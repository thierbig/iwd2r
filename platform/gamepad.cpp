#define NOMINMAX
#include "platform/gamepad.h"

#include "platform/present.h"
#include "platform/replay.h"
#include "platform/window.h"

#include <SDL3/SDL.h>

#include <algorithm>
#include <array>
#include <atomic>
#include <cctype>
#include <chrono>
#include <cmath>
#include <cstring>
#include <mutex>
#include <string>
#include <utility>
#include <vector>

namespace platform::gamepad {

namespace {

    constexpr float kPi = 3.14159265358979323846f;
    constexpr float kTapMs = 110.0f;
    constexpr float kClickMs = 90.0f;
    constexpr float kMoveStep = 180.0f;
    constexpr float kMoveIntervalMs = 300.0f;
    constexpr float kWheelRate = 4.0f; // notches per second at full trigger
    constexpr float kMaxFrameSeconds = 0.1f;
    // One shoulder waits this long for the other before acting on its own.
    constexpr float kShoulderWindowMs = 80.0f;

    float Clamp(float v, float lo, float hi)
    {
        return v < lo ? lo : (v > hi ? hi : v);
    }

    float StickAxis(int16_t raw)
    {
        const float v = Clamp(static_cast<float>(raw) / 32767.0f, -1.0f, 1.0f);
        const float a = std::fabs(v);
        if (a <= kStickDeadzone)
            return 0.0f;
        const float scaled = (a - kStickDeadzone) / (1.0f - kStickDeadzone);
        return v < 0.0f ? -scaled : scaled;
    }

    float TriggerAxis(int16_t raw)
    {
        const float v = Clamp(static_cast<float>(raw) / 32767.0f, 0.0f, 1.0f);
        if (v <= kTriggerDeadzone)
            return 0.0f;
        return (v - kTriggerDeadzone) / (1.0f - kTriggerDeadzone);
    }

    bool Rising(bool now, bool before) { return now && !before; }

    // The engine's camera pan key for a direction vector (screen axes, right
    // and down positive): one of the arrow keys or the diagonal numpad keys
    // whose m_nKeyScrollState is the matching of the eight directions.
    int PanKey(float x, float y)
    {
        if (x == 0.0f && y == 0.0f)
            return 0;
        const float angle = std::atan2(y, x); // -pi..pi, 0 east
        // Sectors: east, south-east, south, south-west, west, north-west,
        // north, north-east.
        static const int kKeys[8] = {
            VK_RIGHT, VK_NUMPAD3, VK_DOWN, VK_NUMPAD1,
            VK_LEFT, VK_NUMPAD7, VK_UP, VK_NUMPAD9
        };
        int sector = static_cast<int>(std::lround(angle / (kPi / 4.0f)));
        sector = ((sector % 8) + 8) % 8;
        return kKeys[sector];
    }

    // CGameSprite's 16-step direction (0 south, 4 west, 8 north, 12 east) for
    // a screen-axis vector.
    int DirectionFromVector(float x, float y)
    {
        if (x == 0.0f && y == 0.0f)
            return 0;
        const float angle = std::atan2(-x, y);
        int dir = static_cast<int>(std::lround(angle / (kPi / 8.0f)));
        dir = ((dir % 16) + 16) % 16;
        return dir;
    }

    struct Runtime {
        // Published to the engine's input thread (GetCursorPos /
        // GetAsyncKeyState). The main thread writes, the AI thread reads.
        std::atomic<bool> active { false };
        // True while the pad owns the pointer (a stick or button was used
        // since the mouse last moved); see Mapper::Update and MouseMoved.
        std::atomic<bool> cursorOwned { false };
        std::atomic<int> cursorX { 0 };
        std::atomic<int> cursorY { 0 };
        // Per virtual key: bit 0 down, bit 1 pressed since the last read,
        // bit 2 repeat (a fresh press on every read while held).
        std::array<std::atomic<unsigned char>, 256> keys;
        // Main thread only.
        std::vector<int> lastDown;
        Mapper mapper;
        WorldReader reader = nullptr;
        DialogScroller dialogScroller = nullptr;
        // The world as the AI thread last read it (SampleWorld); haveSample is
        // false from ForgetWorld to the next one. Both under sampleMutex.
        std::mutex sampleMutex;
        World sample;
        bool haveSample = false;
        // What the main thread asks of the next SampleWorld.
        std::atomic<bool> wantTargets { false };
        std::atomic<int> dialogScroll { 0 };
        SDL_Gamepad* pad = nullptr;
        bool haveClock = false;
        std::chrono::steady_clock::time_point last;
        std::chrono::steady_clock::time_point nextScan;
        // What the overlay producer draws this frame (main thread writes,
        // presenter reads under the mutex).
        std::mutex overlayMutex;
        OverlayView overlay;

        Runtime()
        {
            for (auto& key : keys)
                key.store(0);
        }
    };

    Runtime& R()
    {
        static Runtime runtime;
        return runtime;
    }

    // The screen alone, before the engine's reader fills in the rest.
    World EmptyWorld()
    {
        const SIZE screen = platform::present::ScreenSize();
        World world;
        world.width = std::max(1, static_cast<int>(screen.cx));
        world.height = std::max(1, static_cast<int>(screen.cy));
        world.view = { 0, 0, world.width, world.height };
        return world;
    }

