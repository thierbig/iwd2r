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
#include "CUIManager.h"
#include "engine_world.h"
#include "platform/data_dir.h"
#include "platform/gamepad.h"
#include "platform/gamepad_overlay.h"
#include "platform/present.h"
#include "platform/text_overlay.h"
#include "platform/win32_api.h"
#include "platform/window.h"

#include <cmath>
#include <cstdlib>
#include <string>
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

bool HasKey(const Output& out, int vk)
{
    for (const Key& key : out.keys) {
        if (key.vk == vk && key.down)
            return true;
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
    for (CTypedPtrList<CPtrList, int*>* list : { &area->m_lVertSort, &area->m_lVertSortBack, &area->m_lVertSortFlight }) {
        POSITION pos = list->GetHeadPosition();
        while (pos != NULL) {
            const LONG id = static_cast<LONG>(reinterpret_cast<INT_PTR>(list->GetNext(pos)));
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
    Mapper cyc;
    p = PadState();
    p.lb = true;
    CHECK(HasKey(cyc.Update(p, 0.016f, world), '1')); // leader slot 1 -> previous slot 0
    p = PadState();
    cyc.Update(p, 0.05f, world);
    p.rb = true;
    CHECK(HasKey(cyc.Update(p, 0.016f, world), '3')); // leader slot 1 -> next slot 2
    // With one member there is nothing to cycle to.
    Mapper solo;
    p = PadState();
    p.rb = true;
    CHECK_FALSE(HasKey(solo.Update(p, 0.016f, BaseWorld()), '1'));

    // Right stick pans the camera with the engine's scroll keys: east, then
    // the north-east diagonal (numpad 9).
    Mapper pan;
    p = PadState();
    p.rx = 1.0f;
    CHECK(HasKey(pan.Update(p, 0.016f, world), VK_RIGHT));
    p = PadState();
    p.rx = 0.7f;
    p.ry = -0.7f;
    CHECK(HasKey(pan.Update(p, 0.016f, world), VK_NUMPAD9));
    // Off returns no pan key.
    out = pan.Update(PadState(), 0.016f, world);
    CHECK(out.keys.empty());

    // D-pad pans too.
    Mapper dpad;
    p = PadState();
    p.dpadUp = true;
    CHECK(HasKey(dpad.Update(p, 0.016f, world), VK_UP));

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

    // A trigger in front loses to a door slightly farther when close.
    World prefer = BaseWorld();
    prefer.targets.push_back(MakeTarget(TargetKind::Trigger, 330, 300, 430, 300)); // 30 ahead
    prefer.targets.push_back(MakeTarget(TargetKind::Door, 360, 300, 460, 300)); // 60 ahead
    CHECK(platform::gamepad::SelectTarget(prefer, 12) == 1);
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
    const BOOL savedFullscreen = g_pBaldurChitin->m_bFullscreen;
    const BOOL savedEngineActive = g_pBaldurChitin->m_bEngineActive;
    const BOOL savedReinitializing = g_pBaldurChitin->m_bReInitializing;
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

    // A visible door and an explored container are targets.
    door->m_dwFlags = doorFlags & ~0x80u;
    World world = readTargets();
    const bool doorVisible = HasTargetAt(world, TargetKind::Door, door->m_pos);
    const bool containerVisible = HasTargetAt(world, containerKind, container->m_pos);
    const bool triggerVisible = HasTargetAt(world, TargetKind::Trigger, region->m_pos);
    // A type-0 trigger is a trap or a script area the player never sees.
    const bool trapExcluded = !HasTargetAt(world, TargetKind::Trigger, trap->m_pos);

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
    const bool triggerOffExcluded = !HasTargetAt(world, TargetKind::Trigger, region->m_pos);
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
    CHECK(platform::gamepad::WheelCount(Wheel::Screen) == 8);
    CHECK(std::string(platform::gamepad::WheelEntry(Wheel::QuickAction, 0).label) == "PAUSE");
    CHECK(platform::gamepad::WheelEntry(Wheel::QuickAction, 0).vk == VK_SPACE);
    CHECK(platform::gamepad::WheelEntry(Wheel::QuickAction, 6).vk == '=');
    CHECK(platform::gamepad::WheelEntry(Wheel::Screen, 0).vk == 'I');
    CHECK(platform::gamepad::WheelEntry(Wheel::Screen, 7).vk == 'G');
    CHECK(platform::gamepad::WheelEntry(Wheel::Screen, -1).vk == 0);
    CHECK(platform::gamepad::WheelEntry(Wheel::Screen, 8).vk == 0);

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

TEST_CASE("gamepad: both shoulders toggle Clean HUD instead of cycling the party", "[gamepad]")
{
    World world = BaseWorld();
    world.partySize = 3;
    world.leaderIndex = 1;
    Mapper mapper;
    PadState pad;
    pad.lb = true;
    pad.rb = true;
    Output out = mapper.Update(pad, 0.016f, world);
    CHECK(out.toggleCleanHud);
    CHECK_FALSE(HasKey(out, '1'));
    CHECK_FALSE(HasKey(out, '3'));
    // Held: no second toggle.
    out = mapper.Update(pad, 0.016f, world);
    CHECK_FALSE(out.toggleCleanHud);
    // Released, then R1 alone cycles the party as before.
    mapper.Update(PadState(), 0.016f, world);
    pad = PadState();
    pad.rb = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK_FALSE(out.toggleCleanHud);
    CHECK(HasKey(out, '3'));
    pad = PadState();
    pad.lb = true;
    out = mapper.Update(pad, 0.016f, world);
    CHECK_FALSE(out.toggleCleanHud);
    CHECK(HasKey(out, '1'));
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

TEST_CASE("gamepad: the engine fills the focus table on menu screens and Clean HUD hides and restores the interface", "[gamepad][data]")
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

    // The world screen: no focus table (P1 drive/tactical mode only).
    World onWorld = read();
    CHECK(onWorld.worldActive);
    CHECK(onWorld.controls.empty());

    // A menu screen: the active engine's panels give the focusable controls.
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
    }
    g_pBaldurChitin->pActiveEngine = previous;

    // Clean HUD: L1+R1 on the world screen calls HideInterface and disabling
    // the controller restores it through UnhideInterface.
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
    CHECK(world->GetManager()->m_bHidden == TRUE);
    platform::gamepad::SetEnabled(false);
    CHECK(world->GetManager()->m_bHidden == FALSE);

    // Turning Clean HUD on from a menu screen does nothing to the interface.
    platform::gamepad::SetEnabled(true);
    g_pBaldurChitin->pActiveEngine = options;
    platform::gamepad::StepTest(chord, 0.016f, plain);
    CHECK(world->GetManager()->m_bHidden == FALSE);
    CHECK_FALSE(options->GetManager()->m_bHidden);
    platform::gamepad::SetEnabled(false);
    g_pBaldurChitin->pActiveEngine = previous;
}
