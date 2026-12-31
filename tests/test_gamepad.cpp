#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CBaldurChitin.h"
#include "CBaldurEngine.h"
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CGameDoor.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CGameTrigger.h"
#include "CInfGame.h"
#include "CScreenOptions.h"
#include "CScreenWorld.h"
#include "CUIControlTextDisplay.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "engine_world.h"
#include "object_ids.h"
#include "platform/data_dir.h"
#include "platform/gamepad.h"
#include "platform/gamepad_overlay.h"
#include "platform/present.h"
#include "platform/text_overlay.h"
#include "platform/virtual_pad.h"
#include "platform/win32_api.h"
#include "platform/window.h"

#include <SDL3/SDL.h>

#include <chrono>
#include <cmath>
#include <cstdlib>
#include <string>
#include <thread>
#include <vector>

using platform::gamepad::ControlRect;
using platform::gamepad::Key;
using platform::gamepad::Mapper;
using platform::gamepad::Mode;
using platform::gamepad::Output;
using platform::gamepad::OverlayView;
using platform::gamepad::PadState;
using platform::gamepad::Target;
using platform::gamepad::TargetKind;
using platform::gamepad::Wheel;
using platform::gamepad::World;

namespace {

struct ControllerGuard {
    bool before = platform::gamepad::Enabled();
    ~ControllerGuard() { platform::gamepad::SetEnabled(before); }
};

// The engine's world reader is back when a case that used its own ends.
struct ReaderGuard {
    platform::gamepad::WorldReader before;
    explicit ReaderGuard(platform::gamepad::WorldReader reader)
        : before(platform::gamepad::SetWorldReader(reader))
    {
    }
    ~ReaderGuard() { platform::gamepad::SetWorldReader(before); }
};

bool HasKey(const Output& out, int vk)
{
    for (const Key& key : out.keys) {
        if (key.vk == vk && key.down)
            return true;
    }
    return false;
}

bool KeyRepeats(const Output& out, int vk)
{
    for (const Key& key : out.keys) {
        if (key.vk == vk && key.down)
            return key.repeat;
    }
    return false;
}

World BaseWorld()
{
    World world;
    world.width = 800;
    world.height = 600;
    world.view = { 0, 0, 800, 520 };
    world.partySize = 1;
    world.leaderIndex = 0;
    world.hasLeader = true;
    world.leaderX = 300;
    world.leaderY = 300;
    world.hasLeaderScreen = true;
    world.leaderScreenX = 400;
    world.leaderScreenY = 300;
    world.facing = 12; // east
    return world;
}

Target MakeTarget(TargetKind kind, int x, int y, int screenX, int screenY, bool inView = true)
{
    Target target;
    target.kind = kind;
    target.x = x;
    target.y = y;
    target.screenX = screenX;
    target.screenY = screenY;
    target.inView = inView;
    return target;
}

bool HasTargetAt(const World& world, TargetKind kind, const CPoint& pos)
{
    for (const Target& target : world.targets) {
        if (target.kind == kind && target.x == pos.x && target.y == pos.y)
            return true;
    }
    return false;
}

// The first object of `type` on one of the area's lists for which `accept`
// holds (the tests' lookup, as test_creature_render's FindObject).
template <class T, class F>
T* FindAreaObject(CGameArea* area, BYTE type, F accept)
{
    CGameObjectArray* objects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    for (ObjectIds list : ObjectIds::Sorted(area)) {
        while (list.HasNext()) {
            const LONG id = list.NextId();
            CGameObject* object = NULL;
            if (objects->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &object, INFINITE) == CGameObjectArray::SUCCESS) {
                objects->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
                if (object && object->GetObjectType() == type && accept(static_cast<T*>(object)))
                    return static_cast<T*>(object);
            }
        }
    }
    return NULL;
}

}

TEST_CASE("gamepad: normalized axes apply the stick and trigger deadzones", "[gamepad]")
{
    PadState neutral = platform::gamepad::Normalize(0, 0, 0, 0, 0, 0);
    CHECK(neutral.lx == 0.0f);
    CHECK(neutral.ly == 0.0f);
    CHECK(neutral.lt == 0.0f);
    CHECK(neutral.rt == 0.0f);

    // Inside the 0.25 stick deadzone: zero.
    PadState inside = platform::gamepad::Normalize(8000, -8000, 0, 0, 0, 0);
    CHECK(inside.lx == 0.0f);
    CHECK(inside.ly == 0.0f);

    // Full deflection is 1; half (16384) rescales from 0.25 to 0.75 ->
    // (0.5 - 0.25) / 0.75 = 1/3. Negative keeps its sign.
    const PadState half = platform::gamepad::Normalize(32767, -16384, 0, 0, 0, 0);
    CHECK(std::fabs(half.lx - 1.0f) < 1e-4f);
    CHECK(std::fabs(half.ly + 1.0f / 3.0f) < 1e-3f);

    // Triggers: 0.20 deadzone, 0..1 range. 0.5 -> 0.375; 32767 -> 1.
    const PadState triggers = platform::gamepad::Normalize(0, 0, 0, 0, 16384, 32767);
    CHECK(std::fabs(triggers.lt - 0.375f) < 1e-3f);
    CHECK(std::fabs(triggers.rt - 1.0f) < 1e-4f);
    const PadState lowTrigger = platform::gamepad::Normalize(0, 0, 0, 0, 3000, 0);
    CHECK(lowTrigger.lt == 0.0f);
}

TEST_CASE("gamepad: the Controller INI value parses on and off", "[gamepad]")
{
    bool enabled = true;
    CHECK(platform::gamepad::ParseEnabled("on", &enabled));
    CHECK(enabled);
    CHECK(platform::gamepad::ParseEnabled("ON", &enabled));
    CHECK(enabled);
    CHECK(platform::gamepad::ParseEnabled("1", &enabled));
    CHECK(enabled);
    CHECK(platform::gamepad::ParseEnabled("true", &enabled));
    CHECK(enabled);

    CHECK(platform::gamepad::ParseEnabled("off", &enabled));
    CHECK_FALSE(enabled);
    CHECK(platform::gamepad::ParseEnabled("0", &enabled));
    CHECK_FALSE(enabled);
    CHECK(platform::gamepad::ParseEnabled("false", &enabled));
    CHECK_FALSE(enabled);
    // "yes" is accepted as on (the key is documented as on/off; the aliases
    // are forgiving).
    CHECK(platform::gamepad::ParseEnabled("yes", &enabled));
    CHECK(enabled);

    CHECK_FALSE(platform::gamepad::ParseEnabled("maybe", &enabled));
    CHECK_FALSE(enabled);
    CHECK_FALSE(platform::gamepad::ParseEnabled("", &enabled));
    CHECK_FALSE(enabled);
}

TEST_CASE("gamepad: tactical mode moves the virtual cursor and clamps it", "[gamepad]")
{
    Mapper mapper;
    World world = BaseWorld();
    PadState pad;
    pad.lx = 1.0f;
    Output out = mapper.Update(pad, 0.1f, world);
    REQUIRE(out.active);
    CHECK(out.mode == Mode::Tactical);
    CHECK(out.cursorOwned);
    CHECK(out.cursorX == 480);
    CHECK(out.cursorY == 300);

    // Up-left diagonal: -80 and -60 in 0.1 s at 800x600.
    pad = PadState();
    pad.lx = -1.0f;
    pad.ly = -1.0f;
    out = mapper.Update(pad, 0.1f, world);
    CHECK(out.cursorX == 400);
    CHECK(out.cursorY == 240);

    // Keeps moving right until it hits the right edge.
    pad = PadState();
    pad.lx = 1.0f;
    for (int i = 0; i < 20; ++i)
        out = mapper.Update(pad, 0.1f, world);
    CHECK(out.cursorX == 799);
    CHECK(out.cursorY == 240);
}

