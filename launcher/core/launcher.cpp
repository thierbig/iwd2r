#include "launcher/core/launcher.h"

#include "launcher/core/process.h"

#include <algorithm>
#include <cstdlib>

namespace launcher {

namespace {

    // The copy's folder below games/. In lower case, as the engine makes the
    // paths of [Alias].
    const char kVanilla[] = "vanilla";
    const char kIwd2ee[] = "iwd2ee";
    const char kStaging[] = "iwd2ee.new";
    const char kReplaced[] = "iwd2ee.old";
    // The launcher's folder beside its program.
    const char kDataFolder[] = "iwd2r data";

    // What IWD2EE adds to a copy of the game: its own files, the changed ones
    // and its installer's backups.
    constexpr uint64_t kUnpackedSize = 1700u * 1000u * 1000u; // GOG's installer, unpacked
    constexpr uint64_t kIwd2eeRoom = 700u * 1000u * 1000u;

    const char* FolderName(Game game)
    {
        return game == Game::Vanilla ? kVanilla : game == Game::Iwd2ee ? kIwd2ee
            : game == Game::VanillaMods                                ? "vanilla-mods"
                                                                       : "iwd2ee-mods";
    }

    Result NotInstalled(Game game)
    {
        return { Code::NotInstalled, HasMods(game) ? "There is no game with mods yet." : game == Game::Vanilla ? "The game isn't installed yet."
                                                                                                               : "The Enhanced Edition isn't installed yet." };
    }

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

const char* GameName(Game game)
{
    return game == Game::Vanilla ? "the original game" : game == Game::Iwd2ee ? "the Enhanced Edition"
        : game == Game::VanillaMods                                           ? "the original game with mods"
                                                                              : "the Enhanced Edition with mods";
}

Launcher::Launcher(stdfs::path root, System& system)
    : m_root(std::move(root))
    , m_system(system)
    , m_pack(system)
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
    bool saved = false;
    if (ReadWholeFile(m_root / "settings.json", text)) {
        const std::optional<Json> json = Json::Parse(text);
        saved = json && json->IsObject();
        if (saved)
            m_settings = *json;
    }
    ReadState();
    TurnOnVSync(saved);
    // Only its name was missing. When that fails again, Install says why.
    if (m_stage == Stage::Finished)
        (void)PutInPlace();
    if (m_nextFinished)
        (void)PutModdedInPlace();
    // A game with mods that wasn't finished: nothing of it is used again.
    for (const Game game : kGames) {
        if (HasMods(game) && !(m_nextFinished && m_nextGame == game))
            (void)ClearNew(game);
    }
    m_shelf.Open(m_root);
    m_pack.Open(m_root / "packs");
    m_facts = ReadFactsNote(m_root / "facts.json");
    return {};
}

stdfs::path Launcher::GameFolder(Game game) const
{
    return m_root / "games" / FolderName(game);
}

stdfs::path Launcher::ListFile(Game game) const
{
    return m_root / "games" / (std::string(FolderName(game)) + ".files");
}

stdfs::path Launcher::StagingFolder() const
{
    return m_root / "games" / kStaging;
}

stdfs::path Launcher::StagingList() const
{
    return m_root / "games" / (std::string(kStaging) + ".files");
}

CopyState Launcher::State(Game game) const
{
    if (game == Game::Iwd2ee && m_iwd2ee.state != CopyState::Ready)
        return m_stage == Stage::None ? CopyState::None : CopyState::Unfinished;
    return Of(game).state;
}

const std::string& Launcher::Source(Game game) const
{
    return State(game) == CopyState::Unfinished && game == Game::Iwd2ee ? m_staging.source : Of(game).source;
}

const std::vector<int>& Launcher::Parts() const
{
    return m_stage == Stage::None ? m_iwd2ee.parts : m_staging.parts;
}

bool Launcher::Iwd2eeIsOld() const
{
    return Ready(Game::Iwd2ee) && !m_iwd2ee.parts.empty() && m_iwd2ee.revision != m_sources.revision;
}

Game Launcher::Played() const
{
    // The game with mods may have been taken away since.
    for (const Game game : { m_last.game, WithoutMods(m_last.game) }) {
        if (!m_last.started.empty() && Ready(game))
            return game;
    }
    return Ready(Game::Iwd2ee) && (CanPlayIwd2ee() || !Ready(Game::Vanilla)) ? Game::Iwd2ee : Game::Vanilla;
}

Json Launcher::CopyToJson(const Copy& copy)
{
    Json json = Json::Object();
    json.Set("state", copy.state == CopyState::Ready ? "ready" : copy.state == CopyState::Unfinished ? "copying"
                                                                                                     : "none");
    json.Set("source", copy.source);
    json.Set("with_saves", copy.withSaves);
    json.Set("modded", copy.modded);
    if (copy.made != 0)
        json.Set("made", copy.made);
    return json;
}

Launcher::Copy Launcher::CopyFromJson(const Json& json)
{
    Copy copy;
    const std::string state = json["state"].AsText();
    copy.state = state == "ready" ? CopyState::Ready : state == "copying" ? CopyState::Unfinished
                                                                          : CopyState::None;
    copy.source = json["source"].AsText();
    copy.withSaves = json["with_saves"].AsBool();
    copy.modded = json["modded"].AsBool();
    for (const Json& part : json["parts"].Items())
        copy.parts.push_back(static_cast<int>(part.AsInt()));
    if (!copy.parts.empty())
        copy.revision = json["revision"].AsText(kFirstRevision);
    copy.made = json["made"].AsInt();
    copy.from = json["from"].AsInt();
    copy.mods = ListFromJson(json["mods"]);
    for (const auto& hash : json["hashes"].Members())
        copy.hashes[hash.first] = hash.second.AsText();
    for (const Json& result : json["results"].Items())
        copy.results.push_back(ResultFromJson(result));
    copy.damaged = json["damaged"].AsBool();
    return copy;
}

void Launcher::ReadState()
{
    std::string text;
    if (!ReadWholeFile(m_root / "state.json", text))
        return;
    const std::optional<Json> json = Json::Parse(text);
    if (!json)
        return;
    m_vanilla = CopyFromJson((*json)["games"]["vanilla"]);
    // Someone may have thrown the copy away to win back the room.
    if (m_vanilla.state == CopyState::Ready && !FindChild(GameFolder(), "CHITIN.KEY"))
        m_vanilla.state = CopyState::Unfinished;
    // This one is made from the start.
    m_iwd2ee = CopyFromJson((*json)["games"]["iwd2ee"]);
    if (!FindChild(GameFolder(Game::Iwd2ee), "CHITIN.KEY"))
        m_iwd2ee.state = CopyState::None;
    const Json& staging = (*json)["games"]["iwd2ee.new"];
    m_staging = CopyFromJson(staging);
    const std::string stage = staging["stage"].AsText();
    m_stage = stage == "copying" ? Stage::Copying : stage == "installing" ? Stage::Installing
        : stage == "finished"                                             ? Stage::Finished
                                                                          : Stage::None;
    for (const Game game : kGames) {
        if (!HasMods(game))
            continue;
        Copy& copy = m_modded[game == Game::Iwd2eeMods ? 1 : 0];
        copy = CopyFromJson((*json)["games"][FolderName(game)]);
        if (!FindChild(GameFolder(game), "CHITIN.KEY"))
            copy.state = CopyState::None;
        // Only written when it was finished.
        if (const Json* const next = (*json)["games"].Find(std::string(FolderName(game)) + ".new")) {
            m_next = CopyFromJson(*next);
            m_nextGame = game;
            m_nextFinished = true;
        }
    }
    m_version = (*json)["version"].AsText();
    m_versionBefore = (*json)["version_before"].AsText();
    const Json& run = (*json)["last_run"];
    for (const Game game : kGames) {
        if (run["game"].AsText() == FolderName(game))
            m_last.game = game;
    }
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
    const auto withParts = [](const Copy& copy) {
        Json parts = Json::List();
        for (const int part : copy.parts)
            parts.Append(part);
        return CopyToJson(copy).Set("parts", parts).Set("revision", copy.revision);
    };
    Json games = Json::Object();
    games.Set("vanilla", CopyToJson(m_vanilla));
    if (m_iwd2ee.state == CopyState::Ready)
        games.Set("iwd2ee", withParts(m_iwd2ee));
    if (m_stage != Stage::None)
        games.Set(kStaging, withParts(m_staging).Set("stage", m_stage == Stage::Copying ? "copying" : m_stage == Stage::Installing ? "installing"
                                                                                                                                   : "finished"));
    const auto withMods = [](const Copy& copy) {
        Json hashes = Json::Object();
        for (const auto& hash : copy.hashes)
            hashes.Set(hash.first, hash.second);
        Json results = Json::List();
        for (const ModResult& result : copy.results)
            results.Append(ResultToJson(result));
        return CopyToJson(copy).Set("from", copy.from).Set("mods", ListToJson(copy.mods)).Set("hashes", hashes).Set("results", results).Set("damaged", copy.damaged);
    };
    for (const Game game : kGames) {
        if (HasMods(game) && Of(game).state == CopyState::Ready)
            games.Set(FolderName(game), withMods(Of(game)));
    }
    if (m_nextFinished)
        games.Set(std::string(FolderName(m_nextGame)) + ".new", withMods(m_next));
    Json run = Json::Object();
    run.Set("game", FolderName(m_last.game));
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
    json.Set("version_before", m_versionBefore);
    json.Set("games", games);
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

bool Launcher::CanPlayIwd2ee() const
{
    const std::optional<InstalledVersion> version = PlayedVersion();
    const Bundled use = BundledUse();
    if (use == Bundled::Added || (use == Bundled::Refreshed && (!version || version->version == OwnVersion())))
        return PlaysIwd2ee(m_bundled);
    return version && PlaysIwd2ee(version->program);
}

namespace {

    stdfs::path IniPath(const stdfs::path& folder)
    {
        return FindChild(folder, "icewind2.ini").value_or(folder / "icewind2.ini");
    }

    Result NoIwd2ee()
    {
        return { Code::NoIwd2ee, "This iwd2r was built without the Enhanced Edition, so it can't play it. The original game works." };
    }

}

void Launcher::TurnOnVSync(bool saved)
{
    // Off was the default until 0.1.5, and was written down for everybody, so
    // nothing says who chose it. Whoever turns it off from now on keeps that.
    constexpr char kDone[] = "v_sync_was_turned_on";
    if (m_settings[kDone].AsBool())
        return;
    FileLock locks[std::size(kGames)];
    for (size_t i = 0; i < std::size(kGames); ++i) {
        // The game runs: the next start of the launcher does it.
        if (Ready(kGames[i]) && !TakeGameLock(locks[i], kGames[i]).Good())
            return;
    }
    for (const Game game : kGames) {
        IniFile ini;
        if (!Ready(game) || !ini.Load(IniPath(GameFolder(game))))
            continue;
        ini.Set("Program Options", "V-Sync", "on");
        if (!ini.Save(IniPath(GameFolder(game))))
            return;
    }
    m_settings.Set("v_sync", true);
    m_settings.Set(kDone, true);
    // Without saved settings the first save writes this.
    if (saved)
        (void)WriteFileSafely(m_root / "settings.json", m_settings.Write());
}

platform::achievements::Record Launcher::Achievements() const
{
    std::string text;
    ReadWholeFile(m_root / kAchievements, text);
    return platform::achievements::Read(text);
}

Settings Launcher::CurrentSettings() const
{
    Settings settings;
    settings.FromJson(m_settings);
    IniFile ini;
    if (Ready(Played()) && ini.Load(IniPath(GameFolder(Played()))))
        TakeIni(settings, ini);
    return settings;
}

void Launcher::TakeIni(Settings& settings, const IniFile& ini) const
{
    settings.FromIni(ini);
    for (const bool creatures : { false, true }) {
        std::string& folder = creatures ? settings.creaturePack : settings.hdPack;
        const stdfs::path path = FromUtf8(folder);
        // Also the place it had before iwd2r's folder was moved.
        const bool ours = path == PackFolder(creatures) || (!folder.empty() && path.filename() == PackFolder(creatures).filename() && path.parent_path().filename() == m_pack.Folder().filename() && !IsFolder(path));
        if (ours)
            folder.clear();
    }
}

Settings Launcher::WithPack(Settings settings) const
{
    if (!settings.usePack)
        return settings;
    if (settings.hdPack.empty() && m_pack.Has("hd"))
        settings.hdPack = ToUtf8(PackFolder(false));
    if (settings.creaturePack.empty() && m_pack.Has("creatures"))
        settings.creaturePack = ToUtf8(PackFolder(true));
    return settings;
}

Result Launcher::WriteIni(const stdfs::path& folder, const std::string& name, const Settings& settings) const
{
    const stdfs::path path = IniPath(folder);
    IniFile ini;
    ini.Load(path); // a missing one starts empty; the game has its own defaults
    PointAtCopy(ini, name);
    WithPack(settings).ToIni(ini, m_desktop);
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
    // All locks first, so that either every game gets them or none.
    FileLock locks[std::size(kGames)];
    for (size_t i = 0; i < std::size(kGames); ++i) {
        if (!Ready(kGames[i]))
            continue;
        if (const Result result = TakeGameLock(locks[i], kGames[i]); !result.Good())
            return result;
    }
    for (const Game game : kGames) {
        if (!Ready(game))
            continue;
        if (const Result result = WriteIni(GameFolder(game), FolderName(game), settings); !result.Good())
            return result;
    }
    settings.ToJson(m_settings);
    if (!WriteFileSafely(m_root / "settings.json", m_settings.Write()))
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "settings.json") + "." };
    return {};
}