    void PublishInactive()
    {
        Runtime& r = R();
        // Cleared first: a SampleWorld under way must not store its copy after
        // ForgetWorld.
        if (r.active.exchange(false)) {
            // The pad is gone: a wheel it held open, a tap or a held button
            // must not count as let go when it is back. The mode stays.
            const Mode mode = r.mapper.mode();
            r.mapper.Reset();
            r.mapper.setMode(mode);
            r.dialogScroll.store(0);
            ForgetWorld();
        }
        r.cursorOwned.store(false);
        for (const int vk : r.lastDown)
            r.keys[static_cast<size_t>(vk)].store(0);
        r.lastDown.clear();
        {
            const std::lock_guard<std::mutex> lock(r.overlayMutex);
            r.overlay = OverlayView();
        }
    }

    void PublishOverlay(const World& world, const Output& out)
    {
        OverlayView view;
        view.active = out.active;
        if (out.mode == Mode::Drive && out.target >= 0 && out.target < static_cast<int>(world.targets.size())) {
            const Target& target = world.targets[static_cast<size_t>(out.target)];
            if (target.inView) {
                view.hasTarget = true;
                view.targetX = target.screenX;
                view.targetY = target.screenY;
                view.targetKind = target.kind;
            }
        }
        if (out.focus >= 0 && out.focus < static_cast<int>(world.controls.size())) {
            const ControlRect& control = world.controls[static_cast<size_t>(out.focus)];
            view.hasFocus = true;
            view.focusX = control.x;
            view.focusY = control.y;
            view.focusWidth = control.width;
            view.focusHeight = control.height;
        }
        if (out.radial != Wheel::None) {
            view.wheel = out.radial;
            view.wheelSelection = out.wheelSelection;
        }
        Runtime& r = R();
        const std::lock_guard<std::mutex> lock(r.overlayMutex);
        r.overlay = view;
    }

    void Publish(const Output& out)
    {
        Runtime& r = R();
        r.cursorX.store(out.cursorX);
        r.cursorY.store(out.cursorY);
        r.cursorOwned.store(out.cursorOwned);
        bool now[256] = {};
        bool repeat[256] = {};
        for (const Key& key : out.keys) {
            if (key.down && key.vk > 0 && key.vk < 256) {
                now[key.vk] = true;
                if (key.repeat)
                    repeat[key.vk] = true;
            }
        }
        for (const int vk : r.lastDown) {
            if (!now[vk])
                r.keys[static_cast<size_t>(vk)].store(0);
        }
        r.lastDown.clear();
        for (int vk = 1; vk < 256; ++vk) {
            if (!now[vk])
                continue;
            std::atomic<unsigned char>& slot = r.keys[static_cast<size_t>(vk)];
            if (repeat[vk]) {
                // A held camera pan key reads as a fresh press on every poll
                // (see VirtualKeyState): the engine's own repeat waits for the
                // keyboard delay and would stop a synthetic key from panning.
                slot.store(5);
            } else if ((slot.load() & 1) == 0) {
                // Only a new press writes; a key already down needs no store,
                // so the input thread's clear of the fresh bit cannot be undone.
                slot.store(3);
            }
            r.lastDown.push_back(vk);
        }
        r.active.store(true);
    }

    void EnqueueWheel(const Output& out)
    {
        if (out.wheel == 0)
            return;
        const short delta = static_cast<short>(out.wheel * 120);
        platform::window::EnqueueMessage(WM_MOUSEWHEEL,
            static_cast<WPARAM>(static_cast<DWORD>(static_cast<WORD>(delta)) << 16),
            MAKELONG(out.cursorX, out.cursorY));
    }

    void Step(const PadState& pad, bool connected, float dt, bool haveWorld, const World& testWorld)
    {
        Runtime& r = R();
        if (!connected) {
            PublishInactive();
            return;
        }
        World world;
        if (haveWorld) {
            world = testWorld;
        } else {
            const std::lock_guard<std::mutex> lock(r.sampleMutex);
            if (r.haveSample) {
                world = r.sample;
            } else {
                world = EmptyWorld();
                world.worldActive = false;
            }
        }
        const Output out = r.mapper.Update(pad, dt, world);
        r.wantTargets.store(r.mapper.mode() == Mode::Drive);
        r.dialogScroll.fetch_add(out.dialogScroll);
        PublishOverlay(world, out);
        Publish(out);
        EnqueueWheel(out);
    }

    bool PollSdl(PadState* out)
    {
        Runtime& r = R();
        if (!SDL_WasInit(SDL_INIT_GAMEPAD)) {
            if (!SDL_InitSubSystem(SDL_INIT_GAMEPAD))
                return false;
        }
        if (!r.pad) {
            // Look for a pad at most twice a second: the window pump runs far
            // more often than a controller is plugged in.
            const auto now = std::chrono::steady_clock::now();
            if (now < r.nextScan)
                return false;
            r.nextScan = now + std::chrono::milliseconds(500);
            int count = 0;
            SDL_JoystickID* ids = SDL_GetGamepads(&count);
            if (ids) {
                for (int i = 0; i < count; ++i) {
                    if (!SDL_IsGamepad(ids[i]))
                        continue;
                    r.pad = SDL_OpenGamepad(ids[i]);
                    if (r.pad)
                        break;
                }
                SDL_free(ids);
            }
        }
        if (!r.pad)
            return false;
        if (!SDL_GamepadConnected(r.pad)) {
            SDL_CloseGamepad(r.pad);
            r.pad = nullptr;
            return false;
        }
        *out = Normalize(
            SDL_GetGamepadAxis(r.pad, SDL_GAMEPAD_AXIS_LEFTX),
            SDL_GetGamepadAxis(r.pad, SDL_GAMEPAD_AXIS_LEFTY),
            SDL_GetGamepadAxis(r.pad, SDL_GAMEPAD_AXIS_RIGHTX),
            SDL_GetGamepadAxis(r.pad, SDL_GAMEPAD_AXIS_RIGHTY),
            SDL_GetGamepadAxis(r.pad, SDL_GAMEPAD_AXIS_LEFT_TRIGGER),
            SDL_GetGamepadAxis(r.pad, SDL_GAMEPAD_AXIS_RIGHT_TRIGGER));
        out->a = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_SOUTH);
        out->b = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_EAST);
        out->x = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_WEST);
        out->y = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_NORTH);
        out->lb = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_LEFT_SHOULDER);
        out->rb = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_RIGHT_SHOULDER);
        out->back = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_BACK);
        out->start = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_START);
        out->ls = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_LEFT_STICK);
        out->rs = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_RIGHT_STICK);
        out->dpadUp = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_DPAD_UP);
        out->dpadDown = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_DPAD_DOWN);
        out->dpadLeft = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_DPAD_LEFT);
        out->dpadRight = SDL_GetGamepadButton(r.pad, SDL_GAMEPAD_BUTTON_DPAD_RIGHT);
        return true;
    }

    std::atomic<bool> g_enabled { false };

}

