// Action indicators: over each portrait, what that character is doing (the
// spell, the weapon, the lock...), with a small one for a move, the song, the
// search or the stealth that goes on beside it. A switch of the IEex Options
// menu.
//
// What they show, their places and sizes are IEex's (IEex_Gui_State.lua:
// 636-1018, 1396-1417, 2092-2140 and 2881-2936, by Bubb and the IWD2EE team;
// docs/THIRD_PARTY.md); no code is copied. IEex makes a panel of buttons; here
// they are pictures only, drawn over the world.
#include <algorithm>
#include <array>
#include <map>
#include <mutex>
#include <tuple>
#include <utility>
#include <vector>

#include "Iwd2eeUi.h"

#include "CAIAction.h"
#include "CBaldurChitin.h"
#include "CGameDoor.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CGameTrigger.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CScreenWorld.h"
#include "CSpell.h"
#include "CUIControlBase.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidCell.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "ScreenLayout.h"
#include "ieex/ui_logic.h"
#include "platform/ddraw_shim.h"

namespace iwd2ee {
namespace {

    constexpr DWORD kToolbarPanel = 1;
    constexpr DWORD kStripPanel = 23; // quickloot's, between the two
    constexpr int kPortraits = 6;
    constexpr int kFistSlot = 10;
    constexpr int kPictureInset = 24; // of the 30 of a slot
    constexpr int kSong = 1;
    constexpr int kSearch = 2;
    constexpr int kStealth = 3;

    // A frame of an animation, as large as fits into size x size (0: the
    // whole slot), in the slot's middle.
    struct Icon {
        CResRef res;
        int sequence;
        int frame;
        int size;
    };
    using Icons = std::vector<Icon>;

    // What is over a portrait: the order, and at its left what goes on beside
    // it and, above that, the move.
    enum { kOrder,
        kBeside,
        kMove,
        kSlots };
    using Shown = std::array<Icons, kSlots>;
    // Left, top (from the panels' edge up) and side of each.
    constexpr int kPlaces[kSlots][3] = { { 16, -30, 30 }, { 0, -16, 16 }, { 0, -31, 16 } };

    struct State {
        // Guards shown and orders. Never held while an object is asked for.
        std::mutex mutex;
        std::array<Shown, kPortraits> shown;
        // The orders the party's members were given, before the mod's Lua
        // makes another action of some.
        std::map<LONG, int> orders;

        // The game thread's.
        std::array<ui::OrderMemory<Shown>, kPortraits> memories;
        std::array<LONG, kPortraits> characters {};

        // The main thread's.
        std::map<std::tuple<CString, int, int, int>, ui::Picture> pictures;
        std::vector<std::pair<RECT, Icons>> placed;
    };

    // Never destroyed: the game thread may still use it when the process ends.
    State& S()
    {
        static State* const s = new State;
        return *s;
    }

    CGameObject* Share(LONG id)
    {
        CGameObject* pObject = NULL;
        BYTE rc;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
        return rc == CGameObjectArray::SUCCESS ? pObject : NULL;
    }

    void Unshare(LONG id)
    {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    }

    Icons InSlot(const CResRef& res, int sequence)
    {
        return { { CResRef("STONSLOT"), 0, 0, 0 }, { res, sequence, 0, kPictureInset } };
    }

    CResRef SpellIcon(const CResRef& cResRef)
    {
        CSpell cSpell;
        cSpell.SetResRef(cResRef, TRUE, TRUE);
        RESREF icon = {};
        return cSpell.pRes != NULL && cSpell.GetIcon(icon) ? CResRef(icon) : CResRef("");
    }

    CResRef AbilityIcon(CItem* pItem, INT nAbility)
    {
        CResRef icon("");
        if (pItem != NULL && pItem->Demand()) {
            const ITEM_ABILITY* pAbility = pItem->GetAbility(nAbility);
            if (pAbility != NULL) {
                icon = CResRef(pAbility->quickSlotIcon);
            }
            pItem->Release();
        }
        return icon;
    }

    Icons Cast(const CAIAction& action)
    {
        const CString sSpell = action.m_string1.IsEmpty() ? CString(ui::SpellFile(action.m_specificID).c_str()) : action.m_string1;
        if (sSpell.CompareNoCase("SPIN108") == 0) {
            return { { CResRef("GUIBTACT"), 0, 124, 0 } }; // animal empathy
        }
        const CResRef icon = SpellIcon(CResRef(sSpell));
        return icon != "" ? InSlot(icon, 0) : Icons();
    }

