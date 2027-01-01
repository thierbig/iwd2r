#include "launcher/core/pack.h"

#include "launcher/core/json.h"
#include "launcher/core/launcher.h"
#include "launcher/core/sha256.h"
#include "launcher/core/signed.h"
#include "launcher/core/unzip.h"

#include <algorithm>
#include <cerrno>
#include <cstdlib>
#include <cstring>
#include <set>

namespace launcher {

const char* const kPackIndex = "iwd2r-hd-pack.txt";

namespace {

    // Far more than they need; a server can't fill the memory.
    constexpr uint64_t kMostIndex = 1024u * 1024u;
    constexpr uint64_t kMostList = 32u * 1024u * 1024u;
    constexpr uint64_t kMostBytes = 4ull * 1000 * 1000 * 1000;
    // Bytes nobody needs between two files cost less than another request.
    constexpr uint64_t kGap = 512u * 1024u;
    constexpr char kPart[] = ".part";
    constexpr char kStopped[] = "Stopped. The download goes on where it was when you start it again.";

    bool GoodId(const std::string& id)
    {
        return !id.empty() && id.size() <= 20 && id.find_first_not_of("abcdefghijklmnopqrstuvwxyz") == std::string::npos;
    }

    // Only what the game reads: its creature pack and the folders of its HD
    // pack.
    bool GoodFolder(const std::string& folder)
    {
        return folder == "creatures" || (folder.compare(0, 3, "hd/") == 0 && GoodId(folder.substr(3)));
    }

    // A way below the releases' address, which it can't leave.
    bool GoodAddress(const std::string& name)
    {
        return SafeEntryName(name) && name.find_first_of("%#& ") == std::string::npos && name.find("//") == std::string::npos;
    }

    bool ReadNumber(const Json& json, uint64_t least, uint64_t most, uint64_t& number)
    {
        const int64_t value = json.AsInt(-1);
        number = static_cast<uint64_t>(std::max<int64_t>(0, value));
        return value >= 0 && number >= least && number <= most;
    }

    bool ReadPart(const Json& json, PackPart& part)
    {
        constexpr uint64_t kMuch = uint64_t(1) << 50;
        uint64_t version = 0;
        const std::optional<Version> game = Version::Parse(json["game"].AsText());
        part.id = json["id"].AsText();
        part.name = json["name"].AsText();
        part.about = json["about"].AsText();
        part.folder = json["folder"].AsText();
        part.optional = json["optional"].AsBool();
        part.list.name = json["list"]["name"].AsText();
        part.list.sha256 = json["list"]["sha256"].AsText();
        if (!GoodId(part.id) || part.name.empty() || !GoodFolder(part.folder) || !game || !ReadNumber(json["version"], 1, 1000000, version))
            return false;
        part.version = static_cast<int>(version);
        part.game = *game;
        return ReadNumber(json["files"], 1, 1000000, part.files) && ReadNumber(json["bytes"], 1, kMuch, part.bytes) && ReadNumber(json["download"], 1, kMuch, part.download)
            && ReadNumber(json["list"]["size"], 1, kMostList, part.list.size) && GoodAddress(part.list.name) && IsSha256(part.list.sha256);
    }

    Json WritePart(const PackPart& part)
    {
        Json json = Json::Object();
        json.Set("id", part.id).Set("name", part.name).Set("about", part.about).Set("folder", part.folder);
        json.Set("version", part.version).Set("game", part.game.Text());
        if (part.optional)
            json.Set("optional", true);
        json.Set("files", part.files).Set("bytes", part.bytes).Set("download", part.download);
        json.Set("list", Json::Object().Set("name", part.list.name).Set("size", part.list.size).Set("sha256", part.list.sha256));
        return json;
    }

    // [ name, size, hash ], and in a list from the server its place.
    bool ReadPackFile(const Json& json, PackFile& file)
    {
        if (json.Items().size() < 3)
            return false;
        file.name = json.Items()[0].AsText();
        file.sha256 = json.Items()[2].AsText();
        // The name for a file that isn't whole ends with .part.
        return ReadNumber(json.Items()[1], 1, kMostBytes, file.size) && IsSha256(file.sha256) && SafeEntryName(file.name) && file.name.find('/') == std::string::npos && !EndsWithNoCase(file.name, kPart);
    }

    // What packs/<part>.json and packs/new/<part>.json hold.
    std::string WriteInstalled(const PackPart& part, int number, const std::vector<PackFile>& files)
    {
        // By hand: the JSON writer gives each value a line of its own.
        std::string text = "{ \"number\": " + std::to_string(number) + ",\n\"part\": " + WritePart(part).Write() + ",\n\"files\": [\n";
        for (size_t i = 0; i < files.size(); ++i)
            text += (i == 0 ? "[ " : ",\n[ ") + Json(files[i].name).Write() + ", " + std::to_string(files[i].size) + ", \"" + files[i].sha256 + "\" ]";
        return text + "\n] }\n";
    }

