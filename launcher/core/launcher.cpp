#include "launcher/core/launcher.h"

#include "launcher/core/process.h"

#include <algorithm>

namespace launcher {

namespace {

    // The copy's folder below games/. In lower case, as the engine makes the
    // paths of [Alias].
    const char kVanilla[] = "vanilla";

    // The end of a text file, starting at a line.
    std::string Tail(const stdfs::path& path, size_t most)
    {
        std::string text;
        ReadWholeFile(path, text);
        if (text.size() <= most)
            return text;
        const size_t line = text.find('\n', text.size() - most);
        return line == std::string::npos ? text.substr(text.size() - most) : text.substr(line + 1);
    }

    // What the game said about its end: its last own message, or the last
    // line that says anything. The messages come through another stream than
    // the rest, so they needn't be last in the file.
    std::string LastWords(const stdfs::path& log)
    {
        const std::string text = Tail(log, 8000);
        std::string last;
        std::string message;
        for (size_t pos = 0; pos < text.size();) {
            const size_t end = std::min(text.find('\n', pos), text.size());
            const std::string line = Trim(text.substr(pos, end - pos));
            pos = end + 1;
            if (line.size() > 3)
                last = line;
            if (StartsWithNoCase(line, "iwd2r: ") || StartsWithNoCase(line, "MessageBoxA: "))
                message = line.substr(line.find(": ") + 2);
        }
        return (message.empty() ? last : message).substr(0, 400);
    }

    void ReplaceAll(std::string& text, const std::string& from, const std::string& to)
    {
        if (from.empty())
            return;
        for (size_t at = text.find(from); at != std::string::npos; at = text.find(from, at + to.size()))
            text.replace(at, from.size(), to);
    }

    // The home folder's name often is the player's own name.
    void HideHome(std::string& text)
    {
        const stdfs::path home = HomeFolder();
        if (home.empty() || home == home.root_path())
            return;
        std::string plain = ToUtf8(home);
        ReplaceAll(text, plain, "~");
        ReplaceAll(text, ToUtf8Generic(home), "~");
        if (const std::optional<std::string> narrow = ToGamePath(home))
            ReplaceAll(text, *narrow, "~");
        ReplaceAll(plain, "\\", "\\\\");
        ReplaceAll(text, plain, "~");
    }

