#include "launcher/core/github.h"

#include "launcher/core/copy.h"
#include "launcher/core/download.h"
#include "launcher/core/http.h"
#include "launcher/core/json.h"

#include <algorithm>
#include <cerrno>
#include <cstring>

namespace launcher {

namespace {

    // No mod comes near this; an endless answer must not fill the disk.
    constexpr uint64_t kLargest = 4000000000;

    class TextSink : public HttpSink {
    public:
        bool Begin(int status, uint64_t) override
        {
            text.clear();
            return status == 200;
        }
        bool Write(const char* data, size_t size) override
        {
            if (text.size() + size > (8u << 20))
                return false;
            text.append(data, size);
            return true;
        }
        std::string text;
    };

    class FileSink : public HttpSink {
    public:
        FileSink(const stdfs::path& path, Job& job)
            : m_path(path)
            , m_job(job)
        {
        }
        bool Begin(int status, uint64_t) override
        {
            if (status != 200)
                return false;
            have = 0;
            m_job.Reach(0);
            m_file = OpenFile(m_path, "wb");
            if (!m_file)
                error = errno != 0 ? errno : EIO;
            return m_file != nullptr;
        }
        bool Write(const char* data, size_t size) override
        {
            if (size > kLargest - have)
                return false;
            errno = 0;
            if (std::fwrite(data, 1, size, m_file.get()) != size) {
                error = errno != 0 ? errno : EIO;
                return false;
            }
            have += size;
            m_job.Reach(have);
            return true;
        }
        bool Close()
        {
            const bool good = m_file && error == 0 && FlushToDisk(m_file.get());
            if (m_file && !good && error == 0)
                error = errno != 0 ? errno : EIO;
            m_file.reset();
            return good;
        }
        uint64_t have = 0;
        int error = 0;

    private:
        stdfs::path m_path;
        Job& m_job;
        FilePtr m_file;
    };

