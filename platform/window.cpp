// The engine's one popup window, its message queue and polled input, over
// SDL3. SDL events become WM_* messages in a Win32-shaped queue that the
// engine's PeekMessageA/GetMessageA loop drains and dispatches to its own
// window procedure.
#define NOMINMAX
#include "platform/window.h"
#include "platform/backdrop.h"
#include "platform/bug_report.h"
#include "platform/crash.h"

#include "platform/classic_look.h"
#include "platform/clipboard.h"
#include "platform/creature_outline.h"
#include "platform/creature_pack.h"
#include "platform/data_dir.h"
#include "platform/follow_camera.h"
#include "platform/gamepad.h"
#include "platform/grey_pause.h"
#include "platform/health_bars.h"
#include "platform/input_settings.h"
#include "platform/journal_note.h"
#include "platform/lighting.h"
#include "platform/limb_motion.h"
#include "platform/mac_screen.h"
#include "platform/movie.h"
#include "platform/options_panel.h"
#include "platform/os_pointer.h"
#include "platform/present.h"
#include "platform/quiet.h"
#include "platform/replay.h"
#include "platform/script.h"
#include "platform/smooth_motion.h"
#include "platform/spell_area.h"
#include "platform/sprite_layer.h"
#include "platform/text_layer.h"
#include "platform/wasd.h"
#include "platform/win32_api.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <map>
#include <mutex>
#include <string>
#include <thread>

namespace {

struct WindowRecord {
    SDL_Window* window = nullptr;
    WNDPROC proc = nullptr;
    std::string title;
    bool minimized = false;
    bool destroying = false;
};

struct State {
    // Guards queue, current, quitting, quitCode, classes and messageIds.
    // The engine may post from worker threads; everything else runs on the
    // main thread, which is also the only writer of current.
    std::mutex mutex;
    std::deque<MSG> queue;
    std::vector<SDL_KeyboardEvent> scripted; // LookKey's, from the input script
    WindowRecord* current = nullptr;
    bool quitting = false;
    std::map<std::string, WNDPROC> classes;
    std::map<std::string, UINT> messageIds;
    UINT nextMessageId = 0xC000;
    ATOM nextAtom = 0xC000;

    int cursorCount = 0;
    HCURSOR cursor = nullptr;

