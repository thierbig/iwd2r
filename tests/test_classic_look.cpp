// The one key for the original's picture (platform/classic_look.h): its option,
// and every layer it leaves out.
#define NOMINMAX
#include "data_view.h"
#include "gpu_video.h"
#include "platform/backdrop.h"
#include "platform/classic_look.h"
#include "platform/ddraw_shim.h"
#include "platform/hotkey.h"
#include "platform/map_layer.h"
#include "platform/options_panel.h"
#include "platform/png.h"
#include "platform/portraits.h"
#include "platform/present.h"
#include "platform/smooth_motion.h"
#include "platform/sprite_layer.h"
#include "platform/text_fonts.h"
#include "platform/text_layer.h"
#include "platform/text_overlay.h"
#include "platform/ui_layer.h"
#include "platform/ui_pack.h"
#include "platform/wasd.h"
#include "platform/win32_api.h"
#include "platform/window.h"
#include "platform/world_view.h"

#include <catch2/catch_test_macros.hpp>

#include <SDL3/SDL.h>

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>
#include <thread>
#include <vector>

namespace fs = std::filesystem;
namespace look = platform::classic_look;
namespace present = platform::present;

namespace {

SDL_KeyboardEvent Key(SDL_Keycode code, SDL_Keymod mod = SDL_KMOD_NONE)
{
    SDL_KeyboardEvent e = {};
    e.type = SDL_EVENT_KEY_DOWN;
    e.key = code;
    e.scancode = SDL_GetScancodeFromKey(code, nullptr);
    e.mod = mod;
    e.down = true;
    return e;
}

struct Hd {
    Hd() { look::Reset(); }
    ~Hd()
    {
        look::SetRedraw(nullptr);
        look::SetKey(look::kDefaultKey);
        look::Reset();
    }
};

}

TEST_CASE("Classic Look Key: a key that types nothing, with or without modifiers, or off", "[look]")
{
    const Hd hd;
    REQUIRE(look::SetKey(look::kDefaultKey));
    CHECK(look::IsKey(Key(SDLK_INSERT)));
    // Shift+Insert and Ctrl+Insert paste and copy in the game's text fields.
    CHECK_FALSE(look::IsKey(Key(SDLK_INSERT, SDL_KMOD_LSHIFT)));
    CHECK_FALSE(look::IsKey(Key(SDLK_INSERT, SDL_KMOD_LCTRL)));
    CHECK_FALSE(look::IsKey(Key(SDLK_I)));

    // A key that types would switch in a text field: refused, the old one stays.
    CHECK_FALSE(look::SetKey("H"));
    CHECK_FALSE(look::SetKey("Shift+H"));
    CHECK_FALSE(look::SetKey("Ctrl+"));
    CHECK_FALSE(look::SetKey("Nonsense"));
    CHECK(look::IsKey(Key(SDLK_INSERT)));

    REQUIRE(look::SetKey(" ctrl + shift + h "));
    CHECK(look::IsKey(Key(SDLK_H, static_cast<SDL_Keymod>(SDL_KMOD_RCTRL | SDL_KMOD_LSHIFT))));
    CHECK_FALSE(look::IsKey(Key(SDLK_H, SDL_KMOD_LCTRL)));
    CHECK_FALSE(look::IsKey(Key(SDLK_INSERT)));
    REQUIRE(look::SetKey("off"));
    CHECK_FALSE(look::IsKey(Key(SDLK_INSERT)));
    CHECK_FALSE(look::IsKey(Key(SDLK_UNKNOWN)));
}

