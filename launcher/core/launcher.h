// The launcher's folder and everything it does there: install, repair, start
// the game, settings, the crash report. No window: the window and the
// unattended runs call this.
//
//   versions/1.0.3/      the game program, one folder per version; two are
//                        kept. A released one has its signed list of files
//   versions/1.0.4.new/  the next one until every file in it is checked
//   games/vanilla/       the copy of the player's game
//   games/vanilla.files  what was copied, with sizes and hashes
//   games/iwd2ee/        a second copy with IWD2EE installed
//   games/iwd2ee.new/    that copy while it is made; it gets its name when
//                        everything in it is right
//   games/vanilla-mods/  the original game with the player's mods, made from
//                        games/vanilla; games/iwd2ee-mods in the same way. Also
//                        made in a folder ".new" first (modded.cpp)
//   mods/, mods.json     the player's mods and their lists (mods.h)
//   packs/               the HD pack's parts (pack.h)
//   downloads/           IWD2EE and its installer, as fetched from their pages
//   logs/, reports/      what the game printed, saved crash reports
//   settings.json        the choices made
//   achievements.txt     what the player earned, written by the game
//                        (platform/achievement_list.h)
//   facts.json           whether the player shares facts (facts.h)
//   state.json           how far the installation is, the last run
#pragma once

#include "launcher/core/copy.h"
#include "launcher/core/facts.h"
#include "launcher/core/game_check.h"
#include "launcher/core/github.h"
#include "launcher/core/gog_installer.h"
#include "launcher/core/iwd2ee.h"
#include "launcher/core/job.h"
#include "launcher/core/lock.h"
#include "launcher/core/mod_install.h"
#include "launcher/core/mod_share.h"
#include "launcher/core/mods.h"
#include "launcher/core/pack.h"
#include "launcher/core/release.h"
#include "launcher/core/result.h"
#include "launcher/core/settings.h"
#include "launcher/core/system.h"
#include "launcher/core/version.h"
#include "platform/achievement_list.h"

#include <iterator>
#include <optional>
#include <string>
#include <vector>

namespace launcher {

constexpr const char* kAchievements = "achievements.txt";

enum class CopyState { None,
    Unfinished,
    Ready };

// The games the launcher keeps, each in a folder of its own.
enum class Game { Vanilla,
    Iwd2ee,
    VanillaMods,
    Iwd2eeMods };
constexpr Game kGames[] = { Game::Vanilla, Game::Iwd2ee, Game::VanillaMods, Game::Iwd2eeMods };
const char* GameName(Game game); // "the original game", "the Enhanced Edition with mods"
constexpr bool IsIwd2ee(Game game) { return game == Game::Iwd2ee || game == Game::Iwd2eeMods; }
constexpr bool HasMods(Game game) { return game == Game::VanillaMods || game == Game::Iwd2eeMods; }
constexpr Game WithMods(Game game) { return IsIwd2ee(game) ? Game::Iwd2eeMods : Game::VanillaMods; }
constexpr Game WithoutMods(Game game) { return IsIwd2ee(game) ? Game::Iwd2ee : Game::Vanilla; }
using GameLocks = FileLock[std::size(kGames)];

struct InstallRequest {
    Game game = Game::Vanilla;
    std::string source; // the player's game, UTF-8
    bool withSaves = false;
    bool allowMods = false; // the player knows it has mods
    Settings settings;
    // A new copy takes the game's own auto-pause from the player's INI
    // unless the player chose some.
    bool keepPause = true;
    // IWD2EE's parts; none for the recommended ones. A game that has IWD2EE
    // already is copied as it is instead, and nothing is downloaded.
    std::vector<int> parts;
    // Makes a finished IWD2EE copy anew. Saves, characters and settings stay.
    bool again = false;
};

struct LastRun {
    Game game = Game::Vanilla;
    std::string started; // TimeStamp(); empty when the game never ran
    std::string log; // UTF-8 path
    int exitCode = 0;
    bool crashed = false;
    std::string how; // "signal 11"
    std::string report; // where the player saved the report, if he did
    bool seen = false; // the player was told about this crash
};

// What the server has of the HD pack, and what each part needs from there.
struct PackOffer {
    PackIndex index;
    std::map<std::string, uint64_t> bytes; // by part; 0 for one that is as it should be
};

struct UninstallReport {
    stdfs::path saves; // where the player's saves are now; empty for none
    stdfs::path left; // what this running program can't remove; empty for none
};

// What building a game with the mods of its list would do.
struct ModPlan {
    bool needed = false; // the game with mods isn't what the list says
    bool first = false; // there is none yet
    bool baseIsNew = false; // the game it was made from was made anew since
    bool damaged = false; // Repair couldn't put it right
    bool moved = false;
    std::vector<std::string> added; // names
    std::vector<std::string> removed;
    std::vector<std::string> changed; // other choices, or another version
    std::vector<std::string> empty; // switched on, but nothing chosen
    size_t mods = 0; // that will be installed
    double seconds = -1; // what it took the last time, when all of it is known
};

struct ApplyRequest {
    Game game = Game::Vanilla; // the one without mods
    bool bringSaves = false; // the first time: from the game without mods
    AskPlayer ask;
    bool afresh = false; // never goes on from the game with mods that is there
};

struct ApplyReport {
    std::vector<ModResult> mods; // as far as it came
    std::string failed; // the id of the one that failed; empty for none
    std::string words; // the end of what WeiDU printed about it
};

class Launcher {
public:
    Launcher(stdfs::path root, System& system);