    int smokeFrames = 0;
    bool smokeDone = false;
    bool smokeEnvRead = false;
    int scriptFrame = 0; // PresentedFrames() at the script's last step
    unsigned controlPolls = 0; // ButtonPolls() at the control channel's last look
};

State& S()
{
    static State state;
    return state;
}

char g_arrowCursor;

// Win32's "pressed since the last GetAsyncKeyState call" bit, per virtual
// key: set by the pump on key and mouse-button presses (main thread),
// cleared by GetAsyncKeyState when it reports it (the engine's input
// thread). A tap released before the next poll is still seen once.
std::array<std::atomic<bool>, 256> g_pressedSincePoll;

// platform::window::ButtonPolls: the engine's reads of the mouse buttons.
std::atomic<unsigned> g_buttonPolls { 0 };

void MarkPressed(int vk)
{
    if (vk > 0 && vk < static_cast<int>(g_pressedSincePoll.size()))
        g_pressedSincePoll[static_cast<size_t>(vk)].store(true);
}

bool TakePressed(int vk)
{
    if (vk <= 0 || vk >= static_cast<int>(g_pressedSincePoll.size()))
        return false;
    return g_pressedSincePoll[static_cast<size_t>(vk)].exchange(false);
}

// Marks the generic key and, for modifiers, the sided one too.
void MarkKeyPressed(SDL_Scancode sc)
{
    MarkPressed(platform::window::VKForScancode(sc));
    switch (sc) {
    case SDL_SCANCODE_LSHIFT:
        MarkPressed(VK_LSHIFT);
        break;
    case SDL_SCANCODE_RSHIFT:
        MarkPressed(VK_RSHIFT);
        break;
    case SDL_SCANCODE_LCTRL:
        MarkPressed(VK_LCONTROL);
        break;
    case SDL_SCANCODE_RCTRL:
        MarkPressed(VK_RCONTROL);
        break;
    case SDL_SCANCODE_LALT:
        MarkPressed(VK_LMENU);
        break;
    case SDL_SCANCODE_RALT:
        MarkPressed(VK_RMENU);
        break;
    default:
        break;
    }
}

HWND ToHwnd(WindowRecord* record) { return reinterpret_cast<HWND>(record); }

// The live window when hWnd names it, else nullptr. Compares the pointer
// only, so stale handles are never dereferenced.
WindowRecord* Rec(HWND hWnd)
{
    WindowRecord* current = S().current;
    return hWnd != NULL && hWnd == ToHwnd(current) ? current : nullptr;
}

std::string Lower(const char* text)
{
    std::string s(text);
    for (char& c : s)
        c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return s;
}

bool VideoUp() { return SDL_WasInit(SDL_INIT_VIDEO) != 0; }

// Desktop pixels per engine pixel (Program Options/Scale). The engine sees
// the desktop, its window and its client area in engine pixels: window
// sizes and positions it sets are multiplied by this, those it reads
// divided.
int Scale() { return platform::present::WindowScale(); }
int ToEngine(int desktopPixels) { return desktopPixels / Scale(); }
int ToDesktop(int enginePixels) { return enginePixels * Scale(); }

// Between SDL's window points and the picture's count (present::WindowUnit).
int FromPoints(int points) { return static_cast<int>(std::lround(static_cast<float>(points) * platform::present::WindowUnit())); }
int ToPoints(int size) { return static_cast<int>(std::lround(static_cast<float>(size) / platform::present::WindowUnit())); }

void WindowSize(SDL_Window* window, int* w, int* h)
{
    SDL_GetWindowSize(window, w, h);
    *w = FromPoints(*w);
    *h = FromPoints(*h);
}

void WindowPosition(SDL_Window* window, int* x, int* y)
{
    SDL_GetWindowPosition(window, x, y);
    *x = FromPoints(*x);
    *y = FromPoints(*y);
}

// UI scaling (InitScreen's uiScale): the UI panels' scale and where the
// regions for the current screen come from.
struct RegionState {
    double uiScale = 1;
    platform::window::RegionSource source = nullptr;
};

RegionState& UiRegions()
{
    static RegionState state;
    return state;
}

bool SameRect(const RECT& a, const RECT& b)
{
    return a.left == b.left && a.top == b.top && a.right == b.right && a.bottom == b.bottom;
}

bool SameRegions(const std::vector<platform::compose::Region>& a, const std::vector<platform::compose::Region>& b)
{
    if (a.size() != b.size())
        return false;
    for (size_t i = 0; i < a.size(); i++) {
        if (!SameRect(a[i].frame, b[i].frame) || !SameRect(a[i].window, b[i].window) || a[i].scale != b[i].scale
            || a[i].ui != b[i].ui)
            return false;
    }
    return true;
}

// The dummy and offscreen drivers have no real desktop: no global mouse, no
// message boxes.
bool Headless()
{
    const char* driver = VideoUp() ? SDL_GetCurrentVideoDriver() : SDL_GetHint(SDL_HINT_VIDEO_DRIVER);
    return driver && (SDL_strcasecmp(driver, "dummy") == 0 || SDL_strcasecmp(driver, "offscreen") == 0);
}

// The primary display's desktop size (the dummy driver reports a fixed
// 1024x768 one). Only the window's placement, SM_CXFULLSCREEN, the work
// area and WM_DISPLAYCHANGE use it: the engine's screen coordinates are the
// virtual screen's (present::ScreenSize).
void RefreshDesktopSize()
{
    if (!VideoUp())
        return;
    const SDL_DisplayMode* mode = SDL_GetDesktopDisplayMode(SDL_GetPrimaryDisplay());
    if (!mode || mode->w <= 0 || mode->h <= 0)
        return;
#ifdef __APPLE__
    // A picture wider than the screen's points is meant for its pixels.
    const bool pixels = mode->pixel_density > 1.0f && ToDesktop(platform::present::ScreenSize().cx) > mode->w;
    platform::present::SetWindowUnit(pixels ? mode->pixel_density : 1.0f);
#endif
    platform::present::SetDesktopSize(FromPoints(mode->w), FromPoints(mode->h));
}

// Clamps one window coordinate so a size-long window starting there lies
// within [origin, origin + extent), or at origin when it cannot fit.
int ClampToDesktop(int pos, int size, int origin, int extent)
{
    if (size >= extent || pos < origin)
        return origin;
    return std::min(pos, origin + extent - size);
}

// msg.pt is left zero: the engine never reads it, and filling it would call
// SDL from whichever thread posts.
// Posts unless a non-null hWnd no longer names the live window; checked and
// queued under one lock so a worker cannot post to a window being destroyed.
bool Enqueue(HWND hWnd, UINT message, WPARAM wParam, LPARAM lParam)
{
    MSG msg = {};
    msg.hwnd = hWnd;
    msg.message = message;
    msg.wParam = wParam;
    msg.lParam = lParam;
    msg.time = GetTickCount();
    std::lock_guard<std::mutex> lock(S().mutex);
    if (hWnd != NULL && hWnd != ToHwnd(S().current))
        return false;
    S().queue.push_back(msg);
    return true;
}

bool Matches(const MSG& msg, HWND hWnd, UINT filterMin, UINT filterMax)
{
    if (hWnd != NULL && msg.hwnd != hWnd)
        return false;
    if (filterMin == 0 && filterMax == 0)
        return true;
    return msg.message >= filterMin && msg.message <= filterMax;
}

// Takes the first matching message; once the window is destroyed and the
// queue holds nothing matching, reports WM_QUIT every time.
bool Fetch(LPMSG msg, HWND hWnd, UINT filterMin, UINT filterMax, bool remove)
{
    State& s = S();
    std::lock_guard<std::mutex> lock(s.mutex);
    auto it = std::find_if(s.queue.begin(), s.queue.end(),
        [&](const MSG& m) { return Matches(m, hWnd, filterMin, filterMax); });
    if (it != s.queue.end()) {
        *msg = *it;
        if (remove)
            s.queue.erase(it);
        return true;
    }
    if (s.quitting) {
        *msg = MSG();
        msg->message = WM_QUIT;
        return true;
    }
    return false;
}

// Display events only set displayChanged; the pump coalesces them into one
// WM_DISPLAYCHANGE.
// In the replay mode (platform/replay.h) focus and real input never reach
// the engine, as the replay recorder's focus guard and message hooks keep
// them from the original.
bool ReplayDrops(const SDL_Event& e)
{
    switch (e.type) {
    case SDL_EVENT_WINDOW_FOCUS_GAINED:
    case SDL_EVENT_WINDOW_FOCUS_LOST:
    case SDL_EVENT_MOUSE_WHEEL:
    case SDL_EVENT_MOUSE_BUTTON_DOWN:
    case SDL_EVENT_KEY_DOWN:
        return true;
    default:
        return false;
    }
}

// Names a switch on stderr and on the screen.
void Switched(const char* what, const char* state)
{
    std::fprintf(stderr, "%s: %s\n", what, state);
    std::string text = std::string(what) + ": " + state;
    text[0] = static_cast<char>(SDL_toupper(text[0]));
    platform::classic_look::Say(text);
}

// The presenter and its filter decide whether the menus fill another part of
// the frame (Fit Menus), which needs its stone.
void Placed()
{
    platform::window::RefreshRegions();
    platform::classic_look::Redraw();
}

// What Ctrl+Shift and a key switch, or a row of the options' panel; false for
// a key that is none. Nothing changes without pressed.
bool Switch(SDL_Scancode key, bool pressed)
{
    namespace present = platform::present;
    switch (key) {
    case SDL_SCANCODE_R:
        // The presenter, gpu or classic.
        if (pressed) {
            Switched("presenter", present::BackendKindName(present::ToggleBackend()));
            Placed();
        }
        return true;
    case SDL_SCANCODE_F:
        // The gpu presenter's filter.
        if (pressed && present::ActiveBackend() != present::BackendKind::Gpu) {
            Switched("filter", "only with the gpu presenter");
        } else if (pressed) {
            Switched("filter", present::FilterName(present::NextFilter()));
            Placed();
        }
        return true;
    case SDL_SCANCODE_V:
        if (pressed && present::ActiveBackend() != present::BackendKind::Gpu)
            Switched("V-Sync", "only with the gpu presenter");
        else if (pressed)
            Switched("V-Sync", present::ToggleVSync() ? "on" : "off");
        return true;
    case SDL_SCANCODE_T:
        // The text: the bitmap fonts or the scalable faces (platform/text_layer.h).
        if (pressed)
            Switched("text", platform::text::Toggle() ? "scalable" : "classic");
        return true;
    case SDL_SCANCODE_C:
        // The smooth creatures (platform/sprite_layer.h).
        if (pressed) {
            Switched("creatures", platform::sprites::Toggle() ? "smooth" : "classic");
            if (platform::creature_pack::HasFolder())
                std::fprintf(stderr, "%s\n", platform::creature_pack::Report().c_str());
        }
        return true;
    case SDL_SCANCODE_M:
        // The HD pack's maps (platform/map_layer.h).
        if (pressed)
            Switched("maps", platform::map_layer::Toggle() ? "HD" : "original");
        return true;
    case SDL_SCANCODE_L:
        // Dynamic light (platform/lighting.h).
        if (pressed && present::ActiveBackend() != present::BackendKind::Gpu)
            Switched("lighting", "only with the gpu presenter");
        else if (pressed)
            Switched("lighting", platform::lighting::Toggle() ? "HD" : "original");
        return true;
    case SDL_SCANCODE_S:
        // Smooth Motion (platform/smooth_motion.h).
        if (pressed)
            Switched("smooth motion", platform::smooth_motion::Toggle() ? "on" : "off");
        return true;
    case SDL_SCANCODE_I:
        // The poses between two poses (platform/limb_motion.h).
        if (pressed && !platform::limb_motion::HasFolder())
            Switched("smooth limbs", "only with the limb maps");
        else if (pressed)
            Switched("smooth limbs", platform::limb_motion::Toggle() ? "on" : "off");
        return true;
    case SDL_SCANCODE_P:
        // The system's pointer or the one in the frame (platform/os_pointer.h).
        if (pressed)
            Switched("smooth pointer", platform::os_pointer::Toggle() ? "on" : "off");
        return true;
    case SDL_SCANCODE_W:
        // The view moves with W, A, S and D (platform/wasd.h).
        if (pressed)
            Switched("WASD panning", platform::wasd::Toggle() ? "on" : "off");
        return true;
    case SDL_SCANCODE_G:
        // The view follows the group as it walks (platform/follow_camera.h).
        if (pressed)
            Switched("follow camera", platform::follow_camera::Toggle() ? "on" : "off");
        return true;
    case SDL_SCANCODE_J:
        // A bar over each creature in a fight (platform/health_bars.h).
        if (pressed)
            Switched("health bars", platform::health_bars::Toggle() ? "on" : "off");
        return true;
    case SDL_SCANCODE_K:
        // What an aimed spell will reach (platform/spell_area.h).
        if (pressed)
            Switched("spell area", platform::spell_area::Toggle() ? "on" : "off");
        return true;
    case SDL_SCANCODE_U:
        // A line around the creatures (platform/creature_outline.h).
        if (pressed)
            Switched("creature outline", platform::creature_outline::Name(platform::creature_outline::Next()));
        return true;
    case SDL_SCANCODE_Y:
        // The world without colours while paused (platform/grey_pause.h).
        if (pressed)
            Switched("grey when paused", platform::grey_pause::Toggle() ? "on" : "off");
        return true;
    case SDL_SCANCODE_O:
        if (pressed)
            platform::options_panel::Toggle();
        return true;
    default:
        return false;
    }
}

// The keys that change only the picture; none is a key press for the engine.
bool LookKey(const SDL_KeyboardEvent& key)
{
    // The original's picture and back (platform/classic_look.h).
    if (platform::classic_look::IsKey(key)) {
        if (!key.repeat)
            platform::classic_look::Toggle();
        return true;
    }
    return (key.mod & SDL_KMOD_CTRL) != 0 && (key.mod & SDL_KMOD_SHIFT) != 0 && Switch(key.scancode, !key.repeat);
}

void Translate(const SDL_Event& e, bool& displayChanged)
{
    using platform::window::EnqueueMessage;
    if (platform::replay::Active() && ReplayDrops(e))
        return;
    // The bug report's key, and everything while its panel is open.
    if (platform::bug_report::HandleEvent(e, S().current ? S().current->window : nullptr))
        return;
    const auto press = [](SDL_Scancode key) {
        // The original look has a key of its own.
        if (key == SDL_SCANCODE_H)
            platform::classic_look::Toggle();
        else
            Switch(key, true);
    };
    if (platform::options_panel::HandleEvent(e, S().current ? S().current->window : nullptr, press))
        return;
    if (platform::journal_note::HandleEvent(e, S().current ? S().current->window : nullptr))
        return;
    // The last device that moved owns the pointer: the real mouse takes it
    // back from the optional pad (platform/gamepad.h).
    if (e.type == SDL_EVENT_MOUSE_MOTION || e.type == SDL_EVENT_MOUSE_BUTTON_DOWN || e.type == SDL_EVENT_MOUSE_WHEEL)
        platform::gamepad::MouseMoved();
    if (e.type == SDL_EVENT_MOUSE_MOTION)
        return;
    WindowRecord* rec = S().current;
    const SDL_WindowID id = rec ? SDL_GetWindowID(rec->window) : 0;

    if (e.type == SDL_EVENT_QUIT) {
        EnqueueMessage(WM_CLOSE, 0, 0);
        return;
    }
    if (e.type >= SDL_EVENT_DISPLAY_FIRST && e.type <= SDL_EVENT_DISPLAY_LAST) {
        displayChanged = true;
        return;
    }
    if (e.type >= SDL_EVENT_WINDOW_FIRST && e.type <= SDL_EVENT_WINDOW_LAST) {
        if (!rec || e.window.windowID != id)
            return;
        switch (e.type) {
        case SDL_EVENT_WINDOW_CLOSE_REQUESTED:
            EnqueueMessage(WM_CLOSE, 0, 0);
            break;
        case SDL_EVENT_WINDOW_RESIZED:
            platform::window::RefreshRegions();
            EnqueueMessage(WM_SIZE, SIZE_RESTORED, MAKELONG(ToEngine(FromPoints(e.window.data1)), ToEngine(FromPoints(e.window.data2))));
            break;
        case SDL_EVENT_WINDOW_MOVED:
            EnqueueMessage(WM_MOVE, 0, MAKELONG(ToEngine(FromPoints(e.window.data1)), ToEngine(FromPoints(e.window.data2))));
            break;
        case SDL_EVENT_WINDOW_MINIMIZED:
            rec->minimized = true;
            EnqueueMessage(WM_SIZE, SIZE_MINIMIZED, 0);
            break;
        case SDL_EVENT_WINDOW_RESTORED:
        case SDL_EVENT_WINDOW_MAXIMIZED: {
            rec->minimized = false;
            int w = 0;
            int h = 0;
            WindowSize(rec->window, &w, &h);
            platform::window::RefreshRegions();
            EnqueueMessage(WM_SIZE, SIZE_RESTORED, MAKELONG(ToEngine(w), ToEngine(h)));
            break;
        }
        case SDL_EVENT_WINDOW_FOCUS_GAINED:
            platform::movie::FocusBack();
            platform::quiet::SetBehind(false);
            EnqueueMessage(WM_ACTIVATEAPP, 1, 0);
            break;
        case SDL_EVENT_WINDOW_FOCUS_LOST:
            platform::quiet::SetBehind(true);
            EnqueueMessage(WM_ACTIVATEAPP, 0, 0);
            EnqueueMessage(WM_KILLFOCUS, 0, 0);
            break;
        default:
            break;
        }
        return;
    }
    if (e.type == SDL_EVENT_MOUSE_WHEEL) {
        if (!rec || e.wheel.windowID != id)
            return;
        float dy = e.wheel.y;
        if (e.wheel.direction == SDL_MOUSEWHEEL_FLIPPED)
            dy = -dy;
        const short delta = static_cast<short>(std::lround(dy * 120.0f));
        // Screen coordinates are the engine's frame coordinates.
        float fx = 0.0f;
        float fy = 0.0f;
        platform::present::WindowToFrame(e.wheel.mouse_x, e.wheel.mouse_y, &fx, &fy);
        const int px = static_cast<int>(fx);
        const int py = static_cast<int>(fy);
        EnqueueMessage(WM_MOUSEWHEEL, static_cast<WPARAM>(static_cast<DWORD>(static_cast<WORD>(delta)) << 16), MAKELONG(px, py));
        return;
    }
    if (e.type == SDL_EVENT_MOUSE_BUTTON_DOWN) {
        if (e.button.button == SDL_BUTTON_LEFT)
            MarkPressed(VK_LBUTTON);
        else if (e.button.button == SDL_BUTTON_RIGHT)
            MarkPressed(VK_RBUTTON);
        else if (e.button.button == SDL_BUTTON_MIDDLE)
            MarkPressed(VK_MBUTTON);
        return;
    }
    if (e.type == SDL_EVENT_KEY_DOWN) {
        if (LookKey(e.key))
            return;
        platform::clipboard::KeyPressed(e.key);
        // Auto-repeat is not a new press: the engine times its own repeat.
        if (!e.key.repeat)
            MarkKeyPressed(e.key.scancode);
        // Left Alt only: AltGr arrives as right Alt (plus Ctrl) and types text.
        if (!rec || e.key.windowID != id || (e.key.mod & SDL_KMOD_LALT) == 0)
            return;
        const int vk = platform::window::VKForScancode(e.key.scancode);
        if (vk == 0)
            return;
        // Repeat count 1, context code (Alt held) in bit 29.
        const LPARAM lParam = static_cast<LPARAM>(1u | (static_cast<DWORD>(e.key.scancode & 0xFF) << 16) | (1u << 29));
        EnqueueMessage(WM_SYSKEYDOWN, static_cast<WPARAM>(vk), lParam);
    }
}

void CheckSmoke()
{
    State& s = S();
    if (s.smokeFrames <= 0 || s.smokeDone || platform::present::PresentedFrames() < s.smokeFrames)
        return;
    s.smokeDone = true;
    std::printf("framebuffer-hash: %016llx\n", static_cast<unsigned long long>(platform::present::HashPrimary()));
    std::fflush(stdout);
    platform::window::EnqueueMessage(WM_DESTROY, 0, 0);
}

}