PadState Normalize(int16_t lx, int16_t ly, int16_t rx, int16_t ry, int16_t lt, int16_t rt)
{
    PadState state;
    state.lx = StickAxis(lx);
    state.ly = StickAxis(ly);
    state.rx = StickAxis(rx);
    state.ry = StickAxis(ry);
    state.lt = TriggerAxis(lt);
    state.rt = TriggerAxis(rt);
    return state;
}

bool ParseEnabled(const char* text, bool* enabled)
{
    if (enabled)
        *enabled = false;
    if (!text)
        return false;
    std::string value(text);
    while (!value.empty() && std::isspace(static_cast<unsigned char>(value.front())))
        value.erase(value.begin());
    while (!value.empty() && std::isspace(static_cast<unsigned char>(value.back())))
        value.pop_back();
    for (char& c : value)
        c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    if (value.empty())
        return false;
    if (value == "on" || value == "1" || value == "true" || value == "yes") {
        if (enabled)
            *enabled = true;
        return true;
    }
    if (value == "off" || value == "0" || value == "false" || value == "no")
        return true;
    return false;
}

void SetEnabled(bool enabled)
{
    g_enabled.store(enabled);
    Runtime& r = R();
    if (!enabled) {
        PublishInactive();
        r.mapper.Reset();
    }
}

bool Enabled() { return g_enabled.load(); }

WorldReader SetWorldReader(WorldReader reader) { return std::exchange(R().reader, reader); }

void SetDialogScroller(DialogScroller scroller) { R().dialogScroller = scroller; }

void OverlayViewSnapshot(OverlayView* out)
{
    if (!out)
        return;
    Runtime& r = R();
    const std::lock_guard<std::mutex> lock(r.overlayMutex);
    *out = r.overlay;
}

namespace {
    const WheelItem kQuickActions[] = {
        { "PAUSE", VK_SPACE },
        { "REST", 'Z' },
        { "SPECIAL", 'V' },
        { "DIALOG", 'D' },
        { "FORMATION", 'F' },
        { "QUICK SAVE", 'Q' },
        // The engine polls VK_OEM_PLUS (the '=' key), not the character 0x3D.
        { "SELECT ALL", VK_OEM_PLUS },
        { "TOGGLE AI", 'A' },
    };
    const WheelItem kScreens[] = {
        { "INVENTORY", 'I' },
        { "CHARACTER", 'R' },
        { "JOURNAL", 'J' },
        { "MAP", 'M' },
        { "SPELLBOOK", 'S' },
        { "OPTIONS", 'O' },
        { "RETURN", 'G' },
    };
}

int WheelCount(Wheel wheel)
{
    switch (wheel) {
    case Wheel::QuickAction:
        return static_cast<int>(sizeof(kQuickActions) / sizeof(kQuickActions[0]));
    case Wheel::Screen:
        return static_cast<int>(sizeof(kScreens) / sizeof(kScreens[0]));
    default:
        return 0;
    }
}

WheelItem WheelEntry(Wheel wheel, int index)
{
    const int count = WheelCount(wheel);
    if (index < 0 || index >= count)
        return { "", 0 };
    return wheel == Wheel::QuickAction ? kQuickActions[index] : kScreens[index];
}

int SelectWheelItem(int count, float x, float y, float threshold)
{
    if (count <= 0)
        return -1;
    if (std::sqrt(x * x + y * y) < threshold)
        return -1;
    const float angle = std::atan2(x, -y); // clockwise from the top
    const float sector = 2.0f * kPi / static_cast<float>(count);
    int index = static_cast<int>(std::lround(angle / sector));
    index = ((index % count) + count) % count;
    return index;
}

