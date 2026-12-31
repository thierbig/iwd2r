// Builds a game with the player's mods: from the launcher's own clean copy,
// in a folder beside the one that is played, mod by mod, and only when every
// one of them is in does it take the old one's place. Whatever happens before
// that, the game that is there, its saves and the list stay as they were.
#include "launcher/core/launcher.h"

#include "launcher/core/process.h"
#include "launcher/core/unzip.h"
#include "launcher/core/weidu.h"

#include <algorithm>
#include <chrono>
#include <set>

namespace launcher {

namespace {

    // Made while the game runs, or the player's: not taken over from the game
    // without mods.
    const char* const kStays[] = { "mpsave", "save", "temp", "tempsave", "cache", "crash" };
    // What the player may have added to.
    const char* const kPlayersFolders[] = { "characters", "portraits", "sounds", "scripts" };
    const char* const kPlayersFiles[] = { "icewind2.ini", "keymap.ini", "party.ini" };

    // IWD2EE's own way to get along with other mods, from its archive. It has
    // to be installed after all of them.
    constexpr char kPatch[] = "iwd2ee_mod_compatibility_patch";
    // IWD2EE leaves this file for it.
    constexpr char kPatchNeeds[] = "usInitialModifications.txt";

    size_t Index(Game game) { return static_cast<size_t>(game); }

    double Seconds() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }

    bool TakesPatch(const stdfs::path& game)
    {
        const std::optional<stdfs::path> folder = FindChild(game, "override");
        return folder && FindChild(*folder, kPatchNeeds);
    }

    int64_t TimeOf(const stdfs::path& path)
    {
        std::error_code ec;
        const stdfs::file_time_type time = stdfs::last_write_time(path, ec);
        return ec ? 0 : static_cast<int64_t>(time.time_since_epoch().count());
    }

    // The files a game with mods starts with, relative to folder.
    Result FilesOf(const stdfs::path& folder, Job& job, std::vector<std::string>& names, uint64_t& bytes)
    {
        std::error_code ec;
        for (stdfs::recursive_directory_iterator it(folder, ec), end; !ec && it != end; it.increment(ec)) {
            if (job.Stopping())
                return { Code::Stopped, "Stopped. Your game is as it was." };
            const std::string name = ToUtf8Generic(it->path().lexically_relative(folder));
            const bool stays = std::any_of(std::begin(kStays), std::end(kStays), [&](const char* one) { return EqualsNoCase(one, name); });
            if (stays || EqualsNoCase(name, "iwd2ee/backup")) {
                it.disable_recursion_pending();
                continue;
            }
            if (!it->is_regular_file(ec))
                continue;
            names.push_back(name);
            bytes += it->file_size(ec);
        }
        return ec ? Result { Code::ReadFailed, "Can't read " + ToUtf8(folder) + " (" + ec.message() + ")." } : Result();
    }

    bool SameChoices(const ListedMod& a, const ListedMod& b) { return a.id == b.id && a.choices == b.choices; }

    // The answers to what is chosen; others may be left from earlier.
    bool SameAnswers(const ListedMod& a, const ListedMod& b)
    {
        return std::all_of(a.choices.begin(), a.choices.end(), [&](int choice) {
            const auto one = a.answers.find(choice);
            const auto two = b.answers.find(choice);
            return (one == a.answers.end() ? std::vector<ModAnswer>() : one->second) == (two == b.answers.end() ? std::vector<ModAnswer>() : two->second);
        });
    }

}

ModShelf::Lister Launcher::ModLister()
{
    return [this](const stdfs::path& folder, const std::string& script, int language, Job& job, std::string& output) -> Result {
        const stdfs::path downloads = m_root / "downloads";
        if (const Result result = Fetch(m_sources.weidu, downloads, m_system, job); !result.Good())
            return result;
        ProcessRequest request;
        if (const Result result = UnpackWeidu(m_sources, downloads, job, request.program); !result.Good())
            return result;
        job.Begin("Reading the mod's choices", 0);
        std::error_code ec;
        stdfs::create_directories(m_root / "logs", ec);
        DropOldLogs();
        request.arguments = { "--nogame", "--list-components-json", script, std::to_string(language) };
        request.folder = folder;
        request.log = m_root / "logs" / ("mods-" + TimeStamp() + "-list.log");
        request.job = &job;
        const ProcessEnd end = RunProcess(request);
        if (end.stopped)
            return { Code::Stopped, "Stopped. Nothing was added." };
        if (!end.started)
            return { Code::InstallFailed, "WeiDU didn't start: " + end.error };
        ReadWholeFile(request.log, output);
        return {};
    };
}