TEST_CASE("gamepad: tactical clicks, hotkeys, party cycle, camera pan and zoom", "[gamepad]")
{
    Mapper mapper;
    World world = BaseWorld();
    world.partySize = 3;
    world.leaderIndex = 1;

    // A is a left click; held buttons do not click again until released and
    // pressed again, and the pulse is finite (90 ms).
    PadState pad;
    pad.a = true;
    Output out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, VK_LBUTTON));
    out = mapper.Update(pad, 0.05f, world);
    CHECK(HasKey(out, VK_LBUTTON));
    out = mapper.Update(pad, 0.05f, world);
    CHECK(HasKey(out, VK_LBUTTON)); // 24 ms of the 90 ms pulse left
    out = mapper.Update(pad, 0.05f, world);
    CHECK_FALSE(HasKey(out, VK_LBUTTON)); // pulse over while still held
    out = mapper.Update(pad, 0.05f, world);
    CHECK_FALSE(HasKey(out, VK_LBUTTON));
    pad.a = false;
    mapper.Update(pad, 0.016f, world);
    pad.a = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, VK_LBUTTON));

    // B, X, Y and Start map to right click, character record, inventory and
    // pause.
    Mapper hot;
    PadState p;
    p.b = true;
    CHECK(HasKey(hot.Update(p, 0.016f, world), VK_RBUTTON));
    p = PadState();
    p.x = true;
    CHECK(HasKey(hot.Update(p, 0.016f, world), 'R'));
    p = PadState();
    p.y = true;
    CHECK(HasKey(hot.Update(p, 0.016f, world), 'I'));
    p = PadState();
    p.start = true;
    CHECK(HasKey(hot.Update(p, 0.016f, world), VK_SPACE));

    // L1/R1 cycle the party by injecting the portrait's digit key ('1'+slot).
    // A single shoulder waits briefly for the chord; releasing it acts at
    // once, holding it past the window acts without waiting for release.
    Mapper cyc;
    p = PadState();
    p.lb = true;
    out = cyc.Update(p, 0.016f, world);
    CHECK_FALSE(HasKey(out, '1'));
    out = cyc.Update(PadState(), 0.016f, world);
    CHECK(HasKey(out, '1')); // leader slot 1 -> previous slot 0
    p = PadState();
    p.rb = true;
    out = cyc.Update(p, 0.016f, world);
    CHECK_FALSE(HasKey(out, '3'));
    out = cyc.Update(PadState(), 0.016f, world);
    CHECK(HasKey(out, '3')); // leader slot 1 -> next slot 2
    // Held alone past 80 ms it acts while still held, once, not on release.
    Mapper held;
    p = PadState();
    p.lb = true;
    out = held.Update(p, 0.05f, world);
    CHECK_FALSE(HasKey(out, '1'));
    out = held.Update(p, 0.05f, world); // 100 ms total
    CHECK(HasKey(out, '1'));
    out = held.Update(p, 0.12f, world); // much past the 110 ms tap pulse
    out = held.Update(p, 0.016f, world);
    CHECK_FALSE(HasKey(out, '1'));
    out = held.Update(PadState(), 0.016f, world);
    CHECK_FALSE(HasKey(out, '1'));
    // With one member there is nothing to cycle to.
    Mapper solo;
    p = PadState();
    p.rb = true;
    solo.Update(p, 0.016f, world);
    CHECK_FALSE(HasKey(solo.Update(PadState(), 0.016f, world), '1'));

    // Right stick pans the camera with the engine's scroll keys: east, then
    // the north-east diagonal (numpad 9). The held key repeats on every poll.
    Mapper pan;
    p = PadState();
    p.rx = 1.0f;
    out = pan.Update(p, 0.016f, world);
    CHECK(HasKey(out, VK_RIGHT));
    CHECK(KeyRepeats(out, VK_RIGHT));
    p = PadState();
    p.rx = 0.7f;
    p.ry = -0.7f;
    out = pan.Update(p, 0.016f, world);
    CHECK(HasKey(out, VK_NUMPAD9));
    // Off returns no pan key.
    out = pan.Update(PadState(), 0.016f, world);
    CHECK(out.keys.empty());

    // D-pad pans too.
    Mapper dpad;
    p = PadState();
    p.dpadUp = true;
    out = dpad.Update(p, 0.016f, world);
    CHECK(HasKey(out, VK_UP));
    CHECK(KeyRepeats(out, VK_UP));

    // RT/LT zoom through the mouse wheel: 4 notches per second at full tilt.
    Mapper zoom;
    p = PadState();
    p.rt = 1.0f;
    out = zoom.Update(p, 0.5f, world);
    CHECK(out.wheel == 2);
    p = PadState();
    p.lt = 1.0f;
    out = zoom.Update(p, 0.25f, world);
    CHECK(out.wheel == -1);
}

TEST_CASE("gamepad: Back toggles between tactical and drive mode", "[gamepad]")
{
    Mapper mapper;
    World world = BaseWorld();
    PadState pad;
    pad.back = true;
    Output out = mapper.Update(pad, 0.016f, world);
    CHECK(out.mode == Mode::Drive);
    CHECK(mapper.mode() == Mode::Drive);
    // Holding Back does not toggle back again.
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.mode == Mode::Drive);
    mapper.Update(PadState(), 0.016f, world);
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.mode == Mode::Tactical);
}

TEST_CASE("gamepad: the drive-mode cone selects the nearest interactable", "[gamepad]")
{
    World world = BaseWorld(); // leader at (300,300), facing east
    world.targets.push_back(MakeTarget(TargetKind::Container, 180, 300, 250, 300)); // west, far
    world.targets.push_back(MakeTarget(TargetKind::Door, 360, 300, 460, 300)); // east, 60 away
    world.targets.push_back(MakeTarget(TargetKind::Npc, 300, 200, 400, 200)); // north, 100 away

    // Facing east: the door wins (in the cone, 60 away).
    CHECK(platform::gamepad::SelectTarget(world, 12) == 1);
    // Facing west (4): the container at 120 away is in the cone and wins.
    CHECK(platform::gamepad::SelectTarget(world, 4) == 0);
    // Facing north (8): the npc wins.
    CHECK(platform::gamepad::SelectTarget(world, 8) == 2);
    // Facing south (0): nothing in the cone and nothing within 56 -> none.
    CHECK(platform::gamepad::SelectTarget(world, 0) == -1);

    // A target just behind the leader still counts within nearRadius.
    World near = BaseWorld();
    near.targets.push_back(MakeTarget(TargetKind::Door, 270, 300, 380, 300)); // 30 behind, west
    CHECK(platform::gamepad::SelectTarget(near, 12) == 0);

    // Out of view or out of range targets are skipped.
    World skipped = BaseWorld();
    skipped.targets.push_back(MakeTarget(TargetKind::Door, 310, 300, 410, 300, false));
    skipped.targets.push_back(MakeTarget(TargetKind::Door, 300, 100, 400, 100, true)); // 200 north, but facing east
    CHECK(platform::gamepad::SelectTarget(skipped, 12) == -1);

    // A travel trigger in front loses to a door slightly farther when close.
    World prefer = BaseWorld();
    prefer.targets.push_back(MakeTarget(TargetKind::TravelTrigger, 330, 300, 430, 300)); // 30 ahead
    prefer.targets.push_back(MakeTarget(TargetKind::Door, 360, 300, 460, 300)); // 60 ahead
    CHECK(platform::gamepad::SelectTarget(prefer, 12) == 1);
    // An info trigger is penalised the same way.
    World info = BaseWorld();
    info.targets.push_back(MakeTarget(TargetKind::InfoTrigger, 330, 300, 430, 300));
    info.targets.push_back(MakeTarget(TargetKind::Door, 360, 300, 460, 300));
    CHECK(platform::gamepad::SelectTarget(info, 12) == 1);
}

TEST_CASE("gamepad: drive mode moves the leader and activates the target", "[gamepad]")
{
    World world = BaseWorld();
    world.targets.push_back(MakeTarget(TargetKind::Door, 360, 300, 460, 300)); // east, screen (460,300)

    Mapper mapper;
    mapper.setMode(Mode::Drive);

    // Left stick right: clicks the ground 180 px ahead of the leader, clamped
    // to the view, and pulses again every 300 ms while held.
    PadState pad;
    pad.lx = 1.0f;
    Output out = mapper.Update(pad, 0.016f, world);
    CHECK(out.target == 0);
    CHECK(out.cursorX == 580);
    CHECK(out.cursorY == 300);
    CHECK(HasKey(out, VK_LBUTTON));

    // Simulate 0.6 s at 20 ms: the pulse ends, then another click fires about
    // every 300 ms.
    bool wasDown = HasKey(out, VK_LBUTTON);
    bool clickedAgain = false;
    bool sawUp = false;
    for (int i = 0; i < 30; ++i) {
        out = mapper.Update(pad, 0.02f, world);
        const bool down = HasKey(out, VK_LBUTTON);
        if (!down)
            sawUp = true;
        if (!wasDown && down && sawUp)
            clickedAgain = true;
        wasDown = down;
    }
    CHECK(sawUp);
    CHECK(clickedAgain);

    // Destination clamps to the view (leader at x=720 -> +180 hits right 799).
    World edge = BaseWorld();
    edge.leaderScreenX = 720;
    Mapper clamped;
    clamped.setMode(Mode::Drive);
    out = clamped.Update(pad, 0.016f, edge);
    CHECK(out.cursorX == 799);

    // With the stick centred the cursor sits on the highlighted target.
    Mapper idle;
    idle.setMode(Mode::Drive);
    out = idle.Update(PadState(), 0.016f, world);
    CHECK(out.target == 0);
    CHECK(out.cursorX == 460);
    CHECK(out.cursorY == 300);
    CHECK_FALSE(HasKey(out, VK_LBUTTON));

    // A activates it: the cursor goes to the target and left-clicks there.
    pad = PadState();
    pad.a = true;
    out = idle.Update(pad, 0.016f, world);
    CHECK(out.target == 0);
    CHECK(out.cursorX == 460);
    CHECK(out.cursorY == 300);
    CHECK(HasKey(out, VK_LBUTTON));
}

