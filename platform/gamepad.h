// Internal: optional local SDL3 gamepad support (issue #384, P1 and P2).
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
//                         (on a menu screen: cancel, like B)
//   Start                 pause (Space)
//   Left stick            tactical: move the virtual cursor; drive: move the
//                         party leader (clicks the ground ahead of the leader);
//                         menu: move the focus ring; open wheel: pick an entry;
//                         dialog: pick an option
//   Right stick / D-pad   pan the camera (the engine's arrow keys); on a menu
//                         the D-pad moves the focus ring and the right stick
//                         moves a free pointer (maps, sliders, lists) until
//                         the focus is moved again
//   A                     tactical: left click; drive: activate the target;
//                         menu: click the focused control's centre (or the
//                         free pointer); dialog: confirm the picked option
//   B                     right click (on a menu screen: cancel, Escape)
//   X                     character record (R)
//   Y                     inventory (I)
//   L1 / R1               previous / next party member (held briefly so the
//                         L1+R1 chord is not lost to one arriving first)
//   L1 + R1 together      tap H, the engine's own Clean HUD toggle
//   LT / RT               zoom out / in (mouse wheel)
//   LS click (hold)       quick-action radial wheel; release confirms
//   RS click (hold)       screen radial wheel; release confirms
//
// In drive mode a cone in front of the leader (the direction the left stick
// pushes, else the leader's facing) picks the nearest interactable (door,
// container, ground loot, travel/info trigger, or a non-party sprite); the
// virtual cursor sits on it and A clicks it. Targets come from the engine's
// read side (src/ControllerSources.cpp). P2 draws the highlight ring and
// prompt, the menu focus ring and the radial wheels as a text::Overlay
// (platform/gamepad_overlay.h); on a non-world screen the active panels'
// focusable controls form the focus table that the stick and D-pad walk, and
// while a world conversation waits for a reply the cursor jumps to the first
// visible option, and stepping to an option scrolled out of view scrolls the
// dialog text through the display's own page scroll.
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
    TravelTrigger, // EXIT: a trigger that leaves the area
    InfoTrigger, // LOOK: a trigger that shows its description
    Npc,
    Loot };

// The radial wheels: held with the stick click (LS quick actions, RS screens),
// the left stick picks an entry, releasing confirms it. Pure entry tables.
enum class Wheel { None,
    QuickAction,
    Screen };

struct WheelItem {
    const char* label;
    int vk; // Win32 virtual-key code injected on release (0 for none)
};

int WheelCount(Wheel wheel);
WheelItem WheelEntry(Wheel wheel, int index);
// The entry a stick direction highlights on a wheel of count entries (0 at
// the top, clockwise), or -1 when the stick is within threshold of centre.
int SelectWheelItem(int count, float x, float y, float threshold = 0.4f);

// A focusable control on the active screen's panel, in engine screen pixels.
// panelId and controlId are the engine's CUIPanel::m_nID and
// CUIControlBase::m_nID, so the focus stays on the same control when the list
// shifts as a control becomes enabled or disabled. The sentinel 0xFFFFFFFF
// marks a rectangle without ids (pure mapping tests).
struct ControlRect {
    int x = 0;
    int y = 0;
    int width = 0;
    int height = 0;
    uint32_t panelId = 0xFFFFFFFFu;
    uint32_t controlId = 0xFFFFFFFFu;
    // For a dialog option: the display row its first line is on, -1 for the
    // Continue / End Dialog button (always on screen).
    int row = -1;
};

// The next control in direction (dx, dy), one of -1, 0 or 1 each, from the
// current one; when current is below 0 the walk starts at (originX, originY).
// The nearest control ahead wins, off-axis ones penalised; stays on current
// (or -1) when nothing lies that way. Pure.
int MoveFocus(const std::vector<ControlRect>& controls, int current, int dx, int dy, int originX, int originY);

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
    // The active non-world screen's focusable controls (engine screen
    // pixels); menu focus navigation runs only with a non-empty table and
    // never on the world screen, whose pad behaviour stays P1's. menuId
    // changes with the screen, resetting the focused control.
    std::vector<ControlRect> controls;
    uint64_t menuId = 0;
    // The world screen's conversation options while the engine waits for a
    // reply: the numbered player replies in display order, including those
    // scrolled out of view, followed by the Continue / End Dialog button
    // when one is active (empty when no dialog is up). dialogId changes with
    // the entry, resetting the picked option.
    std::vector<ControlRect> dialogOptions;
    uint64_t dialogId = 0;
    bool dialogActive = false;
    // The dialog text display's scroll window: the first visible row
    // (CUIControlTextDisplay::field_5A), the number of visible rows
    // (field_A6A) and the total row count. An option whose row is outside
    // [dialogTopRow, dialogTopRow + dialogVisibleRows) is off screen.
    int dialogTopRow = 0;
    int dialogVisibleRows = 0;
    int dialogRowCount = 0;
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
    // A held camera pan key: report a fresh press on every engine input poll
    // so the view scrolls continuously while the stick or D-pad is held.
    bool repeat = false;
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
    // Menu focus navigation: focused control index, -1 when none (or while
    // the right stick's free pointer is active).
    int focus = -1;
    // Dialog option picked this frame (index into World::dialogOptions), or
    // -1 when no dialog is up.
    int dialogOption = -1;
    // Dialog text scroll this frame in rows: positive scrolls down (later
    // rows, CUIControlTextDisplay::OnPageDown), negative up.
    int dialogScroll = 0;
    // The radial wheel held open this frame and its highlighted entry (-1
    // until the stick picks one).
    Wheel radial = Wheel::None;
    int wheelSelection = -1;
};