Result Launcher::AddModFrom(const std::string& address, Job& job, std::vector<std::string>& added)
{
    added.clear();
    const std::optional<GitHubPlace> place = ReadGitHub(address);
    if (!place)
        return { Code::Refused, "This isn't the address of a GitHub page, like github.com/owner/mod. Download the mod in your browser and drop it here." };
    GitHubRelease release;
    if (const Result result = FindOnGitHub(*place, m_github, m_system, job, release); !result.Good())
        return result;
    stdfs::path file;
    if (const Result result = FetchFromGitHub(*place, release, m_root / "downloads" / "mods", m_system, job, file); !result.Good())
        return result;
    const Result result = m_shelf.Add(file, place->Page(), release.name, ModLister(), job, added);
    // Unpacked it is on the shelf; stopped here it needn't come again.
    std::error_code ec;
    if (result.code != Code::Stopped)
        stdfs::remove(file, ec);
    return result;
}

GameFacts Launcher::Facts(Game game) const
{
    GameFacts facts;
    if (!Ready(game))
        return facts;
    std::string log;
    if (const std::optional<stdfs::path> path = FindChild(GameFolder(game), "WeiDU.log"))
        ReadWholeFile(*path, log);
    facts.parts = PartsInLog(log);
    facts.files = GameFiles(GameFolder(game));
    return facts;
}

Game Launcher::ToPlay() const
{
    const Game played = Played();
    return Ready(WithMods(played)) ? WithMods(played) : played;
}

ModList Launcher::Wanted(Game game) const
{
    ModList wanted;
    for (const ListedMod& mod : m_shelf.List(IsIwd2ee(game))) {
        if (mod.on && !mod.choices.empty())
            wanted.push_back(mod);
    }
    return wanted;
}

ModPlan Launcher::PlanMods(Game game) const
{
    ModPlan plan;
    const Copy& built = Of(WithMods(game));
    const bool there = Ready(WithMods(game));
    const auto name = [&](const std::string& id) {
        if (const Mod* const mod = m_shelf.Find(id))
            return mod->name;
        for (const ModResult& result : built.results) {
            if (result.id == id)
                return result.name;
        }
        return id;
    };
    const auto in = [](const ModList& list, const std::string& id) {
        const auto it = std::find_if(list.begin(), list.end(), [&](const ListedMod& mod) { return mod.id == id; });
        return it == list.end() ? nullptr : &*it;
    };
    const ModList wanted = Wanted(game);
    const ModList had = there ? built.mods : ModList();
    plan.mods = wanted.size();
    plan.first = !there;
    plan.baseIsNew = there && built.from != Of(WithoutMods(game)).made;
    plan.damaged = there && built.damaged;
    std::vector<std::string> before;
    std::vector<std::string> now;
    for (const ListedMod& mod : wanted) {
        const ListedMod* const old = in(had, mod.id);
        if (old == nullptr) {
            plan.added.push_back(name(mod.id));
            continue;
        }
        now.push_back(mod.id);
        const auto hash = built.hashes.find(mod.id);
        const Mod* const files = m_shelf.Find(mod.id);
        if (!SameChoices(*old, mod) || !SameAnswers(*old, mod) || files == nullptr || hash == built.hashes.end() || hash->second != files->hash + " " + std::to_string(files->language))
            plan.changed.push_back(name(mod.id));
    }
    for (const ListedMod& mod : had) {
        if (in(wanted, mod.id) == nullptr)
            plan.removed.push_back(name(mod.id));
        else
            before.push_back(mod.id);
    }
    plan.moved = before != now;
    // A new one between the others moves those behind it as well.
    for (size_t i = 0; i < wanted.size() && !plan.moved; ++i)
        plan.moved = i < had.size() && plan.removed.empty() && wanted[i].id != had[i].id;
    for (const ListedMod& mod : m_shelf.List(IsIwd2ee(game))) {
        if (mod.on && mod.choices.empty())
            plan.empty.push_back(name(mod.id));
    }
    plan.needed = there ? plan.baseIsNew || plan.damaged || plan.moved || !plan.added.empty() || !plan.removed.empty() || !plan.changed.empty() : !wanted.empty();
    plan.seconds = m_shelf.Took(IsIwd2ee(game) ? ":iwd2ee" : ":vanilla");
    if (TakesPatch(GameFolder(WithoutMods(game)))) {
        const double took = m_shelf.Took(":patch");
        plan.seconds = took < 0 || plan.seconds < 0 ? -1 : plan.seconds + took;
    }
    for (const ListedMod& mod : wanted) {
        const double took = m_shelf.Took(mod.id);
        plan.seconds = took < 0 || plan.seconds < 0 ? -1 : plan.seconds + took;
    }
    return plan;
}

