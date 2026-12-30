// The bug report from its key to the zip and back to the game
// (platform/bug_report.h), with SDL events for the player and a small stand-in
// for the engine on a thread of its own.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/bug_report.h"
#include "platform/frame_gate.h"
#include "platform/fs.h"
#include "platform/present.h"
#include "platform/win32_api.h"
#include "platform/window.h"

#include <SDL3/SDL.h>

#include <atomic>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <thread>
#include <vector>

namespace stdfs = std::filesystem;
namespace bug_report = platform::bug_report;

namespace {

LRESULT CALLBACK QuietProc(HWND, UINT, WPARAM, LPARAM) { return 0; }

std::string Read(const stdfs::path& path)
{
    std::ifstream file(path, std::ios::binary);
    return { std::istreambuf_iterator<char>(file), std::istreambuf_iterator<char>() };
}

class FakeEngine : public bug_report::Engine {
public:
    bool canSave = true;
    bool saves = true;
    stdfs::path root;

    bug_report::Game Read() const override
    {
        bug_report::Game game;
        game.screen = "world";
        game.canSave = canSave;
        game.whyNot = canSave ? "" : "Cannot save game while in dialog mode";
        return game;
    }

    bool Save(const std::string& folder, std::string* why) override
    {
        CHECK(bug_report::Saving());
        CHECK(folder == "reports\\new-save");
        if (!saves) {
            *why = "the game could not save";
            return false;
        }
        stdfs::create_directories(root / "reports" / "new-save");
        std::ofstream(root / "reports" / "new-save" / "ICEWIND2.GAM", std::ios::binary) << "new game";
        return true;
    }
};

// A window with a frame in it, a game folder with one save, and the AI thread.
struct Stage {
    FakeEngine engine;
    stdfs::path root;
    std::string rootBefore = platform::fs::DataRoot();
    stdfs::path folderBefore = stdfs::current_path();
    std::vector<uint32_t> frame = std::vector<uint32_t>(320 * 200, 0x203040);
    HWND window = NULL;
    std::atomic<bool> over { false };
    std::atomic<int> updates { 0 };
    std::thread ai;