Result Launcher::TakeGameLock(FileLock& lock, Game game) const
{
    std::error_code ec;
    stdfs::create_directories(m_root / "games", ec);
    switch (lock.Take(m_root / "games" / (std::string(FolderName(game)) + ".lock"))) {
    case FileLock::Answer::Held:
        return { Code::GameRunning, game == Game::Vanilla ? "The game is running. Quit it first." : HasMods(game) ? "The game with mods is running, or a mod's installer is still busy. Wait for it, or quit it first."
                                                                                                                  : "The Enhanced Edition is running, or its installer is still busy. Wait for it, or quit it first." };
    case FileLock::Answer::Failed:
        return { Code::WriteFailed, "Can't write in " + ToUtf8(m_root / "games") + "." };
    case FileLock::Answer::Taken:
        break;
    }
    return {};
}

Result Launcher::TakeGameLocks(GameLocks& locks) const
{
    for (size_t i = 0; i < std::size(kGames); ++i) {
        if (const Result result = TakeGameLock(locks[i], kGames[i]); !result.Good())
            return result;
    }
    return {};
}

bool Launcher::CanUnpackInstaller() const
{
    return !InstallerTool(m_bundled).empty();
}

Result Launcher::UnpackGogInstaller(const stdfs::path& installer, Job& job)
{
    const stdfs::path tool = InstallerTool(m_bundled);
    if (tool.empty())
        return { Code::NoProgram, "This launcher can't unpack GOG's installer. Install the game with it, then pick the game's folder." };
    if (m_system.FreeSpace(m_root) < kUnpackedSize)
        return { Code::NoSpace, "Not enough room on this disk to unpack the game: " + SizeText(kUnpackedSize) + " are needed." };
    return Unpack({ tool, installer, UnpackedGame(), m_root / "logs" / "unpack.txt" }, job);
}