Result Launcher::ClearNew(Game game) const
{
    std::error_code ec;
    const stdfs::path folder = NewFolder(game);
    stdfs::remove_all(folder, ec);
    if (!ec)
        stdfs::remove(m_root / "games" / (ToUtf8(folder.filename()) + ".files"), ec);
    return ec ? Result { Code::WriteFailed, "Can't clear away " + ToUtf8(folder) + " (" + ec.message() + ")." } : Result();
}

Result Launcher::PutModdedInPlace()
{
    if (const Result result = SwapFolders(m_nextGame); !result.Good()) {
        // The old one is still played, so this one would miss its new saves.
        if (IsFolder(NewFolder(m_nextGame))) {
            (void)ClearNew(m_nextGame);
            m_nextFinished = false;
            SaveState();
        }
        return result;
    }
    Copy& copy = m_modded[m_nextGame == Game::Iwd2eeMods ? 1 : 0];
    copy = m_next;
    copy.state = IsFolder(GameFolder(m_nextGame)) ? CopyState::Ready : CopyState::None;
    m_next = Copy();
    m_nextFinished = false;
    if (!SaveState())
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    std::error_code ec;
    stdfs::remove_all(m_root / "games" / (ToUtf8(GameFolder(m_nextGame).filename()) + ".old"), ec);
    return {};
}

Result Launcher::ApplyMods(const ApplyRequest& request, Job& job, ApplyReport& report)
{
    report = ApplyReport();
    const Game base = WithoutMods(request.game);
    const Game modded = WithMods(base);
    if (!Ready(base))
        return { Code::NotInstalled, base == Game::Vanilla ? "Install the original game first." : "Install the Enhanced Edition first." };
    ModList wanted = Wanted(base);
    if (wanted.empty() && !Ready(modded))
        return { Code::BadAnswers, "No mod is switched on with something chosen." };
    if (m_nextFinished) {
        if (const Result result = PutModdedInPlace(); !result.Good())
            return result;
    }
    // Nobody may play the one or change the other meanwhile.
    GameLocks locks;
    for (const Game game : { base, modded }) {
        if (const Result result = TakeGameLock(locks[Index(game)], game); !result.Good())
            return result;
    }
    const stdfs::path downloads = m_root / "downloads";
    if (!wanted.empty()) {
        // First, so that a missing connection shows before the long copy.
        const Result result = TakesPatch(GameFolder(base)) ? FetchIwd2ee(m_sources, downloads, m_system, job) : Fetch(m_sources.weidu, downloads, m_system, job);
        if (!result.Good())
            return result;
    }
    std::error_code ec;
    stdfs::create_directories(m_root / "logs", ec);
    DropOldLogs();

    // New mods at the end can go on top of the game with mods that is there:
    // the same as installing all of them again. Not with IWD2EE, whose patch
    // for mods must come after them.
    const Copy& old = Of(modded);
    bool goOn = !request.afresh && Ready(modded) && !old.damaged && old.from == Of(base).made && !TakesPatch(GameFolder(base)) && !old.mods.empty() && wanted.size() >= old.mods.size();
    for (size_t i = 0; goOn && i < old.mods.size(); ++i) {
        const Mod* const mod = m_shelf.Find(old.mods[i].id);
        const auto hash = old.hashes.find(old.mods[i].id);
        goOn = mod != nullptr && SameChoices(old.mods[i], wanted[i]) && SameAnswers(old.mods[i], wanted[i]) && hash != old.hashes.end() && hash->second == mod->hash + " " + std::to_string(mod->language);
    }
    Result result = BuildModded(request, goOn, locks, job, report);
    if (goOn && result.code == Code::Damaged)
        result = BuildModded(request, false, locks, job, report);
    if (!result.Good()) {
        // Measured before the room is given back.
        if ((result.code == Code::InstallFailed || result.code == Code::WriteFailed) && m_system.FreeSpace(NewFolder(modded)) < 20u * 1000u * 1000u)
            result = { Code::NoSpace, "The disk is full. Your game is as it was. Make some room and apply again." };
        const Result cleared = ClearNew(modded);
        (void)cleared; // the next start does it
        return result;
    }
    m_next.state = CopyState::Ready;
    m_next.source = ToUtf8(GameFolder(base));
    m_next.withSaves = false;
    m_next.modded = true;
    m_next.from = Of(base).made;
    m_next.mods = Wanted(base); // with the answers given just now
    m_next.hashes.clear();
    for (const ListedMod& mod : m_next.mods)
        m_next.hashes[mod.id] = m_shelf.Find(mod.id)->hash + " " + std::to_string(m_shelf.Find(mod.id)->language);
    m_next.results = report.mods;
    m_next.damaged = false;
    m_nextGame = modded;
    m_nextFinished = true;
    if (!SaveState()) {
        m_nextFinished = false;
        (void)ClearNew(modded);
        return { Code::WriteFailed, "Can't write " + ToUtf8(m_root / "state.json") + "." };
    }
    return PutModdedInPlace();
}

