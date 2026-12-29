#include "launcher/core/iwd2ee.h"

#include "launcher/core/json.h"
#include "launcher/core/process.h"
#include "launcher/core/sha256.h"
#include "launcher/core/unzip.h"

#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <map>
#include <set>
#include <thread>

namespace launcher {

const std::vector<Iwd2eePart> kIwd2eeParts {
    { 1000, 0, 0, true },
    { 0, 0, 0, true },
    { 1, 0, 0, true },
    { 2, 0, 0, true },
    { 3, 0, 0, true },
    { 96, 0, 0, true },
    { 4, 0, 0, true },
    { 5, 0, 0, true },
    { 6, 1, 0, false },
    { 7, 1, 0, true },
    { 8, 0, 0, true },
    { 94, 0, 0, true },
    { 11, 0, 0, true },
    { 14, 0, 0, true },
    { 27, 0, 0, true },
    { 17, 0, 0, true },
    { 18, 0, 0, true },
    { 20, 0, 0, true },
    { 51, 2, 0, false },
    { 21, 2, 0, true },
    { 23, 0, 0, true },
    { 24, 0, 0, true },
    { 93, 0, 0, true },
    { 36, 0, 0, true },
    { 52, 3, 36, true },
    { 53, 3, 36, false },
    { 37, 0, 0, true },
    { 80, 0, 0, true },
    { 38, 0, 0, true },
    { 39, 0, 0, true },
    { 41, 0, 0, true },
    { 84, 0, 41, true },
    { 42, 4, 0, false },
    { 43, 4, 0, true },
    { 44, 5, 0, true },
    { 45, 5, 0, false },
    { 46, 6, 0, true },
    { 97, 6, 0, false },
    { 47, 7, 0, true },
    { 98, 7, 0, false },
    { 48, 8, 0, true },
    { 49, 8, 0, false },
    { 50, 0, 0, true },
    { 64, 9, 0, true },
    { 66, 9, 0, false },
    { 70, 9, 0, false },
    { 75, 10, 0, true },
    { 76, 10, 0, false },
    { 81, 11, 0, true },
    { 82, 11, 0, false },
    { 85, 0, 0, true },
    { 88, 0, 0, true },
    { 89, 12, 0, true },
    { 90, 12, 0, false },
    { 95, 12, 0, false },
    { 91, 0, 0, true },
    { 92, 0, 0, true },
};

namespace {

    const Iwd2eePart* FindPart(int number)
    {
        const auto it = std::find_if(kIwd2eeParts.begin(), kIwd2eeParts.end(), [&](const Iwd2eePart& part) { return part.number == number; });
        return it == kIwd2eeParts.end() ? nullptr : &*it;
    }

    // A function, because MSVC warns of a condition that never changes.
    bool OnWindows()
    {
#ifdef _WIN32
        return true;
#else
        return false;
#endif
    }

    constexpr char kInstaller[] = "iwd2ee/iwd2ee.tp2";

    // WeiDU's text files. Its Linux and macOS versions take a Windows line
    // end for a part of the text, and then find none of the game's texts.
    bool IsWeiduText(const std::string& name)
    {
        for (const char* end : { ".tra", ".tp2", ".tpa", ".tph", ".baf", ".d" }) {
            if (EndsWithNoCase(name, end))
                return true;
        }
        return false;
    }

    void PlainLines(const std::string& name, std::string& data)
    {
        if (OnWindows() || !IsWeiduText(name))
            return;
        // Only the \r of a line's end.
        size_t to = 0;
        for (size_t from = 0; from < data.size(); ++from) {
            if (data[from] == '\r' && (from + 1 == data.size() || data[from + 1] == '\n'))
                continue;
            data[to++] = data[from];
        }
        data.resize(to);
    }