    explicit Stage(bool running = true)
    {
        root = stdfs::temp_directory_path() / ("iwd2r-bug-flow-" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
        stdfs::create_directories(root / "mpsave" / "000000002-Quick-Save");
        std::ofstream(root / "mpsave" / "000000002-Quick-Save" / "ICEWIND2.GAM", std::ios::binary) << "old game";
        std::ofstream(root / "icewind2.ini", std::ios::binary) << "[Program Options]\nFull Screen=0\n[Multiplayer]\nPlayer Name=Secret\n";
        // The game runs in its folder.
        platform::fs::SetDataRoot(root.string());
        stdfs::current_path(root);
        engine.root = root;
        bug_report::SetEngine(&engine);
        bug_report::SetKey("Ctrl+Shift+B");

        SDL_SetHint(SDL_HINT_VIDEO_DRIVER, "dummy");
        WNDCLASSEXA wc = {};
        wc.cbSize = sizeof(wc);
        wc.lpfnWndProc = QuietProc;
        wc.lpszClassName = "BugReport";
        RegisterClassExA(&wc);
        window = CreateWindowExA(0, "BugReport", "t", WS_POPUP, 0, 0, 320, 200, NULL, NULL, NULL, NULL);
        REQUIRE(window != NULL);
        platform::present::SetPrimary(&frame, 320, 200);
        platform::present::MarkPrimaryDirty();
        Loop(5);
        if (running) {
            ai = std::thread([this] {
                while (!over) {
                    if (!bug_report::HoldsGame())
                        updates++;
                    std::this_thread::sleep_for(std::chrono::milliseconds(1));
                }
            });
        }
    }

    ~Stage()
    {
        over = true;
        if (ai.joinable())
            ai.join();
        bug_report::SetEngine(nullptr);
        platform::present::SetPrimary(nullptr, 0, 0);
        DestroyWindow(window);
        Loop(2);
        platform::fs::SetDataRoot(rootBefore);
        stdfs::current_path(folderBefore);
    }

    void Loop(int passes)
    {
        for (int i = 0; i < passes; i++) {
            MSG m;
            while (PeekMessageA(&m, NULL, 0, 0, PM_REMOVE) && m.message != WM_QUIT) {
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
    }

    void Key(SDL_Keycode code, SDL_Keymod mod = SDL_KMOD_NONE)
    {
        for (const bool down : { true, false }) {
            SDL_Event e = {};
            e.type = down ? SDL_EVENT_KEY_DOWN : SDL_EVENT_KEY_UP;
            e.key.key = code;
            e.key.scancode = SDL_GetScancodeFromKey(code, nullptr);
            e.key.mod = mod;
            e.key.down = down;
            SDL_PushEvent(&e);
        }
        Loop(2);
    }

    void Say(const char* text)
    {
        SDL_Event e = {};
        e.type = SDL_EVENT_TEXT_INPUT;
        e.text.text = text;
        SDL_PushEvent(&e);
        Loop(2);
    }

    void Open() { Key(SDLK_B, static_cast<SDL_Keymod>(SDL_KMOD_LCTRL | SDL_KMOD_LSHIFT)); }

    // The reports made, once there are none in the making.
    std::vector<std::string> Reports(int passes = 6000)
    {
        std::vector<std::string> zips;
        int quiet = 0;
        for (int i = 0; i < passes && quiet < 200; i++) {
            Loop(1);
            zips.clear();
            bool busy = stdfs::exists(root / "reports" / "new-save");
            std::error_code ec;
            for (const auto& entry : stdfs::directory_iterator(root / "reports", ec)) {
                busy = busy || entry.path().extension() == ".part";
                if (entry.path().extension() == ".zip")
                    zips.push_back(Read(entry.path()));
            }
            quiet = busy || zips.empty() ? 0 : quiet + 1;
        }
        return zips;
    }
};

bool Has(const std::string& zip, const char* name) { return zip.find(name) != std::string::npos; }

}

TEST_CASE("the bug report holds the game and gives it back", "[bug_report]")
{
    Stage stage;
    REQUIRE_FALSE(bug_report::IsOpen());
    CHECK(bug_report::Still() == nullptr);
    stage.Open();
    REQUIRE(bug_report::IsOpen());
    CHECK(bug_report::Still() != nullptr);
    CHECK_FALSE(platform::frame_gate::Begin());
    std::this_thread::sleep_for(std::chrono::milliseconds(20));
    const int updates = stage.updates;
    stage.Say("the text");
    stage.Key(SDLK_I);
    CHECK((GetAsyncKeyState('B') & 1) == 0);
    CHECK((GetAsyncKeyState('I') & 1) == 0);
    stage.Loop(20);
    CHECK(stage.updates == updates);

    stage.Key(SDLK_ESCAPE);
    stage.Loop(5);
    CHECK_FALSE(bug_report::IsOpen());
    CHECK((GetAsyncKeyState(VK_ESCAPE) & 1) == 0);
    REQUIRE(platform::frame_gate::Begin());
    platform::frame_gate::End();
    std::this_thread::sleep_for(std::chrono::milliseconds(50));
    CHECK(stage.updates > updates);
    CHECK_FALSE(stdfs::exists(stage.root / "reports"));
    // The game has its keys back.
    stage.Key(SDLK_I);
    CHECK((GetAsyncKeyState('I') & 1) == 1);
}

TEST_CASE("the bug report holds a new save when the game can save", "[bug_report]")
{
    Stage stage;
    stage.Open();
    stage.Say("a bug");
    stage.Key(SDLK_RETURN);
    const auto zips = stage.Reports();
    REQUIRE(zips.size() == 1);
    CHECK(Has(zips[0], "mpsave/000000099-Bug-Report/ICEWIND2.GAM"));
    CHECK_FALSE(Has(zips[0], "000000002-Quick-Save"));
    CHECK(Has(zips[0], "picture.png"));
    CHECK(Has(zips[0], "settings.ini"));
    stage.Key(SDLK_ESCAPE);
    stage.Loop(5);
    CHECK_FALSE(bug_report::IsOpen());
    // The player's own folder is as it was.
    CHECK(Read(stage.root / "mpsave" / "000000002-Quick-Save" / "ICEWIND2.GAM") == "old game");
    CHECK(std::distance(stdfs::directory_iterator(stage.root / "mpsave"), stdfs::directory_iterator()) == 1);
}

TEST_CASE("the bug report holds the newest save when no new one can be made", "[bug_report]")
{
    bool canSave = false;
    bool running = true;
    SECTION("the game does not allow it") { }
    SECTION("the save fails") { canSave = true; }
    SECTION("the game's thread is stuck") { running = false; }
    Stage stage(running);
    stage.engine.canSave = canSave;
    stage.engine.saves = false;
    stage.Open();
    stage.Key(SDLK_RETURN);
    const auto zips = stage.Reports();
    REQUIRE(zips.size() == 1);
    CHECK(Has(zips[0], "mpsave/000000002-Quick-Save/ICEWIND2.GAM"));
    CHECK_FALSE(Has(zips[0], "000000099-Bug-Report"));
    stage.Key(SDLK_ESCAPE);
    stage.Loop(5);
    CHECK_FALSE(bug_report::IsOpen());
}

TEST_CASE("the bug report says when its folder cannot be made", "[bug_report]")
{
    Stage stage;
    std::ofstream(stage.root / "reports") << "in the way";
    stage.Open();
    stage.Say("kept");
    stage.Key(SDLK_RETURN);
    stage.Loop(300);
    REQUIRE(bug_report::IsOpen());
    CHECK(Read(stage.root / "reports") == "in the way");
    stage.Key(SDLK_ESCAPE);
    stage.Loop(5);
    CHECK_FALSE(bug_report::IsOpen());
}