Result Launcher::Install(const InstallRequest& request, Job& job)
{
    job.Begin("Checking your game", 0);
    const GameReport report = CheckGame(FromUtf8(request.source), true, &job);
    if (report.code != Code::Ok && (report.code != Code::HasIwd2ee || request.game != Game::Iwd2ee))
        return { report.code, report.problems.empty() ? report.summary : report.summary + " " + report.problems.front() };
    const stdfs::path source = FromUtf8(report.folder);
    if (IsInside(source, m_root) && !IsInside(source, UnpackedGame()))
        return { Code::BadFolder, "This is iwd2r's own copy. Pick the game you installed." };
    if (IsInside(m_root, source))
        return { Code::BadFolder, "iwd2r's folder can't lie inside your game: " + ToUtf8(m_root) + "." };
    const Result result = request.game == Game::Vanilla ? InstallVanilla(report, request, job) : InstallIwd2ee(report, request, job);
    if (!result.Good())
        return result;
    if (const Result added = AddProgram(); !added.Good())
        return added;
    if (!SaveState())
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    return {};
}

Result Launcher::InstallVanilla(const GameReport& report, const InstallRequest& request, Job& job)
{
    if (report.modded && !request.allowMods)
        return { Code::Modded, report.summary };
    const stdfs::path source = FromUtf8(report.folder);
    std::error_code ec;
    const bool finished = Ready(Game::Vanilla);
    if (finished && !stdfs::equivalent(source, FromUtf8(m_vanilla.source), ec))
        return { Code::BadFolder, "There is a finished copy already, made from " + m_vanilla.source + "." };
    FileLock lock;
    if (const Result result = TakeGameLock(lock, Game::Vanilla); !result.Good())
        return result;

    CopyRequest copy;
    copy.source = source;
    copy.target = GameFolder();
    copy.list = ListFile(Game::Vanilla);
    copy.withSaves = request.withSaves;
    copy.finished = finished;
    if (!finished)
        m_vanilla.state = CopyState::Unfinished;
    m_vanilla.source = report.folder;
    m_vanilla.withSaves = request.withSaves;
    m_vanilla.modded = report.modded;
    if (!finished)
        m_vanilla.made = NextNumber();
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
        ini.Load(IniPath(GameFolder()));
        Settings old;
        old.FromIni(ini);
        settings.pause = old.pause;
    }
    lock.Release();
    m_vanilla.state = CopyState::Ready;
    const Result result = SaveSettings(settings);
    if (!result.Good() && !finished)
        m_vanilla.state = CopyState::Unfinished;
    return result;
}