int MoveFocus(const std::vector<ControlRect>& controls, int current, int dx, int dy, int originX, int originY)
{
    const double len = std::sqrt(static_cast<double>(dx) * dx + static_cast<double>(dy) * dy);
    if (len <= 0.0 || controls.empty())
        return current;
    if (current >= static_cast<int>(controls.size()))
        current = -1;
    double rx = originX;
    double ry = originY;
    if (current >= 0) {
        const ControlRect& from = controls[static_cast<size_t>(current)];
        rx = from.x + from.width * 0.5;
        ry = from.y + from.height * 0.5;
    }
    const double ux = dx / len;
    const double uy = dy / len;
    int best = current;
    double bestScore = 1e300;
    for (size_t i = 0; i < controls.size(); ++i) {
        if (static_cast<int>(i) == current)
            continue;
        const ControlRect& c = controls[i];
        const double ex = c.x + c.width * 0.5 - rx;
        const double ey = c.y + c.height * 0.5 - ry;
        const double primary = ex * ux + ey * uy;
        if (primary <= 0.5)
            continue;
        const double perpendicular = std::fabs(ex * uy - ey * ux);
        const double score = primary + perpendicular * 2.0;
        if (score < bestScore) {
            best = static_cast<int>(i);
            bestScore = score;
        }
    }
    return best;
}

int SelectTarget(const World& world, int facingDirection, int maxRange, float coneDegrees, int nearRadius)
{
    if (!world.hasLeader || world.targets.empty())
        return -1;
    const float step = kPi / 8.0f;
    const float dir = static_cast<float>(((facingDirection % 16) + 16) % 16);
    const float fx = -std::sin(dir * step);
    const float fy = std::cos(dir * step);
    const float coneCos = std::cos(coneDegrees * kPi / 180.0f);
    int best = -1;
    double bestScore = 0.0;
    for (size_t i = 0; i < world.targets.size(); ++i) {
        const Target& t = world.targets[i];
        if (!t.inView)
            continue;
        const double dx = static_cast<double>(t.x - world.leaderX);
        const double dy = static_cast<double>(t.y - world.leaderY);
        const double dist = std::sqrt(dx * dx + dy * dy);
        if (dist > maxRange)
            continue;
        const double cosAngle = dist > 0.0 ? (dx * fx + dy * fy) / dist : 1.0;
        double score = dist;
        if (cosAngle < coneCos) {
            if (dist > nearRadius)
                continue;
            score += nearRadius;
        }
        score += (1.0 - cosAngle) * dist * 0.5;
        if (t.kind == TargetKind::TravelTrigger || t.kind == TargetKind::InfoTrigger)
            score += 40.0;
        if (best < 0 || score < bestScore) {
            best = static_cast<int>(i);
            bestScore = score;
        }
    }
    return best;
}

void Mapper::Reset()
{
    mode_ = Mode::Tactical;
    initialized_ = false;
    ownsPointer_ = false;
    cursorX_ = 0.0f;
    cursorY_ = 0.0f;
    prev_ = PadState();
    std::memset(tapMs_, 0, sizeof(tapMs_));
    movePulseMs_ = 0.0f;
    wheelAccum_ = 0.0f;
    focusIndex_ = -1;
    focusPanelId_ = 0xFFFFFFFFu;
    focusControlId_ = 0xFFFFFFFFu;
    menuPointer_ = false;
    lastMenuId_ = 0;
    menuWasActive_ = false;
    focusStickDir_ = 0;
    focusRepeatMs_ = 0.0f;
    dialogIndex_ = -1;
    lastDialogId_ = 0;
    dialogWasActive_ = false;
    dialogStickDir_ = 0;
    dialogRepeatMs_ = 0.0f;
    pendingLbMs_ = -1.0f;
    pendingRbMs_ = -1.0f;
    shoulderChord_ = false;
    openWheel_ = Wheel::None;
    wheelSelection_ = -1;
}

Mode Mapper::mode() const { return mode_; }

void Mapper::setMode(Mode mode) { mode_ = mode; }

void Mapper::ReleasePointer() { ownsPointer_ = false; }