    std::optional<InstalledPart> ReadInstalled(const stdfs::path& path, const std::string& id)
    {
        std::string text;
        InstalledPart installed;
        if (!ReadWholeFile(path, text))
            return std::nullopt;
        const std::optional<Json> json = Json::Parse(text);
        if (!json || !ReadPart((*json)["part"], installed.part) || installed.part.id != id)
            return std::nullopt;
        installed.number = static_cast<int>((*json)["number"].AsInt());
        for (const Json& item : (*json)["files"].Items()) {
            PackFile file;
            if (!ReadPackFile(item, file))
                return std::nullopt;
            installed.files.push_back(std::move(file));
        }
        return installed;
    }

    // The files of a folder with their sizes.
    std::map<std::string, uint64_t> Sizes(const stdfs::path& folder)
    {
        std::map<std::string, uint64_t> sizes;
        std::error_code ec;
        for (stdfs::directory_iterator it(folder, ec), end; !ec && it != end; it.increment(ec)) {
            std::error_code one;
            const uint64_t size = it->file_size(one);
            if (!one)
                sizes[ToUtf8(it->path().filename())] = size;
        }
        return sizes;
    }

    bool HasSize(const std::map<std::string, uint64_t>& sizes, const PackFile& file)
    {
        const auto it = sizes.find(file.name);
        return it != sizes.end() && it->second == file.size;
    }

    // The names before ".json" in a folder.
    std::vector<std::string> Ids(const stdfs::path& folder)
    {
        std::vector<std::string> ids;
        for (const std::string& name : ListNames(folder)) {
            const std::string id = name.size() > 5 ? name.substr(0, name.size() - 5) : std::string();
            if (EndsWithNoCase(name, ".json") && GoodId(id))
                ids.push_back(id);
        }
        return ids;
    }

    Result FullOr(int error, const stdfs::path& path)
    {
        if (error == ENOSPC)
            return { Code::NoSpace, "The disk is full. Make some room and start again: the download goes on where it stopped." };
        return { Code::WriteFailed, "Can't write " + ToUtf8(path) + " (" + std::strerror(error) + ")." };
    }

    // One file to fetch.
    struct Want {
        const PackFile* file = nullptr;
        uint64_t have = 0; // bytes in its .part file
        int wrong = 0; // how often it came damaged
        bool done = false;
    };

    // Takes some files out of a bundle as it comes in.
    class BundleSink : public HttpSink {
    public:
        BundleSink(std::vector<Want*> run, stdfs::path folder, std::string part, uint64_t& done, Job& job)
            : m_run(std::move(run))
            , m_folder(std::move(folder))
            , m_part(std::move(part))
            , m_done(done)
            , m_job(job)
        {
        }

        uint64_t From() const { return m_run.front()->file->at + m_run.front()->have; }
        uint64_t Count() const { return m_run.back()->file->at + m_run.back()->file->size - From(); }

        int Refusal() const { return m_refusal; }
        int WriteError() const { return m_error; }
        const stdfs::path& Path() const { return m_path; }
        bool Took() const { return m_took; }

        bool Begin(int status, uint64_t start) override
        {
            // Without the range we asked for the whole bundle comes, and what
            // is before our files is let go.
            m_pos = status == 206 ? start : 0;
            m_refusal = (status != 200 && status != 206) || m_pos > From() ? status : 0;
            return m_refusal == 0;
        }

        bool Write(const char* data, size_t size) override
        {
            while (size > 0 && m_at < m_run.size()) {
                Want& want = *m_run[m_at];
                const uint64_t next = want.file->at + want.have;
                if (m_pos < next) {
                    const size_t skip = static_cast<size_t>(std::min<uint64_t>(size, next - m_pos));
                    m_pos += skip;
                    data += skip;
                    size -= skip;
                    continue;
                }
                if (!m_file && !Open(want))
                    return false;
                const size_t take = static_cast<size_t>(std::min<uint64_t>(size, want.file->size - want.have));
                errno = 0;
                if (std::fwrite(data, 1, take, m_file.get()) != take)
                    return Failed();
                m_sum.Add(data, take);
                want.have += take;
                m_pos += take;
                m_done += take;
                data += take;
                size -= take;
                m_took = true;
                m_job.Reach(m_done);
                if (want.have == want.file->size && !Finish(want))
                    return false;
            }
            return size == 0;
        }

        // What the transfer left in memory goes to the file.
        void Close()
        {
            errno = 0;
            if (m_file && m_error == 0 && std::fflush(m_file.get()) != 0)
                Failed();
            m_file.reset();
        }

    private:
        bool Failed()
        {
            m_error = errno != 0 ? errno : EIO;
            return false;
        }