Result Launcher::InstallIwd2ee(const GameReport& report, const InstallRequest& request, Job& job)
{
    const bool asItIs = report.code == Code::HasIwd2ee;
    if (!asItIs && report.modded && !request.allowMods)
        return { Code::Modded, "The Enhanced Edition belongs on a game without other mods. " + report.summary };
    if (!CanPlayIwd2ee())
        return NoIwd2ee();
    Copy next;
    next.state = CopyState::Ready;
    next.source = report.folder;
    next.withSaves = asItIs && request.withSaves;
    next.modded = true;
    next.made = NextNumber();
    if (!asItIs) {
        next.parts = request.parts.empty() ? RecommendedParts() : request.parts;
        if (const std::string wrong = PutInOrder(next.parts); !wrong.empty())
            return { Code::BadAnswers, wrong };
        next.revision = m_sources.revision;
    }
    if (m_stage == Stage::Finished) {
        if (const Result result = PutInPlace(); !result.Good())
            return result;
    }
    if (Ready(Game::Iwd2ee) && !request.again) {
        if (m_iwd2ee.parts != next.parts)
            return { Code::BadFolder, "There is a finished copy of the Enhanced Edition already, with other parts. Install it again to change them." };
        return SaveSettings(request.settings);
    }

    FileLock lock;
    if (const Result result = TakeGameLock(lock, Game::Iwd2ee); !result.Good())
        return result;
    if (!asItIs) {
        // First, so that a missing connection shows before the long copy.
        if (const Result result = FetchIwd2ee(m_sources, m_root / "downloads", m_system, job); !result.Good())
            return result;
    }
    if (m_stage == Stage::Installing) {
        job.Begin("Clearing away the unfinished copy", 0);
        std::error_code ec;
        stdfs::remove_all(StagingFolder(), ec);
        if (!ec)
            stdfs::remove(StagingList(), ec);
        if (ec)
            return { Code::WriteFailed, "Can't clear away " + ToUtf8(StagingFolder()) + " (" + ec.message() + ")." };
    }
    m_stage = Stage::Copying;
    m_staging = next;
    if (!SaveState())
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    if (const Result result = FillStaging(report, request, lock, job); !result.Good())
        return result;
    if (const Result result = PutInPlace(); !result.Good())
        return result;
    // The other game gets the same settings.
    lock.Release();
    return SaveSettings(CurrentSettings());
}

