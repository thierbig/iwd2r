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
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "platform/gamepad.h"
#include "render/world_zoom.h"

#include <cmath>

namespace {

using platform::gamepad::Target;
using platform::gamepad::TargetKind;
using platform::gamepad::World;

// The object an id names: CGameObjectArray::GetShare's THREAD_ASYNCH lookup
// without the call (no share taken, as StateDumpSources' ObjectById).
CGameObject* ObjectById(CBaldurChitin* chitin, LONG id)
{
    CInfGame* game = chitin->m_pObjectGame;
    if (!game)
        return nullptr;
    const CGameObjectArray& objects = game->m_cObjectArray;
    const SHORT index = static_cast<SHORT>((id >> 16) & 0x7FFF);
    if (id == -1 || objects.m_nMaxArrayIndex < index || (id & 0x8000) != 0
        || objects.m_nNextObjectId <= static_cast<SHORT>(id) || !objects.m_pArray) {
        return nullptr;
    }
    const CGameObjectArrayEntry& entry = objects.m_pArray[index];
    if (entry.m_objectId != static_cast<SHORT>(id))
        return nullptr;
    return entry.m_objectPtr;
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

void CollectTargets(CBaldurChitin* chitin, CInfGame* game, CGameArea* area, CInfinity* infinity, const CRect& clear, World* out)
{
    game->BeginListManipulation(area);
    for (CTypedPtrList<CPtrList, int*>* list : { &area->m_lVertSort, &area->m_lVertSortBack, &area->m_lVertSortFlight }) {
        POSITION pos = list->GetHeadPosition();
        while (pos != NULL) {
            const LONG id = static_cast<LONG>(reinterpret_cast<INT_PTR>(list->GetNext(pos)));
            CGameObject* object = ObjectById(chitin, id);
            if (!object)
                continue;
            if (object->m_objectType == CGameObject::TYPE_DOOR) {
                AddTarget(infinity, clear, object, TargetKind::Door, out);
            } else if (object->m_objectType == CGameObject::TYPE_CONTAINER) {
                const CGameContainer* container = static_cast<const CGameContainer*>(object);
                AddTarget(infinity, clear, object, container->m_nPileVidCell > 0 ? TargetKind::Loot : TargetKind::Container, out);
            } else if (object->m_objectType == CGameObject::TYPE_TRIGGER) {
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

void ReadWorldForGamepad(World* out)
{
    CBaldurChitin* chitin = g_pBaldurChitin;
    if (!chitin)
        return;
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

    CGameObject* object = ObjectById(chitin, leaderId);
    CGameSprite* leader = object && object->m_objectType == CGameObject::TYPE_SPRITE ? static_cast<CGameSprite*>(object) : nullptr;
    if (leader) {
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
    if (!out->wantTargets || !leader)
        return;
    CollectTargets(chitin, game, area, infinity, clear, out);
}

const bool g_worldReaderRegistered = (platform::gamepad::SetWorldReader(&ReadWorldForGamepad), true);

}