        bool Open(Want& want)
        {
            m_path = m_folder / (want.file->sha256 + kPart);
            m_job.At(m_part + ": " + want.file->name);
            m_sum = Sha256();
            // The half that is here already counts for the hash as well.
            if (want.have > 0) {
                std::vector<char> block(256 * 1024);
                const FilePtr there = OpenFile(m_path, "rb");
                uint64_t read = 0;
                for (size_t n = 1; there && n > 0; read += n) {
                    n = std::fread(block.data(), 1, block.size(), there.get());
                    m_sum.Add(block.data(), n);
                }
                if (read != want.have)
                    return Failed();
            }
            errno = 0;
            m_file = OpenFile(m_path, want.have == 0 ? "wb" : "ab");
            return m_file != nullptr || Failed();
        }

        bool Finish(Want& want)
        {
            errno = 0;
            if (std::fflush(m_file.get()) != 0)
                return Failed();
            m_file.reset();
            ++m_at;
            if (m_sum.Finish() == want.file->sha256) {
                want.done = PutFileInPlace(m_path, m_folder / FromUtf8(want.file->name));
                return want.done || Failed();
            }
            std::error_code ec;
            stdfs::remove(m_path, ec);
            m_done -= want.have;
            m_job.Reach(m_done);
            want.have = 0;
            ++want.wrong;
            return true;
        }

        std::vector<Want*> m_run;
        stdfs::path m_folder;
        std::string m_part;
        uint64_t& m_done;
        Job& m_job;
        size_t m_at = 0; // in m_run
        uint64_t m_pos = 0; // in the bundle
        stdfs::path m_path;
        FilePtr m_file;
        Sha256 m_sum;
        bool m_took = false;
        int m_refusal = 0;
        int m_error = 0;
    };

}

// Not a constant, for the same reason as the releases' key.
extern char g_packKey[];
char g_packKey[] = IWD2R_PACK_KEY;

PackSource OurPack()
{
    PackSource source;
    source.page = IWD2R_PACK_PAGE;
    source.url = IWD2R_PACK_URL;
    // The placeholder: no such address can ever exist (RFC 2606).
    if (source.url.find(".invalid") != std::string::npos)
        source.url.clear();
    source.key = g_packKey;
    return source;
}

const PackPart* PackIndex::Find(const std::string& id) const
{
    const auto it = std::find_if(parts.begin(), parts.end(), [&](const PackPart& part) { return part.id == id; });
    return it == parts.end() ? nullptr : &*it;
}

Result ReadPackIndex(const std::string& text, const PackSource& source, PackIndex& index)
{
    index = PackIndex();
    const std::optional<std::string> list = SignedText(text, source.key);
    if (!list)
        return { Code::Refused, "The HD pack's index isn't signed with the right key, so it isn't used." };
    const Result unclear { Code::Refused, "The HD pack's index can't be read, so it isn't used." };
    const std::optional<Json> json = Json::Parse(*list);
    if (!json || (*json)["what"].AsText() != "iwd2r hd pack")
        return unclear;
    // Every format to come keeps this one.
    const std::optional<Version> oldest = Version::Parse((*json)["launcher"].AsText());
    if (!oldest)
        return unclear;
    if ((*json)["format"].AsInt() != 1 || OwnVersion() < *oldest)
        return { Code::OldLauncher, "The newest HD pack needs a newer launcher (" + oldest->Text() + "). Update iwd2r first." };
    uint64_t number = 0;
    if (!ReadNumber((*json)["number"], 1, 1000000, number))
        return unclear;
    index.number = static_cast<int>(number);
    for (const Json& note : (*json)["notes"].Items())
        index.notes.push_back(note.AsText());
    std::set<std::string> seen;
    for (const Json& item : (*json)["parts"].Items()) {
        PackPart part;
        // Two parts in one folder could not be told apart.
        if (!ReadPart(item, part) || part.version > index.number || !seen.insert(part.id).second || !seen.insert("folder " + part.folder).second)
            return unclear;
        index.parts.push_back(std::move(part));
    }
    return index.parts.empty() ? unclear : Result();
}

Result ReadPackList(const std::string& text, const PackPart& part, PackList& list)
{
    list = PackList();
    const Result unclear { Code::Refused, "The list of the HD pack's part \"" + part.name + "\" isn't the signed one, so it isn't used." };
    if (text.size() != part.list.size || Sha256Of(text) != part.list.sha256)
        return unclear;
    const std::optional<Json> json = Json::Parse(text);
    if (!json)
        return unclear;
    for (const Json& item : (*json)["bundles"].Items()) {
        uint64_t size = 0;
        const std::string name = item.Items().empty() ? std::string() : item.Items()[0].AsText();
        if (item.Items().size() != 2 || !GoodAddress(name) || !ReadNumber(item.Items()[1], 1, kMostBytes, size))
            return unclear;
        list.bundles.emplace_back(name, size);
    }
    std::set<std::string> names;
    for (const Json& item : (*json)["files"].Items()) {
        PackFile file;
        uint64_t bundle = 0;
        // On Windows two names that differ only in case are one file.
        if (item.Items().size() != 5 || !ReadPackFile(item, file) || !names.insert(LowerAscii(file.name)).second)
            return unclear;
        if (list.bundles.empty() || !ReadNumber(item.Items()[3], 0, list.bundles.size() - 1, bundle) || !ReadNumber(item.Items()[4], 0, kMostBytes, file.at) || file.at + file.size > list.bundles[bundle].second)
            return unclear;
        file.bundle = static_cast<size_t>(bundle);
        list.files.push_back(std::move(file));
    }
    return list.files.empty() ? unclear : Result();
}

// What a part lacks. "needs" points into "list", so it can't be copied: with
// Microsoft's library a growing vector would otherwise do that.
struct HdPack::Plan {
    Plan() = default;
    Plan(Plan&&) = default;
    Plan(const Plan&) = delete;
    Plan& operator=(const Plan&) = delete;

