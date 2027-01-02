// The launcher's pages. Everything the pages show is in this class's plain
// members, so that --pictures can fill them in without a game.
#pragma once

#include "launcher/app/theme.h"
#include "launcher/app/worker.h"
#include "launcher/core/launcher.h"

#include <array>
#include <cstdint>
#include <functional>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

struct SDL_Window;

namespace launcher {

class App {
public:
    explicit App(System& system)
        : m_system(system)
    {
    }

    enum class Page { Welcome, // the very first page
        Looking, // for the player's game
        Game, // question 1
        Play, // question 2
        Parts, // of IWD2EE, from question 2
        Pack, // question 3
        Copying,
        Paused, // the copy was stopped or failed
        Home,
        Hd, // the HD pack's parts
        Changing, // parts go in or out
        Settings,
        Changes, // what is different from the original
        Facts, // what is sent to us, when the player agrees
        Achievements, // earned and open ones, while they are switched on
        Repairing,
        Repaired,
        Updating,
        Switching, // to the other version: asks first
        Care, // repair or uninstall
        Uninstall, // asks first
        Uninstalled,
        Mods, // the list of a game's mods
        ModConfig, // one mod's choices
        ModApply, // says what it will do
        ModBuild,
        ModResults,
        Running, // the game
        Closed }; // nothing works, only Quit

    // Opens the launcher's folder and picks the first page.
    void Start(const stdfs::path& root, const ScreenSize& desktop, SDL_Window* window);
    // The whole window. size is in ImGui's units.
    void Draw(float width, float height);
    void Poll();

    // The player closed the window; true when the program can end now.
    bool Close();
    bool WantsToQuit() const { return m_quit; }
    // After an update: the folder to start again with, empty for no such thing,
    // and the version that came.
    std::string StartsAgain() const { return m_restart && m_quit ? m_root : std::string(); }
    std::string Came() const { return m_release.version.Text(); }
    void Greet(const std::string& words) { m_greeting = words; }
    // The window should be out of the way.
    bool Hidden() const { return m_page == Page::Running; }
    // Something moves on the page, so it needs new frames without input.
    bool Moving() const { return m_worker.Running() || m_packer.Running() || m_factsReader.Running(); }
    // Something moves on the page itself.
    bool Showing() const { return m_page == Page::Copying || m_page == Page::ModBuild || (m_page == Page::Home && m_lively); }

    // Files or folders were dropped on the window.
    void Drop(const std::string& path) { m_dropped.push_back(path); }

    // What is known about newer versions.
    enum class Updates { None, // there is no release yet
        Off, // the player doesn't want the look
        Looking,
        Current,
        Ready,
        Trouble };

    // What is known about the HD pack on its page.
    enum class Packs { None, // it can't be had yet
        Off, // the player doesn't want the look
        Looking,
        Known,
        Trouble };

    struct PackRow {
        PackPart part;
        bool here = false;
        bool want = false;
        uint64_t bytes = 0; // to download, for it to be complete and new
    };

    // A mod in the list that is shown.
    struct ModRow {
        ListedMod listed;
        Mod mod;
        std::vector<Fit> fits; // of each of its choices, in this place of the list
        size_t offered = 0; // choices that aren't for other games
        std::string word; // "New"
    };

    struct Found {
        std::string folder;
        GameReport report;
    };