TEST_CASE("gamepad: drive mode only acts while the world screen is active", "[gamepad]")
{
    Mapper mapper;
    World world = BaseWorld(); // leader at (300,300), facing east
    world.worldActive = false; // e.g. the inventory or character record is up
    world.targets.push_back(MakeTarget(TargetKind::Door, 360, 300, 460, 300));
    mapper.setMode(Mode::Drive);

    // On another screen the pad behaves as in tactical mode: the left stick
    // moves the virtual cursor and A clicks where it sits, not the door.
    PadState pad;
    pad.lx = 1.0f;
    Output out = mapper.Update(pad, 0.1f, world);
    CHECK(out.mode == Mode::Tactical);
    CHECK(out.target == -1);
    CHECK(out.cursorX == 480);
    CHECK(out.cursorY == 300);

    pad = PadState();
    pad.a = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.mode == Mode::Tactical);
    CHECK(out.target == -1);
    CHECK(out.cursorX == 480);
    CHECK(out.cursorY == 300);
    CHECK(HasKey(out, VK_LBUTTON));

    // The stored mode is still Drive; back on the world screen it acts again.
    CHECK(mapper.mode() == Mode::Drive);
    mapper.Update(PadState(), 0.016f, world);
    world.worldActive = true;
    pad = PadState();
    pad.a = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.mode == Mode::Drive);
    CHECK(out.target == 0);
    CHECK(out.cursorX == 460);
    CHECK(out.cursorY == 300);
    CHECK(HasKey(out, VK_LBUTTON));
}

TEST_CASE("gamepad: the virtual cursor and synthetic keys reach GetCursorPos and GetAsyncKeyState", "[gamepad]")
{
    ControllerGuard guard;
    platform::gamepad::SetEnabled(true);
    World world = BaseWorld();
    world.partySize = 1;

    // A pad lying there does not own the pointer: the mouse still gets
    // GetCursorPos.
    POINT point = { -1, -1 };
    platform::gamepad::StepTest(PadState(), 0.016f, world);
    CHECK_FALSE(platform::gamepad::VirtualCursor(&point));

    // A stick takes the pointer for the pad.
    PadState pad;
    pad.lx = 1.0f;
    platform::gamepad::StepTest(pad, 0.1f, world);
    REQUIRE(GetCursorPos(&point));
    CHECK(point.x == 480);
    CHECK(point.y == 300);

    // The real mouse moving gives the pointer back, and an idle pad does not
    // take it again.
    platform::gamepad::MouseMoved();
    CHECK_FALSE(platform::gamepad::VirtualCursor(&point));
    platform::gamepad::StepTest(PadState(), 0.016f, world);
    CHECK_FALSE(platform::gamepad::VirtualCursor(&point));

    // The press reports down plus the first-poll bit once; a held key then
    // reports 0x8000; after release it is 0. A button also takes the pointer
    // back.
    pad = PadState();
    pad.a = true;
    platform::gamepad::StepTest(pad, 0.016f, world);
    CHECK(platform::gamepad::VirtualCursor(&point));
    CHECK(GetAsyncKeyState(VK_LBUTTON) == -32767);
    CHECK(GetAsyncKeyState(VK_LBUTTON) == -32768);
    pad = PadState();
    for (int i = 0; i < 3; ++i)
        platform::gamepad::StepTest(pad, 0.05f, world);
    CHECK(GetAsyncKeyState(VK_LBUTTON) == 0);

    // Hotkeys reach the same poll: X maps to the character record's R.
    pad = PadState();
    pad.x = true;
    platform::gamepad::StepTest(pad, 0.016f, world);
    CHECK(GetAsyncKeyState('R') == -32767);
    CHECK(GetAsyncKeyState('R') == -32768);

    // Disabled (or no pad): nothing synthetic is visible.
    platform::gamepad::SetEnabled(false);
    CHECK_FALSE(platform::gamepad::VirtualCursor(&point));
    CHECK(GetAsyncKeyState(VK_LBUTTON) == 0);
    CHECK(GetAsyncKeyState('R') == 0);
}

