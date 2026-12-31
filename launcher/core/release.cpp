#include "launcher/core/release.h"

#include "launcher/core/copy.h"
#include "launcher/core/json.h"
#include "launcher/core/launcher.h"
#include "launcher/core/signed.h"
#include "launcher/core/unzip.h"

#include <algorithm>
#include <set>

namespace launcher {

const char* const kReleaseList = "iwd2r-release.txt";

namespace {

    // Far more than a list needs; a server can't fill the memory.
    constexpr uint64_t kMostText = 4u * 1024u * 1024u;
    constexpr uint64_t kMostBytes = 4ull * 1000 * 1000 * 1000;

    bool ReadFile(const Json& json, ReleaseFile& file)
    {
        const int64_t size = json["size"].AsInt(-1);
        file.name = json["name"].AsText();
        file.size = static_cast<uint64_t>(std::max<int64_t>(0, size));
        file.sha256 = json["sha256"].AsText();
        return size >= 0 && file.size <= kMostBytes && SafeEntryName(file.name) && IsSha256(file.sha256);
    }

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
    const std::optional<std::string> list = SignedText(text, source.key);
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
        if (!ReadFile(item, file))
            return unclear;
        file.name = NameInVersion(file.name);
        // On Windows two names that differ only in case are one file.
        if (file.name.empty() || !names.insert(LowerAscii(file.name)).second || EqualsNoCase(file.name, kReleaseList))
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
    TextSink sink(kMostText);
    const HttpEnd end = system.Web().Get(source.url + "/latest/download/" + kReleaseList, 0, sink, job);
    if (job.Stopping())
        return { Code::Stopped, "Stopped." };
    if (sink.TooLong())
        return { Code::Refused, "The answer from " + source.page + " isn't a release, so it isn't used." };
    // What the page answers as long as it has no release.
    if (sink.Status() == 404)
        return { Code::NoUpdate, "There is no release yet." };
    if (!sink.Whole(end))
        return { Code::NoNetwork, "Couldn't look for a newer version (" + sink.Trouble(end) + ")." };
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
