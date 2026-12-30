#define NOMINMAX
#include "platform/bug_report.h"

#include "platform/bug_report_file.h"
#include "platform/bug_report_panel.h"
#include "platform/frame_gate.h"
#include "platform/fs.h"
#include "platform/log_tail.h"
#include "platform/png.h"
#include "platform/present.h"
#include "platform/system_facts.h"
#include "platform/win32_api.h"
#include "platform/window.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <future>
#include <iterator>
#include <mutex>
#include <optional>
#include <thread>

#ifndef IWD2R_VERSION_STRING
#define IWD2R_VERSION_STRING "iwd2r unknown"
#endif

namespace platform::bug_report {

namespace stdfs = std::filesystem;

namespace {

    using Clock = std::chrono::steady_clock;

    const char* const kIssues = "https://github.com/thierbig/iwd2r/issues/new";

    // How long the AI thread may take to come to rest, and to save.
    constexpr auto kRestTime = std::chrono::seconds(3);
    constexpr auto kSaveTime = std::chrono::seconds(60);

    // GitHub takes 25 MB for a file; a larger picture is halved.
    constexpr size_t kPictureMost = 12u << 20;

    struct Key {
        SDL_Keycode code = SDLK_B;
        bool ctrl = true;
        bool shift = true;
        bool alt = false;
        bool on = true;
    };

    enum class Step {
        Closed,
        Asking, // the text field
        Writing, // the first file, with the newest save
        Saving, // the AI thread saves
        Rewriting, // the file again, with the new save
        Done,
        Failed,
        Closing, // the game's own frame is shown again before it goes on
    };

    // A picture as a PNG; half is said in the report.
    struct Png {
        std::vector<unsigned char> bytes;
        bool halved = false;
    };

    // What the main thread and the AI thread tell each other.
    struct Shared {
        std::mutex mutex;
        bool rests = false; // the AI thread has seen the panel
        Game game;
        bool saveAsked = false;
        bool saveDone = false;
        bool saveGood = false;
        std::string saveWhy;
    };

    struct State {
        Key key;
        About about;
        Clock::time_point started = Clock::now();

        Step step = Step::Closed;
        std::shared_ptr<const movie::Picture> still;
        std::unique_ptr<frame_gate::Hold> frames;
        std::shared_future<Png> png;
        std::future<Written> writing;
        Report report;
        std::string name;
        Clock::time_point since; // this step's start
        Written written;
        std::string noSave; // why there is no new save, once that is known
        std::string note; // for the last page
        bool noPicture = false;

        TextBox box;
        Panel panel;
        int focus = -1;
        int hover = Panel::kNothing;
        int pressed = Panel::kNothing;
        bool composed = false; // what is shown is what is so
        bool caret = true;
        Clock::time_point caretAt;
        Clock::time_point heldAt;
        HCURSOR cursor = NULL;
        SDL_Window* typing = nullptr; // the window text input was started on
    };

    State& S()
    {
        static State state;
        return state;
    }

    Shared& Both()
    {
        static Shared shared;
        return shared;
    }

    std::atomic<Engine*> g_engine { nullptr };
    std::atomic<bool> g_saving { false };
    std::atomic<std::thread::id> g_saver {};

    // work on a thread of its own. Unlike std::async's, the future does not
    // wait when it goes: the game never stands still for a slow disk.
    template <typename F>
    auto Later(F work) -> std::future<decltype(work())>
    {
        std::packaged_task<decltype(work())()> task(std::move(work));
        auto result = task.get_future();
        std::thread(std::move(task)).detach();
        return result;
    }

    template <typename T>
    bool Ready(const T& future)
    {
        return future.valid() && future.wait_for(std::chrono::seconds(0)) == std::future_status::ready;
    }