Result Launcher::BuildModded(const ApplyRequest& request, bool goOn, const GameLocks& locks, Job& job, ApplyReport& report)
{
    const double began = Seconds();
    const Game base = WithoutMods(request.game);
    const Game modded = WithMods(base);
    const stdfs::path folder = NewFolder(modded);
    const std::string name = ToUtf8(folder.filename());
    report = ApplyReport();
    job.Begin("Making room", 0);
    if (const Result result = ClearNew(modded); !result.Good())
        return result;
    if (const Result result = CopyBase(goOn ? modded : base, modded, job); !result.Good())
        return result;
    std::error_code ec;
    if (!FindChild(folder, "mpsave"))
        stdfs::create_directories(folder / "mpsave", ec);
    if (const Result result = PlainOverride(folder); !result.Good())
        return result;
    // WeiDU looks for the game's archives where the INI says.
    Settings settings = CurrentSettings();
    if (const Result result = WriteIni(folder, name, settings); !result.Good())
        return result;
    const double copied = Seconds();
    if (goOn)
        report.mods = Of(modded).results;
    if (const Result result = InstallMods(request, goOn ? Of(modded).mods.size() : 0, locks[Index(modded)], job, report); !result.Good())
        return result;
    const double installed = Seconds();
    // What the engine reads and WeiDU's work is listed; the player's files
    // come after it.
    if (const Result result = ListGame(folder, ToUtf8(GameFolder(base)), m_root / "games" / (name + ".files"), job); !result.Good())
        return result;
    job.Begin("Bringing your saves and characters", 0);
    if (Ready(modded)) {
        if (const Result result = BringSaves(modded, modded, true); !result.Good())
            return result;
    } else if (request.bringSaves) {
        if (const Result result = BringSaves(base, modded, false); !result.Good())
            return result;
    }
    if (const Result result = WriteIni(folder, ToUtf8(GameFolder(modded).filename()), settings); !result.Good())
        return result;
    FlushPlayersFiles(folder);
    if (job.Stopping())
        return { Code::Stopped, "Stopped. Your game is as it was." };
    m_shelf.NoteTime(IsIwd2ee(base) ? ":iwd2ee" : ":vanilla", copied - began + Seconds() - installed);
    return {};
}