    // What the pages show.
    Page m_page = Page::Looking;
    bool m_ready[4] = { false, false, false, false }; // by Game: installed
    bool m_unfinished = false; // IWD2EE's copy
    bool m_canIwd2ee = false; // this iwd2r plays IWD2EE
    bool m_canUnpack = false; // GOG's installer for Windows
    bool m_keepSaves = true;
    UninstallReport m_uninstalled;
    std::optional<Game> m_playing; // the game without its mods that Home shows, when the player switched
    bool m_want[2] = { true, true }; // by Game: to install; the original always, unless the install has IWD2EE
    bool m_adding = false; // from Home: only what is wanted, no other question
    bool m_again = false; // IWD2EE anew, over a finished one
    std::vector<int> m_parts = RecommendedParts();
    std::vector<Found> m_games;
    int m_chosen = -1;
    bool m_withSaves = false;
    bool m_allowMods = false;
    Settings m_settings;
    bool m_getPack = false; // question 3: download it
    bool m_packAnswered = false; // the usual answer is given, or the player's
    Packs m_packs = Packs::None;
    std::string m_packWords; // the trouble with it
    bool m_classic = false; // the game's Insert, tried on the pages with pictures
    std::string m_modRelease; // of the Enhanced Edition that comes now; empty: no copy of ours
    bool m_modOld = false; // the copy is of an older one
    std::vector<std::string> m_packNotes; // what changed
    std::vector<PackRow> m_packRows;
    uint64_t m_packLeft = 0; // bytes of a download that isn't finished
    uint64_t m_packFree = 0; // room on the disk
    bool m_packBusy = false; // it is being fetched
    Progress m_packProgress; // of that
    double m_packSpeed = 0;
    bool m_packOn = true; // in Settings
    Progress m_progress; // of the pictures; the worker's otherwise
    bool m_pictures = false;
    std::string m_root;
    std::string m_message; // trouble, shown on Home, Paused and Closed
    std::string m_notice; // good news on Home
    std::string m_report; // the saved crash report
    bool m_crashed = false;
    std::string m_version;
    Updates m_updates = Updates::None;
    std::string m_updateWords; // the trouble with it, small print
    Release m_release; // the one that is ready
    PackOffer m_offer; // of the HD pack
    std::string m_otherVersion; // the one to go back or forward to; empty for none
    bool m_otherOlder = false;
    bool m_savesMayNotLoad = false; // in that one
    bool m_factsCan = false; // this build has an address for them
    FactsAnswer m_factsAnswer = FactsAnswer::Open;
    bool m_factsOn = false; // in Settings
    std::string m_factsNumber;
    platform::achievements::Record m_achievements;
    std::string m_factsText; // the page about them; empty while it is read
    RepairReport m_repair;
    Result m_repairResult;
    bool m_brokenIwd2ee = false; // only its installer can mend it
    bool m_brokenProgram = false; // an update can
    bool m_brokenPack = false; // a download can
    std::optional<Game> m_brokenMods; // the mods applied again can

    // The mods' pages (mods_page.cpp), for one of the two games at a time.
    bool m_modsEnhanced = false;
    std::vector<ModRow> m_modRows;
    std::vector<std::pair<std::string, std::string>> m_modOthers; // ids and names of mods that only the other game has
    std::vector<std::pair<std::string, std::string>> m_modTroubles; // names: the first should come before the second
    GameFacts m_modFacts; // of the game without mods
    ModPlan m_modPlan;
    size_t m_modCount[2] = { 0, 0 }; // in the games with mods that are there
    bool m_modsOld[2] = { false, false }; // they have to be applied again
    std::vector<std::string> m_modWaiting; // paths to add, once the player has read the warning
    bool m_modAsking = false; // for the address of a page
    std::string m_modAddress;
    std::optional<SharedList> m_modShared; // a loaded list, before the player says yes
    SharedReport m_modSharedReport;
    std::optional<NewerReport> m_modNewer;
    std::string m_modNews; // what stood at the top of the page last
    std::string m_modShown; // the id of the one that is configured
    std::string m_modFilter;
    int m_modLeaving = -1; // the row that asks whether to remove it
    bool m_bringSaves = true;
    ApplyReport m_modReport;
    Result m_modResult;
    std::optional<ModQuestion> m_modQuestion; // an installer waits for the player
    std::string m_modAnswer;
    bool m_modPast = false; // the results are of an earlier time
    bool m_modReading = false; // one is being added

    // Works out the rows of a list; for the pictures too.
    void SetModRows(const std::vector<Mod>& mods, const ModList& list);

private:
    void DrawWelcome();
    void DrawLooking();
    void DrawGame();
    void DrawPlay();
    void DrawParts();
    void DrawPack();
    void DrawHd();
    void DrawHdState();
    // What the pack's tile offers.
    enum class HdOffer { Show,
        GoOn,
        Fetch };
    theme::Tile HdTile(HdOffer& offer) const;
    theme::Tile Hd3dTile() const;
    using Tiles = std::array<theme::Tile, 4>;
    void DrawTiles(const Tiles& tiles, HdOffer offer, const ImVec2& size, float gap);
    void DrawChanging();
    void DrawCredit(bool sizes);
    void DrawShow();
    void DrawCopying();
    void CallPlayer();
    void ShowInTaskbar();
    void DrawPaused();
    void DrawHome();
    bool WaitsForPack() const;
    void DrawSettings();
    void DrawChanges();
    void DrawAchievements();
    std::string EarnedOfAll() const; // "7 of 24"
    void DrawFacts();
    void DrawFactsQuestion();
    // A panel with a question: words at the left, two buttons and a link at the
    // right. Which was pressed, from 1; 0 for none.
    int DrawQuestion(const char* id, const std::string& title, const ImVec4& color, const std::string& text, const char* first, const char* second, const char* link);
    void DrawRepairing();
    void DrawRepaired();
    theme::Tile GameTile() const;
    theme::Tile Iwd2eeTile() const;
    void DrawUpdating();
    void DrawSwitching();
    void DrawCare();
    void DrawUninstall();
    void DrawUninstalled();
    void DrawMods();
    void DrawModRow(size_t index);
    void DrawModAdd();
    void DrawModOthers();
    void DrawModShared();
    void DrawModNewer();
    void SaveModList();
    void UseModList();
    void LookForNewerMods();
    void DrawModConfig();
    void DrawModChoices(ModRow& row);
    void DrawModApply();
    void DrawModBuild();
    void DrawModQuestion();
    void NoteQuestion();
    void DrawModResults();
    void DrawRunning();
    void DrawClosed();