TEST_CASE("gamepad: a synthetic click reaches the engine's input poll", "[gamepad][data]")
{
    if (engine_world::DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(engine_world::StartEngine(error));
    INFO(error);
    engine_world::FramePump pump;
    std::vector<BYTE> cre = engine_world::FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* sprite = engine_world::NewGameInStartArea(cre);
    REQUIRE(sprite != NULL);
    CInfGame* game = g_pBaldurChitin->GetObjectGame();
    CGameArea* area = game->GetVisibleArea();
    REQUIRE(area != NULL);

    // The engine's read side (src/ControllerSources.cpp) reports the party
    // leader and the area's view.
    const SIZE screen = platform::present::ScreenSize();
    World world;
    world.width = screen.cx;
    world.height = screen.cy;
    world.view = { 0, 0, world.width, world.height };
    REQUIRE(platform::gamepad::ReadWorldTest(&world, true));
    CHECK(world.partySize == 1);
    CHECK(world.leaderIndex == 0);
    CHECK(world.hasLeader);
    CHECK(world.leaderX == sprite->m_pos.x);
    CHECK(world.leaderY == sprite->m_pos.y);
    CHECK(world.facing == sprite->m_nDirection);
    CHECK(world.hasLeaderScreen);
    CHECK(world.view.right > world.view.left);
    CHECK(world.view.bottom > world.view.top);
    CHECK(world.worldActive);

    ControllerGuard guard;
    platform::gamepad::SetEnabled(true);
    // Move the virtual cursor with the left stick to the view's centre.
    world.hasLeaderScreen = true;
    world.leaderScreenX = screen.cx / 2;
    world.leaderScreenY = screen.cy / 2;

    // A button (the left-stick click) takes the pointer for the pad; the
    // virtual cursor starts at the view's centre.
    PadState pad;
    pad.ls = true;
    platform::gamepad::StepTest(pad, 0.016f, world);
    POINT point = { -1, -1 };
    REQUIRE(GetCursorPos(&point));
    CHECK(point.x == screen.cx / 2);
    CHECK(point.y == screen.cy / 2);

    // The engine's own poll (CChitin::AsynchronousUpdate, the AI timer
    // callback) reads GetCursorPos and GetAsyncKeyState. Make it accept the
    // pointer as inside the window and give it a synthetic A click; its
    // mouse-button read must see the click (ButtonPolls counts the reads) and
    // the pointer it records must be the virtual cursor's.
    const BOOLEAN savedFullscreen = g_pBaldurChitin->m_bFullscreen;
    const BOOL savedEngineActive = g_pBaldurChitin->m_bEngineActive;
    const BOOLEAN savedReinitializing = g_pBaldurChitin->m_bReInitializing;
    g_pBaldurChitin->m_bFullscreen = TRUE;
    g_pBaldurChitin->m_bEngineActive = TRUE;
    g_pBaldurChitin->m_bReInitializing = FALSE;
    pad = PadState();
    pad.a = true;
    platform::gamepad::StepTest(pad, 0.016f, world);
    const unsigned pollsBefore = platform::window::ButtonPolls();
    g_pBaldurChitin->AsynchronousUpdate(0, 0, 0, 0, 0);
    CHECK(platform::window::ButtonPolls() > pollsBefore);
    const CPoint pointer = g_pChitin->m_ptPointer;
    CHECK(pointer.x == screen.cx / 2);
    CHECK(pointer.y == screen.cy / 2);

    platform::gamepad::SetEnabled(false);
    g_pBaldurChitin->m_bFullscreen = savedFullscreen;
    g_pBaldurChitin->m_bEngineActive = savedEngineActive;
    g_pBaldurChitin->m_bReInitializing = savedReinitializing;
}

TEST_CASE("gamepad: drive-mode targets leave out hidden, off and unexplored things", "[gamepad][data]")
{
    if (engine_world::DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(engine_world::StartEngine(error));
    INFO(error);
    engine_world::FramePump pump;
    std::vector<BYTE> cre = engine_world::FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* sprite = engine_world::NewGameInStartArea(cre);
    REQUIRE(sprite != NULL);
    CInfGame* game = g_pBaldurChitin->GetObjectGame();
    CGameArea* area = game->GetVisibleArea();
    REQUIRE(area != NULL);
    CVisibilityMap& vis = area->m_visibility;
    REQUIRE(vis.m_pMap != NULL);

    auto tileOf = [&](const CGameObject* object) {
        return static_cast<LONG>(vis.PointToTile(object->m_pos));
    };
    CGameDoor* door = FindAreaObject<CGameDoor>(area, CGameObject::TYPE_DOOR, [](CGameDoor* d) {
        return (d->m_dwFlags & 0x80) == 0;
    });
    REQUIRE(door != NULL);
    const LONG doorTile = tileOf(door);
    CGameContainer* container = FindAreaObject<CGameContainer>(area, CGameObject::TYPE_CONTAINER, [&](CGameContainer* c) {
        return tileOf(c) != doorTile;
    });
    REQUIRE(container != NULL);
    const LONG containerTile = tileOf(container);
    CGameTrigger* region = FindAreaObject<CGameTrigger>(area, CGameObject::TYPE_TRIGGER, [&](CGameTrigger* t) {
        const LONG tile = tileOf(t);
        return t->m_triggerType != 0 && (t->m_dwFlags & 0x100) == 0 && tile != doorTile && tile != containerTile;
    });
    REQUIRE(region != NULL);
    const LONG regionTile = tileOf(region);
    CGameTrigger* trap = FindAreaObject<CGameTrigger>(area, CGameObject::TYPE_TRIGGER, [&](CGameTrigger* t) {
        const LONG tile = tileOf(t);
        return t->m_triggerType == 0 && (t->m_dwFlags & 0x100) == 0 && tile != doorTile && tile != containerTile && tile != regionTile;
    });
    REQUIRE(trap != NULL);
    const LONG trapTile = tileOf(trap);

    const BOOLEAN doorWasExplored = vis.IsTileExplored(doorTile);
    const BOOLEAN containerWasExplored = vis.IsTileExplored(containerTile);
    const BOOLEAN regionWasExplored = vis.IsTileExplored(regionTile);
    const BOOLEAN trapWasExplored = vis.IsTileExplored(trapTile);
    const DWORD doorFlags = door->m_dwFlags;
    const DWORD regionFlags = region->m_dwFlags;

    auto readTargets = [&]() {
        const SIZE screen = platform::present::ScreenSize();
        World world;
        world.width = screen.cx;
        world.height = screen.cy;
        world.view = { 0, 0, world.width, world.height };
        CHECK(platform::gamepad::ReadWorldTest(&world, true));
        CHECK(world.worldActive);
        return world;
    };
    const TargetKind containerKind = container->m_nPileVidCell > 0 ? TargetKind::Loot : TargetKind::Container;

    // Put the chosen objects' tiles in the explored part of the map so each
    // exclusion is by its own flag and not by fog.
    vis.SetTileExplored(doorTile);
    vis.SetTileExplored(containerTile);
    vis.SetTileExplored(regionTile);
    vis.SetTileExplored(trapTile);

    // A visible door and an explored container are targets. A travel trigger
    // (type 2) is the EXIT kind, an info trigger (type 1) the LOOK kind.
    const TargetKind regionKind = region->m_triggerType == 2 ? TargetKind::TravelTrigger : TargetKind::InfoTrigger;
    auto hasTriggerAt = [](const World& filled, const CPoint& pos) {
        return HasTargetAt(filled, TargetKind::TravelTrigger, pos) || HasTargetAt(filled, TargetKind::InfoTrigger, pos);
    };
    door->m_dwFlags = doorFlags & ~0x80u;
    World world = readTargets();
    const bool doorVisible = HasTargetAt(world, TargetKind::Door, door->m_pos);
    const bool containerVisible = HasTargetAt(world, containerKind, container->m_pos);
    const bool triggerVisible = HasTargetAt(world, regionKind, region->m_pos);
    // A type-0 trigger is a trap or a script area the player never sees.
    const bool trapExcluded = !hasTriggerAt(world, trap->m_pos);

    // A secret door (0x80) without the found flag (0x100) is invisible; with
    // the found flag it is a target again.
    door->m_dwFlags = (doorFlags | 0x80u) & ~0x100u;
    world = readTargets();
    const bool doorHiddenExcluded = !HasTargetAt(world, TargetKind::Door, door->m_pos);
    door->m_dwFlags = doorFlags | 0x80u | 0x100u;
    world = readTargets();
    const bool doorFoundIncluded = HasTargetAt(world, TargetKind::Door, door->m_pos);
    door->m_dwFlags = doorFlags & ~0x80u;

    // A trigger switched off (0x100) is not a target.
    region->m_dwFlags = regionFlags | 0x100u;
    world = readTargets();
    const bool triggerOffExcluded = !hasTriggerAt(world, region->m_pos);
    region->m_dwFlags = regionFlags;

    // Things on unexplored tiles are not targets either.
    vis.SetTileUnexplored(doorTile);
    world = readTargets();
    const bool doorUnexploredExcluded = !HasTargetAt(world, TargetKind::Door, door->m_pos);
    vis.SetTileExplored(doorTile);
    vis.SetTileUnexplored(containerTile);
    world = readTargets();
    const bool containerUnexploredExcluded = !HasTargetAt(world, containerKind, container->m_pos);

    // Restore everything the test changed.
    door->m_dwFlags = doorFlags;
    region->m_dwFlags = regionFlags;
    auto restoreTile = [&](LONG tile, BOOLEAN wasExplored) {
        if (wasExplored)
            vis.SetTileExplored(tile);
        else
            vis.SetTileUnexplored(tile);
    };
    restoreTile(doorTile, doorWasExplored);
    restoreTile(containerTile, containerWasExplored);
    restoreTile(regionTile, regionWasExplored);
    restoreTile(trapTile, trapWasExplored);

    CHECK(doorVisible);
    CHECK(containerVisible);
    CHECK(triggerVisible);
    CHECK(trapExcluded);
    CHECK(doorHiddenExcluded);
    CHECK(doorFoundIncluded);
    CHECK(triggerOffExcluded);
    CHECK(doorUnexploredExcluded);
    CHECK(containerUnexploredExcluded);
}

TEST_CASE("gamepad: the radial wheel table and selection are pure", "[gamepad]")
{
    CHECK(platform::gamepad::WheelCount(Wheel::None) == 0);
    CHECK(platform::gamepad::WheelCount(Wheel::QuickAction) == 8);
    // ARBITRATION is multiplayer and its slot is gone.
    CHECK(platform::gamepad::WheelCount(Wheel::Screen) == 7);
    CHECK(std::string(platform::gamepad::WheelEntry(Wheel::QuickAction, 0).label) == "PAUSE");
    CHECK(platform::gamepad::WheelEntry(Wheel::QuickAction, 0).vk == VK_SPACE);
    // SELECT ALL injects VK_OEM_PLUS, the key the engine polls for '='.
    CHECK(platform::gamepad::WheelEntry(Wheel::QuickAction, 6).vk == VK_OEM_PLUS);
    CHECK(platform::gamepad::WheelEntry(Wheel::Screen, 0).vk == 'I');
    CHECK(platform::gamepad::WheelEntry(Wheel::Screen, 6).vk == 'G');
    CHECK(platform::gamepad::WheelEntry(Wheel::Screen, -1).vk == 0);
    CHECK(platform::gamepad::WheelEntry(Wheel::Screen, 7).vk == 0);

    // Eight entries, 0 at the top, clockwise: top, top-right, right, ...;
    // within the threshold of centre nothing is selected.
    CHECK(platform::gamepad::SelectWheelItem(8, 0.0f, -1.0f) == 0);
    CHECK(platform::gamepad::SelectWheelItem(8, 0.7f, -0.7f) == 1);
    CHECK(platform::gamepad::SelectWheelItem(8, 1.0f, 0.0f) == 2);
    CHECK(platform::gamepad::SelectWheelItem(8, 0.7f, 0.7f) == 3);
    CHECK(platform::gamepad::SelectWheelItem(8, 0.0f, 1.0f) == 4);
    CHECK(platform::gamepad::SelectWheelItem(8, -0.7f, 0.7f) == 5);
    CHECK(platform::gamepad::SelectWheelItem(8, -1.0f, 0.0f) == 6);
    CHECK(platform::gamepad::SelectWheelItem(8, -0.7f, -0.7f) == 7);
    CHECK(platform::gamepad::SelectWheelItem(8, 0.1f, 0.1f) == -1);
    CHECK(platform::gamepad::SelectWheelItem(0, 0.0f, -1.0f) == -1);
    // Four entries: top, right, bottom, left.
    CHECK(platform::gamepad::SelectWheelItem(4, 1.0f, 0.0f) == 1);
    CHECK(platform::gamepad::SelectWheelItem(4, 0.0f, 1.0f) == 2);
    CHECK(platform::gamepad::SelectWheelItem(4, -1.0f, 0.0f) == 3);
}

TEST_CASE("gamepad: the menu focus walk picks the nearest control in the stick direction", "[gamepad]")
{
    const std::vector<ControlRect> grid = {
        { 0, 0, 100, 30 }, // 0 top-left
        { 200, 0, 100, 30 }, // 1 top-right
        { 0, 100, 100, 30 }, // 2 bottom-left
        { 200, 100, 100, 30 }, // 3 bottom-right
    };
    CHECK(platform::gamepad::MoveFocus(grid, 0, 1, 0, 400, 300) == 1);
    CHECK(platform::gamepad::MoveFocus(grid, 1, 1, 0, 400, 300) == 1); // nothing to the right
    CHECK(platform::gamepad::MoveFocus(grid, 1, -1, 0, 400, 300) == 0);
    CHECK(platform::gamepad::MoveFocus(grid, 0, 0, 1, 400, 300) == 2);
    CHECK(platform::gamepad::MoveFocus(grid, 1, 0, 1, 400, 300) == 3);
    CHECK(platform::gamepad::MoveFocus(grid, 2, 1, 0, 400, 300) == 3);
    CHECK(platform::gamepad::MoveFocus(grid, 3, 0, -1, 400, 300) == 1);
    // Starting from the screen centre when no control is focused.
    CHECK(platform::gamepad::MoveFocus(grid, -1, 1, 0, 150, 50) == 1);
    CHECK(platform::gamepad::MoveFocus(grid, -1, -1, 0, 150, 50) == 0);
    CHECK(platform::gamepad::MoveFocus({}, -1, 1, 0, 400, 300) == -1);
}

TEST_CASE("gamepad: the radial wheels open on a held stick click, pick and confirm on release", "[gamepad]")
{
    World world = BaseWorld();
    Mapper mapper;
    PadState pad;
    pad.ls = true;
    Output out = mapper.Update(pad, 0.016f, world);
    CHECK(out.radial == Wheel::QuickAction);
    CHECK(out.wheelSelection == -1);
    CHECK(out.keys.empty());

    // No selection yet: releasing cancels without a key.
    PadState release;
    Mapper cancel;
    pad = PadState();
    pad.ls = true;
    out = cancel.Update(pad, 0.016f, world);
    CHECK(out.radial == Wheel::QuickAction);
    out = cancel.Update(release, 0.016f, world);
    CHECK(out.radial == Wheel::None);
    CHECK(out.keys.empty());

    // Stick right picks entry 2 (SPECIAL); the selection is sticky when the
    // stick returns to centre, and releasing confirms it with its key.
    pad.lx = 1.0f;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.radial == Wheel::QuickAction);
    CHECK(out.wheelSelection == 2);
    CHECK_FALSE(HasKey(out, 'V')); // not yet: release confirms
    pad.lx = 0.0f;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.wheelSelection == 2);
    pad = PadState();
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.radial == Wheel::None);
    CHECK(HasKey(out, 'V'));

    // RS opens the screen wheel; stick right is entry 2 (JOURNAL).
    Mapper screens;
    pad = PadState();
    pad.rs = true;
    out = screens.Update(pad, 0.016f, world);
    CHECK(out.radial == Wheel::Screen);
    pad.lx = 1.0f;
    out = screens.Update(pad, 0.016f, world);
    CHECK(out.wheelSelection == 2);
    pad = PadState();
    out = screens.Update(pad, 0.016f, world);
    CHECK(out.radial == Wheel::None);
    CHECK(HasKey(out, 'J'));
}