namespace platform::window {

void PumpEvents()
{
    if (SDL_WasInit(SDL_INIT_EVENTS)) {
        bool displayChanged = false;
        SDL_Event e;
        while (SDL_PollEvent(&e))
            Translate(e, displayChanged);
        platform::clipboard::Serve();
        if (displayChanged) {
            RefreshDesktopSize();
            RefreshRegions();
            const SIZE desktop = platform::present::DesktopSize();
            EnqueueMessage(WM_DISPLAYCHANGE, 32, MAKELONG(ToEngine(desktop.cx), ToEngine(desktop.cy)));
        }
    }
    std::vector<SDL_KeyboardEvent> scripted;
    {
        std::lock_guard<std::mutex> lock(S().mutex);
        scripted.swap(S().scripted);
    }
    for (const SDL_KeyboardEvent& key : scripted)
        LookKey(key);
    // The engine switches screens (world, full UI) and the world screen its
    // view size between pumps; the regions follow before the next present.
    RefreshRegions();
    platform::os_pointer::Pump();
    platform::bug_report::Pump(S().current ? S().current->window : nullptr);
    platform::classic_look::Pump();
    // The classic look shows none of the film.
    const bool chapterDue = platform::backdrop::TakeDue() && !platform::classic_look::Shown();
    if (platform::movie::TakeDue() || chapterDue)
        platform::present::MarkPrimaryDirty();
    if (chapterDue || !platform::backdrop::Paces() || platform::classic_look::Shown())
        platform::present::PresentIfDirty();
    CheckSmoke();
    // The control channel and the script run once per presented frame (the
    // replay mode advances the script from its own frame instead); the
    // channel also after the engine has read the mouse buttons, so a driver
    // waiting for that read hears of it within the AI update.
    const int frames = platform::present::PresentedFrames();
    const unsigned polls = g_buttonPolls.load();
    if (S().scriptFrame < frames || S().controlPolls != polls) {
        S().controlPolls = polls;
        platform::script::PollControl();
    }
    if (platform::replay::Active())
        S().scriptFrame = frames;
    while (S().scriptFrame < frames) {
        S().scriptFrame++;
        platform::script::Advance();
    }
    // The optional gamepad (platform/gamepad.h): its virtual cursor and
    // synthetic keys are published for the engine's input thread. Not while the
    // bug report's panel is open: the game would find its keys pressed.
    if (!platform::bug_report::IsOpen())
        platform::gamepad::Pump();
}

void ScriptKey(int vk, bool ctrl, bool shift, bool alt)
{
    SDL_KeyboardEvent key = {};
    key.scancode = static_cast<SDL_Scancode>(ScancodeForVK(vk));
    key.mod = static_cast<SDL_Keymod>((ctrl ? SDL_KMOD_LCTRL : 0) | (shift ? SDL_KMOD_LSHIFT : 0) | (alt ? SDL_KMOD_LALT : 0));
    key.key = SDL_GetKeyFromScancode(key.scancode, SDL_KMOD_NONE, false);
    std::lock_guard<std::mutex> lock(S().mutex);
    S().scripted.push_back(key);
}

void EnqueueMessage(UINT message, WPARAM wParam, LPARAM lParam)
{
    Enqueue(MainWindow(), message, wParam, lParam);
}

bool OwnPointer()
{
    const State& s = S();
    return platform::present::OnPresentThread() && VideoUp() && s.current && s.cursor == NULL && platform::os_pointer::Ready(s.current->window);
}

bool NativeDesktopSize(int* width, int* height)
{
    *width = 0;
    *height = 0;
    if (!VideoUp() && !SDL_Init(SDL_INIT_VIDEO))
        return false;
    const SDL_DisplayMode* mode = SDL_GetDesktopDisplayMode(SDL_GetPrimaryDisplay());
    if (!mode || mode->w <= 0 || mode->h <= 0)
        return false;
    *width = mode->w;
    *height = mode->h;
#ifdef __APPLE__
    const char* const driver = SDL_GetCurrentVideoDriver();
    if (driver && SDL_strcasecmp(driver, "cocoa") == 0) {
        double safe = 0;
        double menu = 0;
        platform::mac_screen::Top(&safe, &menu);
        *height = platform::mac_screen::BelowNotch(mode->h, safe, menu);
    }
    // All of a Retina display's pixels, as on any other system.
    if (mode->pixel_density > 1.0f) {
        *width = static_cast<int>(static_cast<float>(*width) * mode->pixel_density);
        *height = static_cast<int>(static_cast<float>(*height) * mode->pixel_density);
    }
#endif
    return true;
}

double RefreshRate()
{
    if (!VideoUp())
        return 60;
    const WindowRecord* const rec = S().current;
    const SDL_DisplayID display = rec && rec->window ? SDL_GetDisplayForWindow(rec->window) : SDL_GetPrimaryDisplay();
    const SDL_DisplayMode* const mode = SDL_GetCurrentDisplayMode(display ? display : SDL_GetPrimaryDisplay());
    return mode && mode->refresh_rate >= 20 ? static_cast<double>(mode->refresh_rate) : 60;
}

bool InitScreen(int width, int height, int scale, double uiScale)
{
    platform::present::SetScreenSize(width, height);
    platform::present::SetWindowScale(scale);
    UiRegions().uiScale = uiScale >= 1 ? uiScale : platform::present::WindowScale();
    RefreshRegions();
    SDL_SetHint(SDL_HINT_QUIT_ON_LAST_WINDOW_CLOSE, "0");
    // A borderless fullscreen window stays put when another window takes
    // focus (alt-tab); see CloseWindow.
    SDL_SetHint(SDL_HINT_VIDEO_MINIMIZE_ON_FOCUS_LOSS, "0");
    if (!VideoUp() && !SDL_Init(SDL_INIT_VIDEO))
        return false;
    RefreshDesktopSize();
    return true;
}

void SetRegionSource(RegionSource source)
{
    UiRegions().source = source;
    if (source) {
        RefreshRegions();
    } else if (!platform::present::Regions()->empty()) {
        // The source's owner is going away: back to the whole frame.
        platform::present::SetRegions({});
    }
}

void RefreshRegions()
{
    const RegionState& r = UiRegions();
    const int worldScale = platform::present::WindowScale();
    const bool equal = r.uiScale == worldScale;
    if (equal && !r.source) {
        // Equal scales: the presenter's own path, untouched.
        if (!platform::present::Regions()->empty())
            platform::present::SetRegions({});
        return;
    }
    // The window in pixels: the live window's client area (not while
    // minimised, when it has none), else the virtual screen at the world
    // scale, which is what CreateWindowExA will make.
    const SIZE screen = platform::present::ScreenSize();
    SIZE window = { screen.cx * worldScale, screen.cy * worldScale };
    WindowRecord* rec = S().current;
    if (rec && VideoUp()) {
        if (rec->minimized || (SDL_GetWindowFlags(rec->window) & SDL_WINDOW_MINIMIZED))
            return;
        int w = 0;
        int h = 0;
        WindowSize(rec->window, &w, &h);
        if (w > 0 && h > 0) {
            window.cx = w;
            window.cy = h;
        }
    }
    std::vector<platform::compose::Region> regions;
    if (r.source) {
        regions = r.source(window);
    } else {
        regions = platform::compose::Layout(screen, window, r.uiScale, worldScale, {}, nullptr);
    }
    // At equal scales the source gives none for a screen shown as the whole
    // frame.
    if (!SameRegions(regions, *platform::present::Regions()))
        platform::present::SetRegions(std::move(regions));
}

unsigned ButtonPolls() { return g_buttonPolls.load(); }

HWND MainWindow()
{
    std::lock_guard<std::mutex> lock(S().mutex);
    return ToHwnd(S().current);
}

void SetSmokeFrames(int n)
{
    S().smokeFrames = n;
    S().smokeDone = false;
}

void InstallFatalMessageBox()
{
    platform::SetFatalMessageHandler([](const char* text, const char* caption) {
        // MessageBoxA writes the line to stderr itself.
        MessageBoxA(NULL, text, caption, MB_OK | MB_ICONERROR);
    });
}

}