    PackPart part;
    PackList list;
    std::vector<const PackFile*> needs; // not as they should be in the part's folder
    std::map<std::string, stdfs::path> have; // by hash: files in there that are
    std::set<std::string> staged; // names that are here already
    uint64_t half = 0; // bytes of files that are here in part
    bool asListed = false; // the part's own list is this one

    // The bytes to fetch, each file once.
    uint64_t Bytes() const
    {
        std::set<std::string> hashes;
        uint64_t bytes = 0;
        for (const PackFile* file : needs) {
            if (have.count(file->sha256) == 0 && hashes.insert(file->sha256).second)
                bytes += file->size;
        }
        return bytes;
    }
};

void HdPack::Open(const stdfs::path& folder)
{
    m_folder = folder;
    std::error_code ec;
    stdfs::remove_all(m_folder / "gone", ec);
    std::vector<InstalledPart> installed;
    for (const std::string& id : Ids(m_folder)) {
        std::optional<InstalledPart> part = ReadInstalled(PartFile(id), id);
        // Its folder is gone when a removal stopped halfway or the player
        // threw it away.
        if (part && (IsFolder(PartFolder(part->part)) || IsFolder(ChangingFolder(id))))
            installed.push_back(std::move(*part));
    }
    const std::lock_guard<std::mutex> guard(m_mutex);
    m_installed = std::move(installed);
}

std::vector<InstalledPart> HdPack::Installed() const
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    return m_installed;
}

std::optional<InstalledPart> HdPack::Current(const std::string& id) const
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    const auto it = std::find_if(m_installed.begin(), m_installed.end(), [&](const InstalledPart& part) { return part.part.id == id; });
    return it == m_installed.end() ? std::nullopt : std::optional<InstalledPart>(*it);
}

bool HdPack::Has(const std::string& folder) const
{
    const std::lock_guard<std::mutex> guard(m_mutex);
    return std::any_of(m_installed.begin(), m_installed.end(), [&](const InstalledPart& part) { return part.part.folder == folder || part.part.folder.compare(0, folder.size() + 1, folder + "/") == 0; });
}

int HdPack::Number() const
{
    std::string text;
    int number = ReadWholeFile(m_folder / "number.txt", text) ? std::atoi(text.c_str()) : 0;
    for (const InstalledPart& part : Installed())
        number = std::max(number, part.number);
    return number;
}

Result HdPack::Look(const PackSource& source, Job& job, PackIndex& index) const
{
    job.Begin("Looking for the HD pack", 0);
    TextSink sink(kMostIndex);
    const HttpEnd end = m_system.Web().Get(source.url + "/latest/download/" + kPackIndex, 0, sink, job);
    if (job.Stopping())
        return { Code::Stopped, "Stopped." };
    if (sink.TooLong())
        return { Code::Refused, "The answer from " + source.page + " isn't the HD pack's index, so it isn't used." };
    if (!sink.Whole(end))
        return { Code::NoNetwork, "Couldn't look for the HD pack (" + sink.Trouble(end) + ")." };
    if (const Result result = ReadPackIndex(sink.Text(), source, index); !result.Good())
        return result;
    // A signed one from long ago would bring old mistakes back.
    if (index.number < Number()) {
        index = PackIndex();
        return { Code::Refused, "The HD pack on " + source.page + " is older than yours, so it isn't used." };
    }
    return {};
}

Result HdPack::GetList(const PackSource& source, const PackPart& part, Job& job, PackList& list) const
{
    for (size_t attempt = 0;; ++attempt) {
        TextSink sink(part.list.size);
        const HttpEnd end = m_system.Web().Get(source.url + "/" + part.list.name, 0, sink, job);
        if (job.Stopping())
            return { Code::Stopped, kStopped };
        if (sink.TooLong() || sink.Whole(end))
            return ReadPackList(sink.TooLong() ? std::string() : sink.Text(), part, list);
        if (attempt == 2)
            return { Code::NoNetwork, "Can't download the HD pack from " + source.page + ": " + sink.Trouble(end) + ". Try again later: what is here already is kept." };
        job.Wait(source.waits.empty() ? 0 : source.waits.front());
    }
}