    // Makes the folder, takes its lock (one launcher at a time) and reads
    // what is there. Everything else needs this first.
    Result Open();

    const stdfs::path& Root() const { return m_root; }
    stdfs::path GameFolder(Game game = Game::Vanilla) const;

    CopyState State(Game game = Game::Vanilla) const;
    bool Ready(Game game) const { return State(game) == CopyState::Ready; }
    const std::string& Source(Game game = Game::Vanilla) const;
    bool WithSaves() const { return Of(Game::Vanilla).withSaves; }
    bool Modded() const { return Of(Game::Vanilla).modded; }
    // The parts asked for: of the unfinished IWD2EE copy, or of the finished
    // one. Empty for a copy that had IWD2EE already.
    const std::vector<int>& Parts() const;
    // The finished IWD2EE copy is of another revision than the one that comes
    // now. False for a copy that had IWD2EE already: that one is the player's.
    bool Iwd2eeIsOld() const;
    // IWD2EE's new copy was begun and isn't in its place yet.
    bool Unfinished() const { return m_stage != Stage::None; }
    // The game played last, if it is ready; else IWD2EE before the original.
    Game Played() const;
    const LastRun& Last() const { return m_last; }

    // The program to add to versions/ when it differs from what is there: the
    // one that came with the launcher. Empty for none.
    void SetBundledProgram(const stdfs::path& program) { m_bundled = program; }
    void SetDesktop(const ScreenSize& desktop) { m_desktop = desktop; }
    // The version Play starts, or nothing.
    std::optional<InstalledVersion> PlayedVersion() const;

    // Where new versions come from; the tests have their own.
    void SetReleases(const ReleaseSource& source) { m_releases = source; }
    const ReleaseSource& Releases() const { return m_releases; }
    // False until there is a key: the first release brings it.
    bool HasReleases() const { return !m_releases.key.empty(); }
    // Asks for the newest release. NoUpdate when it isn't newer than what is
    // installed. It changes nothing, so it can run beside everything else
    // but Open and Update.
    Result LookForUpdate(Job& job, Release& release) const;
    // Fetches this release into a folder of its own, checks it and only then
    // plays it from now on. Never while a game runs.
    Result Update(const Release& release, Job& job);
    // The other version that is kept: the one before the last change.
    std::optional<InstalledVersion> OtherVersion() const;
    // Whether the played version is as it was released: Damaged otherwise. It
    // can be had again with LookForUpdate and Update.
    Result CheckProgram(Job& job) const;
    // Whether saves made with the played version may not load in the other
    // one: it is older and the save format changed between them.
    bool SavesMayNotLoad() const;
    // Plays the other version from now on.
    Result SwitchVersion(Job& job);

    // Where the HD pack comes from; the tests have their own.
    void SetPackSource(const PackSource& source) { m_packSource = source; }
    const PackSource& PacksFrom() const { return m_packSource; }
    // False until there are a key and an address.
    bool HasPack() const { return !m_packSource.key.empty() && !m_packSource.url.empty(); }
    const HdPack& Pack() const { return m_pack; }
    // These two change nothing the game reads, so they can run beside
    // everything else but Open, the first also beside the second.
    Result LookForPack(Job& job, PackOffer& offer) const;
    Result FetchPack(const PackIndex& index, const std::vector<std::string>& parts, Job& job) const;
    void DropPackDownload() const { m_pack.DropUnfinished(); }
    // Something was fetched, or a power cut came in the middle of a change.
    bool PackWaits() const;
    // Puts what was fetched in place and tells the game about it. Never while
    // a game runs; Play does it by itself. The first part also changes the
    // settings that would hide it.
    Result PlacePack(Job& job);
    Result RemovePack(const std::vector<std::string>& parts, Job& job);
    Result CheckPack(Job& job, RepairReport& report);

    // Whether the version Play would start can play IWD2EE.
    bool CanPlayIwd2ee() const;
    // Where IWD2EE and WeiDU come from; the tests have their own.
    void SetSources(const Iwd2eeSources& sources) { m_sources = sources; }
    const Iwd2eeSources& Sources() const { return m_sources; }