    Png MakePng(const std::shared_ptr<const movie::Picture>& still)
    {
        Png png;
        png.bytes = EncodePng(still->pixels.data(), still->width, still->height, still->width * 4, true);
        if (png.bytes.size() <= kPictureMost || still->width < 2 || still->height < 2)
            return png;
        const int w = still->width / 2;
        const int h = still->height / 2;
        std::vector<uint32_t> half(static_cast<size_t>(w) * static_cast<size_t>(h));
        const size_t pitch = static_cast<size_t>(still->width);
        for (size_t y = 0; y < static_cast<size_t>(h); y++) {
            for (size_t x = 0; x < static_cast<size_t>(w); x++) {
                const uint32_t* const p = still->pixels.data() + 2 * y * pitch + 2 * x;
                uint32_t out = 0;
                for (const int shift : { 0, 8, 16 }) {
                    const uint32_t sum = ((p[0] >> shift) & 255) + ((p[1] >> shift) & 255) + ((p[pitch] >> shift) & 255) + ((p[pitch + 1] >> shift) & 255);
                    out |= ((sum + 2) / 4) << shift;
                }
                half[y * static_cast<size_t>(w) + x] = out;
            }
        }
        png.bytes = EncodePng(half.data(), w, h, w * 4, true);
        png.halved = true;
        return png;
    }

    stdfs::path GameFolder()
    {
        std::error_code ec;
        const std::string root = fs::DataRoot();
        return stdfs::absolute(root.empty() ? stdfs::path(".") : stdfs::path(root), ec);
    }

    std::tm LocalTime()
    {
        const std::time_t now = std::time(nullptr);
        const std::tm* const at = std::localtime(&now);
        return at ? *at : std::tm {};
    }

    std::string Pack(const std::string& folder)
    {
        if (folder.empty())
            return "none";
        const std::string parts = PackVersions(stdfs::path(folder));
        return (parts.empty() ? std::string("version not known") : parts) + ", in " + folder;
    }

    std::string Size(int w, int h) { return std::to_string(w) + "x" + std::to_string(h); }

    // As the last frame had it; a screen without panels has none.
    std::string InterfaceScale()
    {
        for (const compose::Region& region : *present::Regions()) {
            if (region.ui) {
                char text[16];
                std::snprintf(text, sizeof(text), "%g", static_cast<double>(region.scale));
                return text;
            }
        }
        return std::to_string(present::WindowScale());
    }

    // Main thread: everything but what the AI thread and the files tell.
    std::vector<std::vector<std::string>> Facts(const std::optional<Game>& game)
    {
        const State& s = S();
        std::vector<std::vector<std::string>> facts(4);
        facts[0].push_back("Version: " IWD2R_VERSION_STRING);
        facts[0].push_back("Edition: " + s.about.edition);
        facts[0].push_back("HD pack: " + Pack(s.about.hdPack));
        facts[0].push_back("Creature pack: " + Pack(s.about.creaturePack));
        const long long ran = std::chrono::duration_cast<std::chrono::minutes>(Clock::now() - s.started).count();
        facts[0].push_back("Running for: " + std::to_string(ran / 60) + " h " + std::to_string(ran % 60) + " min");

        if (game) {
            facts[1].push_back("Screen: " + game->screen + (game->paused ? ", paused" : ""));
            for (const auto& [name, value] : { std::pair("Area", game->area), std::pair("Game time", game->time), std::pair("Chapter", game->chapter), std::pair("Party", game->party), std::pair("Zoom", game->zoom) }) {
                if (!value.empty())
                    facts[1].push_back(std::string(name) + ": " + value);
            }
        } else {
            facts[1].push_back("Screen: not known, the game was busy (loading, or stuck)");
        }

        const std::string cards = system_facts::GraphicsCards();
        facts[2].push_back("System: " + system_facts::System() + ", " + std::to_string(SDL_GetNumLogicalCPUCores()) + " processors, " + std::to_string(SDL_GetSystemRAM() / 1024) + " GB");
        facts[2].push_back("Graphics card: " + (cards.empty() ? present::Device() : cards));
        facts[2].push_back(std::string("Presenter: ") + present::BackendKindName(present::ActiveBackend()) + ", " + present::Device());
        const char* const driver = SDL_GetCurrentVideoDriver();
        const SIZE desktop = present::DesktopSize();
        const SIZE screen = present::ScreenSize();
        facts[2].push_back("Display: " + Size(desktop.cx, desktop.cy) + (driver ? std::string(", ") + driver : std::string()));
        facts[2].push_back("Window: " + (s.still ? Size(s.still->width, s.still->height) : std::string("not known")));
        facts[2].push_back("Game screen: " + Size(screen.cx, screen.cy) + ", world scale " + std::to_string(present::WindowScale()) + ", interface scale " + InterfaceScale());
        char when[64] = "";
        const std::tm now = LocalTime();
        std::strftime(when, sizeof(when), "%Y-%m-%d %H:%M:%S", &now);
        facts[3].push_back(std::string("Reported: ") + when);
        return facts;
    }