TEST_CASE("the classic look's key switches once a press, and the engine never gets it", "[look][window]")
{
    const Hd hd;
    SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER, "dummy", SDL_HINT_OVERRIDE);
    REQUIRE(SDL_Init(SDL_INIT_VIDEO));
    int redrawn = 0;
    look::SetRedraw([&redrawn] { redrawn++; });
    REQUIRE(look::SetKey(look::kDefaultKey));
    platform::window::PumpEvents();
    MSG msg;
    while (PeekMessageA(&msg, nullptr, 0, 0, PM_REMOVE)) { }

    SDL_Event e;
    SDL_zero(e);
    e.key = Key(SDLK_INSERT);
    REQUIRE(SDL_PushEvent(&e));
    e.key.repeat = true;
    REQUIRE(SDL_PushEvent(&e));
    platform::window::PumpEvents();
    CHECK(look::Drawn());
    CHECK(redrawn == 1);
    CHECK_FALSE(PeekMessageA(&msg, nullptr, 0, 0, PM_REMOVE));
    // The input script's key press does the same.
    platform::window::ScriptKey(VK_INSERT, false, false, false);
    platform::window::PumpEvents();
    CHECK_FALSE(look::Drawn());
    CHECK(redrawn == 2);
    platform::window::ScriptKey(VK_INSERT, false, true, false);
    platform::window::PumpEvents();
    CHECK_FALSE(look::Drawn());
    SDL_Quit();
    SDL_ResetHint(SDL_HINT_VIDEO_DRIVER);
}

TEST_CASE("Ctrl+Shift and a letter switch Smooth Motion, the filter and V-Sync, and the screen says so", "[look][window]")
{
    namespace motion = platform::smooth_motion;
    const Hd hd;
    SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER, "dummy", SDL_HINT_OVERRIDE);
    REQUIRE(SDL_Init(SDL_INIT_VIDEO));
    const auto press = [](SDL_Keycode code, SDL_Keymod mod, bool repeat = false) {
        SDL_Event e;
        SDL_zero(e);
        e.key = Key(code, mod);
        e.key.repeat = repeat;
        REQUIRE(SDL_PushEvent(&e));
        platform::window::PumpEvents();
    };
    constexpr auto kBoth = static_cast<SDL_Keymod>(SDL_KMOD_LCTRL | SDL_KMOD_LSHIFT);

    motion::SetOn(false);
    press(SDLK_S, SDL_KMOD_LCTRL);
    CHECK_FALSE(motion::On());
    CHECK(look::Note(640, 480) == nullptr);
    press(SDLK_S, kBoth);
    CHECK(motion::On());
    const platform::text::Overlay* const note = look::Note(640, 480);
    REQUIRE(note != nullptr);
    CHECK_FALSE(note->empty);
    press(SDLK_S, kBoth, true);
    CHECK(motion::On());

    // The classic look moves as the original does and leaves the option alone.
    look::Toggle();
    CHECK_FALSE(motion::On());
    look::Toggle();
    CHECK(motion::On());
    press(SDLK_S, kBoth);
    CHECK_FALSE(motion::On());

    // These two are the gpu presenter's; without it they change nothing.
    REQUIRE(present::ActiveBackend() == present::BackendKind::Classic);
    const present::Filter filter = present::CurrentFilter();
    const bool vsync = present::VSync();
    press(SDLK_F, kBoth);
    press(SDLK_V, kBoth);
    CHECK(present::CurrentFilter() == filter);
    CHECK(present::VSync() == vsync);
    CHECK(present::ToggleVSync() == !vsync);
    CHECK(present::ToggleVSync() == vsync);
    std::vector<std::string> names;
    for (int i = 0; i < 5; i++)
        names.emplace_back(present::FilterName(present::NextFilter()));
    CHECK(present::CurrentFilter() == filter);
    for (const std::string& name : names) {
        present::Filter parsed;
        CHECK(present::ParseFilter(name.c_str(), &parsed));
        CHECK(std::count(names.begin(), names.end(), name) == 1);
    }
    present::SetFilter(filter);
    SDL_Quit();
    SDL_ResetHint(SDL_HINT_VIDEO_DRIVER);
}