    // The saved choices, with what the INI of the game played last says now
    // on top. Saving them writes them to every game.
    Settings CurrentSettings() const;
    Result SaveSettings(const Settings& settings);
    // What the games wrote down; empty when there is no file.
    platform::achievements::Record Achievements() const;

    // GOG's installer for Windows, where it can't run: unpacked into
    // UnpackedGame(), which Install then takes like the player's own install.
    bool CanUnpackInstaller() const;
    Result UnpackGogInstaller(const stdfs::path& installer, Job& job);
    stdfs::path UnpackedGame() const { return m_root / "downloads" / "gog"; }

    // Copies the game, or goes on with an unfinished copy. On a finished one
    // it only adds what is missing. IWD2EE is copied, fetched, installed and
    // checked in a folder of its own first.
    Result Install(const InstallRequest& request, Job& job);
    Result Repair(Job& job, RepairReport& report, Game game = Game::Vanilla);
    // Removes everything the launcher put into its folder, and nothing else.
    // Never while a game runs. When it worked, this object is of no more use.
    Result Uninstall(bool keepSaves, Job& job, UninstallReport& report);
    // Starts the game and waits until it has ended.
    Result Play(Job& job, Game game = Game::Vanilla);

    // The player's mods (modded.cpp). The lists are changed there; the game
    // with mods only by ApplyMods.
    ModShelf& Mods() { return m_shelf; }
    const ModShelf& Mods() const { return m_shelf; }
    // Lists a mod's choices; fetches WeiDU the first time.
    ModShelf::Lister ModLister();
    // Fetches the newest version of a mod from its GitHub page and takes it.
    Result AddModFrom(const std::string& address, Job& job, std::vector<std::string>& added);
    // Takes over a list that another player made (mod_share.h). Mods that
    // aren't here are fetched from their pages on GitHub.
    Result LoadModList(const SharedList& shared, Job& job, SharedReport& report);
    // Asks the page of every mod for its newest version. Changes nothing.
    Result LookForNewerMods(Job& job, NewerReport& report);
    void SetGitHub(const std::string& api) { m_github = api; } // the tests have their own
    // What is known about a game without mods, for CheckFit.
    GameFacts Facts(Game game) const;
    ModPlan PlanMods(Game game) const;
    // Builds the game with the mods of its list beside the one that is there,
    // which it replaces when everything in it is right.
    Result ApplyMods(const ApplyRequest& request, Job& job, ApplyReport& report);
    // What became of each mod in the finished game with mods.
    const std::vector<ModResult>& ModResults(Game game) const { return Of(WithMods(game)).results; }
    // Takes the game with mods away. Its saves go to "Saved games".
    Result RemoveModded(Game game, Job& job, stdfs::path& saves);
    // The game "Play" starts: with mods where there are some.
    Game ToPlay() const;

    // Facts for us (facts.h). Without an address there is no question, no
    // switch and nothing is sent.
    void SetFactsAddress(const std::string& url) { m_factsAddress = url; } // the tests have their own
    const std::string& FactsGoTo() const { return m_factsAddress; }
    bool HasFacts() const { return IsFactsAddress(m_factsAddress); }
    FactsAnswer SharesFacts() const { return m_facts.answer; }
    const std::string& FactsNumber() const { return m_facts.number; }
    Result AnswerFacts(bool yes);
    FactsSource CollectFacts() const;
    // Whether they are to be sent now. It counts as today's try, however it
    // ends.
    bool BeginFacts();

    // Writes the last run's report to reports/ and says where.
    Result SaveReport(std::string& path);
    void CrashSeen();

private:
    // What is known about one game's copy.
    struct Copy {
        CopyState state = CopyState::None;
        std::string source;
        bool withSaves = false;
        bool modded = false;
        std::vector<int> parts; // of IWD2EE
        std::string revision; // of IWD2EE, when the launcher installed it
        int64_t made = 0; // a new number for each copy that is made anew
        // Of a game with mods:
        int64_t from = 0; // the number of the game it was made from
        ModList mods; // what it was made with
        std::map<std::string, std::string> hashes; // of their files, by id
        std::vector<ModResult> results;
        bool damaged = false;
    };
    // How far the folder iwd2ee.new, or the one of a game with mods, is.
    enum class Stage { None,
        Copying, // can go on after an interruption
        Installing, // half changed: of no more use
        Finished }; // only needs its name

