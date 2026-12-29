// Internal: optional local SDL3 gamepad support (issue #384, P1).
//
// Off by default: [Program Options] Controller=on in icewind2.ini turns it on
// (src/main.cpp). SDL3 is already fetched for the window shim, so there is no
// new dependency and no build option.
//
// The engine still reads its input only through GetCursorPos and
// GetAsyncKeyState (platform/window.cpp, on the AI thread). A pad connected
// while the controller is on publishes a virtual cursor and synthetic key and
// mouse-button states there, after the replay and script checks; the real
// mouse and keyboard keep working, and with Controller=off or no pad
// connected nothing here is visible to the engine. Nothing runs in the replay
// mode (platform/replay.h).
//
// Mapping (see docs/running.md):
//   Back/Select           switch between tactical cursor and drive mode
//   Start                 pause (Space)
//   Left stick            tactical: move the virtual cursor; drive: move the
//                         party leader (clicks the ground ahead of the leader)
//   Right stick / D-pad   pan the camera (the engine's arrow keys)
//   A                     tactical: left click; drive: activate the target
//   B                     right click
//   X                     character record (R)
//   Y                     inventory (I)
//   L1 / R1               previous / next party member
//   LT / RT               zoom out / in (mouse wheel)
//
// In drive mode a cone in front of the leader (the direction the left stick
// pushes, else the leader's facing) picks the nearest interactable (door,
// container, ground loot, trigger, or a non-party sprite); the virtual cursor
// sits on it and A clicks it. Targets come from the engine's read side
// (src/ControllerSources.cpp). P1 selects and activates the target; drawing a
// highlight ring over it is the P2 overlay work.
#pragma once

#include "compat/win_types.h"

#include <cstdint>
#include <vector>