HdPack::Plan HdPack::MakePlan(const PackPart& part, const PackList& list) const
{
    Plan plan;
    plan.part = part;
    plan.list = list;
    const std::map<std::string, uint64_t> sizes = Sizes(PartFolder(part));
    std::map<std::string, std::string> hashes;
    if (const std::optional<InstalledPart> there = Current(part.id)) {
        plan.asListed = there->part.list.sha256 == part.list.sha256;
        for (const PackFile& file : there->files) {
            if (!HasSize(sizes, file))
                continue;
            hashes[file.name] = file.sha256;
            plan.have.emplace(file.sha256, PartFolder(part) / FromUtf8(file.name));
        }
    }
    for (const PackFile& file : plan.list.files) {
        const auto it = hashes.find(file.name);
        if (it == hashes.end() || it->second != file.sha256)
            plan.needs.push_back(&file);
    }
    return plan;
}

Result HdPack::Costs(const PackSource& source, const PackIndex& index, Job& job, std::map<std::string, uint64_t>& bytes) const
{
    for (const PackPart& part : index.parts) {
        const std::optional<InstalledPart> there = Current(part.id);
        if (!there) {
            bytes[part.id] = part.download;
            continue;
        }
        PackList list;
        if (there->part.list.sha256 == part.list.sha256) {
            // The same files; some may be gone.
            list.files = there->files;
        } else if (const Result result = GetList(source, part, job, list); !result.Good()) {
            return result;
        }
        const Plan plan = MakePlan(part, list);
        // One that only loses files, or has them already, still changes.
        bytes[part.id] = plan.needs.empty() && plan.asListed ? 0 : std::max<uint64_t>(1, plan.Bytes());
    }
    return {};
}

// Looks at what an earlier try left. The player may have had a power cut
// since, so each file is read.
Result HdPack::Staged(Plan& plan, Job& job) const
{
    const stdfs::path folder = NewFolder(plan.part.id);
    const std::map<std::string, uint64_t> sizes = Sizes(folder);
    if (sizes.empty())
        return {};
    uint64_t bytes = 0;
    for (const auto& file : sizes)
        bytes += EndsWithNoCase(file.first, kPart) ? 0 : file.second;
    job.Begin("Checking what is here already", bytes);
    std::map<std::string, const PackFile*> names;
    std::set<std::string> hashes;
    for (const PackFile* file : plan.needs) {
        names[file->name] = file;
        hashes.insert(file->sha256 + kPart);
    }
    for (const auto& [name, size] : sizes) {
        std::error_code ec;
        std::string hash;
        const auto it = names.find(name);
        const bool good = it != names.end() ? size == it->second->size && HashFile(folder / FromUtf8(name), hash, &job) && hash == it->second->sha256
                                            : hashes.count(name) != 0;
        if (job.Stopping())
            return { Code::Stopped, kStopped };
        if (!good)
            stdfs::remove(folder / FromUtf8(name), ec);
        else if (it != names.end())
            plan.staged.insert(name);
        else
            plan.half += size;
    }
    return {};
}

Result HdPack::Download(const PackSource& source, Plan& plan, uint64_t& done, Job& job) const
{
    const stdfs::path folder = NewFolder(plan.part.id);
    std::error_code ec;
    stdfs::create_directories(folder, ec);
    std::set<std::string> here;
    for (const PackFile* file : plan.needs) {
        if (plan.staged.count(file->name) != 0)
            here.insert(file->sha256);
    }
    std::vector<Want> wants;
    for (const PackFile* file : plan.needs) {
        if (plan.have.count(file->sha256) != 0 || !here.insert(file->sha256).second)
            continue; // copied from there in the end
        Want want;
        want.file = file;
        want.have = stdfs::file_size(folder / (file->sha256 + kPart), ec);
        if (ec || want.have >= file->size)
            want.have = 0;
        done += want.have;
        wants.push_back(want);
    }
    std::stable_sort(wants.begin(), wants.end(), [](const Want& a, const Want& b) { return a.file->bundle != b.file->bundle ? a.file->bundle < b.file->bundle : a.file->at < b.file->at; });
    job.Reach(done);

    std::string damaged;
    size_t idle = 0; // tries in a row that brought nothing
    while (true) {
        // The files that lie together, in one request.
        std::vector<Want*> run;
        uint64_t end = 0;
        for (Want& want : wants) {
            if (want.done || want.wrong >= 2)
                continue;
            if (!run.empty() && (want.file->bundle != run.front()->file->bundle || want.file->at < end || want.file->at - end > kGap || want.have > 0))
                break;
            run.push_back(&want);
            end = want.file->at + want.file->size;
        }
        if (run.empty())
            break;
        const std::string bundle = plan.list.bundles[run.front()->file->bundle].first;
        BundleSink sink(run, folder, plan.part.name, done, job);
        const HttpEnd answer = m_system.Web().Get(source.url + "/" + bundle, sink.From(), sink, job, sink.Count());
        sink.Close();
        if (sink.WriteError() != 0)
            return FullOr(sink.WriteError(), sink.Path());
        if (job.Stopping())
            return { Code::Stopped, kStopped };
        for (const Want* want : run) {
            if (want->wrong >= 2)
                damaged = want->file->name;
        }
        if (std::all_of(run.begin(), run.end(), [](const Want* want) { return want->done || want->wrong > 0; })) {
            idle = 0;
            continue;
        }
        idle = sink.Took() ? 0 : idle + 1;
        const int status = sink.Refusal();
        // Asking again doesn't help, but for "too long" and "too often".
        const bool final = status >= 400 && status < 500 && status != 408 && status != 429;
        if (final || idle > source.waits.size()) {
            const std::string why = status != 0 ? "the server answered " + std::to_string(status) : answer.error.empty() ? "the connection broke off"
                                                                                                                         : answer.error;
            return { Code::NoNetwork, "Can't download the HD pack from " + source.page + ": " + why + ". Try again later: the download goes on where it stopped." };
        }
        job.Wait(idle == 0 ? 300 : source.waits[idle - 1]);
        if (job.Stopping())
            return { Code::Stopped, kStopped };
    }
    if (!damaged.empty())
        return { Code::Refused, "The file " + damaged + " from " + source.page + " isn't the signed one, twice in a row, so \"" + plan.part.name + "\" stays as it is. Try again later." };
    return {};
}