    // The item under way, else the one the order names, by its file or slot.
    Icons UseItem(CGameSprite& sprite, const CAIAction& action)
    {
        CItem* pItem = sprite.m_curItem;
        INT nAbility = pItem != NULL ? sprite.field_55A0 : action.m_specificID2;
        CItem* const* const pItems = sprite.m_equipment.m_items;
        const int nSlots = static_cast<int>(std::size(sprite.m_equipment.m_items));
        if (pItem == NULL && !action.m_string1.IsEmpty()) {
            const CResRef cResRef(action.m_string1);
            CItem* const* const pFound = std::find_if(pItems, pItems + nSlots, [&](const CItem* p) { return p != NULL && p->GetResRef() == cResRef; });
            pItem = pFound != pItems + nSlots ? *pFound : NULL;
        } else if (pItem == NULL && action.m_specificID >= 0 && action.m_specificID < nSlots) {
            pItem = pItems[action.m_specificID];
        }
        const CResRef icon = AbilityIcon(pItem, nAbility);
        return icon != "" ? InSlot(icon, 1) : Icons();
    }

    // The launcher, and over it the weapon or what the launcher shoots.
    Icons Attack(CGameSprite& sprite)
    {
        Icons icons = { { CResRef("STONSLOT"), 0, 0, 0 } };
        const int nSlots = static_cast<int>(std::size(sprite.m_equipment.m_items));
        const int nSlot = sprite.m_equipment.m_selectedWeapon;
        INT nAbility = sprite.m_equipment.m_selectedWeaponAbility;
        CItem* pItem = nSlot < nSlots ? sprite.m_equipment.m_items[nSlot] : NULL;
        if (pItem == NULL) {
            pItem = sprite.m_equipment.m_items[kFistSlot];
            nAbility = 0;
        }
        if (pItem == NULL || !pItem->Demand()) {
            return icons;
        }
        const ITEM_ABILITY* pAbility = pItem->GetAbility(nAbility);
        const BYTE nType = pAbility != NULL ? static_cast<BYTE>(pAbility->type) : static_cast<BYTE>(1);
        CItem* pLauncher = NULL;
        if (nType == 2) {
            SHORT nLauncherSlot;
            pLauncher = sprite.GetLauncher(pAbility, nLauncherSlot);
        }
        pItem->Release();
        if (nType == 4) {
            return icons; // a launcher without anything to shoot
        }
        for (const CResRef& icon : { AbilityIcon(pLauncher, 0), AbilityIcon(pItem, nAbility) }) {
            if (icon != "") {
                icons.push_back({ icon, 1, 0, kPictureInset });
            }
        }
        return icons;
    }

    // A door or a way out, by the cursor over it.
    Icons ByCursor(LONG id, BYTE nType)
    {
        CGameObject* pObject = Share(id);
        if (pObject == NULL) {
            return {};
        }
        int nCursor = -1;
        if (pObject->GetObjectType() == nType) {
            nCursor = static_cast<int>(nType == CGameObject::TYPE_DOOR ? static_cast<CGameDoor*>(pObject)->m_cursorType : static_cast<CGameTrigger*>(pObject)->m_cursorType);
        }
        Unshare(id);
        return nCursor >= 0 ? InSlot(CResRef("B3INDCUR"), nCursor + 1) : Icons();
    }

    Icons OrderIcons(CGameSprite& sprite, const CAIAction& action, int nOrder)
    {
        if (ui::IsCast(nOrder)) {
            return Cast(action);
        }
        if (ui::IsItemUse(nOrder)) {
            return UseItem(sprite, action);
        }
        if (ui::IsAttack(nOrder)) {
            return Attack(sprite);
        }
        if (ui::OrderPicture(nOrder) != -1) {
            return InSlot(CResRef("B3INDCUR"), ui::OrderPicture(nOrder));
        }
        switch (nOrder) {
        case ui::kOrderProtect:
            return { { CResRef("GUIBTACT"), 0, 0, 0 } };
        case ui::kOrderLeaveAreaName:
            return ByCursor(action.m_specificID, CGameObject::TYPE_TRIGGER);
        case ui::kOrderOpenDoor:
            return ByCursor(action.m_specificID, CGameObject::TYPE_DOOR);
        default:
            return {};
        }
    }

    Icons StateIcons(const CGameSprite& sprite)
    {
        switch (sprite.m_nModalState) {
        case kSong: {
            const CSpellResRefList& songs = g_pBaldurChitin->GetObjectGame()->m_songs;
            Icons icons = { { CResRef("GUIBTBUT"), 0, 0, 0 } };
            if (sprite.m_nLastSong < songs.m_nCount) {
                icons.push_back({ SpellIcon(songs.m_pList[sprite.m_nLastSong]), 0, 0, 14 });
            }
            return icons;
        }
        case kSearch:
            return { { CResRef("GUIBTACT"), 0, 36, 0 } };
        case kStealth:
            return { { CResRef("GUIBTACT"), 0, 28, 0 } };
        default:
            return {};
        }
    }