namespace platform::gamepad {

// One poll of a pad, normalized: sticks in -1..1 (right and down positive,
// deadzone already applied); triggers 0..1 (deadzone applied); buttons down.
struct PadState {
    float lx = 0.0f;
    float ly = 0.0f;
    float rx = 0.0f;
    float ry = 0.0f;
    float lt = 0.0f;
    float rt = 0.0f;
    bool a = false;
    bool b = false;
    bool x = false;
    bool y = false;
    bool lb = false;
    bool rb = false;
    bool back = false;
    bool start = false;
    bool ls = false;
    bool rs = false;
    bool dpadUp = false;
    bool dpadDown = false;
    bool dpadLeft = false;
    bool dpadRight = false;
};

constexpr float kStickDeadzone = 0.25f;
constexpr float kTriggerDeadzone = 0.20f;

// SDL's raw axis readings (sticks -32768..32767, triggers 0..32767) as a
// PadState: sticks rescaled outside kStickDeadzone, triggers outside
// kTriggerDeadzone. Pure.
PadState Normalize(int16_t lx, int16_t ly, int16_t rx, int16_t ry, int16_t lt, int16_t rt);

// [Program Options] Controller: on, 1 or true; off, 0 or false
// (case-insensitive). False (and *enabled = false) for anything else.
bool ParseEnabled(const char* text, bool* enabled);

// Turns the controller on or off. Set once from src/main.cpp before the
// engine starts; tests may flip it between cases.
void SetEnabled(bool enabled);
bool Enabled();

enum class Mode { Tactical,
    Drive };

enum class TargetKind { Door,
    Container,
    Trigger,
    Npc,
    Loot };

// One interactable the drive-mode cone can pick (world position and its
// engine screen position, when in view).
struct Target {
    TargetKind kind = TargetKind::Npc;
    int x = 0;
    int y = 0;
    int screenX = 0;
    int screenY = 0;
    bool inView = false;
};

// The part of the engine screen (in engine pixels) the world view takes.
struct View {
    int left = 0;
    int top = 0;
    int right = 800;
    int bottom = 600;
};

// What the mapping reads from the game: engine screen size, the party, the
// leader and (drive mode) the nearby interactables. The engine fills it
// through the WorldReader registered from src/ControllerSources.cpp.
struct World {
    int width = 800;
    int height = 600;
    View view;
    int partySize = 0;
    // Portrait slot of the party leader, 0..partySize-1, or -1.
    int leaderIndex = -1;
    bool hasLeader = false;
    int leaderX = 0;
    int leaderY = 0;
    bool hasLeaderScreen = false;
    int leaderScreenX = 0;
    int leaderScreenY = 0;
    // CGameSprite::m_nDirection, 0..15 (0 south, 4 west, 8 north, 12 east).
    int facing = 0;
    // True when the world screen (CScreenWorld) is the engine's active
    // screen. The reader sets it; drive mode only acts while it is true, and
    // on any other screen the pad behaves as in tactical mode. Default true
    // so pure mapping tests need not fill it in.
    bool worldActive = true;
    // True when the runtime asked for targets (drive mode). The reader skips
    // the area walk otherwise.
    bool wantTargets = false;
    std::vector<Target> targets;
};

// The drive-mode cone: the best target within maxRange of the leader and
// coneDegrees either side of facingDirection (a 16-step game direction), or
// otherwise one within nearRadius (an adjacent door or container). Triggers
// are penalised so a real object in front wins. Index into world.targets, or
// -1. Pure.
int SelectTarget(const World& world, int facingDirection, int maxRange = 220, float coneDegrees = 75.0f, int nearRadius = 56);

// One synthetic key or mouse button for this frame, in Win32 virtual-key
// codes (VK_LBUTTON, VK_RBUTTON, VK_SPACE, 'R', 'I', '1'..'6', arrow and
// numpad keys for camera pan).
struct Key {
    int vk = 0;
    bool down = false;
};

struct Output {
    bool active = false;
    Mode mode = Mode::Tactical;
    int cursorX = 0;
    int cursorY = 0;
    bool cursorOwned = false;
    std::vector<Key> keys;
    // Highlighted drive-mode target (index into World::targets), -1 if none.
    int target = -1;
    // Mouse-wheel notches this frame: positive zooms in, negative out.
    int wheel = 0;
};

// The pure mapping: pad state and world in, virtual input out. No SDL, no
// engine. dt is in seconds.
class Mapper {
public:
    void Reset();
    Mode mode() const;
    void setMode(Mode mode);
    // The real mouse moved: the pad gives the pointer back until a stick or
    // button is used again.
    void ReleasePointer();
    Output Update(const PadState& pad, float dt, const World& world);

private:
    Mode mode_ = Mode::Tactical;
    bool initialized_ = false;
    bool ownsPointer_ = false;
    float cursorX_ = 0.0f;
    float cursorY_ = 0.0f;
    PadState prev_;
    float tapMs_[256] = {};
    float movePulseMs_ = 0.0f;
    float wheelAccum_ = 0.0f;
};

// The engine's read side (src/ControllerSources.cpp). Called on the main
// thread while pumping the window, with out->wantTargets already set.
using WorldReader = void (*)(World* world);
void SetWorldReader(WorldReader reader);

// Polls SDL and advances the controller. Called from platform::window::
// PumpEvents on the main thread; a no-op unless Enabled() and not in the
// replay mode.
void Pump();

// The real mouse moved (or was clicked): the last device that moved owns the
// pointer, so the mouse takes it back from the pad until a stick or button
// on the pad is used again. Called on the main thread from platform/window.
void MouseMoved();

// The virtual cursor read by platform/window.cpp's GetCursorPos (AI thread).
// False when no pad is active or the mouse owns the pointer, so the real
// mouse is used. When true, *point is the pad's cursor; the pad owns the
// pointer.
bool VirtualCursor(POINT* point);

// The synthetic state of vk read by GetAsyncKeyState: 0x8000 while down plus
// 0x0001 on the first read after the press. True only while a pad is active.
// The fresh bit is consumed by the read, as Win32's is.
bool VirtualKeyState(int vk, SHORT* state);

// Tests only: advances one frame from pad with an explicit world, as Pump
// does from SDL. A no-op when not Enabled(). Leaves the published virtual
// input for VirtualCursor/VirtualKeyState.
void StepTest(const PadState& pad, float dt, const World& world);

// Tests only: fills world from the engine's reader (when registered), with
// wantTargets set to targets. False when no reader is registered.
bool ReadWorldTest(World* world, bool targets);

}