    std::string IniText()
    {
        std::string text;
        if (std::FILE* const file = std::fopen(fs::Resolve(".\\Icewind2.ini").c_str(), "rb")) {
            char part[4096];
            for (size_t n = 0; (n = std::fread(part, 1, sizeof(part), file)) > 0;)
                text.append(part, n);
            std::fclose(file);
        }
        return text;
    }

    // On the writer's thread.
    Written WriteReport(Report report, const std::shared_future<Png>& png, const stdfs::path& folder, const std::string& name, const stdfs::path& replace)
    {
        try {
            if (png.valid()) {
                try {
                    report.picture = png.get().bytes;
                    if (png.get().halved)
                        report.facts.back().push_back("Picture: half its size");
                } catch (...) {
                }
            }
            if (report.picture.empty())
                report.facts.back().push_back("Picture: none, it could not be taken");
            const Private names = system_facts::Names();
            return Write(folder, name, Zip(report, names), replace);
        } catch (const std::bad_alloc&) {
            return { {}, "There isn't enough memory for it." };
        } catch (const std::exception& error) {
            return { {}, std::string("Something went wrong: ") + ToUtf8(error.what()) };
        }
    }

    void Go(Step step)
    {
        State& s = S();
        s.step = step;
        s.since = Clock::now();
        s.composed = false;
        s.hover = Panel::kNothing;
        s.pressed = Panel::kNothing;
        s.focus = step == Step::Asking ? Panel::kField : 0;
    }

    void Type(SDL_Window* window)
    {
        State& s = S();
        if (s.typing == window)
            return;
        s.typing = window;
        if (window)
            SDL_StartTextInput(window);
    }

    void Open(SDL_Window* window)
    {
        State& s = S();
        auto still = std::make_shared<movie::Picture>();
        s.noPicture = false;
        if (!present::ReadbackPresented(&still->pixels, &still->width, &still->height) || still->pixels.empty()) {
            // The presenter can't say what it shows: the engine's own frame.
            const uint32_t* pixels = nullptr;
            int pitch = 0;
            if (!present::PrimaryFrame(&pixels, &still->width, &still->height, &pitch))
                return; // nothing was ever shown
            still->pixels.assign(pixels, pixels + static_cast<size_t>(still->width) * static_cast<size_t>(still->height));
            for (uint32_t& p : still->pixels)
                p &= 0xFFFFFFu;
        }
        s.still = still;
        s.png = Later([still] { return MakePng(still); }).share();
        {
            Shared& both = Both();
            const std::lock_guard<std::mutex> lock(both.mutex);
            both.rests = false;
            both.game = Game();
            both.saveAsked = false;
            both.saveDone = false;
        }
        s.frames = std::make_unique<frame_gate::Hold>();
        g_open = true;
        movie::Hold();
        s.written = {};
        s.note.clear();
        s.caret = true;
        s.caretAt = Clock::now();
        Type(window);
        s.cursor = SetCursor(LoadCursorA(NULL, IDC_ARROW));
        SDL_ShowCursor();
        Go(Step::Asking);
        std::fprintf(stderr, "bug report: open\n");
    }