TEST_CASE("the options' panel: a click on a row does what its key does, and the game gets no click on it", "[look][window]")
{
    namespace panel = platform::options_panel;
    namespace motion = platform::smooth_motion;
    const Hd hd;
    SDL_SetHintWithPriority(SDL_HINT_VIDEO_DRIVER, "dummy", SDL_HINT_OVERRIDE);
    REQUIRE(SDL_Init(SDL_INIT_VIDEO));
    platform::window::PumpEvents();
    const auto push = [](SDL_Event e) {
        REQUIRE(SDL_PushEvent(&e));
        platform::window::PumpEvents();
    };
    const auto key = [&push](SDL_Keycode code) {
        SDL_Event e;
        SDL_zero(e);
        e.key = Key(code, static_cast<SDL_Keymod>(SDL_KMOD_LCTRL | SDL_KMOD_LSHIFT));
        push(e);
    };
    const auto mouse = [&push](Uint32 type, float x, float y) {
        SDL_Event e;
        SDL_zero(e);
        e.type = type;
        if (type == SDL_EVENT_MOUSE_MOTION) {
            e.motion.x = x;
            e.motion.y = y;
        } else {
            e.button.button = SDL_BUTTON_LEFT;
            e.button.x = x;
            e.button.y = y;
        }
        push(e);
    };
    // The middle of a row, as a player finds it.
    const auto row = [](SDL_Scancode code) {
        float first = -1;
        float last = -1;
        for (int y = 0; y < 600; y++) {
            if (panel::At(60, static_cast<float>(y)) != code)
                continue;
            first = first < 0 ? static_cast<float>(y) : first;
            last = static_cast<float>(y);
        }
        REQUIRE(first >= 0);
        return (first + last) / 2;
    };

    motion::SetOn(false);
    CHECK(panel::Compose(800, 600) == nullptr);
    key(SDLK_O);
    REQUIRE(panel::IsOpen());
    const platform::text::Overlay* shown = panel::Compose(800, 600);
    REQUIRE(shown != nullptr);
    CHECK_FALSE(shown->empty);
    const uint64_t version = shown->version;
    CHECK(panel::Compose(800, 600)->version == version); // drawn once

    GetAsyncKeyState(VK_LBUTTON);
    const float smooth = row(SDL_SCANCODE_S);
    mouse(SDL_EVENT_MOUSE_MOTION, 60, smooth);
    CHECK(panel::HasMouse());
    CHECK(panel::Compose(800, 600)->version > version); // the row is lit
    mouse(SDL_EVENT_MOUSE_BUTTON_DOWN, 60, smooth);
    CHECK(motion::On());
    CHECK(GetAsyncKeyState(VK_LBUTTON) == 0);
    mouse(SDL_EVENT_MOUSE_BUTTON_UP, 60, smooth);

    // Ctrl+Shift+W and its row are one switch.
    platform::wasd::SetOn(false);
    key(SDLK_W);
    CHECK(platform::wasd::On());
    REQUIRE(panel::Compose(800, 600) != nullptr);
    const float wasd = row(SDL_SCANCODE_W);
    mouse(SDL_EVENT_MOUSE_BUTTON_DOWN, 60, wasd);
    mouse(SDL_EVENT_MOUSE_BUTTON_UP, 60, wasd);
    CHECK_FALSE(platform::wasd::On());

    // The original look rests Smooth Motion; its row turns it on and off.
    REQUIRE(panel::Compose(800, 600) != nullptr);
    const float original = row(SDL_SCANCODE_H);
    mouse(SDL_EVENT_MOUSE_BUTTON_DOWN, 60, original);
    mouse(SDL_EVENT_MOUSE_BUTTON_UP, 60, original);
    CHECK(look::Drawn());
    CHECK_FALSE(motion::On());
    CHECK(motion::Chosen());
    mouse(SDL_EVENT_MOUSE_BUTTON_DOWN, 60, original);
    mouse(SDL_EVENT_MOUSE_BUTTON_UP, 60, original);
    CHECK_FALSE(look::Drawn());

    // Beside the panel the click is the game's.
    mouse(SDL_EVENT_MOUSE_MOTION, 790, 590);
    CHECK_FALSE(panel::HasMouse());
    mouse(SDL_EVENT_MOUSE_BUTTON_DOWN, 790, 590);
    CHECK(GetAsyncKeyState(VK_LBUTTON) != 0);

    // The last row closes it. The click stays the panel's until it ends.
    REQUIRE(panel::Compose(800, 600) != nullptr);
    const float close = row(SDL_SCANCODE_O);
    mouse(SDL_EVENT_MOUSE_BUTTON_DOWN, 60, close);
    CHECK_FALSE(panel::IsOpen());
    CHECK(panel::HasMouse());
    mouse(SDL_EVENT_MOUSE_BUTTON_UP, 60, close);
    CHECK_FALSE(panel::HasMouse());
    CHECK(panel::Compose(800, 600) == nullptr);
    motion::SetOn(false);
    SDL_Quit();
    SDL_ResetHint(SDL_HINT_VIDEO_DRIVER);
}