TEST_CASE("gamepad: menu focus navigation walks controls, clicks the centre and cancels", "[gamepad]")
{
    World world = BaseWorld();
    world.worldActive = false;
    world.menuId = 42;
    world.controls = {
        { 100, 100, 120, 30 }, // 0
        { 300, 100, 120, 30 }, // 1
        { 100, 160, 120, 30 }, // 2
        { 300, 160, 120, 30 }, // 3
    };
    Mapper mapper;
    Output out = mapper.Update(PadState(), 0.016f, world);
    CHECK(out.focus == 0);
    CHECK(out.cursorX == 160);
    CHECK(out.cursorY == 115);

    // D-pad right moves focus and the virtual cursor to the control centre.
    PadState pad;
    pad.dpadRight = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.focus == 1);
    CHECK(out.cursorX == 360);
    CHECK(out.cursorY == 115);
    // A clicks at the focused control's centre.
    pad = PadState();
    pad.a = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, VK_LBUTTON));
    CHECK(out.cursorX == 360);
    // Left stick down moves to the control below.
    pad = PadState();
    pad.ly = 1.0f;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.focus == 3);
    CHECK(out.cursorY == 175);
    // B and Back cancel with Escape; Back does not toggle drive mode here.
    pad = PadState();
    pad.b = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, VK_ESCAPE));
    CHECK_FALSE(HasKey(out, VK_RBUTTON));
    pad = PadState();
    pad.back = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, VK_ESCAPE));
    CHECK(mapper.mode() == Mode::Tactical);

    // A new screen resets focus to its first control.
    world.menuId = 43;
    out = mapper.Update(PadState(), 0.016f, world);
    CHECK(out.focus == 0);
    // The world screen ignores the table: P1 tactical cursor still moves.
    World worldScreen = BaseWorld();
    worldScreen.controls = world.controls;
    worldScreen.menuId = 1;
    Mapper tactical;
    pad = PadState();
    pad.lx = 1.0f;
    out = tactical.Update(pad, 0.1f, worldScreen);
    CHECK(out.focus == -1);
    CHECK(out.cursorX == 480);
}

TEST_CASE("gamepad: the right stick moves a free pointer on menu screens until the focus moves", "[gamepad]")
{
    World world = BaseWorld();
    world.worldActive = false;
    world.menuId = 42;
    world.controls = {
        { 100, 100, 120, 30 },
        { 300, 100, 120, 30 },
    };
    Mapper mapper;
    Output out = mapper.Update(PadState(), 0.016f, world);
    CHECK(out.focus == 0);
    CHECK(out.cursorX == 160);
    CHECK(out.cursorY == 115);

    // Right stick right: the pointer leaves the focused control and the ring
    // is hidden; A clicks where the pointer is.
    PadState pad;
    pad.rx = 1.0f;
    out = mapper.Update(pad, 0.1f, world);
    CHECK(out.focus == -1);
    CHECK(out.cursorX == 240); // 80 px at 800 wide in 0.1 s
    CHECK(out.cursorY == 115);
    CHECK(out.cursorOwned);
    pad = PadState();
    pad.a = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, VK_LBUTTON));
    CHECK(out.cursorX == 240);
    CHECK(out.focus == -1);

    // Right stick down also moves the pointer.
    pad = PadState();
    pad.ry = 1.0f;
    out = mapper.Update(pad, 0.1f, world);
    CHECK(out.focus == -1);
    CHECK(out.cursorX == 240);
    CHECK(out.cursorY == 175);

    // Moving the focus with the D-pad takes the pointer back to the focused
    // control's centre, and A clicks there again.
    pad = PadState();
    pad.dpadRight = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.focus == 1);
    CHECK(out.cursorX == 360);
    CHECK(out.cursorY == 115);
    pad = PadState();
    pad.a = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, VK_LBUTTON));
    CHECK(out.cursorX == 360);

    // The world screen still pans with the right stick, not a menu pointer.
    World worldScreen = BaseWorld();
    Mapper worldMapper;
    pad = PadState();
    pad.rx = 1.0f;
    out = worldMapper.Update(pad, 0.1f, worldScreen);
    CHECK(HasKey(out, VK_RIGHT));
    CHECK(out.focus == -1);
    CHECK(out.cursorX == 400);
}

TEST_CASE("gamepad: menu focus stays on the same panel and control when the list shifts", "[gamepad]")
{
    World world = BaseWorld();
    world.worldActive = false;
    world.menuId = 51;
    world.controls = {
        { 100, 100, 120, 30, 1, 10 },
        { 300, 100, 120, 30, 1, 11 },
        { 100, 160, 120, 30, 1, 12 },
    };
    Mapper mapper;
    Output out = mapper.Update(PadState(), 0.016f, world);
    CHECK(out.focus == 0);
    PadState pad;
    pad.dpadRight = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.focus == 1);
    CHECK(out.cursorX == 360);

    // Control 10 becomes disabled, so the list shifts up: control 11 moves
    // from index 1 to index 0 and the ring and A follow it, not the index.
    world.controls = {
        { 300, 100, 120, 30, 1, 11 },
        { 100, 160, 120, 30, 1, 12 },
    };
    out = mapper.Update(PadState(), 0.016f, world);
    CHECK(out.focus == 0);
    CHECK(out.cursorX == 360);
    CHECK(out.cursorY == 115);
    pad = PadState();
    pad.a = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, VK_LBUTTON));
    CHECK(out.cursorX == 360);

    // A control inserted before it shifts the same way: control 11 is at
    // index 2 and the ring follows it there.
    world.controls = {
        { 100, 100, 120, 30, 1, 10 },
        { 500, 100, 120, 30, 1, 13 },
        { 300, 100, 120, 30, 1, 11 },
        { 100, 160, 120, 30, 1, 12 },
    };
    out = mapper.Update(PadState(), 0.016f, world);
    CHECK(out.focus == 2);
    CHECK(out.cursorX == 360);
    CHECK(out.cursorY == 115);

    // The panel id is part of the identity: the same control id on another
    // panel is not the focused control.
    world.controls = {
        { 100, 100, 120, 30, 1, 10 },
        { 300, 100, 120, 30, 2, 11 },
        { 100, 160, 120, 30, 1, 12 },
    };
    out = mapper.Update(PadState(), 0.016f, world);
    CHECK(out.focus != 1); // control 11 on panel 2 is not the focused (panel 1, 11)
    // When the focused control is gone entirely the focus stays valid.
    CHECK(out.focus >= 0);
    CHECK(out.focus < static_cast<int>(world.controls.size()));
}