    void OpenMods(bool enhanced);
    void NoteMods();
    void AddMods(const std::vector<std::string>& paths);
    void ReadMods();
    void ChangeMods(const ModList& list);
    void ApplyMods();
    void Look();
    void AddGame(const std::string& folder);
    void Install();
    void PlayGame(Game game);
    void AddGameCopy(Game game, bool again);
    void NoteState();
    void Repair();
    void LookForUpdate();
    void LookAgain(); // once an hour, while nothing else goes on
    void Update();
    void SwitchVersion();
    void LookForPack();
    void NotePack();
    void OpenHd(bool choosing);
    void ApplyPack();
    void FetchPack(const std::vector<std::string>& parts);
    void ChangePack(const std::vector<std::string>& remove);
    void KeepPackCurrent();
    bool PackWanted() const;
    std::string PackPace() const;
    void ChangeRoot(const std::string& folder);
    void OpenRoot(const stdfs::path& root);
    void AfterOpen();
    void GoHome();
    void NoteFacts();
    void OpenFacts();
    void AnswerFacts(bool yes);
    void ShareFacts(); // once a day at most, and only after a yes

    // A folder in a text field with a Browse button; true when it changed.
    bool FolderField(const char* id, std::string& folder);
    void Browse(std::function<void(const std::string&)> then);
    void BrowseMods(bool folder);
    void BrowseInstaller();
    void UnpackInstaller(const std::string& installer);
    void FocusIfNew() const;
    Progress NowDoing() const { return m_pictures ? m_progress : m_worker.Now(); }

    System& m_system;
    std::unique_ptr<Launcher> m_launcher;
    // Looks for a newer version while everything else goes on. After the
    // launcher, which it uses.
    Worker m_looker;
    Worker m_packLooker;
    // Fetches the HD pack, also while the game runs.
    Worker m_packer;
    // Sends the facts, and reads them for their page. Both only use what they
    // were given.
    Worker m_factsSender;
    Worker m_factsReader;
    Page m_afterFacts = Page::Home;
    Pace m_pace;
    bool m_placeWanted = false; // something came that has to be put in place
    bool m_choosingPack = false; // the HD page belongs to question 3
    Page m_afterChange = Page::Home;
    ScreenSize m_desktop;
    SDL_Window* m_window = nullptr;
    Worker m_worker;
    bool m_quit = false;
    std::string m_greeting; // once, when the start page opens
    bool m_restart = false; // the new version's launcher is there
    uint64_t m_lookedAt = 0; // when the last look for updates began
    int m_taskbar = -1; // percent shown there, or -1
    double m_homeSince = -1; // when the start page opened
    bool m_lively = false; // something moves on it
    double m_showSince = -1; // when the pictures of the installation began
    bool m_quitAfter = false; // when the game or the copy has ended
    Page m_shown = Page::Closed; // in the last frame
    bool m_newPage = false;
    // Between the page and the thread that installs.
    struct Asking {
        std::mutex mutex;
        std::optional<ModQuestion> question;
        std::optional<std::string> answer;
    };
    std::shared_ptr<Asking> m_asking;
    // Frames that still give the answer's field the keyboard: a panel that has
    // just come doesn't take it in its first one.
    int m_modQuestionNew = 0;
    bool m_modAskNew = false; // the field for the address has just come
    bool m_modHeld = false; // a row of the mods' list is pulled
    std::string m_other; // the folder typed on the game page
    std::string m_newRoot;
    bool m_changingRoot = false;
    Game m_running = Game::Vanilla;

    // Folders picked in the system's dialog, which may answer from another
    // thread, and after this object is gone.
    struct Inbox {
        std::mutex mutex;
        std::vector<std::pair<std::string, bool>> answers; // text, and whether it is a folder (or an error)
    };
    std::shared_ptr<Inbox> m_inbox = std::make_shared<Inbox>();
    std::function<void(const std::string&)> m_picked;
    std::vector<std::string> m_dropped;
};

}