TEST_CASE("the screen follows the key with the first frame drawn after it, or a moment later", "[look]")
{
    const Hd hd;
    look::Toggle();
    CHECK(look::Drawn());
    CHECK_FALSE(look::Shown());
    look::Pump();
    CHECK_FALSE(look::Shown());
    look::NewFrame();
    CHECK(look::Shown());
    look::Toggle();
    look::NewFrame();
    CHECK_FALSE(look::Shown());
    // Nothing is drawn: a loading screen.
    look::Toggle();
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
    look::Pump();
    CHECK(look::Shown());
}

TEST_CASE("the pointer drawn on the screen between two frames is no new frame", "[look][ddraw]")
{
    const Hd hd;
    IDirectDraw* dd = nullptr;
    REQUIRE(DirectDrawCreate(nullptr, &dd, nullptr) == DD_OK);
    REQUIRE(dd->SetCooperativeLevel(nullptr, DDSCL_FULLSCREEN | DDSCL_EXCLUSIVE) == DD_OK);
    REQUIRE(dd->SetDisplayMode(640, 480, 32, 60, 0) == DD_OK);
    DDSURFACEDESC ddsd = {};
    ddsd.dwSize = sizeof(ddsd);
    ddsd.dwFlags = DDSD_CAPS | DDSD_BACKBUFFERCOUNT;
    ddsd.ddsCaps.dwCaps = DDSCAPS_PRIMARYSURFACE | DDSCAPS_FLIP | DDSCAPS_COMPLEX;
    ddsd.dwBackBufferCount = 1;
    IDirectDrawSurface* front = nullptr;
    REQUIRE(dd->CreateSurface(&ddsd, &front, nullptr) == DD_OK);
    DDSCAPS caps = { DDSCAPS_BACKBUFFER };
    IDirectDrawSurface* back = nullptr;
    REQUIRE(front->GetAttachedSurface(&caps, &back) == DD_OK);

    look::Toggle();
    RECT pointer = { 0, 0, 32, 32 };
    REQUIRE(front->BltFast(100, 100, back, &pointer, DDBLTFAST_WAIT) == DD_OK);
    REQUIRE(front->Blt(&pointer, back, &pointer, DDBLT_WAIT, nullptr) == DD_OK);
    CHECK_FALSE(look::Shown());
    REQUIRE(front->Flip(nullptr, DDFLIP_WAIT) == DD_OK);
    CHECK(look::Shown());
    // In a window the whole frame is copied instead.
    look::Toggle();
    RECT whole = { 0, 0, 640, 480 };
    REQUIRE(front->Blt(&whole, back, &whole, DDBLT_WAIT, nullptr) == DD_OK);
    CHECK_FALSE(look::Shown());
    back->Release();
    front->Release();
    dd->Release();
}

TEST_CASE("in the classic look the engine's frame gets no map or creature of the pack", "[look]")
{
    const Hd hd;
    namespace sprites = platform::sprites;
    namespace map_layer = platform::map_layer;
    const bool creatures = sprites::Enabled();
    const bool maps = map_layer::Enabled();
    const int factor = sprites::WorldLayer().Factor();
    sprites::WorldLayer().SetFactor(2);
    sprites::SetEnabled(true);
    map_layer::SetEnabled(true);
    REQUIRE(sprites::Drawing());
    REQUIRE(map_layer::Drawing());
    look::Toggle();
    CHECK_FALSE(sprites::Drawing());
    CHECK_FALSE(map_layer::Drawing());
    // The options stay, for the way back.
    CHECK(sprites::Enabled());
    CHECK(map_layer::Enabled());
    look::Toggle();
    CHECK(sprites::Drawing());
    CHECK(map_layer::Drawing());
    sprites::SetEnabled(creatures);
    map_layer::SetEnabled(maps);
    sprites::WorldLayer().SetFactor(factor);
}