Output Mapper::Update(const PadState& pad, float dt, const World& world)
{
    Output out;
    out.active = true;
    if (!initialized_) {
        cursorX_ = static_cast<float>(world.width) / 2.0f;
        cursorY_ = static_cast<float>(world.height) / 2.0f;
        initialized_ = true;
    }
    if (dt < 0.0f)
        dt = 0.0f;
    const float dtMs = dt * 1000.0f;

    auto tap = [&](int vk) {
        if (vk <= 0 || vk >= 256)
            return;
        const float value = vk == VK_LBUTTON || vk == VK_RBUTTON ? kClickMs : kTapMs;
        tapMs_[vk] = std::max(tapMs_[vk], value);
    };

    // The last device that moved owns the pointer: any stick or button
    // takes it for the pad until the real mouse moves (MouseMoved).
    const bool padUsed = pad.lx != 0.0f || pad.ly != 0.0f || pad.rx != 0.0f || pad.ry != 0.0f
        || pad.lt != 0.0f || pad.rt != 0.0f || pad.a || pad.b || pad.x || pad.y
        || pad.lb || pad.rb || pad.back || pad.start || pad.ls || pad.rs
        || pad.dpadUp || pad.dpadDown || pad.dpadLeft || pad.dpadRight;
    if (padUsed)
        ownsPointer_ = true;

    // Menu focus navigation runs on a non-world screen with a focus table;
    // the world screen's pad behaviour is P1's and does not use it.
    const bool menuNav = !world.worldActive && !world.controls.empty();
    // While the world screen waits for a dialog reply the cursor sits on the
    // option lines instead of the world.
    const bool dialogUp = world.dialogActive && !world.dialogOptions.empty();

    // Mode and the buttons both modes share. On a menu screen Back cancels
    // instead of switching modes.
    if (Rising(pad.back, prev_.back) && !menuNav)
        mode_ = mode_ == Mode::Tactical ? Mode::Drive : Mode::Tactical;
    // Drive mode only acts while the world screen is the active engine; on
    // any other screen the pad behaves as in tactical mode.
    const Mode activeMode = mode_ == Mode::Drive && !world.worldActive ? Mode::Tactical : mode_;
    out.mode = activeMode;

    // Radial wheels: hold LS (quick actions) or RS (screens); the left stick
    // picks, releasing confirms. While one is open nothing else acts.
    if (openWheel_ == Wheel::None) {
        if (Rising(pad.ls, prev_.ls)) {
            openWheel_ = Wheel::QuickAction;
            wheelSelection_ = -1;
        } else if (Rising(pad.rs, prev_.rs)) {
            openWheel_ = Wheel::Screen;
            wheelSelection_ = -1;
        }
    }
    const bool wheelBusy = openWheel_ != Wheel::None;
    if (wheelBusy) {
        const bool held = openWheel_ == Wheel::QuickAction ? pad.ls : pad.rs;
        const int count = WheelCount(openWheel_);
        const int picked = SelectWheelItem(count, pad.lx, pad.ly);
        if (picked >= 0)
            wheelSelection_ = picked;
        if (held) {
            out.radial = openWheel_;
            out.wheelSelection = wheelSelection_;
        } else {
            if (wheelSelection_ >= 0) {
                const WheelItem item = WheelEntry(openWheel_, wheelSelection_);
                if (item.vk != 0)
                    tap(item.vk);
            }
            openWheel_ = Wheel::None;
            wheelSelection_ = -1;
        }
    }

    auto firePartyCycle = [&](bool forward) {
        if (world.partySize <= 1 || world.leaderIndex < 0 || world.leaderIndex >= world.partySize)
            return;
        const int next = forward
            ? (world.leaderIndex + 1) % world.partySize
            : (world.leaderIndex + world.partySize - 1) % world.partySize;
        tap('1' + next);
    };

    int panKey = 0;
    if (!wheelBusy) {
        // L1/R1: wait kShoulderWindowMs for both shoulders before a single
        // one acts, so a few frames' skew between L1 and R1 is not a party
        // cycle before the Clean HUD chord. A released shoulder acts at once.
        const bool lbRising = Rising(pad.lb, prev_.lb);
        const bool rbRising = Rising(pad.rb, prev_.rb);
        if (!pad.lb && !pad.rb)
            shoulderChord_ = false;
        if (!shoulderChord_) {
            if (lbRising)
                pendingLbMs_ = kShoulderWindowMs;
            if (rbRising)
                pendingRbMs_ = kShoulderWindowMs;
            if (pad.lb && pad.rb && pendingLbMs_ >= 0.0f && pendingRbMs_ >= 0.0f) {
                if (world.worldActive)
                    tap('H');
                pendingLbMs_ = -1.0f;
                pendingRbMs_ = -1.0f;
                shoulderChord_ = true;
            }
        }
        if (pendingLbMs_ >= 0.0f) {
            if (!pad.lb) {
                firePartyCycle(false);
                pendingLbMs_ = -1.0f;
            } else {
                pendingLbMs_ -= dtMs;
                if (pendingLbMs_ <= 0.0f) {
                    firePartyCycle(false);
                    pendingLbMs_ = -1.0f;
                }
            }
        }
        if (pendingRbMs_ >= 0.0f) {
            if (!pad.rb) {
                firePartyCycle(true);
                pendingRbMs_ = -1.0f;
            } else {
                pendingRbMs_ -= dtMs;
                if (pendingRbMs_ <= 0.0f) {
                    firePartyCycle(true);
                    pendingRbMs_ = -1.0f;
                }
            }
        }

        if (Rising(pad.start, prev_.start))
            tap(VK_SPACE);
        if (Rising(pad.x, prev_.x))
            tap('R');
        if (Rising(pad.y, prev_.y))
            tap('I');
        if (menuNav) {
            if (Rising(pad.b, prev_.b))
                tap(VK_ESCAPE);
            if (Rising(pad.back, prev_.back))
                tap(VK_ESCAPE);
        } else if (Rising(pad.b, prev_.b)) {
            tap(VK_RBUTTON);
        }

        // LT/RT: zoom through the engine's mouse wheel.
        const float wheelDir = pad.rt - pad.lt;
        if (wheelDir != 0.0f) {
            wheelAccum_ += wheelDir * kWheelRate * dt;
            while (wheelAccum_ >= 1.0f) {
                out.wheel++;
                wheelAccum_ -= 1.0f;
            }
            while (wheelAccum_ <= -1.0f) {
                out.wheel--;
                wheelAccum_ += 1.0f;
            }
        } else {
            wheelAccum_ = 0.0f;
        }

        if (dialogUp) {
            const bool dialogReset = !dialogWasActive_ || world.dialogId != lastDialogId_;
            if (dialogReset) {
                lastDialogId_ = world.dialogId;
                dialogIndex_ = 0;
                dialogStickDir_ = 0;
                dialogRepeatMs_ = 0.0f;
                ownsPointer_ = true;
            }
            dialogWasActive_ = true;
            menuWasActive_ = false;
            focusIndex_ = -1;
            focusStickDir_ = 0;
            focusRepeatMs_ = 0.0f;

            const int count = static_cast<int>(world.dialogOptions.size());
            if (dialogIndex_ < 0 || dialogIndex_ >= count)
                dialogIndex_ = 0;

            // A numbered reply is on screen when its first row lies in the
            // display's visible window; the Continue / End Dialog button
            // (row -1) always is.
            auto optionVisible = [&](int index) {
                const ControlRect& option = world.dialogOptions[static_cast<size_t>(index)];
                if (option.row < 0)
                    return true;
                if (world.dialogVisibleRows <= 0)
                    return false;
                return option.row >= world.dialogTopRow
                    && option.row < world.dialogTopRow + world.dialogVisibleRows;
            };
            // Rows to scroll the dialog text to bring the option on screen:
            // positive down (OnPageDown), negative up (OnPageUp), bounded by
            // the display's last page.
            auto scrollToOption = [&](int index) {
                const ControlRect& option = world.dialogOptions[static_cast<size_t>(index)];
                if (option.row < 0 || world.dialogVisibleRows <= 0)
                    return 0;
                const int top = world.dialogTopRow;
                const int visible = world.dialogVisibleRows;
                int maxTop = world.dialogRowCount - visible;
                if (maxTop < 0)
                    maxTop = 0;
                int newTop = top;
                if (option.row < top)
                    newTop = option.row;
                else if (option.row >= top + visible)
                    newTop = option.row - visible + 1;
                newTop = std::min(std::max(newTop, 0), maxTop);
                return newTop - top;
            };

            int scroll = 0;
            if (dialogReset) {
                // Start on the first option that is on screen, like the old
                // jump to the first visible reply row.
                int first = 0;
                for (int i = 0; i < count; ++i) {
                    if (optionVisible(i)) {
                        first = i;
                        break;
                    }
                }
                dialogIndex_ = first;
                scroll = scrollToOption(dialogIndex_);
            }

            int step = 0;
            if (Rising(pad.dpadDown, prev_.dpadDown)) {
                step = 1;
            } else if (Rising(pad.dpadUp, prev_.dpadUp)) {
                step = -1;
            }
            if (step != 0) {
                dialogStickDir_ = 0;
                dialogRepeatMs_ = 0.0f;
            } else {
                int dir = 0;
                if (pad.ly >= 0.5f)
                    dir = 1;
                else if (pad.ly <= -0.5f)
                    dir = -1;
                if (dir != 0) {
                    if (dir != dialogStickDir_) {
                        dialogStickDir_ = dir;
                        dialogRepeatMs_ = 350.0f;
                        step = dir;
                    } else {
                        dialogRepeatMs_ -= dtMs;
                        if (dialogRepeatMs_ <= 0.0f) {
                            dialogRepeatMs_ = 150.0f;
                            step = dir;
                        }
                    }
                } else {
                    dialogStickDir_ = 0;
                    dialogRepeatMs_ = 0.0f;
                }
            }
            if (step != 0) {
                const int next = std::min(std::max(dialogIndex_ + step, 0), count - 1);
                if (next != dialogIndex_) {
                    dialogIndex_ = next;
                    ownsPointer_ = true;
                    scroll = scrollToOption(dialogIndex_);
                }
            }
            const ControlRect& option = world.dialogOptions[static_cast<size_t>(dialogIndex_)];
            // The read side recomputes the row's rectangle on the next frame
            // with the new top row; place the cursor where it will be now.
            const float scrolledY = option.y - static_cast<float>(scroll * option.height);
            cursorX_ = option.x + option.width * 0.5f;
            cursorY_ = scrolledY + option.height * 0.5f;
            out.dialogOption = dialogIndex_;
            out.dialogScroll = scroll;
            out.focus = -1;
            if (Rising(pad.a, prev_.a))
                tap(VK_LBUTTON);
            // The right stick still pans the camera behind the dialog; the
            // D-pad and left stick pick the options.
            panKey = PanKey(pad.rx, pad.ry);
        } else if (menuNav) {
            dialogWasActive_ = false;
            dialogIndex_ = -1;
            dialogStickDir_ = 0;
            dialogRepeatMs_ = 0.0f;

            auto storeFocus = [&](int index) {
                focusIndex_ = index;
                if (index >= 0 && index < static_cast<int>(world.controls.size())) {
                    const ControlRect& control = world.controls[static_cast<size_t>(index)];
                    focusPanelId_ = control.panelId;
                    focusControlId_ = control.controlId;
                } else {
                    focusPanelId_ = 0xFFFFFFFFu;
                    focusControlId_ = 0xFFFFFFFFu;
                }
            };
            auto resolveFocus = [&]() {
                if (world.controls.empty()) {
                    storeFocus(-1);
                    return;
                }
                const bool hasIds = focusPanelId_ != 0xFFFFFFFFu || focusControlId_ != 0xFFFFFFFFu;
                if (hasIds) {
                    for (size_t i = 0; i < world.controls.size(); ++i) {
                        if (world.controls[i].panelId == focusPanelId_ && world.controls[i].controlId == focusControlId_) {
                            focusIndex_ = static_cast<int>(i);
                            return;
                        }
                    }
                }
                if (focusIndex_ < 0)
                    focusIndex_ = 0;
                if (focusIndex_ >= static_cast<int>(world.controls.size()))
                    focusIndex_ = static_cast<int>(world.controls.size()) - 1;
                storeFocus(focusIndex_);
            };

            if (!menuWasActive_ || world.menuId != lastMenuId_) {
                lastMenuId_ = world.menuId;
                storeFocus(0);
                menuPointer_ = false;
                focusStickDir_ = 0;
                focusRepeatMs_ = 0.0f;
            }
            menuWasActive_ = true;
            resolveFocus();

            int dx = 0;
            int dy = 0;
            bool move = false;
            if (Rising(pad.dpadRight, prev_.dpadRight)) {
                dx = 1;
                move = true;
            } else if (Rising(pad.dpadLeft, prev_.dpadLeft)) {
                dx = -1;
                move = true;
            } else if (Rising(pad.dpadDown, prev_.dpadDown)) {
                dy = 1;
                move = true;
            } else if (Rising(pad.dpadUp, prev_.dpadUp)) {
                dy = -1;
                move = true;
            }
            if (move) {
                focusStickDir_ = 0;
                focusRepeatMs_ = 0.0f;
            } else {
                if (pad.lx >= 0.5f || pad.lx <= -0.5f)
                    dx = pad.lx > 0.0f ? 1 : -1;
                if (pad.ly >= 0.5f || pad.ly <= -0.5f)
                    dy = pad.ly > 0.0f ? 1 : -1;
                if (dx != 0 && dy != 0) {
                    if (std::fabs(pad.lx) >= std::fabs(pad.ly))
                        dy = 0;
                    else
                        dx = 0;
                }
                if (dx != 0 || dy != 0) {
                    const int code = dx * 4 + dy;
                    if (code != focusStickDir_) {
                        focusStickDir_ = code;
                        focusRepeatMs_ = 350.0f;
                        move = true;
                    } else {
                        focusRepeatMs_ -= dtMs;
                        if (focusRepeatMs_ <= 0.0f) {
                            focusRepeatMs_ = 150.0f;
                            move = true;
                        }
                    }
                } else {
                    focusStickDir_ = 0;
                    focusRepeatMs_ = 0.0f;
                }
            }
            if (move && (dx != 0 || dy != 0)) {
                int next = MoveFocus(world.controls, focusIndex_, dx, dy, world.width / 2, world.height / 2);
                if (next < 0 || next >= static_cast<int>(world.controls.size()))
                    next = 0;
                storeFocus(next);
                menuPointer_ = false;
            }

            // The right stick moves a free pointer on the menu screens (the
            // world and area maps are one big button each, and sliders, scroll
            // bars and text lists are not buttons): A clicks there until the
            // focus is moved again by the D-pad or left stick.
            if (pad.rx != 0.0f || pad.ry != 0.0f) {
                cursorX_ += pad.rx * static_cast<float>(world.width) * dt;
                cursorY_ += pad.ry * static_cast<float>(world.height) * dt;
                cursorX_ = Clamp(cursorX_, 0.0f, static_cast<float>(std::max(world.width - 1, 0)));
                cursorY_ = Clamp(cursorY_, 0.0f, static_cast<float>(std::max(world.height - 1, 0)));
                menuPointer_ = true;
            }
            out.focus = menuPointer_ ? -1 : focusIndex_;
            if (!menuPointer_ && focusIndex_ >= 0 && focusIndex_ < static_cast<int>(world.controls.size())) {
                const ControlRect& control = world.controls[static_cast<size_t>(focusIndex_)];
                cursorX_ = control.x + control.width * 0.5f;
                cursorY_ = control.y + control.height * 0.5f;
            }
            if (Rising(pad.a, prev_.a))
                tap(VK_LBUTTON);
        } else {
            menuWasActive_ = false;
            focusIndex_ = -1;
            focusPanelId_ = 0xFFFFFFFFu;
            focusControlId_ = 0xFFFFFFFFu;
            menuPointer_ = false;
            focusStickDir_ = 0;
            focusRepeatMs_ = 0.0f;
            dialogWasActive_ = false;
            dialogIndex_ = -1;
            dialogStickDir_ = 0;
            dialogRepeatMs_ = 0.0f;

            // Camera pan: right stick when deflected, else the d-pad.
            panKey = PanKey(pad.rx, pad.ry);
            if (panKey == 0) {
                const float dx = (pad.dpadRight ? 1.0f : 0.0f) - (pad.dpadLeft ? 1.0f : 0.0f);
                const float dy = (pad.dpadDown ? 1.0f : 0.0f) - (pad.dpadUp ? 1.0f : 0.0f);
                panKey = PanKey(dx, dy);
            }

            int target = -1;
            if (activeMode == Mode::Tactical) {
                cursorX_ += pad.lx * static_cast<float>(world.width) * dt;
                cursorY_ += pad.ly * static_cast<float>(world.height) * dt;
                cursorX_ = Clamp(cursorX_, 0.0f, static_cast<float>(std::max(world.width - 1, 0)));
                cursorY_ = Clamp(cursorY_, 0.0f, static_cast<float>(std::max(world.height - 1, 0)));
                if (Rising(pad.a, prev_.a))
                    tap(VK_LBUTTON);
            } else {
                int facing = world.facing;
                if (pad.lx != 0.0f || pad.ly != 0.0f)
                    facing = DirectionFromVector(pad.lx, pad.ly);
                target = SelectTarget(world, facing);
                out.target = target;
                bool placed = false;
                if (Rising(pad.a, prev_.a) && target >= 0) {
                    const Target& t = world.targets[static_cast<size_t>(target)];
                    cursorX_ = static_cast<float>(t.screenX);
                    cursorY_ = static_cast<float>(t.screenY);
                    tap(VK_LBUTTON);
                    placed = true;
                }
                const float mag = std::sqrt(pad.lx * pad.lx + pad.ly * pad.ly);
                if (mag > 0.0f && world.hasLeaderScreen && !placed) {
                    float destX = static_cast<float>(world.leaderScreenX) + pad.lx * kMoveStep;
                    float destY = static_cast<float>(world.leaderScreenY) + pad.ly * kMoveStep;
                    destX = Clamp(destX, static_cast<float>(world.view.left), static_cast<float>(std::max(world.view.right - 1, world.view.left)));
                    destY = Clamp(destY, static_cast<float>(world.view.top), static_cast<float>(std::max(world.view.bottom - 1, world.view.top)));
                    if (movePulseMs_ <= 0.0f) {
                        tap(VK_LBUTTON);
                        movePulseMs_ = kMoveIntervalMs;
                    }
                    cursorX_ = destX;
                    cursorY_ = destY;
                    placed = true;
                } else if (mag == 0.0f) {
                    movePulseMs_ = 0.0f;
                }
                if (!placed) {
                    if (target >= 0) {
                        const Target& t = world.targets[static_cast<size_t>(target)];
                        cursorX_ = static_cast<float>(t.screenX);
                        cursorY_ = static_cast<float>(t.screenY);
                    } else if (world.hasLeaderScreen) {
                        cursorX_ = static_cast<float>(world.leaderScreenX);
                        cursorY_ = static_cast<float>(world.leaderScreenY);
                    }
                }
                if (movePulseMs_ > 0.0f)
                    movePulseMs_ = std::max(0.0f, movePulseMs_ - dtMs);
            }
        }
    }
    cursorX_ = Clamp(cursorX_, 0.0f, static_cast<float>(std::max(world.width - 1, 0)));
    cursorY_ = Clamp(cursorY_, 0.0f, static_cast<float>(std::max(world.height - 1, 0)));

    // Held and tapped keys for this frame.
    bool emitted[256] = {};
    auto emit = [&](int vk, bool repeat = false) {
        if (vk <= 0 || vk >= 256 || emitted[vk])
            return;
        emitted[vk] = true;
        Key key;
        key.vk = vk;
        key.down = true;
        key.repeat = repeat;
        out.keys.push_back(key);
    };
    emit(panKey, true);
    for (int vk = 0; vk < 256; ++vk) {
        if (tapMs_[vk] > 0.0f)
            emit(vk);
    }
    for (int vk = 0; vk < 256; ++vk) {
        if (tapMs_[vk] > 0.0f)
            tapMs_[vk] = std::max(0.0f, tapMs_[vk] - dtMs);
    }

    out.cursorX = static_cast<int>(std::lround(cursorX_));
    out.cursorY = static_cast<int>(std::lround(cursorY_));
    out.cursorOwned = ownsPointer_;
    prev_ = pad;
    return out;
}