TEST_CASE("gamepad: a dialog puts the cursor on its options and steps between them", "[gamepad]")
{
    World world = BaseWorld();
    world.dialogActive = true;
    world.dialogId = 3;
    world.dialogOptions = {
        { 100, 200, 300, 24 }, // option 0
        { 100, 224, 300, 24 }, // option 1
        { 100, 248, 300, 24 }, // option 2
    };
    Mapper mapper;
    Output out = mapper.Update(PadState(), 0.016f, world);
    CHECK(out.dialogOption == 0);
    CHECK(out.cursorX == 250);
    CHECK(out.cursorY == 212);
    CHECK(out.cursorOwned);

    // Left stick down moves to the next option and the cursor follows it.
    PadState pad;
    pad.ly = 1.0f;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.dialogOption == 1);
    CHECK(out.cursorX == 250);
    CHECK(out.cursorY == 236);
    // Holding the stick does not jump again immediately.
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.dialogOption == 1);
    out = mapper.Update(pad, 0.4f, world); // past the repeat delay
    CHECK(out.dialogOption == 2);
    // Past the last option it stays there.
    out = mapper.Update(pad, 0.4f, world);
    CHECK(out.dialogOption == 2);
    // The D-pad moves too; up goes back.
    pad = PadState();
    pad.dpadUp = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.dialogOption == 1);
    mapper.Update(PadState(), 0.016f, world);
    pad = PadState();
    pad.dpadUp = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.dialogOption == 0);

    // A confirms the picked option at its own line.
    pad = PadState();
    pad.ly = 1.0f;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(out.dialogOption == 1);
    pad = PadState();
    pad.a = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, VK_LBUTTON));
    CHECK(out.cursorX == 250);
    CHECK(out.cursorY == 236);

    // A new dialog entry resets the pick to the first option.
    world.dialogId = 4;
    out = mapper.Update(PadState(), 0.016f, world);
    CHECK(out.dialogOption == 0);
    CHECK(out.cursorX == 250);
    CHECK(out.cursorY == 212);

    // Once the dialog is gone the world cursor behaves as before.
    world.dialogActive = false;
    world.dialogOptions.clear();
    pad = PadState();
    pad.lx = 1.0f;
    out = mapper.Update(pad, 0.1f, world);
    CHECK(out.dialogOption == -1);
    CHECK(out.focus == -1);
}

TEST_CASE("gamepad: stepping to a scrolled-out dialog option scrolls the dialog text", "[gamepad]")
{
    const uint32_t kNone = 0xFFFFFFFFu;
    const int kRowHeight = 24;
    auto displayOption = [&](int row, int top) {
        // The read side computes the row rectangle from the display top row
        // and the font height.
        ControlRect rect;
        rect.x = 100;
        rect.y = 100 + (row - top) * kRowHeight;
        rect.width = 300;
        rect.height = kRowHeight;
        rect.panelId = kNone;
        rect.controlId = kNone;
        rect.row = row;
        return rect;
    };
    auto syncRows = [&](World& w) {
        for (ControlRect& option : w.dialogOptions) {
            if (option.row >= 0)
                option.y = 100 + (option.row - w.dialogTopRow) * kRowHeight;
        }
    };
    auto makeWorld = [&](int top, int visible, int rowCount) {
        World world = BaseWorld();
        world.dialogActive = true;
        world.dialogId = 10;
        world.dialogTopRow = top;
        world.dialogVisibleRows = visible;
        world.dialogRowCount = rowCount;
        world.dialogOptions = {
            displayOption(2, top), // hidden above
            displayOption(4, top), // visible when top is 4
            displayOption(6, top),
            displayOption(8, top), // hidden below when top is 4, visible when top is 5
            displayOption(10, top), // hidden below until the last page
        };
        ControlRect button;
        button.x = 500;
        button.y = 500;
        button.width = 100;
        button.height = 30;
        button.row = -1; // the Continue / End Dialog button is always on screen
        world.dialogOptions.push_back(button);
        return world;
    };

    {
        World world = makeWorld(4, 4, 12);
        Mapper mapper;
        // Starts on the first option that is on screen, not the hidden row 2.
        Output out = mapper.Update(PadState(), 0.016f, world);
        CHECK(out.dialogOption == 1);
        CHECK(out.dialogScroll == 0);
        CHECK(out.cursorX == 250);
        CHECK(out.cursorY == 112);

        // Stepping among visible options does not scroll.
        PadState down;
        down.ly = 1.0f;
        out = mapper.Update(down, 0.016f, world);
        CHECK(out.dialogOption == 2);
        CHECK(out.dialogScroll == 0);
        CHECK(out.cursorY == 160);
        mapper.Update(PadState(), 0.016f, world);

        // Stepping to row 8, one row below the visible window, scrolls it
        // down one row and puts the cursor on its coming line.
        out = mapper.Update(down, 0.016f, world);
        CHECK(out.dialogOption == 3);
        CHECK(out.dialogScroll == 1);
        CHECK(out.cursorX == 250);
        CHECK(out.cursorY == 184);
        mapper.Update(PadState(), 0.016f, world);

        // The engine applies the scroll; the next frame finds the option at
        // its new line with no further scroll.
        world.dialogTopRow += out.dialogScroll;
        syncRows(world);
        out = mapper.Update(PadState(), 0.016f, world);
        CHECK(out.dialogOption == 3);
        CHECK(out.dialogScroll == 0);
        CHECK(out.cursorY == 184);

        // Row 10 is two rows below this window: scroll the two rows so it
        // lands on the last visible line.
        out = mapper.Update(down, 0.016f, world);
        CHECK(out.dialogOption == 4);
        CHECK(out.dialogScroll == 2);
        CHECK(out.cursorY == 184);
        mapper.Update(PadState(), 0.016f, world);
        world.dialogTopRow += out.dialogScroll;
        syncRows(world);

        // The Continue / End Dialog button is always on screen: no scroll.
        out = mapper.Update(down, 0.016f, world);
        CHECK(out.dialogOption == 5);
        CHECK(out.dialogScroll == 0);
        CHECK(out.cursorX == 550);
        CHECK(out.cursorY == 515);
        mapper.Update(PadState(), 0.016f, world);

        // Past the last option there is nothing more to step to or scroll.
        out = mapper.Update(down, 0.016f, world);
        CHECK(out.dialogOption == 5);
        CHECK(out.dialogScroll == 0);
    }

    {
        // Stepping up to an option above the visible window scrolls back.
        World world = makeWorld(6, 3, 12);
        Mapper mapper;
        Output out = mapper.Update(PadState(), 0.016f, world);
        CHECK(out.dialogOption == 2); // row 6, first visible
        CHECK(out.dialogScroll == 0);
        PadState up;
        up.dpadUp = true;
        out = mapper.Update(up, 0.016f, world);
        CHECK(out.dialogOption == 1); // row 4, two rows above the top
        CHECK(out.dialogScroll == -2);
        CHECK(out.cursorX == 250);
        CHECK(out.cursorY == 112);
        world.dialogTopRow += out.dialogScroll;
        syncRows(world);
        out = mapper.Update(PadState(), 0.016f, world);
        CHECK(out.dialogOption == 1);
        CHECK(out.dialogScroll == 0);
        CHECK(out.cursorY == 112);

        // Up again to row 2, which is now two rows above the top.
        out = mapper.Update(up, 0.016f, world);
        CHECK(out.dialogOption == 0);
        CHECK(out.dialogScroll == -2);
        CHECK(out.cursorY == 112);
        world.dialogTopRow += out.dialogScroll;
        syncRows(world);
        mapper.Update(PadState(), 0.016f, world);

        // At the first option and the top of the display: no scroll, even
        // though the display has rows below.
        out = mapper.Update(up, 0.016f, world);
        CHECK(out.dialogOption == 0);
        CHECK(out.dialogScroll == 0);
    }

    {
        // A dialog whose text all fits: stepping never scrolls it.
        World world = makeWorld(0, 4, 4);
        world.dialogOptions.resize(2);
        world.dialogOptions[0] = displayOption(0, 0);
        world.dialogOptions[1] = displayOption(2, 0);
        Mapper mapper;
        Output out = mapper.Update(PadState(), 0.016f, world);
        CHECK(out.dialogOption == 0);
        CHECK(out.dialogScroll == 0);
        PadState down;
        down.dpadDown = true;
        out = mapper.Update(down, 0.016f, world);
        CHECK(out.dialogOption == 1);
        CHECK(out.dialogScroll == 0);
        mapper.Update(PadState(), 0.016f, world);
        out = mapper.Update(down, 0.016f, world);
        CHECK(out.dialogOption == 1);
        CHECK(out.dialogScroll == 0);
    }
}

TEST_CASE("gamepad: a held camera pan key repeats as a fresh press on every poll", "[gamepad]")
{
    ControllerGuard guard;
    platform::gamepad::SetEnabled(false);
    platform::gamepad::SetEnabled(true);
    World world = BaseWorld();
    PadState pad;
    pad.rx = 1.0f;
    platform::gamepad::StepTest(pad, 0.016f, world);
    CHECK(GetAsyncKeyState(VK_RIGHT) == 1);
    CHECK(GetAsyncKeyState(VK_RIGHT) == 1);
    platform::gamepad::StepTest(pad, 0.016f, world);
    CHECK(GetAsyncKeyState(VK_RIGHT) == 1);
    platform::gamepad::StepTest(PadState(), 0.016f, world);
    CHECK(GetAsyncKeyState(VK_RIGHT) == 0);
    platform::gamepad::SetEnabled(false);
}