Result Launcher::FillStaging(const GameReport& report, const InstallRequest& request, const FileLock& lock, Job& job)
{
    const bool asItIs = m_staging.parts.empty();
    const stdfs::path folder = StagingFolder();
    CopyRequest copy;
    copy.source = FromUtf8(m_staging.source);
    copy.target = folder;
    copy.list = StagingList();
    copy.withSaves = m_staging.withSaves;
    copy.withExe = !asItIs;
    copy.extraRoom = asItIs ? 0 : kIwd2eeRoom;
    if (const Result result = CopyGame(copy, m_system, job); !result.Good())
        return result;
    std::error_code ec;
    if (!FindChild(folder, "mpsave"))
        stdfs::create_directories(folder / "mpsave", ec);

    Settings settings = request.settings;
    if (request.keepPause && !Ready(Game::Vanilla) && !Ready(Game::Iwd2ee)) {
        IniFile ini;
        ini.Load(IniPath(folder));
        Settings old;
        old.FromIni(ini);
        settings.pause = old.pause;
    }
    if (!asItIs) {
        // WeiDU looks for the game's archives where the INI says, which must
        // not be the original game.
        if (const Result result = WriteIni(folder, kStaging, settings); !result.Good())
            return result;
        m_stage = Stage::Installing;
        if (!SaveState())
            return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
        stdfs::create_directories(m_root / "logs", ec);
        DropOldLogs();
        Iwd2eeInstall install;
        install.sources = m_sources;
        install.downloads = m_root / "downloads";
        install.game = folder;
        install.parts = m_staging.parts;
        // French is 1 in dialog.tlk and 3 in the pinned iwd2ee.tp2. On a
        // French game the core needs typo.tra (@57000 onwards) to install.
        install.language = report.tlkLanguage == 1 ? 3 : 0;
        install.log = m_root / "logs" / ("iwd2ee-" + TimeStamp() + ".log");
        install.lock = &lock;
        if (const Result result = launcher::InstallIwd2ee(install, job); !result.Good()) {
            if (result.code == Code::InstallFailed && m_system.FreeSpace(folder) < 20u * 1000u * 1000u)
                return { Code::NoSpace, "The disk is full. Make some room and start again: nothing is downloaded a second time." };
            return result;
        }
        if (const Result result = ListGame(folder, m_staging.source, StagingList(), job); !result.Good())
            return result;
    }
    if (Ready(Game::Iwd2ee)) {
        job.Begin("Bringing your saves and characters", 0);
        if (const Result result = KeepPlayersFiles(); !result.Good())
            return result;
    }
    if (const Result result = WriteIni(folder, kIwd2ee, settings); !result.Good())
        return result;
    FlushPlayersFiles(folder);
    m_stage = Stage::Finished;
    if (!SaveState())
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    return {};
}

Result Launcher::KeepPlayersFiles()
{
    const stdfs::path from = GameFolder(Game::Iwd2ee);
    const stdfs::path to = StagingFolder();
    std::error_code ec;
    for (const char* name : { "mpsave", "save", "characters", "portraits", "icewind2.ini", "keymap.ini", "party.ini" }) {
        const std::optional<stdfs::path> mine = FindChild(from, name);
        if (!mine)
            continue;
        const stdfs::path target = FindChild(to, name).value_or(to / mine->filename());
        // The whole folder as the player has it: a deleted save stays away.
        stdfs::remove_all(target, ec);
        if (!ec)
            stdfs::copy(*mine, target, stdfs::copy_options::recursive, ec);
        if (ec)
            return { Code::WriteFailed, "Can't copy " + ToUtf8(*mine) + " (" + ec.message() + ")." };
    }
    return {};
}

int64_t Launcher::NextNumber() const
{
    return std::max({ m_vanilla.made, m_iwd2ee.made, m_staging.made }) + 1;
}

stdfs::path Launcher::NewFolder(Game game) const
{
    return m_root / "games" / (std::string(FolderName(game)) + ".new");
}

// Puts the new folder in the old one's place, with its list. Doing it again
// after an interruption anywhere in it finishes it.
Result Launcher::SwapFolders(Game game)
{
    const stdfs::path folder = GameFolder(game);
    const stdfs::path next = NewFolder(game);
    const stdfs::path old = m_root / "games" / (std::string(FolderName(game)) + ".old");
    const stdfs::path list = m_root / "games" / (std::string(FolderName(game)) + ".new.files");
    std::error_code ec;
    if (IsFolder(next)) {
        if (IsFolder(folder)) {
            stdfs::remove_all(old, ec);
            if (ec || !RenameFolder(folder, old, ec))
                return { Code::WriteFailed, "Can't move " + ToUtf8(folder) + " away (" + ec.message() + "). Close what uses it and try again." };
        }
        if (!RenameFolder(next, folder, ec)) {
            const std::string why = ec.message();
            if (IsFolder(old))
                RenameFolder(old, folder, ec);
            return { Code::WriteFailed, "Can't rename " + ToUtf8(next) + " (" + why + "). Close what uses it and try again." };
        }
    }
    if (IsFile(list) && !PutFileInPlace(list, ListFile(game)))
        return { Code::WriteFailed, "Can't write " + ToUtf8(ListFile(game)) + "." };
    return {};
}

Result Launcher::PutInPlace()
{
    if (const Result result = SwapFolders(Game::Iwd2ee); !result.Good())
        return result;
    m_iwd2ee = m_staging;
    m_iwd2ee.state = IsFolder(GameFolder(Game::Iwd2ee)) ? CopyState::Ready : CopyState::None;
    m_staging = Copy();
    m_stage = Stage::None;
    if (!SaveState())
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    std::error_code ec;
    stdfs::remove_all(m_root / "games" / kReplaced, ec);
    return {};
}