void SampleWorld()
{
    Runtime& r = R();
    if (!r.active.load())
        return;
    const int scroll = r.dialogScroll.exchange(0);
    if (scroll != 0 && r.dialogScroller)
        r.dialogScroller(scroll);
    World world = EmptyWorld();
    world.wantTargets = r.wantTargets.load();
    if (r.reader)
        r.reader(&world);
    const std::lock_guard<std::mutex> lock(r.sampleMutex);
    if (!r.active.load())
        return; // unplugged during the read
    r.sample = std::move(world);
    r.haveSample = true;
}

void ForgetWorld()
{
    Runtime& r = R();
    const std::lock_guard<std::mutex> lock(r.sampleMutex);
    r.haveSample = false;
}

void Pump()
{
    Runtime& r = R();
    if (!g_enabled.load()) {
        if (r.active.load())
            PublishInactive();
        return;
    }
    if (platform::replay::Active()) {
        PublishInactive();
        return;
    }
    const auto now = std::chrono::steady_clock::now();
    float dt = 0.0f;
    if (r.haveClock)
        dt = std::chrono::duration<float>(now - r.last).count();
    r.haveClock = true;
    r.last = now;
    dt = Clamp(dt, 0.0f, kMaxFrameSeconds);
    PadState pad;
    const bool connected = PollSdl(&pad);
    Step(pad, connected, dt, false, World());
}