// Everything that was fetched is here. What the part has twice is copied,
// and then the part waits for Place.
Result HdPack::Complete(const PackIndex& index, Plan& plan, Job& job) const
{
    const stdfs::path folder = NewFolder(plan.part.id);
    std::map<std::string, uint64_t> sizes = Sizes(folder);
    std::map<std::string, stdfs::path> sources = plan.have;
    for (const PackFile* file : plan.needs) {
        if (HasSize(sizes, *file))
            sources[file->sha256] = folder / FromUtf8(file->name);
    }
    for (const PackFile* file : plan.needs) {
        if (HasSize(sizes, *file))
            continue;
        if (job.Stopping())
            return { Code::Stopped, kStopped };
        CopiedFile copied;
        const auto from = sources.find(file->sha256);
        const Result result = from == sources.end() ? Result { Code::Damaged, {} } : CopyOneFile(from->second, folder / FromUtf8(file->name), nullptr, copied);
        if (result.code == Code::NoSpace || result.code == Code::WriteFailed)
            return result;
        if (!result.Good() || copied.hash != file->sha256) {
            // The one in the part's folder is damaged; Fetch gets this one
            // from the server then.
            std::error_code ec;
            stdfs::remove(folder / FromUtf8(file->name), ec);
            plan.have.erase(file->sha256);
            return { Code::Damaged, "The file " + file->name + " of the HD pack is damaged on this disk. Repair finds such files." };
        }
        sources[file->sha256] = folder / FromUtf8(file->name);
    }
    job.At(plan.part.name + ": writing everything to the disk");
    std::vector<stdfs::path> files;
    for (const PackFile* file : plan.needs)
        files.push_back(folder / FromUtf8(file->name));
    std::error_code ec;
    stdfs::create_directories(folder, ec);
    FlushFolder(folder, files);
    if (!WriteFileSafely(NewFile(plan.part.id), WriteInstalled(plan.part, index.number, plan.list.files)))
        return { Code::WriteFailed, "Can't write " + ToUtf8(NewFile(plan.part.id)) + "." };
    return {};
}