ATOM RegisterClassExA(const WNDCLASSEXA* windowClass)
{
    if (!windowClass || !windowClass->lpszClassName || !windowClass->lpfnWndProc)
        return 0;
    State& s = S();
    std::lock_guard<std::mutex> lock(s.mutex);
    s.classes[Lower(windowClass->lpszClassName)] = windowClass->lpfnWndProc;
    return s.nextAtom++;
}

HWND CreateWindowExA(DWORD exStyle, LPCSTR className, LPCSTR title, DWORD style, int x, int y, int width, int height, HWND, HMENU, HINSTANCE, LPVOID)
{
    State& s = S();
    WNDPROC proc = nullptr;
    {
        std::lock_guard<std::mutex> lock(s.mutex);
        if (s.current || !className)
            return NULL;
        auto it = s.classes.find(Lower(className));
        if (it == s.classes.end())
            return NULL;
        proc = it->second;
    }

    // SDL would otherwise add SDL_EVENT_QUIT to the last window's close
    // request, and the engine would see two WM_CLOSE (two confirmations).
    SDL_SetHint(SDL_HINT_QUIT_ON_LAST_WINDOW_CLOSE, "0");
    // A borderless fullscreen window stays put when another window takes
    // focus (alt-tab); see CloseWindow.
    SDL_SetHint(SDL_HINT_VIDEO_MINIMIZE_ON_FOCUS_LOSS, "0");
    if (!VideoUp() && !SDL_Init(SDL_INIT_VIDEO))
        return NULL;

    RefreshDesktopSize();
    if (width == CW_USEDEFAULT)
        width = 640;
    if (height == CW_USEDEFAULT)
        height = 480;
    width = ToPoints(ToDesktop(width));
    height = ToPoints(ToDesktop(height));
    // The engine asks for a SM_CXSCREEN x SM_CYSCREEN popup: the virtual
    // screen, game-sized. It stays on the desktop; the origin (where the
    // engine's own clamp lands when the game fills the desktop) and
    // CW_USEDEFAULT centre it.
    const bool centred = x == CW_USEDEFAULT || y == CW_USEDEFAULT || (x == 0 && y == 0);
    if (!centred) {
        x = ToPoints(ToDesktop(x));
        y = ToPoints(ToDesktop(y));
        SDL_Rect bounds = {};
        if (SDL_GetDisplayBounds(SDL_GetPrimaryDisplay(), &bounds) && bounds.w > 0 && bounds.h > 0) {
            x = ClampToDesktop(x, width, bounds.x, bounds.w);
            y = ClampToDesktop(y, height, bounds.y, bounds.h);
        }
    }
    SDL_PropertiesID props = SDL_CreateProperties();
    // The engine names its window after the original game; the player sees ours.
    const char* shown = title ? title : "";
    if (std::strcmp(shown, "Icewind Dale II") == 0)
        shown = "Icewind Dale II Resurrected";
    SDL_SetStringProperty(props, SDL_PROP_WINDOW_CREATE_TITLE_STRING, shown);
    SDL_SetNumberProperty(props, SDL_PROP_WINDOW_CREATE_X_NUMBER, centred ? SDL_WINDOWPOS_CENTERED : x);
    SDL_SetNumberProperty(props, SDL_PROP_WINDOW_CREATE_Y_NUMBER, centred ? SDL_WINDOWPOS_CENTERED : y);
    SDL_SetNumberProperty(props, SDL_PROP_WINDOW_CREATE_WIDTH_NUMBER, width);
    SDL_SetNumberProperty(props, SDL_PROP_WINDOW_CREATE_HEIGHT_NUMBER, height);
    SDL_SetBooleanProperty(props, SDL_PROP_WINDOW_CREATE_BORDERLESS_BOOLEAN, (style & WS_POPUP) != 0);
    SDL_SetBooleanProperty(props, SDL_PROP_WINDOW_CREATE_HIDDEN_BOOLEAN, (style & WS_VISIBLE) == 0);
    // iwd2r deviation: the engine creates its window WS_EX_TOPMOST
    // (CChitin.cpp, as the original's exclusive fullscreen needed). Honoured,
    // our borderless window stayed drawn over every other window, so alt-tab
    // moved focus but never showed what it switched to. The window is created
    // normal; an explicit SetWindowPos(HWND_TOPMOST) is still honoured.
    (void)exStyle;
    SDL_SetBooleanProperty(props, SDL_PROP_WINDOW_CREATE_ALWAYS_ON_TOP_BOOLEAN, false);
#ifdef __APPLE__
    // All of a Retina display's pixels; window sizes and the mouse stay in
    // points. Elsewhere a window is as it was: on Windows and X11 points are
    // pixels, and Wayland would change the size of the picture.
    SDL_SetBooleanProperty(props, SDL_PROP_WINDOW_CREATE_HIGH_PIXEL_DENSITY_BOOLEAN, true);
#endif
    SDL_Window* window = SDL_CreateWindowWithProperties(props);
    SDL_DestroyProperties(props);
    if (!window)
        return NULL;

    WindowRecord* rec = new WindowRecord();
    rec->window = window;
    rec->proc = proc;
    rec->title = title ? title : "";

    platform::present::SetPresentTarget(window);

    {
        std::lock_guard<std::mutex> lock(s.mutex);
        s.current = rec;
        // A new window (Alt+Enter recreates it) revives the loop.
        s.quitting = false;
    }
    // Win32 sends WM_SIZE and WM_MOVE while creating a window; the engine
    // takes its client rectangle (the windowed blit target and the pointer
    // bounds) from them. SDL's dummy driver reports neither.
    {
        int cw = 0;
        int ch = 0;
        int wx = 0;
        int wy = 0;
        WindowSize(window, &cw, &ch);
        WindowPosition(window, &wx, &wy);
        platform::window::EnqueueMessage(WM_SIZE, SIZE_RESTORED, MAKELONG(ToEngine(cw), ToEngine(ch)));
        platform::window::EnqueueMessage(WM_MOVE, 0, MAKELONG(ToEngine(wx), ToEngine(wy)));
    }
    platform::window::RefreshRegions();

    if (!s.smokeEnvRead) {
        s.smokeEnvRead = true;
        if (const char* frames = std::getenv("IWD2R_SMOKE_FRAMES"))
            platform::window::SetSmokeFrames(std::atoi(frames));
        S().scriptFrame = platform::present::PresentedFrames();
        platform::script::StartFromEnvironment();
    }
    return ToHwnd(rec);
}