TEST_CASE("gamepad: both shoulders tap H instead of cycling the party", "[gamepad]")
{
    World world = BaseWorld();
    world.partySize = 3;
    world.leaderIndex = 1;
    Mapper mapper;
    PadState pad;
    pad.lb = true;
    pad.rb = true;
    Output out = mapper.Update(pad, 0.016f, world);
    CHECK(HasKey(out, 'H'));
    CHECK_FALSE(HasKey(out, '1'));
    CHECK_FALSE(HasKey(out, '3'));
    // Held: one tap only (its 110 ms pulse ends and does not fire again).
    for (int i = 0; i < 10; ++i) {
        out = mapper.Update(pad, 0.016f, world);
        CHECK_FALSE(HasKey(out, '1'));
        CHECK_FALSE(HasKey(out, '3'));
        if (i >= 7)
            CHECK_FALSE(HasKey(out, 'H'));
    }
    // Released, then R1 alone cycles the party as before, after release.
    mapper.Update(PadState(), 0.016f, world);
    pad = PadState();
    pad.rb = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK_FALSE(HasKey(out, 'H'));
    CHECK_FALSE(HasKey(out, '3'));
    out = mapper.Update(PadState(), 0.016f, world);
    CHECK(HasKey(out, '3'));
    pad = PadState();
    pad.lb = true;
    mapper.Update(pad, 0.016f, world);
    out = mapper.Update(PadState(), 0.016f, world);
    CHECK(HasKey(out, '1'));

    // A few frames' skew between the shoulders is still the chord, not a
    // party cycle from the first one.
    Mapper skew;
    pad = PadState();
    pad.lb = true;
    out = skew.Update(pad, 0.016f, world);
    CHECK_FALSE(HasKey(out, 'H'));
    CHECK_FALSE(HasKey(out, '1'));
    pad.rb = true;
    out = skew.Update(pad, 0.016f, world);
    CHECK(HasKey(out, 'H'));
    CHECK_FALSE(HasKey(out, '1'));
    CHECK_FALSE(HasKey(out, '3'));
    // Releasing one shoulder of the chord does not fire its own action.
    pad = PadState();
    pad.rb = true;
    out = skew.Update(pad, 0.016f, world);
    CHECK_FALSE(HasKey(out, '3'));
    out = skew.Update(PadState(), 0.016f, world);
    CHECK_FALSE(HasKey(out, '3'));

    // On a menu screen (not the world screen) the chord does not tap H.
    World menu = BaseWorld();
    menu.worldActive = false;
    menu.menuId = 9;
    menu.controls = { { 100, 100, 120, 30 } };
    Mapper menuMapper;
    pad = PadState();
    pad.lb = true;
    pad.rb = true;
    out = menuMapper.Update(pad, 0.016f, menu);
    CHECK_FALSE(HasKey(out, 'H'));
}

TEST_CASE("gamepad overlay: the target ring, focus ring and wheels compose into an overlay", "[gamepad]")
{
    ControllerGuard guard;
    platform::text::Placement place;
    place.frame = { 0, 0, 800, 600 };
    place.x = 0.0f;
    place.y = 0.0f;
    place.sx = 1.0f;
    place.sy = 1.0f;
    place.clip = { 0, 0, 800, 600 };
    place.ui = true;
    const std::vector<platform::text::Placement> placements = { place };

    auto painted = [](const platform::text::Overlay& o, int x0, int y0, int x1, int y1) {
        int count = 0;
        for (int y = std::max(0, y0); y < std::min(o.height, y1); y++)
            for (int x = std::max(0, x0); x < std::min(o.width, x1); x++)
                if ((o.pixels[static_cast<size_t>(y) * static_cast<size_t>(o.width) + static_cast<size_t>(x)] >> 24) != 0)
                    count++;
        return count;
    };

    platform::gamepad::SetEnabled(false);
    platform::gamepad::SetEnabled(true);
    CHECK_FALSE(platform::gamepad_overlay::Active());
    CHECK(platform::gamepad_overlay::Compose(placements, 800, 600) == nullptr);

    // Drive mode target: the ring paints around its screen position.
    World world = BaseWorld();
    world.targets.push_back(MakeTarget(TargetKind::Door, 360, 300, 460, 300));
    PadState pad;
    pad.back = true;
    platform::gamepad::StepTest(pad, 0.016f, world);
    REQUIRE(platform::gamepad_overlay::Active());
    const platform::text::Overlay* o = platform::gamepad_overlay::Compose(placements, 800, 600);
    REQUIRE(o != nullptr);
    CHECK(o->width == 800);
    CHECK(o->height == 600);
    CHECK(painted(*o, 435, 275, 485, 325) > 0); // the ring
    CHECK(painted(*o, 0, 0, 10, 10) == 0);

    // Moving the target clears what was drawn last time and marks dirty only
    // the old and new rectangles, not the whole screen.
    const uint64_t version = o->version;
    World moved = BaseWorld();
    moved.targets.push_back(MakeTarget(TargetKind::Door, 360, 300, 600, 100));
    platform::gamepad::StepTest(PadState(), 0.016f, moved);
    o = platform::gamepad_overlay::Compose(placements, 800, 600);
    REQUIRE(o != nullptr);
    CHECK(o->version == version + 1);
    CHECK(o->dirty.right - o->dirty.left < 800);
    CHECK(o->dirty.bottom - o->dirty.top < 600);
    CHECK(painted(*o, 435, 275, 485, 325) == 0); // the old ring is gone
    CHECK(painted(*o, 580, 80, 620, 120) > 0); // the new ring is there

    // Menu focus ring paints over the focused control's rectangle.
    platform::gamepad::SetEnabled(false);
    platform::gamepad::SetEnabled(true);
    World menu = BaseWorld();
    menu.worldActive = false;
    menu.menuId = 7;
    menu.controls = { { 100, 100, 120, 30 } };
    platform::gamepad::StepTest(PadState(), 0.016f, menu);
    o = platform::gamepad_overlay::Compose(placements, 800, 600);
    REQUIRE(o != nullptr);
    CHECK(painted(*o, 98, 100, 104, 130) > 0);
    CHECK(painted(*o, 600, 400, 610, 410) == 0);

    // A held screen wheel paints its disc and labels while the stick picks.
    platform::gamepad::SetEnabled(false);
    platform::gamepad::SetEnabled(true);
    pad = PadState();
    pad.rs = true;
    platform::gamepad::StepTest(pad, 0.016f, world);
    pad.lx = 1.0f;
    platform::gamepad::StepTest(pad, 0.016f, world);
    OverlayView view;
    platform::gamepad::OverlayViewSnapshot(&view);
    CHECK(view.wheel == Wheel::Screen);
    CHECK(view.wheelSelection == 2);
    o = platform::gamepad_overlay::Compose(placements, 800, 600);
    REQUIRE(o != nullptr);
    CHECK(painted(*o, 380, 280, 420, 320) > 0); // the wheel's disc

    // Disabled: nothing to draw.
    platform::gamepad::SetEnabled(false);
    CHECK_FALSE(platform::gamepad_overlay::Active());
    CHECK(platform::gamepad_overlay::Compose(placements, 800, 600) == nullptr);
}