Result Launcher::Repair(Job& job, RepairReport& report, Game game)
{
    report = RepairReport();
    if (!Ready(game))
        return NotInstalled(game);
    FileLock lock;
    if (const Result result = TakeGameLock(lock, game); !result.Good())
        return result;
    // Files IWD2EE's installer made can't come from the original.
    const bool installed = !Of(game).parts.empty() || HasMods(game);
    const char* const again = HasMods(game) ? "Apply your mods again to put it right; your saves stay." : "Install the Enhanced Edition again to put it right; your saves stay.";
    Settings settings = CurrentSettings();
    if (IniFile ini; ini.Load(IniPath(GameFolder(game))))
        TakeIni(settings, ini);
    const std::string source = Of(game).source;
    // Applying the mods again is offered then.
    const auto damaged = [&](const Result& answer) {
        if (HasMods(game)) {
            m_modded[game == Game::Iwd2eeMods ? 1 : 0].damaged = true;
            SaveState();
        }
        return answer;
    };
    CopyList list;
    Result result;
    if (!list.Load(ListFile(game)) || list.files.empty()) {
        if (installed)
            return damaged({ Code::Damaged, std::string(HasMods(game) ? "The list of the files of your game with mods is gone. " : "The list of the Enhanced Edition's files is gone. ") + again });
        // Without the list only the original can tell what is right.
        CopyRequest copy;
        copy.source = FromUtf8(source);
        copy.target = GameFolder(game);
        copy.list = ListFile(game);
        copy.finished = true;
        const GameReport original = CheckGame(copy.source, true, &job);
        if (original.code == Code::Stopped)
            return { Code::Stopped, original.summary };
        if (original.code != (game == Game::Vanilla ? Code::Ok : Code::HasIwd2ee))
            return { Code::Damaged, "The list of copied files is gone, and so is the original game at " + source + "." };
        result = CopyGame(copy, m_system, job);
        if (result.Good() && list.Load(ListFile(game))) {
            report.checked = list.files.size();
            report.repaired.push_back(ToUtf8(ListFile(game).filename()));
        }
    } else {
        result = RepairGame(GameFolder(game), ListFile(game), job, report);
        if (installed && !report.lost.empty())
            result.message = "Damaged: " + report.lost.front() + (report.lost.size() > 1 ? " and " + std::to_string(report.lost.size() - 1) + " more" : std::string()) + ". " + again;
    }
    if (!result.Good())
        return result.code == Code::Damaged ? damaged(result) : result;
    // A fetched INI is the original's.
    if (std::any_of(report.repaired.begin(), report.repaired.end(), [](const std::string& name) { return EqualsNoCase(name, "icewind2.ini"); }))
        result = WriteIni(GameFolder(game), FolderName(game), settings);
    if (result.Good())
        result = AddProgram();
    return result;
}

void Launcher::DropOldLogs() const
{
    // The newest ten of each kind stay. Their names sort by time.
    std::error_code ec;
    for (const char* kind : { "game-", "iwd2ee-", "mods-" }) {
        std::vector<std::string> logs;
        for (const std::string& name : ListNames(m_root / "logs")) {
            if (StartsWithNoCase(name, kind))
                logs.push_back(name);
        }
        // One mod after the other has a log of its own, and WeiDU's beside it.
        const size_t most = std::string(kind) == "mods-" ? 100 : 10;
        for (size_t i = 0; i + most < logs.size(); ++i)
            stdfs::remove(m_root / "logs" / FromUtf8(logs[i]), ec);
    }
}