    // The game is let go at once, when its own frame is on the screen again.
    void Close()
    {
        State& s = S();
        s.still.reset();
        s.png = {};
        s.writing = {};
        s.report = {};
        if (s.typing)
            SDL_StopTextInput(s.typing);
        s.typing = nullptr;
        SetCursor(s.cursor);
        if (s.cursor != NULL) {
            // Shown or not, as the count says.
            ShowCursor(FALSE);
            ShowCursor(TRUE);
        }
        s.step = Step::Closed;
        s.frames.reset();
        g_open = false;
        movie::GoOn();
        std::fprintf(stderr, "bug report: closed\n");
    }

    // For a call that makes threads and large buffers: a failure is a page of
    // the panel, not the end of the game.
    template <typename F>
    void Try(F work)
    {
        State& s = S();
        try {
            work();
        } catch (const std::exception& error) {
            s.written = {};
            s.written.error = std::string("Something went wrong: ") + ToUtf8(error.what());
            Go(Step::Failed);
        }
    }

    std::optional<Game> KnownGame()
    {
        Shared& both = Both();
        const std::lock_guard<std::mutex> lock(both.mutex);
        return both.rests ? std::optional<Game>(both.game) : std::nullopt;
    }

    std::string SaveNote(const std::string& whyNoNew)
    {
        const std::optional<Save>& save = S().report.save;
        return (save ? "the newest there was, \"" + save->name + "\" from " + save->when : std::string("none")) + "; no new one: " + whyNoNew;
    }

    void StartWriting()
    {
        State& s = S();
        const std::optional<Game> game = KnownGame();
        s.report = Report();
        s.report.text = s.box.Text();
        s.report.facts = Facts(game);
        s.report.settings = Settings(IniText());
        std::string why;
        // The start names the graphics card and the settings, the end the bug.
        s.report.printed = log_tail::Read(20000, 60000, &why);
        if (s.report.printed.empty())
            s.report.printed = "(" + why + ")";
        s.report.save = NewestSave(stdfs::path(fs::Resolve(".\\mpsave")));
        s.noSave.clear();
        s.report.saveNote = SaveNote(!game ? "the game was busy" : game->canSave ? "the game stopped while it was made"
                                                                                 : game->whyNot);
        s.name = FileName(LocalTime());
        s.writing = Later([report = s.report, png = s.png, folder = GameFolder() / kFolder, name = s.name] {
            return WriteReport(report, png, folder, name, {});
        });
    }

    void Finish()
    {
        State& s = S();
        std::fprintf(stderr, "bug report: written\n");
        s.box.Clear();
        Go(Step::Done);
    }

    // The file as it is stays, without a new save.
    void KeepFirst(const std::string& why)
    {
        State& s = S();
        std::fprintf(stderr, "bug report: no new save: %s\n", why.c_str());
        s.note = s.report.save ? "The save in it is your newest one, from " + s.report.save->when + ". A new one could not be made: " + ToUtf8(why) + "."
                               : "There is no save in it: " + ToUtf8(why) + ".";
        Finish();
    }

    // The new save's folder and what is in it; nothing else is ever in there.
    void RemoveNewSave()
    {
        const stdfs::path folder = GameFolder() / kFolder / kNewSave;
        std::error_code ec;
        std::vector<stdfs::path> files;
        for (stdfs::directory_iterator at(folder, ec), end; !ec && at != end; at.increment(ec))
            files.push_back(at->path());
        for (const stdfs::path& file : files)
            stdfs::remove(file, ec);
        stdfs::remove(folder, ec);
        fs::InvalidateCache();
    }