Result Launcher::CopyBase(Game from, Game to, Job& job)
{
    const stdfs::path source = GameFolder(from);
    const stdfs::path target = NewFolder(to);
    job.Begin("Looking at the game's files", 0);
    std::vector<std::string> names;
    uint64_t bytes = 0;
    if (const Result result = FilesOf(source, job, names, bytes); !result.Good())
        return result;
    const std::string damaged = "Your copy of " + std::string(GameName(from)) + " is damaged. Repair it, then apply your mods again. Damaged: ";
    CopyList list;
    if (!list.Load(ListFile(from)))
        return { Code::Damaged, damaged + "the list of its files." };
    const std::set<std::string> there(names.begin(), names.end());
    for (const auto& file : list.files) {
        if (!file.second.changes && there.count(file.first) == 0 && !StartsWithNoCase(file.first, "iwd2ee/"))
            return { Code::Damaged, damaged + file.first + "." };
    }
    uint64_t needed = bytes + kSpareRoom;
    // Once unpacked and once installed, with WeiDU's backups in between.
    for (const ListedMod& mod : Wanted(from))
        needed += 3 * m_shelf.Find(mod.id)->bytes;
    if (const uint64_t room = m_system.FreeSpace(m_root / "games"); room < needed)
        return { Code::NoSpace, "Not enough room: a game with mods needs " + SizeText(needed) + " beside the one without, and there is " + SizeText(room) + "." };
    job.Begin("Copying the game", bytes);
    for (const std::string& name : names) {
        if (job.Stopping())
            return { Code::Stopped, "Stopped. Your game is as it was." };
        job.At(name);
        CopiedFile copied;
        if (const Result result = CopyOneFile(source / FromUtf8(name), target / FromUtf8(name), &job, copied); !result.Good())
            return result;
        const auto known = list.files.find(name);
        if (known != list.files.end() && !known->second.changes && known->second.hash != copied.hash)
            return { Code::Damaged, damaged + name + "." };
    }
    // The launcher's original game has no use for it, but a mod may look for
    // it, and gives up when it can't change it.
    const std::optional<stdfs::path> program = FindChild(FromUtf8(Of(WithoutMods(from)).source), "iwd2.exe");
    if (program && !FindChild(target, "iwd2.exe")) {
        CopiedFile copied;
        if (const Result result = CopyOneFile(*program, target / "iwd2.exe", nullptr, copied); !result.Good())
            return result;
    }
    return {};
}

Result Launcher::InstallMods(const ApplyRequest& request, size_t from, const FileLock& lock, Job& job, ApplyReport& report)
{
    const Game base = WithoutMods(request.game);
    const ModList wanted = Wanted(base);
    if (wanted.empty())
        return {};
    stdfs::path weidu;
    if (const Result result = UnpackWeidu(m_sources, m_root / "downloads", job, weidu); !result.Good())
        return result;
    const stdfs::path tools = MakeOggdec(m_root / "downloads", OwnProgram());
    const std::string stamp = TimeStamp();
    for (size_t i = from; i < wanted.size(); ++i) {
        const Mod* const mod = m_shelf.Find(wanted[i].id);
        ModInstall install;
        install.mod = mod;
        install.files = m_shelf.Files(mod->id);
        install.choices = wanted[i].choices;
        install.answers = wanted[i].answers;
        install.game = NewFolder(WithMods(base));
        install.weidu = weidu;
        install.tools = tools;
        install.log = m_root / "logs" / FromUtf8("mods-" + stamp + "-" + std::to_string(i + 1) + "-" + mod->id + ".log");
        install.lock = &lock;
        // The time the player takes to answer says nothing about the mod.
        bool typed = false;
        if (request.ask) {
            install.ask = [&](const ModQuestion* question) {
                typed = typed || question != nullptr;
                return request.ask(question);
            };
        }
        install.doing = "Installing " + mod->name + (wanted.size() > 1 ? " (" + std::to_string(i + 1) + " of " + std::to_string(wanted.size()) + ")" : std::string());
        const double began = Seconds();
        ModResult one;
        std::string words;
        const Result result = InstallMod(install, job, one, words);
        // What was typed is remembered, also when it went wrong later.
        if (mod->asks) {
            ModList list = m_shelf.List(IsIwd2ee(base));
            for (ListedMod& listed : list) {
                if (listed.id != mod->id)
                    continue;
                for (const auto& answers : install.answers) {
                    if (!answers.second.empty())
                        listed.answers[answers.first] = answers.second;
                }
            }
            (void)m_shelf.SetList(IsIwd2ee(base), std::move(list));
        }
        report.mods.push_back(one);
        if (!result.Good()) {
            if (result.code != Code::Stopped) {
                report.failed = mod->id;
                report.words = words;
            }
            return result;
        }
        if (!typed)
            m_shelf.NoteTime(mod->id, Seconds() - began);
    }
    if (!TakesPatch(NewFolder(WithMods(base))))
        return {};
    const double began = Seconds();
    const Result result = PatchForMods(base, weidu, lock, job, report);
    if (result.Good())
        m_shelf.NoteTime(":patch", Seconds() - began);
    return result;
}