BOOL DestroyWindow(HWND hWnd)
{
    WindowRecord* rec = Rec(hWnd);
    if (!rec)
        return FALSE;
    // The engine's WM_DESTROY handler shuts down, which destroys the window
    // again.
    if (rec->destroying)
        return TRUE;
    rec->destroying = true;
    if (rec->proc)
        rec->proc(hWnd, WM_DESTROY, 0, 0);

    // SDL destroys the window's renderer with it; drop present's cached one
    // first.
    platform::present::SetPresentTarget(nullptr);
    SDL_DestroyWindow(rec->window);

    {
        State& s = S();
        std::lock_guard<std::mutex> lock(s.mutex);
        s.queue.erase(std::remove_if(s.queue.begin(), s.queue.end(), [&](const MSG& m) { return m.hwnd == hWnd; }),
            s.queue.end());
        s.current = nullptr;
        s.quitting = true;
    }
    delete rec;
    return TRUE;
}

BOOL ShowWindow(HWND hWnd, int command)
{
    WindowRecord* rec = Rec(hWnd);
    if (!rec)
        return FALSE;
    const BOOL wasVisible = (SDL_GetWindowFlags(rec->window) & SDL_WINDOW_HIDDEN) == 0;
    switch (command) {
    case SW_HIDE:
        SDL_HideWindow(rec->window);
        break;
    case SW_MINIMIZE:
    case SW_SHOWMINIMIZED:
        SDL_ShowWindow(rec->window);
        SDL_MinimizeWindow(rec->window);
        break;
    case SW_MAXIMIZE:
        SDL_ShowWindow(rec->window);
        SDL_MaximizeWindow(rec->window);
        break;
    case SW_RESTORE:
        SDL_ShowWindow(rec->window);
        SDL_RestoreWindow(rec->window);
        break;
    default:
        SDL_ShowWindow(rec->window);
        break;
    }
    return wasVisible;
}