    Icons MoveIcons()
    {
        return { { CResRef("GUIBTBUT"), 0, 0, 0 }, { CResRef("B3MOVE"), 0, 0, 11 } };
    }

    Shown Look(CGameSprite& sprite, ui::OrderMemory<Shown>& memory)
    {
        const CAIAction* pAction = &sprite.m_curAction;
        int nOrder = 0;
        if (pAction->m_actionID != 0) {
            State& s = S();
            const std::lock_guard<std::mutex> lock(s.mutex);
            const auto it = s.orders.find(sprite.m_id);
            nOrder = it != s.orders.end() ? it->second : pAction->m_actionID;
        }
        // Who is told to protect a place walks there first.
        if ((nOrder == ui::kOrderMove || nOrder == ui::kOrderSmallWait) && !sprite.m_queuedActions.IsEmpty()) {
            pAction = sprite.m_queuedActions.GetHead();
            nOrder = pAction->m_actionID;
        }

        Shown shown;
        const bool fresh = memory.Shows(nOrder);
        const Shown* const pLast = fresh ? nullptr : memory.Last();
        const Icons state = StateIcons(sprite);
        if (pLast != nullptr) {
            shown = *pLast;
            if (!state.empty()) {
                shown[kBeside] = state;
            }
        } else {
            const bool move = ui::IsMove(nOrder);
            if (fresh) {
                shown[kOrder] = OrderIcons(sprite, *pAction, nOrder);
                if (move && !state.empty()) {
                    shown[kMove] = MoveIcons();
                }
            }
            shown[kBeside] = !state.empty() || !move ? state : MoveIcons();
        }
        memory.Keep(shown, fresh);
        return shown;
    }

    bool Drawable()
    {
        return ModOptionOn(ModOption::ActionIndicators) && g_pChitin->cVideo.m_nBpp == 32 && !g_pChitin->cVideo.Is3dAccelerated();
    }

    // The frame's own pixels: those that any ground shows under are not.
    ui::Picture Load(const Icon& icon)
    {
        ui::Picture picture;
        CVidCell cell(icon.res, FALSE);
        cell.SequenceSet(static_cast<SHORT>(icon.sequence));
        cell.FrameSet(static_cast<SHORT>(icon.frame));
        CSize size;
        CPoint center;
        if (icon.res == "" || cell.pRes == NULL || !cell.GetCurrentFrameSize(size, FALSE) || !cell.GetCurrentCenterPoint(center, FALSE)
            || size.cx <= 0 || size.cy <= 0 || size.cx > 256 || size.cy > 256) {
            return picture;
        }
        const size_t count = static_cast<size_t>(size.cx) * static_cast<size_t>(size.cy);
        std::vector<uint32_t> onWhite(count, 0xFFFFFF);
        picture.pixels.assign(count, 0);
        for (std::vector<uint32_t>* pInto : { &picture.pixels, &onWhite }) {
            if (!cell.Render(reinterpret_cast<WORD*>(pInto->data()), size.cx * 4, center.x, center.y, 0, -1)) {
                return {};
            }
        }
        picture.width = size.cx;
        picture.height = size.cy;
        for (size_t i = 0; i < count; i++) {
            const uint32_t pixel = picture.pixels[i] & 0xFFFFFF;
            picture.pixels[i] = pixel == (onWhite[i] & 0xFFFFFF) ? pixel | 0xFF000000 : 0;
        }
        return picture;
    }

    const ui::Picture& Fitted(const Icon& icon, int size)
    {
        auto& pictures = S().pictures;
        const auto key = std::make_tuple(CString(icon.res.GetResRefStr()), icon.sequence, icon.frame, size);
        const auto it = pictures.find(key);
        if (it != pictures.end()) {
            return it->second;
        }
        if (pictures.size() > 200) {
            pictures.clear();
        }
        return pictures[key] = ui::Fit(Load(icon), size, size);
    }

} // namespace

void NoteOrder(const CGameSprite& sprite)
{
    if (g_pBaldurChitin->GetObjectGame()->GetCharacterPortraitNum(sprite.m_id) != -1) {
        State& s = S();
        const std::lock_guard<std::mutex> lock(s.mutex);
        if (s.orders.size() > 64) {
            s.orders.clear(); // of games loaded before
        }
        s.orders[sprite.m_id] = sprite.m_curAction.m_actionID;
    }
}

void LookAtOrders()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (!Drawable() || !pGame->m_bGameLoaded || pGame->GetVisibleArea() == NULL) {
        return;
    }
    State& s = S();
    std::array<Shown, kPortraits> shown;
    for (SHORT i = 0; i < kPortraits; i++) {
        const size_t at = static_cast<size_t>(i);
        const LONG id = i < pGame->GetNumCharacters() ? pGame->GetCharacterId(i) : static_cast<LONG>(CGameObjectArray::INVALID_INDEX);
        if (id != s.characters[at]) {
            s.characters[at] = id;
            s.memories[at] = {};
        }
        CGameObject* pObject = id != CGameObjectArray::INVALID_INDEX ? Share(id) : NULL;
        if (pObject == NULL) {
            continue;
        }
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            shown[at] = Look(*static_cast<CGameSprite*>(pObject), s.memories[at]);
        }
        Unshare(id);
    }
    const std::lock_guard<std::mutex> lock(s.mutex);
    s.shown = std::move(shown);
}