Result HdPack::Fetch(const PackSource& source, const PackIndex& index, const std::vector<std::string>& ids, Job& job) const
{
    if (index.number < Number())
        return { Code::Refused, "The HD pack on " + source.page + " is older than yours, so it isn't used." };
    std::error_code ec;
    stdfs::create_directories(m_folder / "new", ec);
    std::string wanted;
    std::vector<Plan> plans;
    for (const std::string& id : ids) {
        const PackPart* const part = index.Find(id);
        if (part == nullptr)
            return { Code::BadAnswers, "The HD pack has no part \"" + id + "\"." };
        wanted += id + "\n";
    }
    if (!WriteFileSafely(m_folder / "new" / "wanted.txt", wanted))
        return { Code::WriteFailed, "Can't write in " + ToUtf8(m_folder) + "." };
    job.Begin("Asking for the HD pack's lists", 0);
    uint64_t total = 0;
    uint64_t room = 0;
    for (const PackPart& part : index.parts) {
        if (std::find(ids.begin(), ids.end(), part.id) == ids.end())
            continue;
        PackList list;
        if (const Result result = GetList(source, part, job, list); !result.Good())
            return result;
        Plan plan = MakePlan(part, list);
        if (plan.needs.empty() && plan.asListed)
            continue;
        const std::optional<InstalledPart> waiting = ReadInstalled(NewFile(part.id), part.id);
        if (waiting && waiting->part.list.sha256 == part.list.sha256)
            continue; // only Place is missing
        // Another list than the waiting part's: it isn't complete any more.
        if (!stdfs::remove(NewFile(part.id), ec) && ec)
            return { Code::WriteFailed, "Can't write in " + ToUtf8(m_folder) + "." };
        if (const Result result = Staged(plan, job); !result.Good())
            return result;
        total += plan.Bytes();
        for (const PackFile* file : plan.needs)
            room += plan.staged.count(file->name) == 0 ? file->size : 0;
        room -= std::min(room, plan.half);
        plans.push_back(std::move(plan));
    }
    const uint64_t spare = m_system.FreeSpace(m_folder);
    if (!plans.empty() && spare < room + kSpareRoom)
        return { Code::NoSpace, "Not enough room on this disk for the HD pack: " + SizeText(room + kSpareRoom) + " are needed, " + SizeText(spare) + " are free." };

    Result all;
    uint64_t done = 0;
    job.Begin("Downloading the HD pack", total);
    for (Plan& plan : plans) {
        std::set<std::string> counted;
        for (const PackFile* file : plan.needs) {
            if (plan.staged.count(file->name) != 0 && plan.have.count(file->sha256) == 0 && counted.insert(file->sha256).second)
                done += file->size;
        }
        const uint64_t before = done;
        Result result = Download(source, plan, done, job);
        if (result.Good())
            result = Complete(index, plan, job);
        for (size_t left = plan.have.size() + 1; result.code == Code::Damaged && plan.have.size() < left;) {
            left = plan.have.size();
            result = Download(source, plan, done, job);
            if (result.Good())
                result = Complete(index, plan, job);
        }
        // One bad part is no reason to leave the others out.
        if (result.code == Code::Refused || result.code == Code::Damaged) {
            all = all.Good() ? result : all;
            done = before;
            continue;
        }
        if (!result.Good())
            return result;
    }
    if (all.Good())
        stdfs::remove(m_folder / "new" / "wanted.txt", ec);
    return all;
}

std::vector<std::string> HdPack::Waiting() const
{
    return Ids(m_folder / "new");
}

std::vector<std::string> HdPack::Unfinished() const
{
    std::vector<std::string> ids;
    std::string text;
    ReadWholeFile(m_folder / "new" / "wanted.txt", text);
    for (size_t pos = 0; pos < text.size();) {
        const size_t end = std::min(text.find('\n', pos), text.size());
        const std::string id = Trim(text.substr(pos, end - pos));
        if (GoodId(id))
            ids.push_back(id);
        pos = end + 1;
    }
    return ids;
}

uint64_t HdPack::UnfinishedBytes() const
{
    uint64_t bytes = 0;
    std::error_code ec;
    for (stdfs::recursive_directory_iterator it(m_folder / "new", ec), end; !ec && it != end; it.increment(ec)) {
        std::error_code one;
        const uint64_t size = it->is_regular_file(one) ? it->file_size(one) : 0;
        bytes += one ? 0 : size;
    }
    return bytes;
}

void HdPack::DropUnfinished() const
{
    std::error_code ec;
    stdfs::remove(m_folder / "new" / "wanted.txt", ec);
    for (const std::string& name : ListNames(m_folder / "new")) {
        // A change that has begun can only go forward.
        if (GoodId(name) && !IsFile(NewFile(name)))
            stdfs::remove_all(NewFolder(name), ec);
    }
}

Result HdPack::Place(Job& job)
{
    Result all;
    for (const std::string& id : Waiting()) {
        const Result result = PlaceOne(id, job);
        if (all.Good())
            all = result;
    }
    return all;
}