BOOL UpdateWindow(HWND hWnd) { return Rec(hWnd) ? TRUE : FALSE; }

BOOL SetWindowPos(HWND hWnd, HWND insertAfter, int x, int y, int cx, int cy, UINT flags)
{
    WindowRecord* rec = Rec(hWnd);
    if (!rec)
        return FALSE;
    if ((flags & SWP_NOMOVE) == 0)
        SDL_SetWindowPosition(rec->window, ToPoints(ToDesktop(x)), ToPoints(ToDesktop(y)));
    if ((flags & SWP_NOSIZE) == 0)
        SDL_SetWindowSize(rec->window, ToPoints(ToDesktop(cx)), ToPoints(ToDesktop(cy)));
    if ((flags & SWP_NOZORDER) == 0) {
        if (insertAfter == HWND_TOPMOST)
            SDL_SetWindowAlwaysOnTop(rec->window, true);
        else if (insertAfter == HWND_NOTOPMOST)
            SDL_SetWindowAlwaysOnTop(rec->window, false);
    }
    if (flags & SWP_SHOWWINDOW)
        SDL_ShowWindow(rec->window);
    if (flags & SWP_HIDEWINDOW)
        SDL_HideWindow(rec->window);
    SDL_SyncWindow(rec->window);
    return TRUE;
}

BOOL GetClientRect(HWND hWnd, LPRECT rect)
{
    WindowRecord* rec = Rec(hWnd);
    if (!rec || !rect)
        return FALSE;
    if (rec->minimized || (SDL_GetWindowFlags(rec->window) & SDL_WINDOW_MINIMIZED)) {
        SetRectEmpty(rect);
        return TRUE;
    }
    int w = 0;
    int h = 0;
    WindowSize(rec->window, &w, &h);
    SetRect(rect, 0, 0, ToEngine(w), ToEngine(h));
    return TRUE;
}

BOOL GetWindowRect(HWND hWnd, LPRECT rect)
{
    WindowRecord* rec = Rec(hWnd);
    if (!rec || !rect)
        return FALSE;
    int x = 0;
    int y = 0;
    int w = 0;
    int h = 0;
    WindowPosition(rec->window, &x, &y);
    WindowSize(rec->window, &w, &h);
    SetRect(rect, x, y, x + w, y + h);
    int top = 0;
    int left = 0;
    int bottom = 0;
    int right = 0;
    if ((SDL_GetWindowFlags(rec->window) & SDL_WINDOW_BORDERLESS) == 0
        && SDL_GetWindowBordersSize(rec->window, &top, &left, &bottom, &right)) {
        rect->left -= FromPoints(left);
        rect->top -= FromPoints(top);
        rect->right += FromPoints(right);
        rect->bottom += FromPoints(bottom);
    }
    SetRect(rect, ToEngine(rect->left), ToEngine(rect->top), ToEngine(rect->right), ToEngine(rect->bottom));
    return TRUE;
}

// The client area is the engine's whole screen (the virtual screen windowed,
// the display mode fullscreen), so client and screen coordinates coincide.
// Only GetWindowRect, SetWindowPos and CreateWindowExA's position are in
// desktop coordinates.
BOOL ClientToScreen(HWND hWnd, LPPOINT point) { return Rec(hWnd) && point ? TRUE : FALSE; }

BOOL ScreenToClient(HWND hWnd, LPPOINT point) { return Rec(hWnd) && point ? TRUE : FALSE; }

HWND GetFocus()
{
    WindowRecord* rec = S().current;
    if (rec && (SDL_GetWindowFlags(rec->window) & SDL_WINDOW_INPUT_FOCUS))
        return ToHwnd(rec);
    return NULL;
}

int GetSystemMetrics(int index)
{
    // SM_CXSCREEN is the engine's screen (the window it creates is that
    // size); SM_CXFULLSCREEN stays the real desktop, which the engine
    // compares the game resolution against to allow windowed mode and to
    // place the window.
    switch (index) {
    case SM_CXSCREEN:
        return platform::present::ScreenSize().cx;
    case SM_CYSCREEN:
        return platform::present::ScreenSize().cy;
    case SM_CXFULLSCREEN:
        RefreshDesktopSize();
        return ToEngine(platform::present::DesktopSize().cx);
    case SM_CYFULLSCREEN:
        RefreshDesktopSize();
        return ToEngine(platform::present::DesktopSize().cy);
    case SM_CXDOUBLECLK:
        return platform::input_settings::kDoubleClickWidth;
    case SM_CYDOUBLECLK:
        return platform::input_settings::kDoubleClickHeight;
    case SM_SWAPBUTTON:
        return platform::input_settings::kSwapButton;
    default:
        return 0;
    }
}