    std::string Section(const std::string& ini, const std::string& name)
    {
        const size_t start = ini.find("[" + name + "]");
        if (start == std::string::npos)
            return {};
        const size_t end = ini.find("\n[", start);
        return ini.substr(start, end == std::string::npos ? end : end + 1 - start);
    }

}

Launcher::Launcher(stdfs::path root, System& system)
    : m_root(std::move(root))
    , m_system(system)
{
}

Result Launcher::Open()
{
    std::error_code ec;
    m_root = stdfs::absolute(m_root, ec);
    stdfs::create_directories(m_root, ec);
    if (!IsFolder(m_root))
        return { Code::WriteFailed, "Can't make the folder " + ToUtf8(m_root) + "." };
    switch (m_lock.Take(m_root / "launcher.lock")) {
    case FileLock::Answer::Taken:
        break;
    case FileLock::Answer::Held:
        return { Code::Busy, "The launcher is already open." };
    case FileLock::Answer::Failed:
        return { Code::WriteFailed, "Can't write in the folder " + ToUtf8(m_root) + "." };
    }
    std::string text;
    if (ReadWholeFile(m_root / "settings.json", text)) {
        const std::optional<Json> json = Json::Parse(text);
        if (json && json->IsObject())
            m_settings = *json;
    }
    ReadState();
    return {};
}

void Launcher::ReadState()
{
    std::string text;
    if (!ReadWholeFile(m_root / "state.json", text))
        return;
    const std::optional<Json> json = Json::Parse(text);
    if (!json)
        return;
    const Json& game = (*json)["games"]["vanilla"];
    const std::string state = game["state"].AsText();
    m_state = state == "ready" ? CopyState::Ready : state == "copying" ? CopyState::Unfinished
                                                                       : CopyState::None;
    // Someone may have thrown the copy away to win back the room.
    if (m_state == CopyState::Ready && !FindChild(GameFolder(), "CHITIN.KEY"))
        m_state = CopyState::Unfinished;
    m_source = game["source"].AsText();
    m_withSaves = game["with_saves"].AsBool();
    m_modded = game["modded"].AsBool();
    m_version = (*json)["version"].AsText();
    const Json& run = (*json)["last_run"];
    m_last.started = run["started"].AsText();
    m_last.log = run["log"].AsText();
    m_last.exitCode = static_cast<int>(run["exit_code"].AsInt());
    m_last.crashed = run["crashed"].AsBool();
    m_last.how = run["how"].AsText();
    m_last.report = run["report"].AsText();
    m_last.seen = run["seen"].AsBool();
}

bool Launcher::SaveState() const
{
    Json game = Json::Object();
    game.Set("state", m_state == CopyState::Ready ? "ready" : m_state == CopyState::Unfinished ? "copying"
                                                                                               : "none");
    game.Set("source", m_source);
    game.Set("with_saves", m_withSaves);
    game.Set("modded", m_modded);
    Json run = Json::Object();
    run.Set("started", m_last.started);
    run.Set("log", m_last.log);
    run.Set("exit_code", m_last.exitCode);
    run.Set("crashed", m_last.crashed);
    run.Set("how", m_last.how);
    run.Set("report", m_last.report);
    run.Set("seen", m_last.seen);
    Json json = Json::Object();
    json.Set("format", 1);
    json.Set("version", m_version);
    json.Set("games", Json::Object().Set("vanilla", game));
    json.Set("last_run", run);
    return WriteFileSafely(m_root / "state.json", json.Write());
}

std::optional<InstalledVersion> Launcher::PlayedVersion() const
{
    const std::vector<InstalledVersion> versions = ListVersions(m_root / "versions");
    for (const InstalledVersion& version : versions) {
        if (version.version.Text() == m_version)
            return version;
    }
    if (versions.empty())
        return std::nullopt;
    return versions.back();
}

stdfs::path Launcher::IniPath() const
{
    return FindChild(GameFolder(), "icewind2.ini").value_or(GameFolder() / "icewind2.ini");
}

Settings Launcher::CurrentSettings() const
{
    Settings settings;
    settings.FromJson(m_settings);
    IniFile ini;
    if (m_state == CopyState::Ready && ini.Load(IniPath()))
        settings.FromIni(ini);
    return settings;
}

Result Launcher::WriteIni(const Settings& settings) const
{
    const stdfs::path path = IniPath();
    IniFile ini;
    ini.Load(path); // a missing one starts empty; the game has its own defaults
    PointAtCopy(ini, kVanilla);
    settings.ToIni(ini, m_desktop);
    if (!ini.Save(path))
        return { Code::WriteFailed, "Can't write " + ToUtf8(path) + "." };
    return {};
}

Result Launcher::SaveSettings(const Settings& settings)
{
    for (const std::string* folder : { &settings.hdPack, &settings.creaturePack }) {
        if (folder->empty())
            continue;
        const std::string wrong = folder == &settings.hdPack ? CheckHdPack(FromUtf8(*folder)) : CheckCreaturePack(FromUtf8(*folder));
        if (!wrong.empty())
            return { Code::BadFolder, wrong + " (" + *folder + ")" };
        // The game keeps these paths in 260 characters.
        const std::optional<std::string> path = ToGamePath(FromUtf8(*folder));
        if (!path || path->size() >= 260)
            return { Code::BadFolder, "The game can't use this folder's name; move the pack to a shorter, simpler path: " + *folder };
    }
    if (m_state == CopyState::Ready) {
        FileLock lock;
        if (const Result result = TakeGameLock(lock); !result.Good())
            return result;
        if (const Result result = WriteIni(settings); !result.Good())
            return result;
    }
    settings.ToJson(m_settings);
    if (!WriteFileSafely(m_root / "settings.json", m_settings.Write()))
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "settings.json") + "." };
    return {};
}

Result Launcher::TakeGameLock(FileLock& lock) const
{
    std::error_code ec;
    stdfs::create_directories(m_root / "games", ec);
    switch (lock.Take(m_root / "games" / "vanilla.lock")) {
    case FileLock::Answer::Held:
        return { Code::GameRunning, "The game is running. Quit it first." };
    case FileLock::Answer::Failed:
        return { Code::WriteFailed, "Can't write in " + ToUtf8(m_root / "games") + "." };
    case FileLock::Answer::Taken:
        break;
    }
    return {};
}

Result Launcher::AddProgram()
{
    if (m_bundled.empty())
        return {};
    const Version version = OwnVersion();
    const Result result = AddVersion(m_root / "versions", version, m_bundled);
    if (result.Good() && m_version != version.Text()) {
        m_version = version.Text();
        SaveState();
    }
    return result;
}