namespace {

constexpr int kW = 160;
constexpr int kH = 90;

struct Offscreen {
    SDL_Window* window = nullptr;
    explicit Offscreen(int scale)
    {
        REQUIRE(InitGpuVideo());
        present::SetBackend(present::BackendKind::Classic);
        present::SetWindowScale(scale);
        window = SDL_CreateWindow("look", kW * scale, kH * scale, SDL_WINDOW_HIDDEN);
        REQUIRE(window != nullptr);
        present::SetPresentTarget(window);
        present::SetRegions({ { { 0, 0, kW, kH }, { 0, 0, kW * scale, kH * scale }, static_cast<float>(scale), false } });
    }
    ~Offscreen()
    {
        platform::world_view::Clear();
        present::SetPresentTarget(nullptr);
        present::SetRegions({});
        present::SetWindowScale(1);
        SDL_DestroyWindow(window);
        SDL_Quit();
        SDL_ResetHint(SDL_HINT_VIDEO_DRIVER);
    }
};

// How many pixels of the shown picture in the rectangle (frame pixels) are not
// the engine's, each twice as wide and as high.
int NotTheEngines(const std::vector<uint32_t>& frame, const RECT& r = { 0, 0, kW, kH })
{
    present::Present(frame.data(), kW, kH, kW * 4);
    std::vector<uint32_t> out;
    int w = 0;
    int h = 0;
    REQUIRE(present::ReadbackPresented(&out, &w, &h));
    REQUIRE(w == kW * 2);
    REQUIRE(h == kH * 2);
    int wrong = 0;
    for (int y = r.top * 2; y < r.bottom * 2; y++) {
        for (int x = r.left * 2; x < r.right * 2; x++) {
            const uint32_t engine = frame[static_cast<size_t>(y / 2 * kW + x / 2)];
            wrong += ((out[static_cast<size_t>(y * w + x)] ^ engine) & 0xFFFFFFu) != 0;
        }
    }
    return wrong;
}

void Switch()
{
    look::Toggle();
    look::NewFrame();
    look::SetRedraw(nullptr);
}

// The word that says which look it is lies at the top for a second.
void WaitForTheNote()
{
    std::this_thread::sleep_for(std::chrono::milliseconds(1050));
    look::Pump();
}

fs::path NewPack()
{
    const fs::path pack = fs::temp_directory_path() / ("iwd2r_look_" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    fs::create_directories(pack / "ui");
    fs::create_directories(pack / "portraits");
    fs::create_directories(pack / "chapters");
    return pack;
}

}

TEST_CASE("the classic look leaves out every layer, and all are back after it", "[look][present]")
{
    namespace portraits = platform::portraits;
    namespace sprites = platform::sprites;
    namespace text = platform::text;
    const Hd hd;
    const Offscreen screen(2);
    const fs::path pack = NewPack();
    constexpr uint32_t kGround = 0x00203040;
    std::vector<uint32_t> frame(static_cast<size_t>(kW) * kH, kGround);
    const auto fill = [&](const RECT& r, uint32_t colour) {
        for (int y = r.top; y < r.bottom; y++)
            std::fill_n(frame.begin() + y * kW + r.left, r.right - r.left, colour);
    };

    // The interface: a piece with finer pixels.
    std::ofstream(pack / "ui" / "PIECE.HDB") << "x";
    REQUIRE(platform::ui_pack::SetFolder(pack.string()));
    const RECT piece = { 110, 60, 126, 76 };
    fill(piece, 0x00505050);
    const std::vector<uint32_t> fine(16 * 16 * 16, 0xFFE0C010u);
    platform::ui_layer::Draw d;
    d.pixels = fine.data();
    d.width = d.height = 16;
    d.x = piece.left;
    d.y = piece.top;
    d.clip = { 0, 0, kW, kH };
    platform::ui_layer::Frame().Put(d, frame.data(), kW, kH, kW);

    // A portrait.
    {
        std::string bmp(54 + 168 * 168 * 3, '\0');
        bmp[0] = 'B';
        bmp[1] = 'M';
        bmp[10] = 54;
        bmp[14] = 40;
        bmp[18] = bmp[22] = static_cast<char>(168);
        bmp[26] = 1;
        bmp[28] = 24;
        for (size_t i = 54; i < bmp.size(); i += 3)
            bmp[i] = static_cast<char>(0xF0);
        std::ofstream(pack / "portraits" / "HMF_S.BMP", std::ios::binary) << bmp;
    }
    REQUIRE(portraits::SetFolder(pack.string()));
    const RECT face = { 50, 10, 92, 52 };
    fill(face, 0x00111111);
    portraits::Light light;
    for (size_t i = 0; i < light.r.size(); i++)
        light.r[i] = light.g[i] = light.b[i] = static_cast<uint8_t>(i);
    portraits::Put("HMF_S", face, face, frame.data(), kW, kH, kW, light, nullptr);

    // A creature of two pixels, over the map's layer.
    const RECT creature = { 10, 10, 12, 11 };
    fill(creature, 0x00808080);
    sprites::Layer& layer = sprites::WorldLayer();
    const int factor = layer.Factor();
    layer.SetFactor(2);
    sprites::SetEnabled(true);
    layer.AddPainted(kW, kH, creature, { kGround, kGround }, { 0x00808080, 0x00808080 }, { 1, 1 }, std::vector<platform::creature_pack::Paint>(8, { 0, 0xC000, 0x8000, 0x4000 }));

    // A letter, which only marks its place in the frame.
    text::Glyph h;
    const RECT letter = { 10, 40, 20, 54 };
    h.cell = h.box = letter;
    h.clip = { 0, 0, kW, kH };
    h.baseline = 52;
    h.capHeight = 9.0f;
    h.colour = 0xFFFFFF;
    h.codepoint = 'H';
    h.face = static_cast<uint8_t>(text::FallbackFace());
    text::SetEnabled(true);
    const uint32_t tag = text::BackLayer().Add(h);
    fill(letter, kGround | tag << 24);

    present::SetPrimary(&frame, kW, kH);
    const RECT below = { 0, 5, kW, kH };
    const auto layers = [&] {
        CHECK(NotTheEngines(frame, piece) > 0);
        CHECK(NotTheEngines(frame, face) > 0);
        CHECK(NotTheEngines(frame, creature) > 0);
        CHECK(NotTheEngines(frame, letter) > 0);
    };
    layers();
    Switch();
    CHECK(NotTheEngines(frame) > 0); // the note
    WaitForTheNote();
    CHECK(NotTheEngines(frame) == 0);
    Switch();
    // The engine drew the letter again: the switch forgets the old one's place.
    fill(letter, kGround | static_cast<uint32_t>(text::BackLayer().Add(h)) << 24);
    WaitForTheNote();
    layers();
    CHECK(NotTheEngines(frame, { 0, 0, kW, 5 }) == 0);

    // A chapter's picture fills the screen.
    const std::vector<uint32_t> art(320 * 180, 0x00204060u);
    REQUIRE(platform::WritePng((pack / "chapters" / "guichp0b.png").string().c_str(), art.data(), 320, 180, 320 * 4));
    REQUIRE(platform::backdrop::SetFolder(pack.string()));
    REQUIRE(platform::backdrop::Show("GUICHP0B"));
    frame = platform::backdrop::Coarse(kW, kH);
    Switch();
    WaitForTheNote();
    CHECK(NotTheEngines(frame, below) == 0);

    // The hint: with a pack, in HD, once, and gone with the key.
    const auto noted = [] {
        look::Pump();
        return look::Note(1280, 720) != nullptr;
    };
    look::Hint();
    CHECK_FALSE(noted()); // the original's look is on
    Switch();
    WaitForTheNote();
    CHECK_FALSE(noted());
    bool talking = true;
    look::SetHintWhen([&] { return !talking; });
    look::Hint();
    CHECK_FALSE(noted());
    talking = false;
    CHECK_FALSE(noted()); // the next line may follow at once
    WaitForTheNote();
    CHECK(noted());
    look::SetHintWhen(nullptr);
    WaitForTheNote();
    CHECK(noted()); // longer than the word
    Switch();
    WaitForTheNote();
    CHECK_FALSE(noted());
    Switch();
    WaitForTheNote();

    platform::backdrop::SetFolder("");
    portraits::SetFolder("");
    platform::ui_pack::SetFolder("");
    look::Hint();
    look::Pump();
    CHECK(look::Note(1280, 720) == nullptr); // nothing to compare with
    platform::ui_layer::Frame().Clear();
    text::SetEnabled(false);
    text::BackLayer().Clear();
    text::PresentComposer().Reset();
    sprites::SetEnabled(false);
    layer.SetFactor(factor);
}

TEST_CASE("the classic look has hard pixels whatever the filter, and leaves the option alone", "[look][present]")
{
    const Hd hd;
    const Offscreen screen(2);
    std::vector<uint32_t> frame(static_cast<size_t>(kW) * kH);
    for (size_t i = 0; i < frame.size(); i++)
        frame[i] = static_cast<uint32_t>(i * 2654435761u) & 0xFFFFFFu;
#ifdef _WIN32
    _putenv_s("IWD2R_GPU_PROBE", "skip");
#else
    setenv("IWD2R_GPU_PROBE", "skip", 1);
#endif
    present::SetBackend(present::BackendKind::Gpu);
    present::SetPresentTarget(nullptr);
    present::SetPresentTarget(screen.window);
    const bool gpu = present::ActiveBackend() == present::BackendKind::Gpu;
    if (gpu) {
        const present::Filter filter = present::CurrentFilter();
        present::SetFilter(present::Filter::Fsr);
        present::SetPrimary(&frame, kW, kH);
        CHECK(NotTheEngines(frame) > 1000);
        Switch();
        WaitForTheNote();
        CHECK(NotTheEngines(frame) == 0);
        CHECK(present::CurrentFilter() == present::Filter::Fsr);
        Switch();
        WaitForTheNote();
        CHECK(NotTheEngines(frame) > 1000);
        present::SetFilter(filter);
    }
    present::SetBackend(present::BackendKind::Classic);
#ifdef _WIN32
    _putenv_s("IWD2R_GPU_PROBE", "");
#else
    unsetenv("IWD2R_GPU_PROBE");
#endif
    if (!gpu)
        SKIP("the gpu presenter did not start");
}

#ifndef _WIN32
TEST_CASE("the start menu's scalable text gives way to the bitmap fonts and comes back", "[look][data]")
{
    const char* data = std::getenv("IWD2_DATA");
    if (data == nullptr || *data == '\0')
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    const fs::path folder = NewPack();
    std::ofstream(folder / "keys.txt") << "wait 60\nshot a\nkey INSERT\nwait 6\nshot b\nkey INSERT\nwait 6\nshot c\nquit\n";
    // The menu's buttons in the engine's frame; the torch beside them moves.
    const auto run = [&](const std::string& options) {
        const DataView view(data);
        const fs::path shots = folder / (options.empty() ? "plain" : "fine");
        fs::create_directories(shots);
        const std::string command = "SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy IWD2R_AUDIO=null IWD2R_SCRIPT=\"" + (folder / "keys.txt").string()
            + "\" IWD2R_SHOT_DIR=\"" + shots.string() + "\" IWD2_DATA=\"" + view.Path() + "\" IWD2R_INI_OVERRIDE=\"Program Options/Resolution=800" + options
            + "\" timeout 100 \"" IWD2R_EXE "\" > \"" + (shots / "log.txt").string() + "\" 2>&1";
        REQUIRE(std::system(command.c_str()) == 0);
        std::vector<std::vector<uint32_t>> menus;
        for (const char* const name : { "a.png", "b.png", "c.png" }) {
            std::vector<uint32_t> pixels;
            int w = 0;
            int h = 0;
            REQUIRE(platform::ReadPng((shots / name).string().c_str(), &pixels, &w, &h));
            REQUIRE(w == 800);
            std::vector<uint32_t>& menu = menus.emplace_back();
            for (int y = 110; y < 480; y++)
                menu.insert(menu.end(), pixels.begin() + y * w + 545, pixels.begin() + y * w + 745);
        }
        return menus;
    };
    const auto plain = run("");
    const auto fine = run(";Program Options/Text Renderer=scalable");
    CHECK(plain[0] == plain[1]);
    CHECK(fine[0] != plain[0]); // the glyphs are not in the frame
    CHECK(fine[1] == plain[1]);
    CHECK(fine[2] == fine[0]);
}
#endif