BOOL PeekMessageA(LPMSG msg, HWND hWnd, UINT filterMin, UINT filterMax, UINT remove)
{
    if (!msg)
        return FALSE;
    platform::window::PumpEvents();
    if (Fetch(msg, hWnd, filterMin, filterMax, (remove & PM_REMOVE) != 0))
        return TRUE;
    // The engine's idle loop polls this back to back; give the core away.
    std::this_thread::yield();
    return FALSE;
}

BOOL GetMessageA(LPMSG msg, HWND hWnd, UINT filterMin, UINT filterMax)
{
    if (!msg)
        return FALSE;
    for (;;) {
        platform::window::PumpEvents();
        if (Fetch(msg, hWnd, filterMin, filterMax, true))
            return msg->message == WM_QUIT ? FALSE : TRUE;
        if (SDL_WasInit(SDL_INIT_EVENTS))
            SDL_WaitEventTimeout(nullptr, 10);
        else
            Sleep(10);
    }
}

BOOL TranslateMessage(const MSG*) { return FALSE; }

LRESULT DispatchMessageA(const MSG* msg)
{
    if (!msg)
        return 0;
    WindowRecord* rec = Rec(msg->hwnd);
    if (!rec || !rec->proc)
        return 0;
    return rec->proc(msg->hwnd, msg->message, msg->wParam, msg->lParam);
}

BOOL PostMessageA(HWND hWnd, UINT message, WPARAM wParam, LPARAM lParam)
{
    // A failed save asks to end the game; the bug report's own does not.
    if (message == WM_CLOSE && platform::bug_report::Saving())
        return TRUE;
    return Enqueue(hWnd, message, wParam, lParam) ? TRUE : FALSE;
}

LRESULT SendMessageA(HWND hWnd, UINT message, WPARAM wParam, LPARAM lParam)
{
    WindowRecord* rec = Rec(hWnd);
    if (!rec || !rec->proc)
        return 0;
    return rec->proc(hWnd, message, wParam, lParam);
}

void PostQuitMessage(int exitCode) { Enqueue(NULL, WM_QUIT, static_cast<WPARAM>(exitCode), 0); }

LRESULT DefWindowProcA(HWND, UINT, WPARAM, LPARAM) { return 0; }

UINT RegisterWindowMessageA(LPCSTR name)
{
    if (!name || !*name)
        return 0;
    State& s = S();
    std::lock_guard<std::mutex> lock(s.mutex);
    auto inserted = s.messageIds.emplace(Lower(name), s.nextMessageId);
    if (inserted.second)
        s.nextMessageId++;
    return inserted.first->second;
}

BOOL GetUpdateRect(HWND, LPRECT, BOOL) { return FALSE; }

HDC BeginPaint(HWND hWnd, LPPAINTSTRUCT paint)
{
    if (paint) {
        *paint = PAINTSTRUCT();
        GetClientRect(hWnd, &paint->rcPaint);
    }
    return NULL;
}

BOOL EndPaint(HWND, const PAINTSTRUCT*) { return TRUE; }

HCURSOR SetCursor(HCURSOR cursor)
{
    State& s = S();
    HCURSOR previous = s.cursor;
    s.cursor = cursor;
    if (VideoUp()) {
        // The engine draws its own pointer and passes NULL to hide the
        // system one; the arrow brings it back.
        if (cursor != NULL)
            platform::os_pointer::Release();
        if (cursor == NULL && !platform::os_pointer::Shown())
            SDL_HideCursor();
        else if (s.cursorCount >= 0)
            SDL_ShowCursor();
    }
    return previous;
}

HCURSOR LoadCursorA(HINSTANCE, LPCSTR name)
{
    return name == IDC_ARROW ? reinterpret_cast<HCURSOR>(&g_arrowCursor) : NULL;
}

// The pointer in the engine's screen coordinates: the window-relative mouse
// mapped onto the presented frame, clamped to it (or to the client area
// before the first frame) so the engine's edge scrolling still sees the
// edges when the pointer leaves the window or sits in a letterbox bar.
BOOL GetCursorPos(LPPOINT point)
{
    if (!point)
        return FALSE;
    point->x = 0;
    point->y = 0;
    if (platform::replay::Active()) {
        *point = platform::replay::Cursor();
        return TRUE;
    }
    // A running script's cursor is already in the engine's coordinates.
    if (platform::script::InjectedCursor(point))
        return TRUE;
    // The optional gamepad's virtual cursor, after the script's.
    if (platform::gamepad::VirtualCursor(point))
        return TRUE;
    WindowRecord* rec = S().current;
    if (!VideoUp() || !rec)
        return TRUE;
    float wx = 0.0f;
    float wy = 0.0f;
    SDL_GetMouseState(&wx, &wy);
    float fx = 0.0f;
    float fy = 0.0f;
    platform::present::WindowToFrame(wx, wy, &fx, &fy);
    int w = 0;
    int h = 0;
    if (!platform::present::FrameSize(&w, &h)) {
        WindowSize(rec->window, &w, &h);
        w = ToEngine(w);
        h = ToEngine(h);
    }
    point->x = std::clamp(static_cast<LONG>(std::floor(fx)), LONG(0), static_cast<LONG>(std::max(w - 1, 0)));
    point->y = std::clamp(static_cast<LONG>(std::floor(fy)), LONG(0), static_cast<LONG>(std::max(h - 1, 0)));
    return TRUE;
}

// Warps to a point in the engine's screen coordinates, within the window.
BOOL SetCursorPos(int x, int y)
{
    if (platform::replay::Active()) {
        platform::replay::SetCursor(x, y);
        return TRUE;
    }
    WindowRecord* rec = S().current;
    if (!VideoUp() || !rec)
        return FALSE;
    float wx = 0.0f;
    float wy = 0.0f;
    platform::present::FrameToWindow(static_cast<float>(x), static_cast<float>(y), &wx, &wy);
    SDL_WarpMouseInWindow(rec->window, wx, wy);
    return TRUE;
}

int ShowCursor(BOOL show)
{
    State& s = S();
    s.cursorCount += show ? 1 : -1;
    if (VideoUp()) {
        if (s.cursorCount >= 0)
            SDL_ShowCursor();
        else
            SDL_HideCursor();
    }
    return s.cursorCount;
}