// What the controller overlay producer draws this frame: the drive-mode
// target highlight, the menu focus ring and the radial wheels. Filled from
// the mapping output and the world by platform::gamepad::Step.
struct OverlayView {
    bool active = false;
    bool hasTarget = false;
    int targetX = 0;
    int targetY = 0;
    TargetKind targetKind = TargetKind::Npc;
    bool hasFocus = false;
    int focusX = 0;
    int focusY = 0;
    int focusWidth = 0;
    int focusHeight = 0;
    Wheel wheel = Wheel::None;
    int wheelSelection = -1;
};

// A copy of the overlay view last published (main thread writes, the
// presenter reads).
void OverlayViewSnapshot(OverlayView* out);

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
    int focusIndex_ = -1;
    uint32_t focusPanelId_ = 0xFFFFFFFFu;
    uint32_t focusControlId_ = 0xFFFFFFFFu;
    bool menuPointer_ = false;
    uint64_t lastMenuId_ = 0;
    bool menuWasActive_ = false;
    int focusStickDir_ = 0;
    float focusRepeatMs_ = 0.0f;
    int dialogIndex_ = -1;
    uint64_t lastDialogId_ = 0;
    bool dialogWasActive_ = false;
    int dialogStickDir_ = 0;
    float dialogRepeatMs_ = 0.0f;
    // L1/R1: one shoulder waits kShoulderWindowMs for the other so the
    // chord is not lost to a button arriving a few frames first; a released
    // shoulder acts at once, a held one after the window. A pending value of
    // -1 means no action is waiting for that shoulder.
    float pendingLbMs_ = -1.0f;
    float pendingRbMs_ = -1.0f;
    bool shoulderChord_ = false;
    Wheel openWheel_ = Wheel::None;
    int wheelSelection_ = -1;
};

// The engine's read side (src/ControllerSources.cpp). Called on the engine's
// AI thread by SampleWorld, with out->wantTargets already set.
using WorldReader = void (*)(World* world);
// Returns the reader set before. This and SetDialogScroller write a plain
// pointer the AI thread reads: call them only while that thread is not
// running (ControllerSources.cpp does during static initialization).
WorldReader SetWorldReader(WorldReader reader);
// Applies a dialog text scroll (Output::dialogScroll) through the engine's
// text display scroll. Called on the AI thread by SampleWorld.
using DialogScroller = void (*)(int rows);
void SetDialogScroller(DialogScroller scroller);

// Called by the engine on its AI thread at the end of each AI update, the one
// place where the party, the area's objects, the panels and the dialog's
// lines cannot be changed or freed meanwhile: applies the dialog scroll asked
// for since the last call, reads the world and keeps a copy for the main
// thread's Pump. A no-op while no pad is in use.
void SampleWorld();
// The AI thread shows a loading screen: what was read is no longer on the
// screen. Pump has no world until the next SampleWorld.
void ForgetWorld();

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
// 0x0001 on the first read after the press, or 0x0001 on every read for a
// held camera pan key (Key::repeat). True only while a pad is active. The
// fresh bit is consumed by the read, as Win32's is.
bool VirtualKeyState(int vk, SHORT* state);

// Tests only: advances one frame from pad with an explicit world, as Pump
// does from SDL. A no-op when not Enabled(). Leaves the published virtual
// input for VirtualCursor/VirtualKeyState.
void StepTest(const PadState& pad, float dt, const World& world);

// Tests only: fills world from the engine's reader (when registered), with
// wantTargets set to targets. False when no reader is registered.
bool ReadWorldTest(World* world, bool targets);

}