    bool IsName(const std::string& text)
    {
        return !text.empty() && text.size() <= 100 && text != "." && text != ".." && std::all_of(text.begin(), text.end(), [](char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-' || c == '_' || c == '.'; });
    }

    // A release's name as part of an address.
    std::string Escaped(const std::string& text)
    {
        std::string escaped;
        for (const char c : text) {
            if (IsName(std::string(1, c)) || c == '.') {
                escaped += c;
                continue;
            }
            char code[4];
            std::snprintf(code, sizeof(code), "%%%02X", static_cast<unsigned>(static_cast<unsigned char>(c)));
            escaped += code;
        }
        return escaped;
    }

    // Asks GitHub something. missing says that there is no such thing.
    Result Ask(const GitHubPlace& place, const std::string& url, System& system, const Job& job, Json& answer, bool& missing)
    {
        missing = false;
        HttpEnd end;
        TextSink sink;
        for (int i = 0; i < 2; ++i) {
            end = system.Web().Get(url, 0, sink, job);
            if (job.Stopping())
                return { Code::Stopped, "Stopped. Nothing was added." };
            if (end.status != 0)
                break;
            job.Wait(500);
        }
        const std::string page = "github.com/" + place.owner + "/" + place.name;
        if (end.status == 404) {
            missing = true;
            return { Code::NoNetwork, "There is no page " + page + ", or it isn't open to all." };
        }
        // It answers an address only so many times an hour.
        if (end.status == 403 || end.status == 429)
            return { Code::NoNetwork, "GitHub doesn't answer for the moment: it was asked too often from here. Try again in an hour, or download the mod in your browser and drop it here." };
        if (end.status != 200 || !end.whole)
            return { Code::NoNetwork, "Can't reach " + page + ": " + (end.status != 0 && end.status != 200 ? "the server answered " + std::to_string(end.status) : end.error.empty() ? "the connection broke off"
                                                                                                                                                                                     : end.error)
                    + "." };
        std::optional<Json> json = Json::Parse(sink.text);
        if (!json)
            return { Code::NoNetwork, "GitHub's answer about " + page + " can't be read." };
        answer = std::move(*json);
        return {};
    }

    enum class For { All,
        Windows,
        Linux,
        Mac };

    // Authors begin the name with the system, or put it at the end.
    For SystemOf(const std::string& file)
    {
        const auto has = [&](std::initializer_list<const char*> words) {
            for (const std::string word : words) {
                for (size_t at = file.find(word); at != std::string::npos; at = file.find(word, at + 1)) {
                    const auto edge = [&](size_t i) { return i >= file.size() || !((file[i] >= 'a' && file[i] <= 'z') || (file[i] >= '0' && file[i] <= '9')); };
                    if ((at == 0 || edge(at - 1)) && edge(at + word.size()))
                        return true;
                }
            }
            return false;
        };
        return has({ "lin", "linux" }) ? For::Linux : has({ "mac", "osx", "macos" }) ? For::Mac
            : has({ "win", "windows", "win32", "win64" })                            ? For::Windows
                                                                                     : For::All;
    }

#ifdef _WIN32
    constexpr For kHere = For::Windows;
#elif defined(__APPLE__)
    constexpr For kHere = For::Mac;
#else
    constexpr For kHere = For::Linux;
#endif

    // The archive to take; false when a release has only others.
    bool Choose(const Json& assets, const std::string& api, GitHubRelease& release)
    {
        int best = 0;
        for (const Json& asset : assets.Items()) {
            const std::string file = LowerAscii(asset["name"].AsText());
            const std::string url = asset["browser_download_url"].AsText();
            const std::string digest = asset["digest"].AsText();
            // Only from there. The tests' server is api's.
            if (url.compare(0, 19, "https://github.com/") != 0 && (api == kGitHub || url.compare(0, api.size(), api) != 0))
                continue;
            const For system = SystemOf(file);
            const int rank = EndsWithNoCase(file, ".iemod") ? 3 : !EndsWithNoCase(file, ".zip") ? 0
                : system == kHere                                                               ? 2
                : system == For::All                                                            ? 1
                                                                                                : 0;
            const uint64_t size = static_cast<uint64_t>(std::max<int64_t>(0, asset["size"].AsInt()));
            // Of two alike the larger one: the other is an extra.
            if (rank == 0 || rank < best || (rank == best && size <= release.size))
                continue;
            best = rank;
            release.file = asset["name"].AsText();
            release.url = url;
            release.size = size;
            release.sha256 = digest.compare(0, 7, "sha256:") == 0 && digest.size() == 71 ? digest.substr(7) : std::string();
        }
        return best > 0;
    }

}

std::optional<GitHubPlace> ReadGitHub(const std::string& address)
{
    std::string text = address;
    const auto space = [](char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n' || c == '<' || c == '>' || c == '"'; };
    while (!text.empty() && space(text.back()))
        text.pop_back();
    while (!text.empty() && space(text.front()))
        text.erase(0, 1);
    const std::string low = LowerAscii(text);
    size_t at = 0;
    for (const char* const start : { "https://", "http://" })
        at = low.compare(0, std::strlen(start), start) == 0 ? std::strlen(start) : at;
    at += low.compare(at, 4, "www.") == 0 ? 4 : 0;
    if (low.compare(at, 11, "github.com/") != 0)
        return std::nullopt;
    std::vector<std::string> parts { "" };
    for (size_t i = at + 11; i < text.size() && text[i] != '?' && text[i] != '#'; ++i) {
        if (text[i] == '/')
            parts.emplace_back();
        else
            parts.back() += text[i];
    }
    parts.erase(std::remove(parts.begin(), parts.end(), std::string()), parts.end());
    if (parts.size() < 2)
        return std::nullopt;
    if (EndsWithNoCase(parts[1], ".git"))
        parts[1].resize(parts[1].size() - 4);
    if (!IsName(parts[0]) || !IsName(parts[1]))
        return std::nullopt;
    GitHubPlace place { parts[0], parts[1], {} };
    // The page of a release, or a file of one.
    if (parts.size() >= 5 && parts[2] == "releases" && (parts[3] == "tag" || parts[3] == "download") && IsName(parts[4]))
        place.release = parts[4];
    return place;
}

Result FindOnGitHub(const GitHubPlace& place, const std::string& api, System& system, Job& job, GitHubRelease& release)
{
    release = GitHubRelease();
    job.Begin("Asking github.com/" + place.owner + "/" + place.name, 0);
    const std::string base = api + "/repos/" + place.owner + "/" + place.name;
    Json answer;
    bool missing = false;
    Result result = Ask(place, base + (place.release.empty() ? "/releases/latest" : "/releases/tags/" + Escaped(place.release)), system, job, answer, missing);
    if (missing && place.release.empty()) {
        // It may have none, or only early ones.
        result = Ask(place, base + "/releases?per_page=1", system, job, answer, missing);
        if (result.Good() && !answer.Items().empty()) {
            const Json first = answer.Items().front();
            answer = first;
        }
    }
    if (!result.Good())
        return result;
    release.name = answer["tag_name"].AsText();
    if (Choose(answer["assets"], api, release))
        return {};
    std::string which = release.name;
    if (which.empty()) {
        // The files as they are now.
        if (const Result asked = Ask(place, base + "/commits?per_page=1", system, job, answer, missing); !asked.Good())
            return asked;
        if (answer.Items().empty() || !IsName(answer.Items().front()["sha"].AsText()))
            return { Code::NoNetwork, "There is nothing on github.com/" + place.owner + "/" + place.name + " yet." };
        const Json& commit = answer.Items().front();
        which = commit["sha"].AsText();
        release.name = commit["commit"]["committer"]["date"].AsText().substr(0, 10) + " " + which.substr(0, 7);
    }
    release.file = place.name + ".zip";
    release.url = base + "/zipball/" + Escaped(which);
    release.size = 0;
    return {};
}

Result FetchFromGitHub(const GitHubPlace& place, const GitHubRelease& release, const stdfs::path& folder, System& system, Job& job, stdfs::path& path)
{
    const std::string page = "github.com/" + place.owner + "/" + place.name;
    // Its own name is only the server's word.
    const std::string file = place.owner + "-" + place.name + (EndsWithNoCase(release.file, ".iemod") ? ".iemod" : ".zip");
    path = folder / FromUtf8(file);
    if (release.size > 0 && release.sha256.size() == 64)
        return Fetch({ place.name, page, release.url, file, release.size, release.sha256 }, folder, system, job);
    std::error_code ec;
    stdfs::create_directories(folder, ec);
    stdfs::path part = path;
    part += ".part";
    std::string trouble;
    for (int i = 0; i < 3; ++i) {
        job.Begin("Downloading " + place.name + " from " + page, release.size);
        FileSink sink(part, job);
        const HttpEnd end = system.Web().Get(release.url, 0, sink, job);
        const bool written = sink.Close();
        if (sink.error == ENOSPC)
            return { Code::NoSpace, "The disk is full. Make some room and try again." };
        if (sink.error != 0)
            return { Code::WriteFailed, "Can't write " + ToUtf8(part) + " (" + std::strerror(sink.error) + ")." };
        if (job.Stopping()) {
            stdfs::remove(part, ec);
            return { Code::Stopped, "Stopped. Nothing was added." };
        }
        if (written && end.whole && end.status == 200 && (release.size == 0 || sink.have == release.size)) {
            if (!PutFileInPlace(part, path))
                return { Code::WriteFailed, "Can't write " + ToUtf8(path) + "." };
            return {};
        }
        trouble = end.status != 0 && end.status != 200 ? "the server answered " + std::to_string(end.status) : end.error.empty() ? "the connection broke off"
                                                                                                                                 : end.error;
        job.Wait(1000);
    }
    stdfs::remove(part, ec);
    return { Code::NoNetwork, "Can't download " + place.name + " from " + page + ": " + trouble + ". Try again later." };
}

}