    void AskForSave()
    {
        const std::optional<Game> game = KnownGame();
        std::error_code ec;
        const stdfs::space_info disk = stdfs::space(GameFolder(), ec);
        if (!game) {
            KeepFirst("the game was too busy");
        } else if (!game->canSave) {
            KeepFirst(game->whyNot);
        } else if (!ec && disk.available < (50u << 20)) {
            // The engine wants to close the game when a save fills the disk.
            KeepFirst("the disk is nearly full");
        } else {
            // What a crash left there is not this one's.
            RemoveNewSave();
            Shared& both = Both();
            const std::lock_guard<std::mutex> lock(both.mutex);
            both.saveAsked = true;
            both.saveDone = false;
            Go(Step::Saving);
        }
    }

    void TakeSave()
    {
        State& s = S();
        bool good = false;
        std::string why;
        {
            Shared& both = Both();
            const std::lock_guard<std::mutex> lock(both.mutex);
            if (!both.saveDone) {
                if (Clock::now() - s.since < kSaveTime)
                    return;
                both.saveAsked = false;
                why = "it took too long";
            } else {
                good = both.saveGood;
                why = both.saveWhy;
            }
        }
        s.noSave = why;
        if (good) {
            s.report.save = Save { GameFolder() / kFolder / kNewSave, "000000099-Bug-Report", "" };
            s.report.saveNote = "a new one of this moment (mpsave/000000099-Bug-Report)";
        } else {
            s.report.saveNote = SaveNote(why);
        }
        s.writing = Later([report = s.report, png = s.png, folder = GameFolder() / kFolder, name = s.name, file = s.written.file] {
            return WriteReport(report, png, folder, name, file);
        });
        Go(Step::Rewriting);
    }

    std::string Percent(const std::string& path)
    {
        std::string out;
        for (const char c : path) {
            const bool plain = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || (c != '\0' && std::string("/-_.:").find(c) != std::string::npos);
            if (plain) {
                out += c;
            } else {
                char code[4];
                std::snprintf(code, sizeof(code), "%%%02X", static_cast<unsigned>(static_cast<unsigned char>(c)));
                out += code;
            }
        }
        return out;
    }

    void OpenAddress(const std::string& address, const char* failed)
    {
        State& s = S();
        if (!SDL_OpenURL(address.c_str())) {
            s.note = failed;
            s.composed = false;
        }
    }

    void Press(int button)
    {
        State& s = S();
        switch (s.step) {
        case Step::Asking:
            Go(button == 0 ? Step::Writing : Step::Closing);
            break;
        case Step::Done:
            if (button == 0) {
                std::string folder = Shown(s.written.file.parent_path());
                std::replace(folder.begin(), folder.end(), '\\', '/');
                OpenAddress((folder.compare(0, 1, "/") == 0 ? "file://" : "file:///") + Percent(folder), "The folder can't be opened from here.");
            } else if (button == 1) {
                OpenAddress(kIssues, "The browser can't be opened from here: github.com/thierbig/iwd2r/issues/new");
            } else {
                Go(Step::Closing);
            }
            break;
        case Step::Failed:
            if (button == 0)
                Go(Step::Asking);
            else
                Go(Step::Closing);
            break;
        default:
            break;
        }
    }

    View MakeView()
    {
        const State& s = S();
        View view;
        view.focus = s.focus;
        view.hover = s.hover;
        view.caret = s.caret;
        switch (s.step) {
        case Step::Asking: {
            const std::optional<Game> game = KnownGame();
            view.title = "Report a bug";
            view.field = true;
            view.question = "What happened?";
            view.hint = "Shift+Enter starts a new line";
            view.lines = {
                std::string("Your report is one file. In it: these words, a picture of the game from just now, ")
                    + (game && game->canSave ? "a new save of this moment" : "your newest save") + ", your settings and what the game printed. The save and the names of your characters are part of it.",
                "Nothing is sent. You decide who gets the file.",
            };
            view.buttons = { "Save report", "Cancel" };
            break;
        }
        case Step::Writing:
        case Step::Saving:
        case Step::Rewriting:
            view.title = "Report a bug";
            view.lines = { "Writing the report..." };
            break;
        case Step::Done:
            view.title = "Your report is ready";
            view.lines = { Shown(s.written.file), "To send it, open a new issue on GitHub and drop the file into it." };
            if (!s.note.empty())
                view.lines.push_back(s.note);
            view.buttons = { "Open the folder", "Open GitHub", "Back to the game" };
            break;
        case Step::Failed:
            view.title = "The report could not be saved";
            view.lines = { s.written.error, "Your text is still here if you try again." };
            view.buttons = { "Try again", "Back to the game" };
            break;
        default:
            break;
        }
        return view;
    }