Result Launcher::Install(const InstallRequest& request, Job& job)
{
    job.Begin("Checking your game", 0);
    const GameReport report = CheckGame(FromUtf8(request.source), true, &job);
    if (report.code != Code::Ok)
        return { report.code, report.problems.empty() ? report.summary : report.summary + " " + report.problems.front() };
    if (report.modded && !request.allowMods)
        return { Code::Modded, report.summary };
    const stdfs::path source = FromUtf8(report.folder);
    if (IsInside(source, m_root))
        return { Code::BadFolder, "This is iwd2r's own copy. Pick the game you installed." };
    if (IsInside(m_root, source))
        return { Code::BadFolder, "iwd2r's folder can't lie inside your game: " + ToUtf8(m_root) + "." };

    std::error_code ec;
    const bool finished = m_state == CopyState::Ready;
    if (finished && !stdfs::equivalent(source, FromUtf8(m_source), ec))
        return { Code::BadFolder, "There is a finished copy already, made from " + m_source + "." };
    FileLock lock;
    if (const Result result = TakeGameLock(lock); !result.Good())
        return result;

    CopyRequest copy;
    copy.source = source;
    copy.target = GameFolder();
    copy.list = ListFile();
    copy.withSaves = request.withSaves;
    copy.finished = finished;
    if (!finished)
        m_state = CopyState::Unfinished;
    m_source = report.folder;
    m_withSaves = request.withSaves;
    m_modded = report.modded;
    if (!SaveState())
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    if (const Result result = CopyGame(copy, m_system, job); !result.Good())
        return result;
    // The engine lists the saves' folder before it makes one.
    if (!FindChild(GameFolder(), "mpsave"))
        stdfs::create_directories(GameFolder() / "mpsave", ec);

    Settings settings = request.settings;
    if (!finished && request.keepPause) {
        IniFile ini;
        ini.Load(IniPath());
        Settings old;
        old.FromIni(ini);
        settings.pause = old.pause;
    }
    lock.Release();
    m_state = CopyState::Ready;
    if (const Result result = SaveSettings(settings); !result.Good()) {
        if (!finished)
            m_state = CopyState::Unfinished;
        return result;
    }
    if (const Result result = AddProgram(); !result.Good())
        return result;
    if (!SaveState())
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    return {};
}

Result Launcher::Repair(Job& job, RepairReport& report)
{
    report = RepairReport();
    if (m_state != CopyState::Ready)
        return { Code::NotInstalled, "The game isn't installed yet." };
    FileLock lock;
    if (const Result result = TakeGameLock(lock); !result.Good())
        return result;
    const Settings settings = CurrentSettings();
    CopyList list;
    Result result;
    if (!list.Load(ListFile()) || list.files.empty()) {
        // Without the list only the original can tell what is right.
        CopyRequest copy;
        copy.source = FromUtf8(m_source);
        copy.target = GameFolder();
        copy.list = ListFile();
        copy.finished = true;
        const GameReport original = CheckGame(copy.source, true, &job);
        if (original.code == Code::Stopped)
            return { Code::Stopped, original.summary };
        if (original.code != Code::Ok)
            return { Code::Damaged, "The list of copied files is gone, and so is the original game at " + m_source + "." };
        result = CopyGame(copy, m_system, job);
        if (result.Good() && list.Load(ListFile())) {
            report.checked = list.files.size();
            report.repaired.push_back("vanilla.files");
        }
    } else {
        result = RepairGame(GameFolder(), ListFile(), job, report);
    }
    if (!result.Good())
        return result;
    // A fetched INI is the original's.
    if (std::any_of(report.repaired.begin(), report.repaired.end(), [](const std::string& name) { return EqualsNoCase(name, "icewind2.ini"); }))
        result = WriteIni(settings);
    if (result.Good())
        result = AddProgram();
    return result;
}

void Launcher::DropOldLogs() const
{
    // The newest ten stay. Their names sort by time.
    std::vector<std::string> logs;
    for (const std::string& name : ListNames(m_root / "logs")) {
        if (StartsWithNoCase(name, "game-") && EndsWithNoCase(name, ".log"))
            logs.push_back(name);
    }
    std::error_code ec;
    for (size_t i = 0; i + 10 < logs.size(); ++i)
        stdfs::remove(m_root / "logs" / FromUtf8(logs[i]), ec);
}