void PlaceIndicators(CScreenWorld* pWorld)
{
    State& s = S();
    s.placed.clear();
    CUIManager* pManager = pWorld->GetManager();
    CUIPanel* pToolbar = pManager->GetPanel(kToolbarPanel);
    const iwd2r::ScreenLayout& layout = iwd2r::CurrentScreenLayout();
    if (Drawable() && pToolbar != NULL && pToolbar->m_bActive && !pManager->m_bHidden && layout.worldUiScale >= layout.worldScale) {
        const int k = pManager->m_bDoubleSize ? 2 : 1;
        CUIPanel* pStrip = pManager->GetPanel(kStripPanel);
        const LONG nEdge = pStrip != NULL && (pStrip->m_bActive || pStrip->m_bInactiveRender) ? pStrip->m_ptOrigin.y : pToolbar->m_ptOrigin.y;
        const std::lock_guard<std::mutex> lock(s.mutex);
        for (int i = 0; i < kPortraits; i++) {
            const CUIControlBase* pPortrait = pToolbar->GetControl(static_cast<DWORD>(i));
            for (int j = 0; pPortrait != NULL && j < kSlots; j++) {
                const Icons& icons = s.shown[static_cast<size_t>(i)][static_cast<size_t>(j)];
                if (!icons.empty()) {
                    const LONG x = pToolbar->m_ptOrigin.x + pPortrait->m_ptOrigin.x + kPlaces[j][0] * k;
                    const LONG y = nEdge + kPlaces[j][1] * k;
                    s.placed.push_back({ { x, y, x + kPlaces[j][2] * k, y + kPlaces[j][2] * k }, icons });
                }
            }
        }
    }
    std::vector<RECT> rects;
    for (const auto& place : s.placed) {
        rects.push_back(place.first);
    }
    iwd2r::SetStandingRects(std::move(rects));
}

void DrawIndicators(CVidMode* pVidMode)
{
    State& s = S();
    IDirectDrawSurface* const pSurface = pVidMode->pSurfaces[CVIDINF_SURFACE_BACK];
    if (s.placed.empty() || pSurface == NULL) {
        return;
    }
    // Loaded before the surface is locked.
    struct Draw {
        LONG x;
        LONG y;
        ui::Picture picture;
    };
    std::vector<Draw> draws;
    for (const auto& place : s.placed) {
        const RECT& slot = place.first;
        const int side = slot.right - slot.left;
        const int k = g_pBaldurChitin->m_pEngineWorld->GetManager()->m_bDoubleSize ? 2 : 1;
        for (const Icon& icon : place.second) {
            const ui::Picture& picture = Fitted(icon, icon.size == 0 ? side : icon.size * k);
            draws.push_back({ slot.left + (side - picture.width) / 2, slot.top + (side - picture.height) / 2, picture });
        }
    }
    DDSURFACEDESC ddsd = {};
    ddsd.dwSize = sizeof(ddsd);
    if (pSurface->Lock(NULL, &ddsd, DDLOCK_WAIT, NULL) != DD_OK) {
        return;
    }
    for (const Draw& draw : draws) {
        for (int y = 0; y < draw.picture.height; y++) {
            for (int x = 0; x < draw.picture.width; x++) {
                const LONG px = draw.x + x;
                const LONG py = draw.y + y;
                if (px >= 0 && py >= 0 && px < static_cast<LONG>(ddsd.dwWidth) && py < static_cast<LONG>(ddsd.dwHeight)) {
                    uint32_t& pixel = reinterpret_cast<uint32_t*>(static_cast<BYTE*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(py) * static_cast<ptrdiff_t>(ddsd.lPitch))[px];
                    pixel = ui::Over(pixel, draw.picture.pixels[static_cast<size_t>(y) * static_cast<size_t>(draw.picture.width) + static_cast<size_t>(x)]);
                }
            }
        }
    }
    pSurface->Unlock(ddsd.lpSurface);
}

} // namespace iwd2ee