    void KeyDown(const SDL_KeyboardEvent& key)
    {
        State& s = S();
        const int buttons = static_cast<int>(MakeView().buttons.size());
        const bool asking = s.step == Step::Asking;
        const bool typing = asking && s.focus == Panel::kField;
        const int first = asking ? Panel::kField : 0;
        const bool shift = (key.mod & SDL_KMOD_SHIFT) != 0;
        if (buttons == 0)
            return; // it is writing
        s.composed = false;
        s.caret = true;
        s.caretAt = Clock::now();
        switch (key.key) {
        case SDLK_ESCAPE:
            if (!key.repeat)
                Go(Step::Closing);
            return;
        case SDLK_RETURN:
        case SDLK_KP_ENTER:
            if (typing && shift)
                s.box.Insert("\n");
            else if (!key.repeat)
                Press(typing ? 0 : s.focus);
            return;
        case SDLK_TAB:
            s.focus += shift ? -1 : 1;
            if (s.focus >= buttons)
                s.focus = first;
            else if (s.focus < first)
                s.focus = buttons - 1;
            return;
        default:
            break;
        }
        if (!typing) {
            if (key.key == SDLK_SPACE && !key.repeat)
                Press(s.focus);
            else if (key.key == SDLK_LEFT || key.key == SDLK_UP)
                s.focus = std::max(first, s.focus - 1);
            else if (key.key == SDLK_RIGHT || key.key == SDLK_DOWN)
                s.focus = std::min(buttons - 1, s.focus + 1);
            return;
        }
        switch (key.key) {
        case SDLK_BACKSPACE:
            s.box.Backspace();
            break;
        case SDLK_DELETE:
            s.box.Delete();
            break;
        case SDLK_LEFT:
            s.box.Left();
            break;
        case SDLK_RIGHT:
            s.box.Right();
            break;
        case SDLK_UP:
            s.box.MoveTo(s.panel.CaretByLines(-1, s.box));
            break;
        case SDLK_DOWN:
            s.box.MoveTo(s.panel.CaretByLines(1, s.box));
            break;
        case SDLK_HOME:
            s.box.MoveTo(s.panel.LineStart(s.box));
            break;
        case SDLK_END:
            s.box.MoveTo(s.panel.LineEnd(s.box));
            break;
        case SDLK_V:
            if ((key.mod & (SDL_KMOD_CTRL | SDL_KMOD_GUI)) != 0) {
                if (char* const text = SDL_GetClipboardText()) {
                    std::string pasted = ToUtf8(text);
                    pasted.erase(std::remove(pasted.begin(), pasted.end(), '\r'), pasted.end());
                    s.box.Insert(pasted);
                    SDL_free(text);
                }
            }
            break;
        default:
            break;
        }
    }