SHORT GetAsyncKeyState(int vk)
{
    if (platform::replay::Active())
        return platform::replay::Key(vk);
    if (vk == VK_LBUTTON || vk == VK_RBUTTON)
        g_buttonPolls.fetch_add(1);
    SHORT injected = 0;
    if (platform::script::InjectedKey(vk, &injected))
        return injected;
    // The optional gamepad's synthetic state, after the script's (0x8000
    // down plus 0x0001 on the first read after the press). Merged with the
    // real input below: a pad adds input, it does not take the keyboard or
    // mouse away.
    SHORT pad = 0;
    const bool padActive = platform::gamepad::VirtualKeyState(vk, &pad);
    if (!VideoUp())
        return padActive ? pad : 0;
    const SHORT down = -32768; // 0x8000: the key is down now.

    SDL_MouseButtonFlags mask = 0;
    if (vk == VK_LBUTTON)
        mask = SDL_BUTTON_LMASK;
    else if (vk == VK_RBUTTON)
        mask = SDL_BUTTON_RMASK;
    else if (vk == VK_MBUTTON)
        mask = SDL_BUTTON_MMASK;
    // Bit 0: pressed since the last call for this key, as Win32 reports it.
    // The engine treats a state with it as a new press and 0x8000 alone as
    // a held key.
    const SHORT since = TakePressed(vk) ? SHORT(1) : SHORT(0);
    SHORT real = 0;
    if (mask != 0) {
        real = static_cast<SHORT>((!platform::options_panel::HasMouse() && !platform::journal_note::HasMouse() && (SDL_GetMouseState(nullptr, nullptr) & mask) ? down : 0) | since);
    } else {
        int count = 0;
        const bool* keys = SDL_GetKeyboardState(&count);
        auto pressed = [&](int sc) { return keys && sc > 0 && sc < count && keys[sc]; };
        bool isDown = false;
        switch (vk) {
        case VK_SHIFT:
            isDown = pressed(SDL_SCANCODE_LSHIFT) || pressed(SDL_SCANCODE_RSHIFT);
            break;
        case VK_CONTROL:
            isDown = pressed(SDL_SCANCODE_LCTRL) || pressed(SDL_SCANCODE_RCTRL);
            break;
        case VK_MENU:
            isDown = pressed(SDL_SCANCODE_LALT) || pressed(SDL_SCANCODE_RALT);
            break;
        case VK_RETURN:
            isDown = pressed(SDL_SCANCODE_RETURN) || pressed(SDL_SCANCODE_KP_ENTER);
            break;
        default:
            isDown = pressed(platform::window::ScancodeForVK(vk));
            break;
        }
        real = static_cast<SHORT>((isDown ? down : 0) | since);
    }
    if (!padActive)
        return real;
    return static_cast<SHORT>((real & down) | (pad & down) | ((real & 1) | (pad & 1)));
}

HKL GetKeyboardLayout(DWORD) { return reinterpret_cast<HKL>(static_cast<uintptr_t>(0x04090409)); }

int MessageBoxA(HWND hWnd, LPCSTR text, LPCSTR caption, UINT type)
{
    // First, whatever happens next: headless, a box shows nothing, and the
    // text is what the log needs.
    {
        char line[2048];
        platform::crash::FormatMessageBoxLine(caption, text, line, sizeof(line));
        std::fputs(line, stderr);
        std::fflush(stderr);
    }
    SDL_MessageBoxButtonData buttons[3] = {};
    int count = 0;
    auto add = [&](int id, const char* label) {
        buttons[count].buttonID = id;
        buttons[count].text = label;
        count++;
    };
    switch (type & 0x0Fu) {
    case MB_OKCANCEL:
        add(IDOK, "OK");
        add(IDCANCEL, "Cancel");
        break;
    case MB_YESNO:
        add(IDYES, "Yes");
        add(IDNO, "No");
        break;
    case MB_YESNOCANCEL:
        add(IDYES, "Yes");
        add(IDNO, "No");
        add(IDCANCEL, "Cancel");
        break;
    default:
        add(IDOK, "OK");
        break;
    }
    const int defaultId = buttons[0].buttonID;
    const int escapeId = buttons[count - 1].buttonID;
    // Headless, and always in the replay mode (as the recorder answers the
    // original's), the first button without showing anything.
    // Likewise under a script or a state dump: nobody is there to click.
    const char* script = std::getenv("IWD2R_SCRIPT");
    const char* dump = std::getenv("IWD2R_STATE_DUMP");
    if (Headless() || platform::replay::Active() || (script != nullptr && *script != '\0') || (dump != nullptr && *dump != '\0'))
        return defaultId;
    buttons[0].flags |= SDL_MESSAGEBOX_BUTTON_RETURNKEY_DEFAULT;
    buttons[count - 1].flags |= SDL_MESSAGEBOX_BUTTON_ESCAPEKEY_DEFAULT;

    SDL_MessageBoxData box = {};
    switch (type & 0xF0u) {
    case MB_ICONERROR:
        box.flags = SDL_MESSAGEBOX_ERROR;
        break;
    case MB_ICONWARNING:
        box.flags = SDL_MESSAGEBOX_WARNING;
        break;
    default:
        box.flags = SDL_MESSAGEBOX_INFORMATION;
        break;
    }
    WindowRecord* rec = Rec(hWnd);
    box.window = rec ? rec->window : nullptr;
    box.title = caption ? caption : "Error";
    box.message = text ? text : "";
    box.numbuttons = count;
    box.buttons = buttons;
    int chosen = -1;
    if (!SDL_ShowMessageBox(&box, &chosen))
        return IDOK;
    return chosen < 0 ? escapeId : chosen;
}

BOOL CloseWindow(HWND hWnd)
{
    WindowRecord* rec = Rec(hWnd);
    if (!rec)
        return FALSE;
    // iwd2r deviation: the engine's only caller is CChitin::OnAltTab, which
    // minimizes a fullscreen window when it loses focus, as the exclusive
    // display mode of 2002 required. Our fullscreen is a borderless window
    // over the desktop: minimizing it on alt-tab only makes it vanish and
    // fight for focus on the way back. Leave it in place (the engine still
    // pauses on WM_ACTIVATEAPP); a windowed game still minimizes.
    if (rec->window && (SDL_GetWindowFlags(rec->window) & SDL_WINDOW_FULLSCREEN))
        return TRUE;
    ShowWindow(hWnd, SW_MINIMIZE);
    return TRUE;
}

BOOL SystemParametersInfoA(UINT action, UINT, LPVOID value, UINT)
{
    switch (action) {
    case SPI_GETKEYBOARDDELAY:
    case SPI_GETKEYBOARDSPEED:
    case SPI_GETWHEELSCROLLLINES:
    case SPI_GETSCREENSAVEACTIVE:
    case SPI_GETWORKAREA:
        if (!value)
            return FALSE;
        break;
    default:
        break;
    }
    switch (action) {
    case SPI_GETKEYBOARDDELAY:
        *static_cast<int*>(value) = platform::input_settings::kKeyboardDelay;
        return TRUE;
    case SPI_GETKEYBOARDSPEED:
        *static_cast<int*>(value) = platform::input_settings::kKeyboardSpeed;
        return TRUE;
    case SPI_GETWHEELSCROLLLINES:
        *static_cast<UINT*>(value) = platform::input_settings::kWheelScrollLines;
        return TRUE;
    case SPI_GETSCREENSAVEACTIVE:
        *static_cast<BOOL*>(value) = TRUE;
        return TRUE;
    case SPI_SETSCREENSAVEACTIVE:
        return TRUE;
    case SPI_GETWORKAREA: {
        RECT* work = static_cast<RECT*>(value);
        work->left = 0;
        work->top = 0;
        work->right = GetSystemMetrics(SM_CXFULLSCREEN);
        work->bottom = GetSystemMetrics(SM_CYFULLSCREEN);
        return TRUE;
    }
    default:
        return FALSE;
    }
}

UINT GetDoubleClickTime() { return platform::input_settings::kDoubleClickTime; }

HWND FindWindowA(LPCSTR, LPCSTR) { return NULL; }
