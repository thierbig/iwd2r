#include "launcher/core/release.h"

#include "launcher/core/copy.h"
#include "launcher/core/json.h"
#include "launcher/core/launcher.h"
#include "launcher/core/unzip.h"

#include "monocypher-ed25519.h"

#include <algorithm>
#include <array>
#include <set>

namespace launcher {

const char* const kReleaseList = "iwd2r-release.txt";

namespace {

    constexpr char kSignature[] = "iwd2r-signature-1 ";
    // Far more than a list needs; a server can't fill the memory.
    constexpr uint64_t kMostText = 4u * 1024u * 1024u;
    constexpr uint64_t kMostBytes = 4ull * 1000 * 1000 * 1000;

    int Digit(char c)
    {
        return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10
                                                                     : -1;
    }

    template <size_t N>
    bool FromHex(const std::string& text, std::array<uint8_t, N>& bytes)
    {
        if (text.size() != N * 2)
            return false;
        for (size_t i = 0; i < N; ++i) {
            const int high = Digit(text[i * 2]);
            const int low = Digit(text[i * 2 + 1]);
            if (high < 0 || low < 0)
                return false;
            bytes[i] = static_cast<uint8_t>(high * 16 + low);
        }
        return true;
    }

    // The list without its first line, or nothing when the signature isn't
    // ours.
    std::optional<std::string> Signed(const std::string& text, const std::string& key)
    {
        const std::string start = kSignature;
        std::array<uint8_t, 32> publicKey {};
        std::array<uint8_t, 64> signature {};
        const size_t line = start.size() + signature.size() * 2;
        if (text.size() <= line || text.compare(0, start.size(), start) != 0 || text[line] != '\n')
            return std::nullopt;
        if (!FromHex(key, publicKey) || !FromHex(text.substr(start.size(), signature.size() * 2), signature))
            return std::nullopt;
        const std::string list = text.substr(line + 1);
        if (crypto_ed25519_check(signature.data(), publicKey.data(), reinterpret_cast<const uint8_t*>(list.data()), list.size()) != 0)
            return std::nullopt;
        return list;
    }

    bool ReadFile(const Json& json, ReleaseFile& file)
    {
        std::array<uint8_t, 32> hash {};
        const int64_t size = json["size"].AsInt(-1);
        file.name = json["name"].AsText();
        file.size = static_cast<uint64_t>(std::max<int64_t>(0, size));
        file.sha256 = json["sha256"].AsText();
        return size >= 0 && file.size <= kMostBytes && SafeEntryName(file.name) && FromHex(file.sha256, hash);
    }

    class TextSink : public HttpSink {
    public:
        bool Begin(int status, uint64_t start) override
        {
            m_status = status;
            m_text.clear();
            return status == 200 && start == 0;
        }
        bool Write(const char* data, size_t size) override
        {
            m_tooLong = m_text.size() + size > kMostText;
            if (!m_tooLong)
                m_text.append(data, size);
            return !m_tooLong;
        }
        const std::string& Text() const { return m_text; }
        int Status() const { return m_status; }
        bool TooLong() const { return m_tooLong; }

    private:
        std::string m_text;
        int m_status = 0;
        bool m_tooLong = false;
    };