void StepTest(const PadState& pad, float dt, const World& world)
{
    if (!g_enabled.load())
        return;
    Step(pad, true, dt, true, world);
}

bool ReadWorldTest(World* world, bool targets)
{
    Runtime& r = R();
    if (!world || !r.reader)
        return false;
    world->wantTargets = targets;
    r.reader(world);
    return true;
}

void MouseMoved()
{
    Runtime& r = R();
    r.mapper.ReleasePointer();
    r.cursorOwned.store(false);
}

bool VirtualCursor(POINT* point)
{
    Runtime& r = R();
    if (!point || !r.active.load() || !r.cursorOwned.load())
        return false;
    point->x = r.cursorX.load();
    point->y = r.cursorY.load();
    return true;
}

bool VirtualKeyState(int vk, SHORT* state)
{
    Runtime& r = R();
    if (!state || !r.active.load() || vk <= 0 || vk >= 256)
        return false;
    std::atomic<unsigned char>& slot = r.keys[static_cast<size_t>(vk)];
    unsigned char cur = slot.load();
    if ((cur & 4) != 0) {
        // A held camera pan key: every poll is a fresh press without the down
        // bit, which resets the engine's repeat counter each tick and makes
        // its virtual-key loop report the arrow key on every AI update.
        *state = 1;
        return true;
    }
    bool fresh = false;
    while ((cur & 2) != 0) {
        const unsigned char next = static_cast<unsigned char>(cur & ~2u);
        if (slot.compare_exchange_weak(cur, next)) {
            fresh = true;
            cur = next;
            break;
        }
    }
    if ((cur & 2) != 0)
        fresh = true;
    SHORT value = 0;
    if ((cur & 1) != 0)
        value = static_cast<SHORT>(value | 0x8000);
    if (fresh)
        value = static_cast<SHORT>(value | 1);
    *state = value;
    return true;
}

}
