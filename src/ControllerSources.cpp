// The engine's read side for the optional gamepad controller
// (platform/gamepad.h, issue #384 P1). The platform layer does not know the
// engine's classes: this file registers a WorldReader that reads the party
// leader, the view and (drive mode) the area's interactables, the same way
// src/StateDumpSources.cpp reads the replay dump. Nothing here is a recovered
// function and nothing is written to the game.
//
// Called on the window's main thread from platform::gamepad::Pump. The area
// lists are walked under CInfGame::BeginListManipulation as the state dump
// does (the AI thread re-sorts them).

#include "mfc.h"

#include "CBaldurChitin.h"
#include "CBaldurEngine.h"
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CGameDoor.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CGameTrigger.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CScreenWorld.h"
#include "CUIControlBase.h"
#include "CUIControlButton.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "platform/gamepad.h"
#include "render/world_zoom.h"

#include <cmath>
#include <cstdint>

namespace {

using platform::gamepad::ControlRect;
using platform::gamepad::Target;
using platform::gamepad::TargetKind;
using platform::gamepad::World;

// A CGameObject held under a THREAD_1 share, the CGameArea::Render pattern:
// GetShare in a loop while it says DENIED, read under the share, ReleaseShare
// when done. The AI thread may delete objects, so a bare array pointer is not
// safe here (unlike the state dump, which runs with the engine stopped).
class SharedObject {
public:
    SharedObject(CGameObjectArray* objects, LONG id)
        : objects_(objects)
        , id_(id)
    {
        if (!objects_ || id_ == CGameObjectArray::INVALID_INDEX || !objects_->m_pArray)
            return;
        BYTE rc;
        do {
            rc = objects_->GetShare(id_, CGameObjectArray::THREAD_1, &object_, INFINITE);
        } while (rc == CGameObjectArray::DENIED);
        shared_ = rc == CGameObjectArray::SUCCESS;
        if (!shared_)
            object_ = nullptr;
    }

    ~SharedObject()
    {
        if (shared_)
            objects_->ReleaseShare(id_, CGameObjectArray::THREAD_1, INFINITE);
    }

    SharedObject(const SharedObject&) = delete;
    SharedObject& operator=(const SharedObject&) = delete;