TEST_CASE("gamepad: the engine fills the focus table with panel and control ids on menu screens", "[gamepad][data]")
{
    if (engine_world::DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(engine_world::StartEngine(error));
    INFO(error);
    engine_world::FramePump pump;
    std::vector<BYTE> cre = engine_world::FinishedCharacter();
    if (cre.empty()) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    CGameSprite* sprite = engine_world::NewGameInStartArea(cre);
    REQUIRE(sprite != NULL);
    CInfGame* game = g_pBaldurChitin->GetObjectGame();
    REQUIRE(game != NULL);
    CScreenWorld* world = g_pBaldurChitin->m_pEngineWorld;
    REQUIRE(world != NULL);
    CBaldurEngine* previous = g_pBaldurChitin->GetActiveEngine();

    auto read = [&]() {
        const SIZE screen = platform::present::ScreenSize();
        World filled;
        filled.width = screen.cx;
        filled.height = screen.cy;
        filled.view = { 0, 0, filled.width, filled.height };
        REQUIRE(platform::gamepad::ReadWorldTest(&filled, false));
        return filled;
    };

    // The world screen: no focus table (P1 drive/tactical mode only), and no
    // dialog options while no conversation is up.
    World onWorld = read();
    CHECK(onWorld.worldActive);
    CHECK(onWorld.controls.empty());
    CHECK_FALSE(onWorld.dialogActive);
    CHECK(onWorld.dialogOptions.empty());

    // A conversation: the numbered lines on the display and the button of panel
    // 9 are the options. The dialog has no entries here, so the reader cannot
    // have looked at them (the AI thread deletes them).
    {
        CUIControlTextDisplay* display = world->m_pActiveDialogDisplay;
        REQUIRE(display != NULL);
        CUIPanel* panel = display->m_pPanel;
        CUIPanel* buttonPanel = world->GetManager()->GetPanel(9);
        REQUIRE(buttonPanel != NULL);
        CUIControlBase* button = buttonPanel->GetControl(0);
        REQUIRE(button != NULL);
        const BOOL panelWas = panel->m_bActive;
        const BOOL buttonPanelWas = buttonPanel->m_bActive;
        const BOOLEAN buttonWas = button->m_bActive;
        CGameDialogSprite& dialog = world->m_internalLoadedDialog;
        REQUIRE(dialog.m_dialogEntries.GetSize() == 0);
        display->RemoveAll();
        panel->SetActive(TRUE);
        buttonPanel->SetActive(TRUE);
        button->SetActive(FALSE);
        dialog.field_54 = 1;
        dialog.m_waitingForResponse = TRUE;
        const COLORREF white = RGB(255, 255, 255);
        display->DisplayString("Speaker", "Hello.", white, white, -1, FALSE, TRUE);
        display->DisplayString("1:", "First.", white, white, 0, FALSE, TRUE);
        const POSITION second = display->DisplayString("2:", "Second.", white, white, 1, FALSE, TRUE);
        display->DisplayString("", "", white, white, 2, FALSE, TRUE); // the reply behind the button

        World talk = read();
        CHECK(talk.dialogActive);
        REQUIRE(talk.dialogOptions.size() == 2);
        CHECK(talk.dialogOptions[1].y > talk.dialogOptions[0].y);
        const uint64_t firstId = talk.dialogId;

        // The engine's own click test finds the same lines.
        for (size_t i = 0; i < 2; i++) {
            const ControlRect& r = talk.dialogOptions[i];
            const int y = r.y + r.height / 2 - panel->m_ptOrigin.y - display->m_ptOrigin.y;
            const int index = display->field_5A + (y + display->field_A62) / display->m_nFontHeight;
            CHECK(display->m_plstStrings->GetAt(display->m_plstStrings->FindIndex(index))->GetMarker() == static_cast<LONG>(i));
        }

        // A picked reply loses its number; Continue is an option of its own.
        display->SetItemMarker(second, -1);
        button->SetActive(TRUE);
        talk = read();
        REQUIRE(talk.dialogOptions.size() == 2);
        CHECK(talk.dialogOptions[1].panelId == 9);
        CHECK(talk.dialogId == firstId);

        dialog.m_waitingForResponse = FALSE;
        CHECK_FALSE(read().dialogActive);

        dialog.field_54 = 0;
        display->RemoveAll();
        button->SetActive(buttonWas);
        buttonPanel->SetActive(buttonPanelWas);
        panel->SetActive(panelWas);
    }

    // A menu screen: the active engine's panels give the focusable controls,
    // each with its panel and control id so the focus can follow them.
    CBaldurEngine* options = g_pBaldurChitin->m_pEngineOptions;
    REQUIRE(options != NULL);
    g_pBaldurChitin->pActiveEngine = options;
    World onMenu = read();
    CHECK_FALSE(onMenu.worldActive);
    CHECK(onMenu.menuId != 0);
    CHECK_FALSE(onMenu.controls.empty());
    for (const ControlRect& rect : onMenu.controls) {
        CHECK(rect.width > 0);
        CHECK(rect.height > 0);
        CHECK(rect.panelId != 0xFFFFFFFFu);
        CHECK(rect.controlId != 0xFFFFFFFFu);
    }
    g_pBaldurChitin->pActiveEngine = previous;

    // The Clean HUD chord taps H on the synthetic-key path; the engine's own
    // key handler (CScreenWorld::OnKeyDown, keymap index 23) hides and shows
    // the interface with its own checks.
    ControllerGuard guard;
    g_pBaldurChitin->pActiveEngine = world;
    platform::gamepad::SetEnabled(false);
    platform::gamepad::SetEnabled(true);
    World plain;
    plain.width = onWorld.width;
    plain.height = onWorld.height;
    PadState chord;
    chord.lb = true;
    chord.rb = true;
    platform::gamepad::StepTest(chord, 0.016f, plain);
    CHECK(GetAsyncKeyState('H') == -32767);
    platform::gamepad::SetEnabled(false);
    CHECK(GetAsyncKeyState('H') == 0);
    g_pBaldurChitin->pActiveEngine = previous;
}

namespace {

// Sends a request to the virtual pad and runs one frame of the controller.
void PadFrame(const char* request)
{
    std::string why;
    INFO(request);
    REQUIRE(platform::virtual_pad::Request(request, why));
    SDL_UpdateJoysticks();
    platform::gamepad::Pump();
}

// Pumps until the pad has been found (the scan runs twice a second).
bool PadFound()
{
    for (int n = 0; n < 40; ++n) {
        SDL_UpdateJoysticks();
        platform::gamepad::Pump();
        OverlayView view;
        platform::gamepad::OverlayViewSnapshot(&view);
        if (view.active)
            return true;
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
    }
    return false;
}

}

TEST_CASE("gamepad: a virtual pad of the control channel is read as a real one", "[gamepad]")
{
    ControllerGuard guard;
    std::string why;
    CHECK_FALSE(platform::virtual_pad::Request("a=1", why)); // no pad yet
    platform::gamepad::SetEnabled(true);
    PadFrame("plug");
    REQUIRE(PadFound());
    CHECK(GetAsyncKeyState(VK_LBUTTON) == 0);
    PadFrame("a=1");
    CHECK((GetAsyncKeyState(VK_LBUTTON) & 0x8000) != 0);
    PadFrame("a=0 righty=1");
    CHECK(GetAsyncKeyState(VK_DOWN) == 1);
    PadFrame("rest");
    CHECK(GetAsyncKeyState(VK_DOWN) == 0);
    CHECK_FALSE(platform::virtual_pad::Request("nosuch=1", why));
    CHECK_FALSE(platform::virtual_pad::Request("leftx=much", why));
    PadFrame("unplug");
    OverlayView view;
    platform::gamepad::OverlayViewSnapshot(&view);
    CHECK_FALSE(view.active);
}

TEST_CASE("gamepad: a pad pulled out with a wheel open picks nothing when it is back", "[gamepad]")
{
    ControllerGuard guard;
    platform::gamepad::SetEnabled(true);
    PadFrame("plug");
    REQUIRE(PadFound());
    // The left stick to the right on the quick action wheel: SPECIAL (V).
    PadFrame("leftstick=1 leftx=1");
    OverlayView view;
    platform::gamepad::OverlayViewSnapshot(&view);
    REQUIRE(view.wheel == platform::gamepad::Wheel::QuickAction);
    REQUIRE(view.wheelSelection == 2);
    PadFrame("unplug");
    CHECK(GetAsyncKeyState('V') == 0);
    PadFrame("plug");
    REQUIRE(PadFound());
    platform::gamepad::OverlayViewSnapshot(&view);
    CHECK(view.wheel == platform::gamepad::Wheel::None);
    CHECK(GetAsyncKeyState('V') == 0);
    PadFrame("unplug");
}

namespace {

int g_reads = 0;
std::thread::id g_readThread;

void CountRead(World* world)
{
    ++g_reads;
    g_readThread = std::this_thread::get_id();
    world->partySize = 4;
    world->leaderIndex = 1;
}

}

TEST_CASE("gamepad: the pump works from the AI thread's copy and never reads the engine itself", "[gamepad]")
{
    ControllerGuard guard;
    ReaderGuard reader(&CountRead);
    g_reads = 0;
    platform::gamepad::SetEnabled(true);
    platform::gamepad::SampleWorld(); // no pad: nothing to read for
    CHECK(g_reads == 0);
    PadFrame("plug");
    REQUIRE(PadFound());
    PadFrame("rightshoulder=1");
    PadFrame("rightshoulder=0");
    CHECK(g_reads == 0);
    CHECK(GetAsyncKeyState('3') == 0); // no party known yet
    std::thread ai(&platform::gamepad::SampleWorld);
    const std::thread::id aiThread = ai.get_id();
    ai.join();
    CHECK(g_reads == 1);
    CHECK(g_readThread == aiThread);
    PadFrame("rightshoulder=1");
    PadFrame("rightshoulder=0");
    CHECK(GetAsyncKeyState('3') != 0); // the leader is the second
    CHECK(g_reads == 1);
    // Let the tapped key go up again.
    PadFrame("rest");
    for (int n = 0; n < 4; ++n) {
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
        PadFrame("rest");
    }
    REQUIRE(GetAsyncKeyState('3') == 0);
    // A loading screen: the party read before it is not used any more.
    platform::gamepad::ForgetWorld();
    PadFrame("rightshoulder=1");
    PadFrame("rightshoulder=0");
    CHECK(GetAsyncKeyState('3') == 0);
    PadFrame("unplug");
}

TEST_CASE("gamepad: a pad pulled out during the AI thread's read leaves no copy behind", "[gamepad]")
{
    ControllerGuard guard;
    ReaderGuard reader(+[](World* world) {
        CountRead(world);
        PadFrame("unplug");
    });
    g_reads = 0;
    platform::gamepad::SetEnabled(true);
    PadFrame("plug");
    REQUIRE(PadFound());
    platform::gamepad::SampleWorld();
    REQUIRE(g_reads == 1);
    PadFrame("plug");
    REQUIRE(PadFound());
    PadFrame("rightshoulder=1");
    PadFrame("rightshoulder=0");
    CHECK(GetAsyncKeyState('3') == 0); // no party known since
    PadFrame("unplug");
}