    const Copy& Of(Game game) const { return game == Game::Vanilla ? m_vanilla : game == Game::Iwd2ee ? m_iwd2ee
                                                                                                      : m_modded[game == Game::Iwd2eeMods ? 1 : 0]; }
    int64_t NextNumber() const;
    stdfs::path ListFile(Game game) const;
    stdfs::path StagingFolder() const;
    stdfs::path StagingList() const;
    Result TakeGameLocks(GameLocks& locks) const;
    // Writes the settings after parts came or went.
    Result NotePack();
    // The settings from an INI; the launcher's own pack in it isn't taken for
    // a folder of the player's.
    // Once, for copies made while it was off by default. saved: settings.json
    // is there and whole.
    void TurnOnVSync(bool saved);
    void TakeIni(Settings& settings, const IniFile& ini) const;
    // What to write: with the folders of the fetched pack.
    Settings WithPack(Settings settings) const;
    stdfs::path PackFolder(bool creatures) const { return m_pack.Folder() / (creatures ? "creatures" : "hd"); }
    // folder is the game's, or iwd2ee.new; name is what it is called below games/.
    Result WriteIni(const stdfs::path& folder, const std::string& name, const Settings& settings) const;
    Result TakeGameLock(FileLock& lock, Game game) const;
    // What AddProgram does with the program that came with the launcher.
    enum class Bundled { Ignored, // a newer one or a released one is there
        Refreshed, // the same version, perhaps built anew
        Added }; // newer than all others
    Bundled BundledUse() const;
    Result AddProgram();
    // Whether a released version is as it was released. A version that came
    // with the launcher has no list to compare with.
    Result CheckVersion(const InstalledVersion& version, Release& release, Job* job = nullptr) const;
    int SaveFormat(const InstalledVersion& version) const;
    // Only the played version and the one before it stay.
    void DropOldVersions() const;
    Result InstallVanilla(const GameReport& report, const InstallRequest& request, Job& job);
    Result InstallIwd2ee(const GameReport& report, const InstallRequest& request, Job& job);
    Result FillStaging(const GameReport& report, const InstallRequest& request, const FileLock& lock, Job& job);
    Result KeepPlayersFiles();
    Result KeepSaves(Game game, stdfs::path& kept) const;
    // Gives iwd2ee.new its name; also after an interruption in the middle.
    Result PutInPlace();
    Result PutModdedInPlace();
    Result SwapFolders(Game game);
    stdfs::path NewFolder(Game game) const; // where it is made
    Result ClearNew(Game game) const;
    // The mods that are installed: switched on, with something chosen.
    ModList Wanted(Game game) const;
    Result BuildModded(const ApplyRequest& request, bool goOn, const GameLocks& locks, Job& job, ApplyReport& report);
    Result InstallMods(const ApplyRequest& request, size_t from, const FileLock& lock, Job& job, ApplyReport& report);
    Result CopyBase(Game from, Game to, Job& job);
    Result BringSaves(Game from, Game to, bool all) const;
    Result PatchForMods(Game game, const stdfs::path& weidu, const FileLock& lock, Job& job, ApplyReport& report);
    static Json CopyToJson(const Copy& copy);
    static Copy CopyFromJson(const Json& json);
    bool SaveState() const;
    void ReadState();
    void DropOldLogs() const;

    stdfs::path m_root;
    System& m_system;
    FileLock m_lock;
    stdfs::path m_bundled;
    ScreenSize m_desktop;

    Iwd2eeSources m_sources = PinnedSources();
    ReleaseSource m_releases = OurReleases();
    PackSource m_packSource = OurPack();
    std::string m_github = kGitHub;
    std::string m_factsAddress = FactsAddress();
    FactsNote m_facts;
    HdPack m_pack;

    Copy m_vanilla;
    Copy m_iwd2ee;
    Copy m_modded[2]; // the original game, the Enhanced Edition
    ModShelf m_shelf;
    // The game with mods that is being made; one at a time.
    Copy m_next;
    Game m_nextGame = Game::VanillaMods;
    bool m_nextFinished = false; // only needs its name
    Copy m_staging;
    Stage m_stage = Stage::None;
    std::string m_version;
    std::string m_versionBefore;
    LastRun m_last;
    Json m_settings = Json::Object();
};

// The launcher's own version, which is also the bundled program's.
Version OwnVersion();
std::string OwnVersionText(); // "iwd2r 0.1.0 1a2b3c4"

// Where the launcher works: the folder it lies in when its settings are
// there, the folder that was used before, or "iwd2r data" beside it. Where that
// can't be (no right to write, a temporary folder, OneDrive), usual, which is
// DefaultRoot().
stdfs::path ChooseRoot(const stdfs::path& own, const stdfs::path& usual);
stdfs::path ChosenRoot();
Result RememberRoot(const stdfs::path& root);

// The iwd2r program that came with the launcher in this folder: in "program",
// or beside it as in a build. Empty when there is none.
stdfs::path BundledProgram(const stdfs::path& folder);
stdfs::path BundledProgram();

}