    const char* SystemKind()
    {
#if defined(_WIN32) && defined(_WIN64)
        return "windows-x64";
#elif defined(_WIN32)
        return "windows-x86";
#elif defined(__APPLE__)
        return "macos";
#elif defined(__x86_64__)
        return "linux-x64";
#else
        return "other";
#endif
    }

}

const ReleaseFile* Release::Find(const std::string& name) const
{
    const auto it = std::find_if(files.begin(), files.end(), [&](const ReleaseFile& file) { return file.name == name; });
    return it == files.end() ? nullptr : &*it;
}

uint64_t Release::Bytes() const
{
    uint64_t bytes = 0;
    for (const ReleaseFile& file : files)
        bytes += file.size;
    return bytes;
}

// Not a constant, so that no compiler takes it apart: tools/release_pack.py
// looks for the key in the finished program.
extern char g_releaseKey[];
char g_releaseKey[] = IWD2R_RELEASE_KEY;

ReleaseSource OurReleases()
{
    ReleaseSource source;
    source.page = IWD2R_RELEASE_PAGE;
    source.url = IWD2R_RELEASE_URL;
    source.key = g_releaseKey;
    source.system = SystemKind();
    return source;
}

Result ReadRelease(const std::string& text, const ReleaseSource& source, Release& release)
{
    release = Release();
    const std::optional<std::string> list = Signed(text, source.key);
    if (!list)
        return { Code::Refused, "The newest release isn't signed with iwd2r's key, so it isn't used." };
    const Result unclear { Code::Refused, "The newest release's list of files can't be read, so it isn't used." };
    const std::optional<Json> json = Json::Parse(*list);
    if (!json || (*json)["what"].AsText() != "iwd2r release")
        return unclear;
    // Every format to come keeps these two, so that an old launcher can say
    // that it is too old.
    const std::optional<Version> version = Version::Parse((*json)["version"].AsText());
    const std::optional<Version> oldest = Version::Parse((*json)["launcher"].AsText());
    if (!version || !oldest)
        return unclear;
    release.version = *version;
    release.launcher = *oldest;
    const Result tooOld { Code::OldLauncher, "Version " + version->Text() + " is out, but this launcher is too old to install it. Get it from " + source.page + "." };
    if ((*json)["format"].AsInt() != 1)
        return tooOld;
    release.saveFormat = static_cast<int>((*json)["save_format"].AsInt());
    for (const Json& note : (*json)["notes"].Items())
        release.notes.push_back(note.AsText());
    const Json* system = (*json)["systems"].Find(source.system);
    if (system == nullptr)
        return { Code::NoProgram, "Version " + version->Text() + " isn't made for this system (" + source.system + ")." };
    if (!ReadFile((*system)["archive"], release.archive) || release.archive.name.find('/') != std::string::npos)
        return unclear;
    std::set<std::string> names;
    for (const Json& item : (*system)["files"].Items()) {
        ReleaseFile file;
        // On Windows two names that differ only in case are one file.
        if (!ReadFile(item, file) || !names.insert(LowerAscii(file.name)).second || EqualsNoCase(file.name, kReleaseList))
            return unclear;
        release.files.push_back(std::move(file));
    }
    if (release.Find(kProgramName) == nullptr || release.Find(kLauncherName) == nullptr || release.Bytes() > kMostBytes)
        return unclear;
    release.text = text;
    return OwnVersion() < *oldest ? tooOld : Result();
}

Result FetchRelease(const ReleaseSource& source, System& system, Job& job, Release& release)
{
    job.Begin("Looking for a newer version", 0);
    TextSink sink;
    const HttpEnd end = system.Web().Get(source.url + "/latest/download/" + kReleaseList, 0, sink, job);
    if (job.Stopping())
        return { Code::Stopped, "Stopped." };
    if (sink.TooLong())
        return { Code::Refused, "The answer from " + source.page + " isn't a release, so it isn't used." };
    if (sink.Status() != 200 || !end.whole) {
        const std::string why = sink.Status() != 0 && sink.Status() != 200 ? "the server answered " + std::to_string(sink.Status()) : end.error.empty() ? "the connection broke off"
                                                                                                                                                        : end.error;
        return { Code::NoNetwork, "Couldn't look for a newer version (" + why + ")." };
    }
    return ReadRelease(sink.Text(), source, release);
}

std::string ReleaseUrl(const ReleaseSource& source, const Release& release, const std::string& file)
{
    return source.url + "/download/v" + release.version.Text() + "/" + file;
}

Result CheckRelease(const Release& release, const stdfs::path& folder, Job* job)
{
    for (const ReleaseFile& file : release.files) {
        const stdfs::path path = folder / FromUtf8(file.name);
        std::error_code ec;
        std::string hash;
        const bool good = stdfs::file_size(path, ec) == file.size && !ec && HashFile(path, hash, job) && hash == file.sha256;
        if (job != nullptr && job->Stopping())
            return { Code::Stopped, "Stopped." };
        if (!good)
            return { Code::Damaged, "The file " + file.name + " of version " + release.version.Text() + " isn't as it was released." };
    }
    return {};
}

}