// Every step can be done twice: a power cut between any two of them, and the
// next Place goes through all of them again.
Result HdPack::PlaceOne(const std::string& id, Job& job)
{
    std::error_code ec;
    const std::optional<InstalledPart> next = ReadInstalled(NewFile(id), id);
    if (!next) {
        stdfs::remove(NewFile(id), ec);
        return { Code::Damaged, "The downloaded part \"" + id + "\" of the HD pack isn't complete. Download it again: what is here is kept." };
    }
    job.Begin("Putting \"" + next->part.name + "\" in place", 0, false);
    const stdfs::path target = PartFolder(next->part);
    const stdfs::path changing = ChangingFolder(id);
    const stdfs::path fresh = NewFolder(id);
    const bool begun = IsFolder(changing);
    const std::map<std::string, uint64_t> arrived = Sizes(fresh);
    const std::map<std::string, uint64_t> there = Sizes(begun ? changing : target);
    for (const PackFile& file : next->files) {
        if (HasSize(arrived, file) || HasSize(there, file))
            continue;
        if (begun)
            break; // too late to turn back; Repair finds what is missing
        stdfs::remove(NewFile(id), ec);
        return { Code::Damaged, "The file " + file.name + " of the HD pack is missing. Download \"" + next->part.name + "\" again: what is here is kept." };
    }

    const Result busy { Code::WriteFailed, "Can't change " + ToUtf8(target) + ". Close what uses it; the launcher tries again before the next start of the game." };
    stdfs::create_directories(changing.parent_path(), ec);
    stdfs::create_directories(target.parent_path(), ec);
    if (!begun && IsFolder(target)) {
        if (!RenameFolder(target, changing, ec))
            return busy;
    } else if (!begun && IsFolder(fresh)) {
        // A new part: its folder is complete as it is.
        if (!RenameFolder(fresh, changing, ec))
            return busy;
    }
    job.At("away");
    std::set<std::string> names;
    for (const PackFile& file : next->files) {
        names.insert(LowerAscii(file.name));
        if (arrived.count(file.name) == 0 || !IsFile(fresh / FromUtf8(file.name)))
            continue;
        stdfs::rename(fresh / FromUtf8(file.name), changing / FromUtf8(file.name), ec);
        if (ec)
            return busy;
        job.At(file.name);
    }
    if (const std::optional<InstalledPart> before = ReadInstalled(PartFile(id), id)) {
        for (const PackFile& file : before->files) {
            // Windows takes two names that differ only in case for one file.
            if (names.count(LowerAscii(file.name)) == 0)
                stdfs::remove(changing / FromUtf8(file.name), ec);
        }
    }
    job.At("changed");
    if (!RenameFolder(changing, target, ec))
        return busy;
    job.At("in place");
    if (next->number > Number())
        (void)WriteFileSafely(m_folder / "number.txt", std::to_string(next->number) + "\n");
    if (!PutFileInPlace(NewFile(id), PartFile(id)))
        return busy;
    FlushFolder(m_folder, {});
    job.At("noted");
    stdfs::remove_all(fresh, ec);
    const std::lock_guard<std::mutex> guard(m_mutex);
    m_installed.erase(std::remove_if(m_installed.begin(), m_installed.end(), [&](const InstalledPart& part) { return part.part.id == id; }), m_installed.end());
    m_installed.push_back(*next);
    return {};
}

Result HdPack::Remove(const std::vector<std::string>& ids, Job& job)
{
    for (const std::string& id : ids) {
        const std::optional<InstalledPart> part = Current(id);
        std::error_code ec;
        if (!part)
            continue;
        job.Begin("Removing \"" + part->part.name + "\"", 0);
        const stdfs::path gone = m_folder / "gone" / id;
        stdfs::create_directories(gone.parent_path(), ec);
        stdfs::remove_all(gone, ec);
        // Away first and deleted then: the game never sees half of it.
        if (IsFolder(PartFolder(part->part)) && !RenameFolder(PartFolder(part->part), gone, ec))
            return { Code::WriteFailed, "Can't remove " + ToUtf8(PartFolder(part->part)) + ". Close what uses it and try again." };
        job.At("away");
        stdfs::remove(NewFile(id), ec);
        stdfs::remove_all(NewFolder(id), ec);
        stdfs::remove(PartFile(id), ec);
        {
            const std::lock_guard<std::mutex> guard(m_mutex);
            m_installed.erase(std::remove_if(m_installed.begin(), m_installed.end(), [&](const InstalledPart& other) { return other.part.id == id; }), m_installed.end());
        }
        stdfs::remove_all(gone, ec);
    }
    return {};
}

Result HdPack::Check(Job& job, RepairReport& report)
{
    const std::vector<InstalledPart> parts = Installed();
    uint64_t bytes = 0;
    for (const InstalledPart& part : parts)
        bytes += part.part.bytes;
    job.Begin("Checking the HD pack", bytes);
    size_t lost = 0;
    for (const InstalledPart& part : parts) {
        for (const PackFile& file : part.files) {
            const stdfs::path path = PartFolder(part.part) / FromUtf8(file.name);
            std::error_code ec;
            std::string hash;
            job.At(part.part.name + ": " + file.name);
            const bool good = stdfs::file_size(path, ec) == file.size && !ec && HashFile(path, hash, &job) && hash == file.sha256;
            if (job.Stopping())
                return { Code::Stopped, "Stopped." };
            ++report.checked;
            if (good)
                continue;
            stdfs::remove(path, ec);
            report.lost.push_back("HD pack: " + part.part.name + ", " + file.name);
            ++lost;
        }
    }
    if (lost == 0)
        return {};
    return { Code::Damaged, std::to_string(lost) + (lost == 1 ? " file" : " files") + " of the HD pack " + (lost == 1 ? "is" : "are") + " damaged or missing. The game shows its own art there. Get the HD pack's update to have " + (lost == 1 ? "it" : "them") + " again." };
}

}
