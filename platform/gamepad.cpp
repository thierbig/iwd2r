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
#include <string>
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
        // Per virtual key: bit 0 down, bit 1 pressed since the last read.
        std::array<std::atomic<unsigned char>, 256> keys;
        // Main thread only.
        std::vector<int> lastDown;
        Mapper mapper;
        WorldReader reader = nullptr;
        SDL_Gamepad* pad = nullptr;
        bool haveClock = false;
        std::chrono::steady_clock::time_point last;
        std::chrono::steady_clock::time_point nextScan;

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

    void PublishInactive()
    {
        Runtime& r = R();
        r.active.store(false);
        r.cursorOwned.store(false);
        r.mapper.ReleasePointer();
        for (const int vk : r.lastDown)
            r.keys[static_cast<size_t>(vk)].store(0);
        r.lastDown.clear();
    }

    void Publish(const Output& out)
    {
        Runtime& r = R();
        r.cursorX.store(out.cursorX);
        r.cursorY.store(out.cursorY);
        r.cursorOwned.store(out.cursorOwned);
        bool now[256] = {};
        for (const Key& key : out.keys) {
            if (key.down && key.vk > 0 && key.vk < 256)
                now[key.vk] = true;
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
            // Only a new press writes; a key already down needs no store, so
            // the input thread's clear of the fresh bit cannot be undone.
            if ((slot.load() & 1) == 0)
                slot.store(3);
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
            const SIZE screen = platform::present::ScreenSize();
            world.width = std::max(1, static_cast<int>(screen.cx));
            world.height = std::max(1, static_cast<int>(screen.cy));
            world.view = { 0, 0, world.width, world.height };
            if (r.reader) {
                world.wantTargets = r.mapper.mode() == Mode::Drive;
                r.reader(&world);
            }
        }
        const Output out = r.mapper.Update(pad, dt, world);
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

void SetWorldReader(WorldReader reader) { R().reader = reader; }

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
        if (t.kind == TargetKind::Trigger)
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

    // Mode and the buttons both modes share.
    if (Rising(pad.back, prev_.back))
        mode_ = mode_ == Mode::Tactical ? Mode::Drive : Mode::Tactical;
    // Drive mode only acts while the world screen is the active engine; on
    // any other screen the pad behaves as in tactical mode.
    const Mode activeMode = mode_ == Mode::Drive && !world.worldActive ? Mode::Tactical : mode_;
    out.mode = activeMode;
    if (Rising(pad.start, prev_.start))
        tap(VK_SPACE);
    if (Rising(pad.x, prev_.x))
        tap('R');
    if (Rising(pad.y, prev_.y))
        tap('I');
    if (Rising(pad.b, prev_.b))
        tap(VK_RBUTTON);
    if (world.partySize > 1 && world.leaderIndex >= 0 && world.leaderIndex < world.partySize) {
        if (Rising(pad.lb, prev_.lb)) {
            const int next = (world.leaderIndex + world.partySize - 1) % world.partySize;
            tap('1' + next);
        }
        if (Rising(pad.rb, prev_.rb)) {
            const int next = (world.leaderIndex + 1) % world.partySize;
            tap('1' + next);
        }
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

    // Camera pan: right stick when deflected, else the d-pad.
    int panKey = PanKey(pad.rx, pad.ry);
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
    cursorX_ = Clamp(cursorX_, 0.0f, static_cast<float>(std::max(world.width - 1, 0)));
    cursorY_ = Clamp(cursorY_, 0.0f, static_cast<float>(std::max(world.height - 1, 0)));

    // Held and tapped keys for this frame.
    bool emitted[256] = {};
    auto emit = [&](int vk) {
        if (vk <= 0 || vk >= 256 || emitted[vk])
            return;
        emitted[vk] = true;
        Key key;
        key.vk = vk;
        key.down = true;
        out.keys.push_back(key);
    };
    emit(panKey);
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