Result Launcher::Play(Job& job)
{
    if (m_state != CopyState::Ready)
        return { Code::NotInstalled, "The game isn't installed yet." };
    FileLock lock;
    if (const Result result = TakeGameLock(lock); !result.Good())
        return result;
    job.Begin("Starting the game", 0);
    if (const Result result = AddProgram(); !result.Good())
        return result;
    const std::optional<InstalledVersion> version = PlayedVersion();
    if (!version)
        return { Code::NoProgram, "The game program (" + std::string(kProgramName) + ") is missing. It belongs beside the launcher." };
    const std::optional<std::string> data = ToGamePath(GameFolder());
    if (!data)
        return { Code::BadFolder, "The game can't use this folder's name; choose a simpler one: " + ToUtf8(m_root) };
    // Whatever happened to the INI, its paths must never lead to the
    // original game.
    IniFile ini;
    if (!ini.Load(IniPath()) || !PointsAtCopy(ini, kVanilla)) {
        if (const Result result = WriteIni(CurrentSettings()); !result.Good())
            return result;
    }

    std::error_code ec;
    stdfs::create_directories(m_root / "logs", ec);
    DropOldLogs();
    LastRun run;
    run.started = TimeStamp();
    run.log = ToUtf8(m_root / "logs" / ("game-" + run.started + ".log"));
    ProcessRequest request;
    request.program = version->program;
    request.folder = version->folder;
    request.log = FromUtf8(run.log);
    request.variables = { { "IWD2_DATA", *data } };
    request.lock = &lock;
    job.Begin("The game is running", 0);
    const ProcessEnd end = RunProcess(request);
    if (!end.started)
        return { Code::NoProgram, "The game program didn't start: " + end.error };
    run.exitCode = end.exitCode;
    run.crashed = end.crashed;
    run.how = end.how;
    m_last = run;
    SaveState();
    if (end.crashed)
        return { Code::GameFailed, "The game stopped with an error (" + end.how + ")." };
    const std::string words = LastWords(request.log);
    // It ends quietly, with exit code 0, when an archive isn't there.
    if (words.find("the CD request is not ported") != std::string::npos)
        return { Code::GameFailed, "The game stopped because one of its files is missing. Repair finds it." };
    if (end.exitCode != 0) {
        return { Code::GameFailed, "The game ended with an error." + (words.empty() ? std::string() : " It said: " + words) };
    }
    return {};
}

void Launcher::CrashSeen()
{
    m_last.seen = true;
    SaveState();
}

Result Launcher::SaveReport(std::string& path)
{
    if (m_last.started.empty())
        return { Code::NotInstalled, "The game hasn't run yet." };
    std::string text = "iwd2r crash report\n\n";
    text += "Started: " + m_last.started + "\n";
    text += "Ended: " + std::string(m_last.crashed ? "crashed, " + m_last.how : m_last.how.empty() ? "by itself"
                                                                                                   : m_last.how)
        + ", exit code " + std::to_string(m_last.exitCode) + "\n";
    const std::optional<InstalledVersion> version = PlayedVersion();
    text += "Game program: " + (version ? version->version.Text() : std::string("none")) + "\n";
    text += "Launcher: " + OwnVersionText() + "\n";
    text += "System: " + SystemName() + "\n";
    text += "Screen: " + std::to_string(m_desktop.width) + "x" + std::to_string(m_desktop.height) + "\n";
    text += std::string("Game copy: ") + (m_modded ? "with mods" : "clean") + "\n";
    std::string log;
    ReadWholeFile(FromUtf8(m_last.log), log);
    // The start names the graphics card and the settings, the end the crash.
    const size_t most = 60000;
    if (log.size() > 2 * most)
        log = log.substr(0, most) + "\n[... " + std::to_string(log.size() - 2 * most) + " characters left out ...]\n" + log.substr(log.size() - most);
    text += "\n==== What the game printed ====\n" + log;
    std::string ini;
    ReadWholeFile(IniPath(), ini);
    ReplaceAll(ini, "\r\n", "\n");
    // Not the whole file: it also holds multiplayer names and typed cheats.
    text += "\n==== icewind2.ini ====\n" + Section(ini, "Program Options") + "\n" + Section(ini, "Game Options");
    HideHome(text);

    std::error_code ec;
    stdfs::create_directories(m_root / "reports", ec);
    const stdfs::path file = m_root / "reports" / ("iwd2r-report-" + m_last.started + ".txt");
    if (!WriteFileSafely(file, text))
        return { Code::WriteFailed, "Can't write " + ToUtf8(file) + "." };
    path = ToUtf8(file);
    m_last.report = path;
    m_last.seen = true;
    SaveState();
    return {};
}

Version OwnVersion()
{
    return Version::Parse(IWD2R_LAUNCHER_VERSION).value_or(Version());
}

std::string OwnVersionText()
{
    return IWD2R_VERSION_STRING;
}

stdfs::path ChosenRoot()
{
    const stdfs::path own = OwnProgram().parent_path();
    if (!own.empty() && IsFile(own / "settings.json") && IsFile(own / "state.json"))
        return own;
    std::string text;
    if (ReadWholeFile(DefaultRoot() / "location.json", text)) {
        if (const std::optional<Json> json = Json::Parse(text)) {
            const std::string folder = (*json)["folder"].AsText();
            if (!folder.empty())
                return FromUtf8(folder);
        }
    }
    return DefaultRoot();
}

Result RememberRoot(const stdfs::path& root)
{
    std::error_code ec;
    stdfs::create_directories(DefaultRoot(), ec);
    if (!WriteFileSafely(DefaultRoot() / "location.json", Json::Object().Set("folder", ToUtf8(root)).Write()))
        return { Code::WriteFailed, "Can't write in " + ToUtf8(DefaultRoot()) + "." };
    return {};
}

stdfs::path BundledProgram()
{
    const stdfs::path program = OwnProgram().parent_path() / kProgramName;
    return IsFile(program) ? program : stdfs::path();
}

}