Result Launcher::Play(Job& job, Game game)
{
    if (!Ready(game))
        return NotInstalled(game);
    // New parts of the HD pack that came in the meantime. When it doesn't
    // work the game shows what it had, or its own art.
    if (PackWaits())
        (void)PlacePack(job);
    FileLock lock;
    if (const Result result = TakeGameLock(lock, game); !result.Good())
        return result;
    job.Begin("Starting the game", 0);
    if (const Result result = AddProgram(); !result.Good())
        return result;
    const std::optional<InstalledVersion> version = PlayedVersion();
    if (version) {
        Release release;
        if (const Result result = CheckVersion(*version, release); !result.Good())
            return { result.code, result.message + " It isn't started. Get the newest version, or go back to the other one." };
    }
    if (!version)
        return { Code::NoProgram, "The game program (" + std::string(kProgramName) + ") is missing. It belongs beside the launcher." };
    // Without the option it would play IWD2EE's files by the original rules.
    if (IsIwd2ee(game) && !PlaysIwd2ee(version->program))
        return NoIwd2ee();
    const std::optional<std::string> data = ToGamePath(GameFolder(game));
    if (!data)
        return { Code::BadFolder, "The game can't use this folder's name; choose a simpler one: " + ToUtf8(m_root) };
    // Whatever happened to the INI, its paths must never lead to the
    // original game.
    IniFile ini;
    const bool loaded = ini.Load(IniPath(GameFolder(game)));
    Settings settings = CurrentSettings();
    if (loaded)
        TakeIni(settings, ini);
    IniFile right = ini;
    WithPack(settings).ToIni(right, m_desktop);
    // A pack that was moved, or removed by hand.
    const bool packs = ini.Get("Program Options", "HD Pack") == right.Get("Program Options", "HD Pack") && ini.Get("Program Options", "Creature Pack") == right.Get("Program Options", "Creature Pack");
    if (!loaded || !PointsAtCopy(ini, FolderName(game)) || !packs) {
        if (const Result result = WriteIni(GameFolder(game), FolderName(game), settings); !result.Good())
            return result;
    }

    std::error_code ec;
    stdfs::create_directories(m_root / "logs", ec);
    DropOldLogs();
    LastRun run;
    run.game = game;
    run.started = TimeStamp();
    run.log = ToUtf8(m_root / "logs" / ("game-" + run.started + ".log"));
    ProcessRequest request;
    request.program = version->program;
    request.folder = version->folder;
    request.log = FromUtf8(run.log);
    request.variables = { { "IWD2_DATA", *data } };
    // One file for all its games.
    if (const std::optional<std::string> root = ToGamePath(m_root))
        request.variables.push_back({ "IWD2R_ACHIEVEMENTS", *root + "/" + kAchievements });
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

Result Launcher::LookForPack(Job& job, PackOffer& offer) const
{
    offer = PackOffer();
    if (!HasPack())
        return { Code::NoUpdate, "The HD pack as a download comes with the first release." };
    if (const Result result = m_pack.Look(m_packSource, job, offer.index); !result.Good())
        return result;
    return m_pack.Costs(m_packSource, offer.index, job, offer.bytes);
}

Result Launcher::FetchPack(const PackIndex& index, const std::vector<std::string>& parts, Job& job) const
{
    if (!HasPack())
        return { Code::NoUpdate, "The HD pack as a download comes with the first release." };
    // Said before gigabytes are fetched for nothing: Windows and the game keep
    // paths in 260 characters, and a file that is on its way has its hash for
    // a name, "packs/new/creatures/<64 digits>.part".
    const std::optional<std::string> path = ToGamePath(PackFolder(true));
    if (!path || path->size() >= 175)
        return { Code::BadFolder, "The game can't use the HD pack in this folder; choose a shorter, simpler one for iwd2r: " + ToUtf8(m_root) };
    const std::optional<InstalledVersion> version = PlayedVersion();
    for (const std::string& id : parts) {
        const PackPart* const part = index.Find(id);
        if (part != nullptr && version && version->version < part->game)
            return { Code::OldLauncher, "\"" + part->name + "\" needs iwd2r " + part->game.Text() + " or newer. Update iwd2r first." };
    }
    return m_pack.Fetch(m_packSource, index, parts, job);
}

bool Launcher::PackWaits() const
{
    return !m_pack.Waiting().empty() || m_settings["pack_on"].AsBool() == m_pack.Installed().empty();
}

Result Launcher::NotePack()
{
    const bool any = !m_pack.Installed().empty();
    Settings settings = CurrentSettings();
    if (any && !m_settings["pack_on"].AsBool())
        settings.TurnOnHd(m_desktop);
    m_settings.Set("pack_on", any);
    return SaveSettings(settings);
}

Result Launcher::PlacePack(Job& job)
{
    Result placed;
    {
        GameLocks locks;
        if (const Result result = TakeGameLocks(locks); !result.Good())
            return result;
        placed = m_pack.Place(job);
    }
    const Result saved = NotePack();
    return placed.Good() ? saved : placed;
}

Result Launcher::RemovePack(const std::vector<std::string>& parts, Job& job)
{
    Result removed;
    {
        GameLocks locks;
        if (const Result result = TakeGameLocks(locks); !result.Good())
            return result;
        removed = m_pack.Remove(parts, job);
    }
    // What is gone must not stay in the INI, whatever happened to the rest.
    const Result saved = NotePack();
    return removed.Good() ? saved : removed;
}

Result Launcher::CheckPack(Job& job, RepairReport& report)
{
    GameLocks locks;
    if (const Result result = TakeGameLocks(locks); !result.Good())
        return result;
    return m_pack.Check(job, report);
}

void Launcher::CrashSeen()
{
    m_last.seen = true;
    SaveState();
}

Result Launcher::AnswerFacts(bool yes)
{
    FactsNote note = m_facts;
    note.answer = yes ? FactsAnswer::Yes : FactsAnswer::No;
    if (!yes)
        note.number.clear();
    else if (note.number.empty())
        note.number = NewFactsNumber();
    // A no counts at once, also when the disk is full.
    if (!yes)
        m_facts = note;
    if (!WriteFactsNote(m_root / "facts.json", note))
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "facts.json") + "." };
    m_facts = note;
    return {};
}

FactsSource Launcher::CollectFacts() const
{
    FactsSource source;
    source.number = m_facts.number;
    const std::optional<InstalledVersion> version = PlayedVersion();
    source.version = (version ? version->version : OwnVersion()).Text();
    for (const Game game : kGames) {
        if (!Ready(game))
            continue;
        const std::string name = std::string(IsIwd2ee(game) ? "enhanced" : "original") + (HasMods(game) ? "-mods" : "");
        source.games.push_back({ name, GameFolder(game) });
        if (!HasMods(game))
            continue;
        for (const ModResult& result : Of(game).results) {
            FactsSource::Mod mod { name, result.id, result.version, {} };
            for (const ChoiceResult& choice : result.choices) {
                if (choice.kind == ChoiceResult::Kind::Installed || choice.kind == ChoiceResult::Kind::Warned)
                    mod.parts.push_back(choice.number);
            }
            if (mod.parts.empty())
                continue;
            // Only one the launcher fetched from its page is known to be
            // public. What a file says about itself proves nothing.
            const Mod* const known = m_shelf.Find(result.id);
            if (known != nullptr && ReadGitHub(known->from))
                source.mods.push_back(mod);
            else
                ++source.otherMods;
        }
    }
    if (Ready(Game::Iwd2ee) && !m_iwd2ee.parts.empty()) {
        source.enhancedVersion = m_iwd2ee.revision == m_sources.revision ? m_sources.release : m_iwd2ee.revision;
        source.enhancedParts = m_iwd2ee.parts;
    }
    for (const InstalledPart& part : m_pack.Installed())
        source.pack.emplace_back(part.part.id, part.part.version);
    return source;
}