    bool IsKey(const SDL_KeyboardEvent& event)
    {
        const Key& key = S().key;
        if (!key.on)
            return false;
        const auto held = [&](SDL_Keymod mod) { return (event.mod & mod) != 0; };
        // AltGr types: on Windows it is Ctrl and the right Alt.
        return held(SDL_KMOD_CTRL) == key.ctrl && held(SDL_KMOD_SHIFT) == key.shift && held(SDL_KMOD_ALT) == key.alt && !held(SDL_KMOD_GUI)
            && (event.key == key.code || SDL_GetKeyFromScancode(event.scancode, SDL_KMOD_NONE, false) == key.code);
    }

}

std::atomic<bool> g_open { false };

Engine::~Engine() = default;

void SetEngine(Engine* engine) { g_engine = engine; }

void SetAbout(const About& about) { S().about = about; }

bool SetKey(const char* text)
{
    std::string rest = text ? text : "";
    const auto trim = [](std::string part) {
        const size_t first = part.find_first_not_of(" \t");
        return first == std::string::npos ? std::string() : part.substr(first, part.find_last_not_of(" \t") - first + 1);
    };
    const auto same = [](const std::string& a, const char* b) { return SDL_strcasecmp(a.c_str(), b) == 0; };
    rest = trim(rest);
    Key key;
    key.ctrl = false;
    key.shift = false;
    if (rest.empty() || same(rest, "off") || same(rest, "none")) {
        S().key.on = false;
        return true;
    }
    for (size_t plus = rest.find('+'); plus != std::string::npos && plus + 1 < rest.size(); plus = rest.find('+')) {
        const std::string part = trim(rest.substr(0, plus));
        if (same(part, "ctrl") || same(part, "control"))
            key.ctrl = true;
        else if (same(part, "shift"))
            key.shift = true;
        else if (same(part, "alt"))
            key.alt = true;
        else
            return false;
        rest = trim(rest.substr(plus + 1));
    }
    key.code = SDL_GetKeyFromName(rest.c_str());
    // Letters, digits and the like are typed; the others have no character.
    const bool types = (key.code & SDLK_SCANCODE_MASK) == 0;
    if (key.code == SDLK_UNKNOWN || (types && !key.ctrl && !key.alt))
        return false;
    S().key = key;
    return true;
}

bool HandleEvent(const SDL_Event& event, SDL_Window* window)
{
    State& s = S();
    if (s.step == Step::Closed) {
        if (event.type != SDL_EVENT_KEY_DOWN || !window || !IsKey(event.key))
            return false;
        if (!event.key.repeat) {
            try {
                Open(window);
            } catch (const std::exception& error) {
                std::fprintf(stderr, "bug report: cannot open (%s)\n", error.what());
                Close();
            }
        }
        return true;
    }
    const float density = window ? SDL_GetWindowPixelDensity(window) : 1.0f;
    switch (event.type) {
    case SDL_EVENT_QUIT:
    case SDL_EVENT_WINDOW_CLOSE_REQUESTED:
        // The game asks about that itself, but not in the middle of a save.
        if (s.step == Step::Writing || s.step == Step::Saving || s.step == Step::Rewriting)
            return true;
        Close();
        present::MarkPrimaryDirty();
        return false;
    case SDL_EVENT_KEY_DOWN:
        if (!IsKey(event.key))
            KeyDown(event.key);
        return true;
    case SDL_EVENT_TEXT_INPUT:
        if (s.step == Step::Asking && s.focus == Panel::kField) {
            s.box.Insert(event.text.text);
            s.composed = false;
            s.caret = true;
            s.caretAt = Clock::now();
        }
        return true;
    case SDL_EVENT_MOUSE_MOTION: {
        const int hover = s.panel.At(event.motion.x * density, event.motion.y * density);
        if (hover != s.hover) {
            s.hover = hover;
            s.composed = false;
        }
        return true;
    }
    case SDL_EVENT_MOUSE_BUTTON_DOWN:
        if (event.button.button == SDL_BUTTON_LEFT) {
            const float x = event.button.x * density;
            const float y = event.button.y * density;
            s.pressed = s.panel.At(x, y);
            if (s.pressed == Panel::kField) {
                s.focus = Panel::kField;
                s.box.MoveTo(s.panel.CaretAt(x, y, s.box));
                s.composed = false;
            }
        }
        return true;
    case SDL_EVENT_MOUSE_BUTTON_UP:
        // The button acts when it is let go: the game must not see it held.
        if (event.button.button == SDL_BUTTON_LEFT) {
            const int at = s.panel.At(event.button.x * density, event.button.y * density);
            if (at >= 0 && at == s.pressed)
                Press(at);
            s.pressed = Panel::kNothing;
        }
        return true;
    case SDL_EVENT_KEY_UP:
    case SDL_EVENT_TEXT_EDITING:
    case SDL_EVENT_MOUSE_WHEEL:
        return true;
    default:
        return false; // the window's own
    }
}

void Pump(SDL_Window* window)
{
    State& s = S();
    if (s.step == Step::Closed)
        return;
    const Clock::time_point now = Clock::now();
    // A new window (Alt+Enter from the game's own menu) starts without it.
    if (s.typing != window)
        Type(window);
    // The engine opens a movie again when the window is back.
    if (now - s.heldAt > std::chrono::milliseconds(50)) {
        s.heldAt = now;
        movie::Hold();
    }
    switch (s.step) {
    case Step::Asking:
        if (now - s.caretAt > std::chrono::milliseconds(530)) {
            s.caretAt = now;
            s.caret = !s.caret;
            s.composed = false;
        }
        break;
    case Step::Writing:
        if (!s.writing.valid()) {
            // A moment for the AI thread, which may be in the middle of
            // something; one that is stuck is not waited for.
            if (KnownGame() || now - s.since > kRestTime)
                Try(StartWriting);
            break;
        }
        if (!Ready(s.writing))
            break;
        s.written = s.writing.get();
        if (s.written.file.empty()) {
            std::fprintf(stderr, "bug report: not written: %s\n", s.written.error.c_str());
            Go(Step::Failed);
        } else {
            AskForSave();
        }
        break;
    case Step::Saving:
        Try(TakeSave);
        break;
    case Step::Rewriting:
        if (Ready(s.writing)) {
            const Written again = s.writing.get();
            RemoveNewSave();
            if (!s.noSave.empty())
                KeepFirst(s.noSave);
            else if (again.file.empty())
                KeepFirst(again.error);
            else
                Finish();
        }
        break;
    case Step::Closing:
        // First the game's own frame, which the pointer is mapped through,
        // then the game; and not with a button down, which it would take.
        if (s.still) {
            s.still.reset();
            present::MarkPrimaryDirty();
        } else if (SDL_GetMouseState(nullptr, nullptr) == 0) {
            Close();
        }
        return;
    default:
        break;
    }
    if (!s.composed)
        present::MarkPrimaryDirty();
}

bool IsOpen() { return S().step != Step::Closed; }

std::shared_ptr<const movie::Picture> Still() { return S().still; }

const text::Overlay* Compose(int width, int height)
{
    State& s = S();
    if (!s.still || width <= 0 || height <= 0)
        return nullptr;
    static const text::Overlay* last = nullptr;
    if (!s.composed || !last || last->width != width || last->height != height)
        last = &s.panel.Compose(MakeView(), s.box, width, height);
    s.composed = true;
    return last;
}

bool HoldGame()
{
    Shared& both = Both();
    Engine* const engine = g_engine;
    bool save = false;
    bool read = false;
    {
        const std::lock_guard<std::mutex> lock(both.mutex);
        read = !both.rests;
        save = both.saveAsked;
        both.saveAsked = false;
    }
    if (read) {
        Game game;
        if (engine)
            game = engine->Read();
        else
            game.whyNot = "there is no game";
        const std::lock_guard<std::mutex> lock(both.mutex);
        both.game = std::move(game);
        both.rests = true;
    }
    if (save) {
        std::string why;
        g_saver = std::this_thread::get_id();
        g_saving = true;
        const bool good = engine && engine->Save(std::string(kFolder) + "\\" + kNewSave, &why);
        g_saving = false;
        const std::lock_guard<std::mutex> lock(both.mutex);
        both.saveGood = good;
        both.saveWhy = std::move(why);
        both.saveDone = true;
    }
    // During a film the engine calls again at once.
    std::this_thread::sleep_for(std::chrono::milliseconds(5));
    return true;
}

bool Saving() { return g_saving && g_saver.load() == std::this_thread::get_id(); }

}