    // The program is taken from the checked archive again each time, so that
    // nothing changed on the disk since is ever run.
    Result UnpackWeidu(const Iwd2eeSources& sources, const stdfs::path& downloads, Job& job, stdfs::path& program)
    {
        const stdfs::path folder = downloads / "weidu";
        const std::string name = sources.weiduProgram.substr(sources.weiduProgram.rfind('/') + 1);
        program = folder / FromUtf8(name);
        UnpackRequest unpack;
        unpack.archive = downloads / FromUtf8(sources.weidu.file);
        unpack.folder = folder;
        unpack.choose = [&](const std::string& entry) { return entry == sources.weiduProgram ? name : std::string(); };
        // Windows keeps a program that has just run, or that a virus scanner
        // reads, for a moment.
        std::error_code ec;
        Result result;
        for (int i = 0; i < 20; ++i) {
            stdfs::remove(program, ec);
            result = Unpack(unpack, "Unpacking WeiDU", job);
            if (!OnWindows() || result.code != Code::WriteFailed)
                break;
            std::this_thread::sleep_for(std::chrono::milliseconds(250));
        }
        if (!result.Good())
            return result;
        if (!IsFile(program))
            return { Code::Refused, sources.weidu.file + " has no " + sources.weiduProgram + " in it." };
        stdfs::permissions(program, stdfs::perms::owner_all, ec);
        return {};
    }

    // The name of one of the mod's files, without the archive's top folder;
    // empty for anything else.
    std::string ModFile(const std::string& entry)
    {
        const std::string name = entry.substr(std::min(entry.find('/'), entry.size() - 1) + 1);
        return name.compare(0, 7, "iwd2ee/") == 0 ? name : std::string();
    }

    Result UnpackMod(const Iwd2eeSources& sources, const stdfs::path& downloads, const stdfs::path& folder, bool textsOnly, Job& job)
    {
        UnpackRequest unpack;
        unpack.archive = downloads / FromUtf8(sources.mod.file);
        unpack.folder = folder;
        unpack.choose = [&](const std::string& entry) {
            const std::string name = ModFile(entry);
            return !textsOnly || name == kInstaller || (StartsWithNoCase(name, "iwd2ee/tra/") && EndsWithNoCase(name, ".tra")) ? name : std::string();
        };
        unpack.change = PlainLines;
        if (const Result result = Unpack(unpack, "Unpacking the Enhanced Edition", job); !result.Good())
            return result;
        if (!IsFile(folder / "iwd2ee" / "iwd2ee.tp2"))
            return { Code::Refused, sources.mod.file + " has no " + std::string(kInstaller) + " in it." };
        return {};
    }

    // Follows WeiDU's output while it is written.
    class WeiduLog {
    public:
        WeiduLog(stdfs::path path, size_t parts, Job& job)
            : m_path(std::move(path))
            , m_parts(parts)
            , m_job(job)
            , m_start(std::chrono::steady_clock::now())
        {
        }

        void Look()
        {
            if (const FilePtr file = OpenFile(m_path, "rb"); file && std::fseek(file.get(), m_read, SEEK_SET) == 0) {
                char block[4096];
                for (size_t got = 0; (got = std::fread(block, 1, sizeof(block), file.get())) > 0;) {
                    m_read += static_cast<long>(got);
                    m_rest.append(block, got);
                }
            }
            for (size_t end = 0; (end = m_rest.find('\n')) != std::string::npos; m_rest.erase(0, end + 1))
                Line(Trim(m_rest.substr(0, end)));
            const auto minutes = std::chrono::duration_cast<std::chrono::minutes>(std::chrono::steady_clock::now() - m_start).count();
            m_job.At(m_name.empty() ? std::string() : "Part " + std::to_string(m_begun) + " of " + std::to_string(m_parts) + ": " + m_name + (minutes > 0 ? " (" + std::to_string(minutes) + " min)" : std::string()));
        }

        const std::vector<std::string>& Failed() const { return m_failed; }

    private:
        void Line(const std::string& line)
        {
            if (StartsWithNoCase(line, "Installing [")) {
                m_name = line.substr(12, line.rfind(']') == std::string::npos ? std::string::npos : line.rfind(']') - 12);
                // The bar shows finished parts.
                m_job.Reach(m_begun);
                m_begun = std::min(m_begun + 1, m_parts);
            }
            for (const char* sign : { "NOT INSTALLED DUE TO ERRORS", "SKIPPING:", "FATAL ERROR", "Stopping installation because of error" }) {
                if (line.find(sign) != std::string::npos && m_failed.size() < 20)
                    m_failed.push_back(line);
            }
        }

        stdfs::path m_path;
        size_t m_parts;
        Job& m_job;
        std::chrono::steady_clock::time_point m_start;
        long m_read = 0;
        std::string m_rest;
        std::string m_name;
        size_t m_begun = 0;
        std::vector<std::string> m_failed;
    };