bool Launcher::BeginFacts()
{
    const std::string today = TimeStamp().substr(0, 8);
    const bool anything = std::any_of(std::begin(kGames), std::end(kGames), [this](Game game) { return Ready(game); });
    if (!HasFacts() || m_facts.answer != FactsAnswer::Yes || m_facts.day == today || !anything)
        return false;
    // First the note: when it can't be written, every start would send.
    FactsNote note = m_facts;
    note.day = today;
    if (!WriteFactsNote(m_root / "facts.json", note))
        return false;
    m_facts = note;
    return true;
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
    const Copy& copy = Of(m_last.game);
    text += std::string("Game copy: ") + (IsIwd2ee(m_last.game) ? "IWD2EE" : copy.modded ? "with mods"
                                                                                         : "clean");
    if (IsIwd2ee(m_last.game) && Of(WithoutMods(m_last.game)).parts.empty())
        text += ", copied as it was";
    const std::vector<int>& parts = Of(WithoutMods(m_last.game)).parts;
    for (size_t i = 0; i < parts.size(); ++i)
        text += (i == 0 ? ", parts " : " ") + std::to_string(parts[i]);
    text += "\n";
    for (const ModResult& mod : copy.results) {
        text += "Mod: " + mod.id + " " + mod.version + ", choices";
        for (const ChoiceResult& choice : mod.choices)
            text += " " + std::to_string(choice.number) + (choice.kind == ChoiceResult::Kind::LeftOut ? " (left out)" : "");
        text += "\n";
    }
    std::string log;
    ReadWholeFile(FromUtf8(m_last.log), log);
    // The start names the graphics card and the settings, the end the crash.
    const size_t most = 60000;
    if (log.size() > 2 * most)
        log = log.substr(0, most) + "\n[... " + std::to_string(log.size() - 2 * most) + " characters left out ...]\n" + log.substr(log.size() - most);
    text += "\n==== What the game printed ====\n" + log;
    std::string ini;
    ReadWholeFile(IniPath(GameFolder(m_last.game)), ini);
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

namespace {

    // Whether games and the pack can lie beside a launcher in this folder.
    bool CanHoldAll(const stdfs::path& folder)
    {
        std::error_code ec;
        const stdfs::path temporary = stdfs::temp_directory_path(ec);
        // Started from inside a ZIP file, which Windows allows.
        if (folder.empty() || (!ec && IsInside(folder, temporary)))
            return false;
        // Gigabytes that a cloud would upload.
        for (const char* name : { "OneDrive", "OneDriveConsumer", "OneDriveCommercial" }) {
            const char* const cloud = std::getenv(name);
            if (cloud != nullptr && *cloud != '\0' && IsInside(folder, FromGamePath(cloud)))
                return false;
        }
        for (stdfs::path at = folder;; at = at.parent_path()) {
            // Never in a game, nor in a macOS program.
            if (FindChild(at, "chitin.key") || EndsWithNoCase(ToUtf8(at.filename()), ".app"))
                return false;
            if (at == at.parent_path())
                break;
        }
        const stdfs::path test = folder / "iwd2r-can-write";
        const bool writes = OpenFile(test, "wb") != nullptr;
        stdfs::remove(test, ec);
        return writes;
    }

}

stdfs::path ChooseRoot(const stdfs::path& own, const stdfs::path& usual)
{
    const auto used = [](const stdfs::path& folder) { return IsFile(folder / "state.json"); };
    if (!own.empty() && IsFile(own / "settings.json") && used(own))
        return own;
    if (!own.empty() && used(own / kDataFolder))
        return own / kDataFolder;
    std::string text;
    if (ReadWholeFile(usual / "location.json", text)) {
        if (const std::optional<Json> json = Json::Parse(text)) {
            const stdfs::path folder = FromUtf8((*json)["folder"].AsText());
            // Not when the player threw the folder away. A missing disk is
            // another matter: better an error than a second installation.
            if (!folder.empty() && (IsFolder(folder) || !IsFolder(folder.root_path())))
                return folder;
        }
    }
    if (used(usual) || !CanHoldAll(own))
        return usual;
    return own / kDataFolder;
}

stdfs::path ChosenRoot()
{
    return ChooseRoot(OwnProgram().parent_path(), DefaultRoot());
}

Result RememberRoot(const stdfs::path& root)
{
    std::error_code ec;
    stdfs::create_directories(DefaultRoot(), ec);
    if (!WriteFileSafely(DefaultRoot() / "location.json", Json::Object().Set("folder", ToUtf8(root)).Write()))
        return { Code::WriteFailed, "Can't write in " + ToUtf8(DefaultRoot()) + "." };
    return {};
}

stdfs::path BundledProgram(const stdfs::path& folder)
{
    // In a Mac app the launcher is in Contents/MacOS and everything else in
    // Contents/Resources, or its signature wouldn't hold.
    const stdfs::path resources = folder.filename() == "MacOS" ? folder.parent_path() / "Resources" : folder;
    for (const stdfs::path& program : { resources / kProgramFolder / kProgramName, folder / kProgramFolder / kProgramName, folder / kProgramName }) {
        if (IsFile(program))
            return program;
    }
    return {};
}

stdfs::path BundledProgram() { return BundledProgram(OwnProgram().parent_path()); }

}