    CGameObject* get() const { return object_; }

private:
    CGameObjectArray* objects_;
    LONG id_;
    CGameObject* object_ = nullptr;
    bool shared_ = false;
};

// The engine's explored (fog) state for the object's tile, as the door and
// container highlights and the state dump's explored count read it.
bool IsExplored(CGameArea* area, const CPoint& pos)
{
    CVisibilityMap& visibility = area->m_visibility;
    if (!visibility.m_pMap)
        return false;
    return visibility.IsTileExplored(visibility.PointToTile(pos)) != FALSE;
}

bool IsPartyMember(CInfGame* game, LONG id)
{
    SHORT count = game->m_nCharacters;
    if (count < 0)
        count = 0;
    if (count > 6)
        count = 6;
    for (SHORT i = 0; i < count; ++i) {
        if (game->m_characterPortraits[i] == id)
            return true;
    }
    return false;
}

// A world point in engine screen pixels, for the pointer and clicks. The
// unzoomed path is CInfinity::GetScreenCoordinates; with the camera zoom
// (render/world_zoom.h) the world is drawn into its frame scaled by the zoom
// about the seen position, the inverse of render::world_zoom::WorldAt.
CPoint ScreenPoint(CInfinity* infinity, const CPoint& world)
{
    if (!render::world_zoom::Zoomed(*infinity))
        return infinity->GetScreenCoordinates(world);
    const CRect frame = render::world_zoom::ScreenView(*infinity);
    const double zoom = render::world_zoom::Zoom(*infinity);
    constexpr double kExact = 10000.0; // CInfinity::m_ptCurrentPosExact's unit
    const double seenX = static_cast<double>(infinity->m_ptCurrentPosExact.x) / kExact;
    const double seenY = static_cast<double>(infinity->m_ptCurrentPosExact.y) / kExact;
    return CPoint(static_cast<int>(std::lround(frame.left + (static_cast<double>(world.x) - seenX) * zoom)),
        static_cast<int>(std::lround(frame.top + (static_cast<double>(world.y) - seenY) * zoom)));
}

void AddTarget(CInfinity* infinity, const CRect& clear, const CGameObject* object, TargetKind kind, World* out)
{
    Target target;
    target.kind = kind;
    target.x = object->m_pos.x;
    target.y = object->m_pos.y;
    const CPoint screen = ScreenPoint(infinity, object->m_pos);
    target.screenX = screen.x;
    target.screenY = screen.y;
    target.inView = screen.x >= clear.left && screen.x < clear.right
        && screen.y >= clear.top && screen.y < clear.bottom;
    out->targets.push_back(target);
}

void CollectTargets(CInfGame* game, CGameArea* area, CInfinity* infinity, const CRect& clear, World* out)
{
    CGameObjectArray* objects = &game->m_cObjectArray;
    game->BeginListManipulation(area);
    for (CTypedPtrList<CPtrList, int*>* list : { &area->m_lVertSort, &area->m_lVertSortBack, &area->m_lVertSortFlight }) {
        POSITION pos = list->GetHeadPosition();
        while (pos != NULL) {
            const LONG id = static_cast<LONG>(reinterpret_cast<INT_PTR>(list->GetNext(pos)));
            SharedObject shared(objects, id);
            CGameObject* object = shared.get();
            if (!object || !IsExplored(area, object->m_pos))
                continue;
            if (object->m_objectType == CGameObject::TYPE_DOOR) {
                const CGameDoor* door = static_cast<const CGameDoor*>(object);
                // CGameDoor::SetCursor: 0x80 is a secret door, 0x100 says it
                // has been found; an unfound secret door is invisible.
                if ((door->m_dwFlags & 0x80) != 0 && (door->m_dwFlags & 0x100) == 0)
                    continue;
                AddTarget(infinity, clear, object, TargetKind::Door, out);
            } else if (object->m_objectType == CGameObject::TYPE_CONTAINER) {
                const CGameContainer* container = static_cast<const CGameContainer*>(object);
                AddTarget(infinity, clear, object, container->m_nPileVidCell > 0 ? TargetKind::Loot : TargetKind::Container, out);
            } else if (object->m_objectType == CGameObject::TYPE_TRIGGER) {
                const CGameTrigger* trigger = static_cast<const CGameTrigger*>(object);
                // CGameTrigger::IsOver: type 0 is a trap or a script area
                // the player never sees; 0x100 switches a trigger off.
                if (trigger->m_triggerType == 0 || (trigger->m_dwFlags & 0x100) != 0)
                    continue;
                AddTarget(infinity, clear, object, TargetKind::Trigger, out);
            } else if (object->m_objectType == CGameObject::TYPE_SPRITE) {
                if (IsPartyMember(game, id))
                    continue;
                const CGameSprite* sprite = static_cast<const CGameSprite*>(object);
                if (sprite->m_baseStats.m_hitPoints <= 0 || !sprite->m_canBeSeen)
                    continue;
                AddTarget(infinity, clear, object, TargetKind::Npc, out);
            }
        }
    }
    game->EndListManipulation(area);
}

// The active non-world screen's focusable controls: the active, enabled
// buttons on its active, enabled panels, in the manager's list order. Their
// rectangles are in engine screen pixels (panel origin plus control origin),
// the click path CScreen*::OnLButtonDown uses. Read under the manager's render
// lock: the AI thread removes controls (map notes) while the frame is drawn.
// In the replay mode nothing runs here.
void CollectFocusControls(CBaldurChitin* chitin, World* out)
{
    CBaldurEngine* active = chitin->GetActiveEngine();
    if (!active)
        return;
    out->menuId = static_cast<uint64_t>(reinterpret_cast<uintptr_t>(active));
    CUIManager* manager = active->GetManager();
    if (!manager || !manager->m_bInitialized || manager->m_bHidden)
        return;
    CSingleLock renderLock(&manager->field_36, TRUE);
    POSITION panelPos = manager->m_lPanels.GetHeadPosition();
    while (panelPos != NULL) {
        CUIPanel* panel = manager->m_lPanels.GetNext(panelPos);
        if (!panel || !panel->m_bActive || !panel->m_bEnabled)
            continue;
        POSITION pos = panel->m_lControls.GetHeadPosition();
        while (pos != NULL) {
            CUIControlBase* control = panel->m_lControls.GetNext(pos);
            if (!control || !control->m_bActive)
                continue;
            CUIControlButton* button = dynamic_cast<CUIControlButton*>(control);
            if (!button || !button->m_bEnabled || !button->m_bValid)
                continue;
            if (control->m_size.cx <= 0 || control->m_size.cy <= 0)
                continue;
            ControlRect rect;
            rect.x = panel->m_ptOrigin.x + control->m_ptOrigin.x;
            rect.y = panel->m_ptOrigin.y + control->m_ptOrigin.y;
            rect.width = control->m_size.cx;
            rect.height = control->m_size.cy;
            out->controls.push_back(rect);
        }
    }
}

// The pad's Clean HUD action: CScreenWorld::HideInterface /
// UnhideInterface, the same calls the H key makes. Only the world screen can
// hide its interface; the pad remembers that it was the one who hid it so it
// restores it when the controller is turned off or the pad goes away.
bool g_hudHiddenByPad = false;

bool SetCleanHudFromPad(bool clean)
{
    CBaldurChitin* chitin = g_pBaldurChitin;
    if (!chitin || !chitin->m_pEngineWorld) {
        g_hudHiddenByPad = false;
        return false;
    }
    CScreenWorld* world = chitin->m_pEngineWorld;
    CUIManager* manager = world->GetManager();
    if (!manager || !manager->m_bInitialized) {
        g_hudHiddenByPad = false;
        return false;
    }
    if (clean) {
        if (chitin->GetActiveEngine() != world || g_hudHiddenByPad || manager->m_bHidden)
            return g_hudHiddenByPad;
        if (!chitin->field_4A24)
            return false;
        CInfGame* game = chitin->GetObjectGame();
        if (!game || !game->GetVisibleArea())
            return false;
        world->HideInterface();
        if (!manager->m_bHidden)
            return false;
        if (chitin->GetObjectCursor() != NULL)
            manager->ClearTooltip();
        g_hudHiddenByPad = true;
        return true;
    }
    if (g_hudHiddenByPad) {
        g_hudHiddenByPad = false;
        if (manager->m_bHidden)
            world->UnhideInterface();
    }
    return false;
}

void ReadWorldForGamepad(World* out)
{
    CBaldurChitin* chitin = g_pBaldurChitin;
    if (!chitin)
        return;
    // Drive mode only acts while the world screen is the active engine.
    out->worldActive = chitin->m_pEngineWorld != nullptr && chitin->GetActiveEngine() == chitin->m_pEngineWorld;
    if (!out->worldActive)
        CollectFocusControls(chitin, out);
    CInfGame* game = chitin->m_pObjectGame;
    if (!game)
        return;
    SHORT count = game->m_nCharacters;
    if (count < 0)
        count = 0;
    if (count > 6)
        count = 6;
    out->partySize = count;

    const LONG groupLeader = game->m_group.GetGroupLeader();
    out->leaderIndex = -1;
    for (SHORT i = 0; i < count; ++i) {
        if (game->m_characterPortraits[i] == groupLeader) {
            out->leaderIndex = i;
            break;
        }
    }
    if (out->leaderIndex < 0 && count > 0)
        out->leaderIndex = 0;
    const LONG leaderId = groupLeader != CGameObjectArray::INVALID_INDEX ? groupLeader : (count > 0 ? game->m_characterPortraits[out->leaderIndex] : CGameObjectArray::INVALID_INDEX);

    // The area is read on the world screen only: on the loading screen it is
    // still being built or taken down by the AI thread.
    if (!out->worldActive)
        return;
    if (game->m_visibleArea >= CINFGAME_MAX_AREAS)
        return;
    CGameArea* area = game->m_gameAreas[game->m_visibleArea];
    if (!area)
        return;
    CInfinity* infinity = area->GetInfinity();
    if (!infinity)
        return;
    const CRect clear = infinity->GetScreenClearView();
    if (clear.right > clear.left && clear.bottom > clear.top) {
        out->view.left = clear.left;
        out->view.top = clear.top;
        out->view.right = clear.right;
        out->view.bottom = clear.bottom;
    }

    bool hasLeader = false;
    {
        SharedObject shared(&game->m_cObjectArray, leaderId);
        CGameObject* object = shared.get();
        CGameSprite* leader = object && object->m_objectType == CGameObject::TYPE_SPRITE ? static_cast<CGameSprite*>(object) : nullptr;
        if (leader) {
            hasLeader = true;
            out->hasLeader = true;
            out->leaderX = leader->m_pos.x;
            out->leaderY = leader->m_pos.y;
            out->facing = leader->m_nDirection;
            const CPoint screen = ScreenPoint(infinity, leader->m_pos);
            if (screen.x >= clear.left && screen.x < clear.right && screen.y >= clear.top && screen.y < clear.bottom) {
                out->hasLeaderScreen = true;
                out->leaderScreenX = screen.x;
                out->leaderScreenY = screen.y;
            }
        }
    }
    if (!out->wantTargets || !hasLeader || !out->worldActive)
        return;
    CollectTargets(game, area, infinity, clear, out);
}

const bool g_worldReaderRegistered = (platform::gamepad::SetWorldReader(&ReadWorldForGamepad), true);
const bool g_cleanHudRegistered = (platform::gamepad::SetCleanHudSetter(&SetCleanHudFromPad), true);

}