    std::string Numbers(const std::vector<int>& numbers)
    {
        std::string text;
        for (const int number : numbers)
            text += (text.empty() ? "" : ", ") + std::to_string(number);
        return text;
    }

}

Iwd2eeSources PinnedSources()
{
    Iwd2eeSources sources;
    // The final release: version 3.4.2 and one more translation.
    sources.mod.name = "the Enhanced Edition";
    sources.mod.page = "github.com/RedChimera/IWD2EE";
    sources.mod.url = "https://github.com/RedChimera/IWD2EE/archive/60de54611b249d3bcca3f6522ef9db5e7ec27339.zip";
    sources.mod.file = "IWD2EE-60de546.zip";
    sources.mod.size = 102845293;
    sources.mod.sha256 = "90f06b5efcb6b8a3f1ac5df5b628abee5295984d5c92292bb913eebdf176140a";
    sources.modContent = "0c8a1dc5748531c19b8f1482b7d67a317fa3cc7dcb38f656c102ba0518d0b7f3";
    sources.weidu.name = "WeiDU";
    sources.weidu.page = "github.com/WeiDUorg/weidu";
#if defined(_WIN32)
    sources.weidu.file = "WeiDU-Windows-251.zip";
    sources.weidu.size = 2322613;
    sources.weidu.sha256 = "a54c6198d6ebed8139793fcacb225500d563657c23fc775b840383f9750493d8";
    sources.weiduProgram = "WeiDU-Windows/weidu.exe";
#elif defined(__APPLE__) && defined(__aarch64__)
    sources.weidu.file = "WeiDU-Mac-ARM-251.zip";
    sources.weidu.size = 2436465;
    sources.weidu.sha256 = "ba050f5a02f56865667adee7ec1c525a34313928182301081b5ec278c29096be";
    sources.weiduProgram = "WeiDU-Mac/weidu";
#elif defined(__APPLE__)
    sources.weidu.file = "WeiDU-Mac-251.zip";
    sources.weidu.size = 2180042;
    sources.weidu.sha256 = "f387eae88aca0d48842708a6a255f6cf6dabe58fc7370cb4521f1661b3a7bc1e";
    sources.weiduProgram = "WeiDU-Mac/weidu";
#else
    sources.weidu.file = "WeiDU-Linux-251.zip";
    sources.weidu.size = 2723764;
    sources.weidu.sha256 = "3e1a34ec5d6e934b1d4a34541a1312d0170b120c6efe903a732415acde3bd3c0";
    sources.weiduProgram = "WeiDU-Linux/weidu";
#endif
    sources.weidu.url = "https://github.com/WeiDUorg/weidu/releases/download/v251.00/" + sources.weidu.file;
    return sources;
}

std::vector<int> RecommendedParts()
{
    std::vector<int> parts;
    for (const Iwd2eePart& part : kIwd2eeParts) {
        if (part.recommended)
            parts.push_back(part.number);
    }
    return parts;
}

std::string PutInOrder(std::vector<int>& parts)
{
    std::set<int> wanted(parts.begin(), parts.end());
    wanted.insert(kIwd2eeCore);
    for (const int number : wanted) {
        const Iwd2eePart* const part = FindPart(number);
        if (part == nullptr)
            return "The Enhanced Edition has no part " + std::to_string(number) + ".";
        if (part->needs != 0 && wanted.count(part->needs) == 0)
            return "The Enhanced Edition's part " + std::to_string(number) + " needs part " + std::to_string(part->needs) + ".";
    }
    parts.clear();
    std::set<int> groups;
    for (const Iwd2eePart& part : kIwd2eeParts) {
        if (wanted.count(part.number) == 0)
            continue;
        if (part.group != 0 && !groups.insert(part.group).second)
            return "The Enhanced Edition's part " + std::to_string(part.number) + " can't go with another one of its group.";
        parts.push_back(part.number);
    }
    return {};
}

Result FetchIwd2ee(const Iwd2eeSources& sources, const stdfs::path& downloads, System& system, Job& job)
{
    // The small one first: a missing connection shows at once either way.
    if (const Result result = Fetch(sources.weidu, downloads, system, job); !result.Good())
        return result;
    Download mod = sources.mod;
    if (!sources.modContent.empty()) {
        mod.sameContent = [&](const stdfs::path& file, Job& work) {
            std::string hash;
            return ModContent(file, work, hash).Good() && hash == sources.modContent;
        };
    }
    return Fetch(mod, downloads, system, job);
}

Result ModContent(const stdfs::path& archive, Job& job, std::string& hash)
{
    UnpackRequest request;
    request.archive = archive;
    request.choose = ModFile;
    std::map<std::string, std::string> files;
    bool twice = false;
    const Result result = ReadZip(request, "Checking what is in the Enhanced Edition's archive", job, [&](const std::string& name, std::string& data) -> Result {
        twice = !files.emplace(name, name + " " + std::to_string(data.size()) + " " + Sha256Of(data) + "\n").second || twice;
        return {};
    });
    if (!result.Good())
        return result;
    if (twice)
        return { Code::Refused, "The archive holds a file twice." };
    Sha256 sum;
    for (const auto& file : files)
        sum.Add(file.second.data(), file.second.size());
    hash = sum.Finish();
    return {};
}

Result ReadPartNames(const Iwd2eeSources& sources, const stdfs::path& downloads, Job& job, std::vector<PartName>& names)
{
    names.clear();
    const stdfs::path folder = downloads / "parts";
    if (const Result result = UnpackMod(sources, downloads, folder, true, job); !result.Good())
        return result;
    ProcessRequest request;
    if (const Result result = UnpackWeidu(sources, downloads, job, request.program); !result.Good())
        return result;
    job.Begin("Reading the Enhanced Edition's parts", 0);
    request.arguments = { "--nogame", "--no-exit-pause", "--noautoupdate", "--list-components-json", kInstaller, "0" };
    request.folder = folder;
    request.log = folder / "parts.txt";
    request.job = &job;
    const ProcessEnd end = RunProcess(request);
    if (end.stopped)
        return { Code::Stopped, "Stopped." };
    if (!end.started)
        return { Code::InstallFailed, "WeiDU didn't start: " + end.error };
    // The list is one line of JSON among other output.
    std::string text;
    ReadWholeFile(request.log, text);
    const size_t start = text.find("[{\"");
    const size_t stop = start == std::string::npos ? start : text.find('\n', start);
    const std::optional<Json> list = start == std::string::npos ? std::nullopt : Json::Parse(Trim(text.substr(start, stop - start)));
    if (end.exitCode != 0 || !list)
        return { Code::InstallFailed, "WeiDU couldn't read the Enhanced Edition's parts. What it said is in " + ToUtf8(request.log) + "." };
    for (const Json& item : list->Items()) {
        PartName part;
        part.number = static_cast<int>(item["number"].AsInt(-1));
        part.name = item["name"].AsText();
        part.group = item["subgroup"].AsText();
        if (FindPart(part.number) != nullptr)
            names.push_back(std::move(part));
    }
    if (names.size() != kIwd2eeParts.size())
        return { Code::InstallFailed, "The list of the Enhanced Edition's parts isn't the expected one." };
    return {};
}

std::vector<int> PartsInWeiduLog(const std::string& log)
{
    std::vector<int> parts;
    for (size_t pos = 0; pos < log.size();) {
        const size_t end = std::min(log.find('\n', pos), log.size());
        const std::string line = Trim(log.substr(pos, end - pos));
        pos = end + 1;
        // ~IWD2EE/IWD2EE.TP2~ #0 #1000 // IWD2EE Core, on Windows with a
        // backslash
        if (!StartsWithNoCase(line, "~iwd2ee/iwd2ee.tp2~") && !StartsWithNoCase(line, "~iwd2ee\\iwd2ee.tp2~"))
            continue;
        const size_t language = line.find('#');
        const size_t number = language == std::string::npos ? language : line.find('#', language + 1);
        if (number != std::string::npos)
            parts.push_back(std::atoi(line.c_str() + number + 1));
    }
    return parts;
}

bool HasIwd2ee(const stdfs::path& game)
{
    const std::optional<stdfs::path> folder = FindChild(game, "override");
    return folder && FindChild(*folder, "M__IEex.lua");
}

Result InstallIwd2ee(const Iwd2eeInstall& install, Job& job)
{
    std::error_code ec;
    if (!FindChild(install.game, "iwd2.exe"))
        return { Code::Incomplete, "Your game has no iwd2.exe, which the Enhanced Edition's installer needs. Install the game again." };
    if (!OnWindows()) {
        // The installer lists this folder by the name in small letters.
        const std::optional<stdfs::path> folder = FindChild(install.game, "override");
        if (folder && folder->filename() != "override")
            stdfs::rename(*folder, install.game / "override", ec);
        if (ec)
            return { Code::WriteFailed, "Can't rename " + ToUtf8(*folder) + " (" + ec.message() + ")." };
    }
    stdfs::create_directories(install.game / "override", ec);
    if (const Result result = UnpackMod(install.sources, install.downloads, install.game, false, job); !result.Good())
        return result;
    ProcessRequest request;
    if (const Result result = UnpackWeidu(install.sources, install.downloads, job, request.program); !result.Good())
        return result;

    const bool ownShaders = FindChild(install.game, "Shaders") || FindChild(install.game, "ddraw.ini") || FindChild(install.game, "aqrit.cfg");
    // Not --yes: it takes the first part of a group instead of the asked one.
    request.arguments = { "--force-install-list" };
    for (const int part : install.parts)
        request.arguments.push_back(std::to_string(part));
    stdfs::path details = install.log;
    details.replace_extension(".debug");
    // From the game's folder, because WeiDU can't take every letter a
    // player's own folder may have.
    if (const stdfs::path fromGame = details.lexically_relative(install.game); !fromGame.empty())
        details = fromGame;
    for (const std::string& word : { std::string("--no-exit-pause"), std::string("--skip-at-view"), std::string("--noautoupdate"), std::string("--language"), std::string("0"), std::string("--log"), ToUtf8(details), std::string(kInstaller) })
        request.arguments.push_back(word);
    request.folder = install.game;
    request.log = install.log;
    request.lock = install.lock;
    request.job = &job;
    job.Begin("Installing the Enhanced Edition. This takes a while", install.parts.size(), false);
    WeiduLog progress(install.log, install.parts.size(), job);
    request.watch = [&progress] { progress.Look(); };
    const ProcessEnd end = RunProcess(request);
    if (end.stopped)
        return { Code::Stopped, "Stopped. The Enhanced Edition's installer can't go on halfway: it starts again from a clean copy, without downloading again." };
    if (!end.started)
        return { Code::InstallFailed, "WeiDU didn't start: " + end.error };
    progress.Look();

    std::string log;
    if (const std::optional<stdfs::path> path = FindChild(install.game, "WeiDU.log"))
        ReadWholeFile(*path, log);
    const std::vector<int> done = PartsInWeiduLog(log);
    const std::string where = " What WeiDU said is in " + ToUtf8(install.log) + ".";
    if (done != install.parts) {
        std::vector<int> missing;
        for (const int part : install.parts) {
            if (std::find(done.begin(), done.end(), part) == done.end())
                missing.push_back(part);
        }
        std::string text = "The Enhanced Edition's installer failed";
        if (missing.empty())
            text += ": it installed other parts than asked";
        else if (missing.size() < install.parts.size())
            text += " at " + std::string(missing.size() == 1 ? "part " : "parts ") + Numbers(missing);
        text += progress.Failed().empty() ? std::string(".") : ". It said: " + progress.Failed().front();
        return { Code::InstallFailed, text + where };
    }
    if (end.exitCode != 0 || !progress.Failed().empty())
        return { Code::InstallFailed, "The Enhanced Edition's installer ended with an error (" + std::to_string(end.exitCode) + ")." + (progress.Failed().empty() ? std::string() : " It said: " + progress.Failed().front()) + where };
    if (!HasIwd2ee(install.game))
        return { Code::InstallFailed, "The Enhanced Edition's installer left out its script files." + where };

    if (!OnWindows() && !ownShaders) {
        // The installer copies this folder with a Windows command.
        const stdfs::path shaders = install.game / "iwd2ee" / "ddrawfix" / "Shaders";
        if (IsFolder(shaders))
            stdfs::copy(shaders, install.game / "Shaders", stdfs::copy_options::recursive | stdfs::copy_options::overwrite_existing, ec);
        if (ec)
            return { Code::WriteFailed, "Can't write " + ToUtf8(install.game / "Shaders") + " (" + ec.message() + ")." };
    }
    return {};
}

}