Result Launcher::PatchForMods(Game game, const stdfs::path& weidu, const FileLock& lock, Job& job, ApplyReport& report)
{
    const stdfs::path folder = NewFolder(WithMods(game));
    UnpackRequest unpack;
    unpack.archive = m_root / "downloads" / FromUtf8(m_sources.mod.file);
    unpack.folder = folder;
    unpack.choose = [](const std::string& entry) {
        const std::string name = entry.substr(std::min(entry.find('/'), entry.size() - 1) + 1);
        return StartsWithNoCase(name, std::string(kPatch) + "/") ? name : std::string();
    };
    unpack.change = WeiduLines;
    if (const Result result = Unpack(unpack, "Making the mods fit the Enhanced Edition", job); !result.Good())
        return result;
    Mod mod;
    mod.id = kPatch;
    mod.name = "The Enhanced Edition's patch for other mods";
    mod.script = std::string(kPatch) + "/" + kPatch + ".tp2";
    mod.choices.push_back({ 0, mod.name, {}, {}, {} });
    // An archive of a version that has none.
    if (!IsFile(folder / FromUtf8(mod.script)))
        return {};
    ModInstall install;
    install.mod = &mod;
    install.choices = { 0 };
    install.game = folder;
    install.weidu = weidu;
    install.log = m_root / "logs" / FromUtf8("mods-" + TimeStamp() + "-" + mod.id + ".log");
    install.lock = &lock;
    install.doing = "Making the mods fit the Enhanced Edition";
    ModResult one;
    std::string words;
    const Result result = InstallMod(install, job, one, words);
    if (!result.Good() && result.code != Code::Stopped) {
        report.mods.push_back(one);
        report.failed = mod.id;
        report.words = words;
    }
    return result;
}

// Into the new folder, before it gets its name. all: everything the player
// has in the game with mods that is there; else only the saves.
Result Launcher::BringSaves(Game from, Game to, bool all) const
{
    const stdfs::path source = GameFolder(from);
    const stdfs::path target = NewFolder(to);
    std::error_code ec;
    const auto failed = [&](const stdfs::path& path) { return Result { Code::WriteFailed, "Can't copy " + ToUtf8(path) + " (" + ec.message() + ")." }; };
    for (const char* name : { "mpsave", "save" }) {
        const std::optional<stdfs::path> mine = FindChild(source, name);
        if (!mine)
            continue;
        const stdfs::path place = FindChild(target, name).value_or(target / mine->filename());
        // The whole folder as the player has it: a deleted save stays away.
        stdfs::remove_all(place, ec);
        if (!ec)
            stdfs::copy(*mine, place, stdfs::copy_options::recursive, ec);
        if (ec)
            return failed(*mine);
    }
    if (!all)
        return {};
    // Here mods have files too. Only what the player made or changed comes
    // along, so that a removed mod's files stay away.
    CopyList list;
    list.Load(ListFile(from));
    for (const char* name : kPlayersFolders) {
        const std::optional<stdfs::path> mine = FindChild(source, name);
        if (!mine)
            continue;
        const stdfs::path place = FindChild(target, name).value_or(target / mine->filename());
        for (stdfs::recursive_directory_iterator it(*mine, ec), end; !ec && it != end; it.increment(ec)) {
            if (!it->is_regular_file(ec))
                continue;
            const auto known = list.files.find(ToUtf8Generic(it->path().lexically_relative(source)));
            if (known != list.files.end() && known->second.time == TimeOf(it->path()) && known->second.size == it->file_size(ec))
                continue;
            const stdfs::path copy = place / it->path().lexically_relative(*mine);
            stdfs::create_directories(copy.parent_path(), ec);
            stdfs::copy_file(it->path(), copy, stdfs::copy_options::overwrite_existing, ec);
            if (ec)
                return failed(it->path());
        }
        if (ec)
            return failed(*mine);
    }
    for (const char* name : kPlayersFiles) {
        const std::optional<stdfs::path> mine = FindChild(source, name);
        if (!mine)
            continue;
        stdfs::copy_file(*mine, FindChild(target, name).value_or(target / mine->filename()), stdfs::copy_options::overwrite_existing, ec);
        if (ec)
            return failed(*mine);
    }
    return {};
}

}
