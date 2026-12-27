// Quickloot, IWD2EE's strip of ten slots above the toolbar with the items of
// every pile on the ground the looter can see, and the button that opens it.
//
// What it shows and does is IEex's (IEex_Gui_State.lua:1020-1204, 1369-1455,
// 2660-2821 and 2940-3004, IEex_Gui_Patch.lua:71-520, by Bubb and the IWD2EE
// team; docs/THIRD_PARTY.md); no code is copied. IEex lays the strip over the
// world. Here the strip makes the world's view shorter, as the engine's own
// panels do, so that everything made of that view (the world beside the
// panels, UI scaling, where a click goes) knows of it.
#include <algorithm>
#include <atomic>
#include <mutex>
#include <vector>

#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CDerivedStats.h"
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CIcon.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CItem.h"
#include "CMessage.h"
#include "CScreenInventory.h"
#include "CScreenWorld.h"
#include "CUIControlButton.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidInf.h"
#include "CVidMosaic.h"
#include "ScreenLayout.h"
#include "ieex/ui_logic.h"

namespace iwd2ee {

namespace {

    constexpr DWORD kStripPanel = 23;
    constexpr DWORD kToolbarPanel = 1;
    constexpr DWORD kContainerPanel = 8;
    constexpr DWORD kCommPanels[] = { 0, 22 };
    constexpr DWORD kToggleControl = 15;
    constexpr int kSlots = 10;
    constexpr DWORD kPrevControl = 10;
    constexpr DWORD kNextControl = 11;
    constexpr DWORD kBackControl = 12;
    constexpr DWORD kInputToolbar = 0x20;
    constexpr WORD kGroundPile = 4;
    constexpr SHORT kFirstBackpackSlot = 18;
    constexpr STRREF kGroundItem = 12011;
    constexpr int kResBam = 1000;
    constexpr int kResMos = 1004;
    // The width of the strip's picture, and of the 800 wide toolbar's place
    // in it: its slots lie 112 to the left of the 1024 wide one's.
    constexpr int kStripWidth = 1024;
    constexpr int kNarrowOffset = 112;
    const char* const kStripMosaic = "B3QKLOOT";
    const char* const kToggleBam = "USGBTNQL";

    // An item on the ground. The pointer is only compared: the slot is found
    // again in the pile whenever the item is drawn or taken.
    struct Entry {
        LONG container;
        const CItem* item;

        bool operator==(const Entry& other) const { return container == other.container && item == other.item; }
    };

    struct State {
        // Guards items, first and looter: the game thread writes them, the
        // drawing reads them. Never held while an object is asked for.
        std::mutex mutex;
        std::vector<Entry> items;
        int first = 0;
        LONG looter = CGameObjectArray::INVALID_INDEX;

        std::atomic<bool> on { false };
        std::atomic<LONG> hovered { CGameObjectArray::INVALID_INDEX };

        // The game thread's: the toolbar's view, its bottom without the strip
        // and with it. laid: CInfinity::stru_8E79B8 is the one with it.
        std::atomic<bool> laid { false };
        std::atomic<LONG> base { -1 };
        std::atomic<LONG> shortened { -1 };
        POINT looterPos = { 0, 0 };
    };

    // Never destroyed: the game thread may still use it when the process ends.
    State& S()
    {
        static State* const s = new State;
        return *s;
    }

    bool g_enabled = false;
    STRREF g_tooltip = static_cast<STRREF>(-1);

    CGameObjectArray* Objects()
    {
        return g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    }

    template <class T>
    T* Share(LONG id)
    {
        CGameObject* pObject = NULL;
        BYTE rc;
        do {
            rc = Objects()->GetShare(id, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);
        return rc == CGameObjectArray::SUCCESS ? static_cast<T*>(pObject) : NULL;
    }

    void Unshare(LONG id)
    {
        Objects()->ReleaseShare(id, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    }

    bool HasResource(const char* name, int type)
    {
        return g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(CResRef(name), type, FALSE) != NULL;
    }

    bool CanLoot(LONG id)
    {
        if (id == CGameObjectArray::INVALID_INDEX || g_pBaldurChitin->GetObjectGame()->GetCharacterPortraitNum(id) == -1) {
            return false;
        }
        CGameSprite* pSprite = Share<CGameSprite>(id);
        if (pSprite == NULL) {
            return false;
        }
        const bool can = pSprite->GetArea() != NULL && (pSprite->GetBaseStats()->m_generalState & STATE_DEAD) == 0;
        Unshare(id);
        return can;
    }

    // The first selected character, or the first of the party.
    LONG FindLooter()
    {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        const LONG leader = pGame->GetGroup()->GetGroupLeader();
        if (CanLoot(leader)) {
            return leader;
        }
        for (SHORT i = 0; i < pGame->GetNumCharacters(); i++) {
            const LONG id = pGame->GetCharacterId(i);
            if (CanLoot(id)) {
                return id;
            }
        }
        return CGameObjectArray::INVALID_INDEX;
    }

    // Every item of the piles the looter sees: the nearest pile first, a
    // pile's items in their own order.
    std::vector<Entry> FindItems(LONG looter, POINT* pos)
    {
        struct Pile {
            int distance;
            std::vector<Entry> items;
        };
        std::vector<Pile> piles;

        CGameSprite* pLooter = Share<CGameSprite>(looter);
        if (pLooter == NULL) {
            return {};
        }
        const CPoint from = pLooter->GetPos();
        *pos = from;
        CGameArea* pArea = pLooter->GetArea();
        const BYTE* terrain = pLooter->GetVisibleTerrainTable();
        POSITION at = pArea != NULL && terrain != NULL ? pArea->m_lVertSortBack.GetHeadPosition() : NULL;
        while (at != NULL) {
            // The list keeps ids in its pointers.
            const LONG id = static_cast<LONG>(reinterpret_cast<INT_PTR>(pArea->m_lVertSortBack.GetNext(at)));
            CGameObject* pObject = Share<CGameObject>(id);
            if (pObject == NULL) {
                continue;
            }
            if (pObject->GetObjectType() == CGameObject::TYPE_CONTAINER) {
                CGameContainer* pPile = static_cast<CGameContainer*>(pObject);
                const CPoint to = pPile->GetPos();
                if (pPile->m_containerType == kGroundPile && pPile->m_lstItems.GetCount() > 0
                    && pArea->CheckLOS(from, to, terrain, TRUE)) {
                    Pile pile { ui::GroundDistance(from.x - to.x, from.y - to.y), {} };
                    POSITION item = pPile->m_lstItems.GetHeadPosition();
                    while (item != NULL) {
                        const CItem* pItem = pPile->m_lstItems.GetNext(item);
                        // A slot just emptied, until the pile is compressed.
                        if (pItem != NULL) {
                            pile.items.push_back({ id, pItem });
                        }
                    }
                    piles.push_back(std::move(pile));
                }
            }
            Unshare(id);
        }
        Unshare(looter);

        std::stable_sort(piles.begin(), piles.end(), [](const Pile& a, const Pile& b) { return a.distance < b.distance; });
        std::vector<Entry> items;
        for (const Pile& pile : piles) {
            items.insert(items.end(), pile.items.begin(), pile.items.end());
        }
        return items;
    }

    // Where the item lies in its pile now; -1 when it is gone.
    SHORT FindSlot(const Entry& entry)
    {
        CGameObject* pObject = Share<CGameObject>(entry.container);
        if (pObject == NULL) {
            return -1;
        }
        SHORT nFound = -1;
        if (pObject->GetObjectType() == CGameObject::TYPE_CONTAINER) {
            CGameContainer* pPile = static_cast<CGameContainer*>(pObject);
            SHORT nSlot = 0;
            for (POSITION at = pPile->m_lstItems.GetHeadPosition(); at != NULL; nSlot++) {
                if (pPile->m_lstItems.GetNext(at) == entry.item) {
                    nFound = nSlot;
                    break;
                }
            }
        }
        Unshare(entry.container);
        return nFound;
    }

    bool EntryAt(int slot, Entry* entry, LONG* looter)
    {
        State& s = S();
        const std::lock_guard<std::mutex> lock(s.mutex);
        const size_t index = static_cast<size_t>(s.first + slot);
        *looter = s.looter;
        if (index >= s.items.size()) {
            return false;
        }
        *entry = s.items[index];
        return true;
    }

    CUIPanel* StripPanel()
    {
        return g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(kStripPanel);
    }

    void InvalidateStrip()
    {
        CUIPanel* pPanel = StripPanel();
        if (pPanel != NULL) {
            pPanel->InvalidateRect(NULL);
        }
    }

    void TurnPage(int by)
    {
        State& s = S();
        {
            const std::lock_guard<std::mutex> lock(s.mutex);
            s.first = ui::ClampFirst(s.first + by, static_cast<int>(s.items.size()), kSlots);
        }
        InvalidateStrip();
    }

    // Back into the pile, or to where the looter stands.
    void PutBack(LONG container, SHORT nSlot, CItem* pItem, LONG looter)
    {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        STRREF error;
        if ((!pGame->SwapItemGround(container, nSlot, pItem, error, 0xFFFF, FALSE) || pItem != NULL)
            && !pGame->SwapItemGround(container, SHRT_MAX, pItem, error, 0xFFFF, FALSE)) {
            pGame->PutBackItem(pItem, looter);
        }
    }

    // What a click on an item of the engine's container panel does (0x6957E0):
    // the whole stack goes into the first free slot of the backpack, gold to
    // the party's; with the backpack full nothing happens.
    void Take(const Entry& entry, LONG looter)
    {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
        const SHORT nPortrait = pGame->GetCharacterPortraitNum(looter);
        const SHORT nSlot = FindSlot(entry);
        if (nPortrait == -1 || nSlot == -1) {
            return;
        }

        CGameSprite* pLooter = Share<CGameSprite>(looter);
        if (pLooter == NULL) {
            return;
        }
        const bool can = pLooter->InControl() && pGame->CanTakeContainerItem(entry.container, nSlot, pLooter, nPortrait);
        Unshare(looter);
        if (!can) {
            return;
        }

        CItem* pItem = NULL;
        STRREF error;
        if (!pGame->SwapItemGround(entry.container, nSlot, pItem, error, 0xFFFF, FALSE) || pItem == NULL) {
            return;
        }
        g_pBaldurChitin->m_pEngineInventory->PlaySwapSound(NULL, pItem);

        if (pItem->GetResRef() == "MISC07") {
            pGame->AddPartyGold(pItem->GetUsageCount(0));
            pGame->AddDisposableItem(pItem);
        } else {
            const SHORT nEnd = kFirstBackpackSlot + CScreenInventory::PERSONAL_INVENTORY_SIZE;
            SHORT nFree = kFirstBackpackSlot;
            for (; nFree < nEnd; nFree++) {
                CItem* pThere = NULL;
                STRREF description;
                CResRef cResIcon;
                CResRef cResItem;
                WORD wCount;
                pGame->InventoryInfoPersonal(nPortrait, nFree, pThere, description, cResIcon, cResItem, wCount, TRUE);
                if (cResIcon == "") {
                    break;
                }
            }
            if (nFree >= nEnd || !pGame->SwapItemPersonalInventory(nPortrait, pItem, nFree, error, 0xFFFF, FALSE, TRUE)) {
                PutBack(entry.container, nSlot, pItem, looter);
                return;
            }
        }

        // The pile closes the gap, or goes when it is empty.
        g_pBaldurChitin->GetMessageHandler()->AddMessage(
            new CMessageContainerAddItem(CItem(), SHRT_MAX, TRUE, entry.container, entry.container), FALSE);
    }

    // The strip's picture, behind its slots. A control and not the panel's own
    // background, because the 800 wide toolbar shows another part of it.
    class StripBack : public CUIControlBase {
    public:
        StripBack(CUIPanel* pPanel, UI_CONTROL* pInfo, int nOffset)
            : CUIControlBase(pPanel, pInfo, 1)
            , m_nOffset(nOffset)
        {
            m_mosaic.SetResRef(CResRef(kStripMosaic), FALSE, TRUE);
            m_mosaic.m_bDoubleSize = pPanel->m_pManager->m_bDoubleSize;
        }
        BOOL OnLButtonDown(CPoint) override { return FALSE; }
        void TimerAsynchronousUpdate(BOOLEAN) override { }
        void InvalidateRect() override { }
        BOOL NeedRender() override { return FALSE; }
        BOOL Render(BOOL) override
        {
            const CPoint at = m_pPanel->m_ptOrigin - CPoint(m_nOffset, 0);
            CRect rMosaic = m_rDirty;
            rMosaic.OffsetRect(-at.x, -at.y);
            return m_mosaic.Render(CVIDINF_SURFACE_BACK, at.x, at.y, rMosaic, m_rDirty, 0x1, FALSE);
        }

    private:
        CVidMosaic m_mosaic;
        int m_nOffset;
    };

    class StripButton : public CUIControlButton {
    public:
        StripButton(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo)
            : CUIControlButton(pPanel, pInfo, LBUTTON, 1)
        {
        }
        // A quick second click is a click of its own.
        BOOL OnLButtonDblClk(CPoint pt) override { return OnLButtonDown(pt); }
        void OnLButtonClick(CPoint pt) override = 0;
    };

    class PageButton : public StripButton {
    public:
        using StripButton::StripButton;
        void OnLButtonClick(CPoint) override { TurnPage(m_nID == kPrevControl ? -kSlots : kSlots); }
    };

    class ToggleButton : public StripButton {
    public:
        using StripButton::StripButton;
        void OnLButtonClick(CPoint) override { ToggleQuickloot(); }
    };

    class SlotButton : public StripButton {
    public:
        SlotButton(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo)
            : StripButton(pPanel, pInfo)
        {
            // The item's own sound, not the click.
            field_662 = 0;
        }

        void OnLButtonClick(CPoint) override
        {
            Entry entry;
            LONG looter;
            if (EntryAt(static_cast<int>(m_nID), &entry, &looter)) {
                Take(entry, looter);
                InvalidateStrip();
            }
        }

        // The ground slot of the engine's container panel (0x696140), for an
        // item of any pile.
        BOOL Render(BOOL bForce) override
        {
            if (!CUIControlButton::Render(bForce)) {
                return FALSE;
            }

            STRREF strToolTip = kGroundItem;
            Entry entry;
            LONG looter;
            if (EntryAt(static_cast<int>(m_nID), &entry, &looter)) {
                CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
                const SHORT nSlot = FindSlot(entry);
                CItem* pItem = NULL;
                STRREF description;
                CResRef cResIcon;
                CResRef cResItem;
                WORD wCount;
                if (nSlot != -1) {
                    pGame->InventoryInfoGround(entry.container, nSlot, pItem, description, cResIcon, cResItem, wCount);
                }
                if (pItem != NULL && pItem == entry.item && cResIcon != "") {
                    strToolTip = description;
                    RenderItem(pItem, cResIcon, wCount, looter);
                }
            }
            SetToolTipStrRef(strToolTip, static_cast<STRREF>(-1), static_cast<STRREF>(-1));
            return TRUE;
        }

    private:
        void RenderItem(CItem* pItem, const CResRef& cResIcon, WORD wCount, LONG looter)
        {
            CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
            const BOOL bDoubleSize = m_pPanel->m_pManager->m_bDoubleSize;
            const CRect rFrame(m_pPanel->m_ptOrigin + m_ptOrigin, m_size);
            const CPoint pos(rFrame.left, rFrame.top);
            CRect rClip;
            rClip.IntersectRect(rFrame, m_rDirty);

            CIcon::RenderIcon(0, pos, m_size, rClip, cResIcon, bDoubleSize, 0, wCount, FALSE, 0, FALSE, 0);

            const char* state = NULL;
            const SHORT nPortrait = pGame->GetCharacterPortraitNum(looter);
            const bool identified = (pItem->m_flags & 0x1) != 0;
            STRREF error = static_cast<STRREF>(-1);
            if (!identified) {
                state = "STORTIN2";
            } else if (nPortrait != -1 && !pGame->CheckIfPlayerInPortraitSlotCanUseItem(nPortrait, pItem, &error, FALSE)) {
                state = "STORTINT";
            } else {
                CGameSprite* pLooter = Share<CGameSprite>(looter);
                if (pLooter != NULL) {
                    const INT nUsable = pGame->CheckItemUsable(pLooter, pItem);
                    state = nUsable == 2 ? "STORTIN4" : nUsable == 0 ? "STORTINT"
                                                                     : NULL;
                    if (nUsable == 1) {
                        TintLearnableScroll(pLooter, pItem, pos.x, pos.y, rClip, bDoubleSize);
                    }
                    Unshare(looter);
                }
            }
            if (state != NULL) {
                CVidCell tint(CResRef(state), bDoubleSize);
                tint.Render(0, pos.x, pos.y, rClip, NULL, 0, 2, 0xC0);
            }
            if (identified && (pItem->m_flags & 0x8) != 0) {
                CVidCell magic(CResRef("STORTIN3"), bDoubleSize);
                magic.Render(0, pos.x, pos.y, rClip, NULL, 0, 2, 0xC0);
            }
        }
    };

    struct ButtonArt {
        const char* bam;
        BYTE up;
        BYTE down;
    };

    // at and size are on the screen, as the other controls of the panel have
    // them after their constructor doubled them where the UI is.
    template <class T>
    T* AddButton(CUIPanel* pPanel, DWORD nId, const ButtonArt& art, CPoint at, CSize size)
    {
        const int scale = pPanel->m_pManager->m_bDoubleSize ? 2 : 1;
        UI_CONTROL_BUTTON info = {};
        info.base.nID = nId;
        info.base.x = static_cast<WORD>(at.x / scale);
        info.base.y = static_cast<WORD>(at.y / scale);
        info.base.nWidth = static_cast<WORD>(size.cx / scale);
        info.base.nHeight = static_cast<WORD>(size.cy / scale);
        CResRef(art.bam).GetResRef(info.refBam);
        info.nNormalFrame = art.up;
        info.nPressedFrame = art.down;
        info.nDisabledFrame = art.up;
        T* pButton = new T(pPanel, &info);
        pPanel->m_lControls.AddTail(pButton);
        return pButton;
    }

    void AddToggles(CUIManager* pManager)
    {
        const bool narrow = pManager->GetPanel(kToolbarPanel)->m_size.cx < kStripWidth * (pManager->m_bDoubleSize ? 2 : 1);
        const int scale = pManager->m_bDoubleSize ? 2 : 1;
        for (DWORD nPanel : kCommPanels) {
            CUIPanel* pPanel = pManager->GetPanel(nPanel);
            if (pPanel == NULL || pPanel->GetControl(kToggleControl) != NULL) {
                continue;
            }
            ToggleButton* pToggle = AddButton<ToggleButton>(pPanel, kToggleControl, { kToggleBam, 0, 1 },
                CPoint((narrow ? 705 : 817) * scale, 73 * scale), CSize(29 * scale, 34 * scale));
            pToggle->SetActive(static_cast<BOOLEAN>(pPanel->m_bActive));
            pToggle->SetToolTipStrRef(g_tooltip, static_cast<STRREF>(-1), static_cast<STRREF>(-1));
            pToggle->SetToolTipHotKey(0xFFFF, 0xFFFF, QuicklootKeyText());
        }
    }

    bool AddStrip(CUIManager* pManager)
    {
        CUIPanel* pToolbar = pManager->GetPanel(kToolbarPanel);
        CUIPanel* pContainer = pManager->GetPanel(kContainerPanel);
        CUIControlBase* pSlotSize = pContainer != NULL ? pContainer->GetControl(0) : NULL;
        CUIControlBase* pPrev = pToolbar->GetControl(6);
        CUIControlBase* pNext = pToolbar->GetControl(17);
        if (pSlotSize == NULL || pPrev == NULL || pNext == NULL) {
            return false;
        }

        const int scale = pManager->m_bDoubleSize ? 2 : 1;
        UI_PANELHEADER header = {};
        header.nPanelID = kStripPanel;
        header.nWidth = static_cast<WORD>(pToolbar->m_size.cx / scale);
        header.nHeight = static_cast<WORD>(pToolbar->m_size.cy / scale);
        pManager->AddPanel(&header);
        CUIPanel* pStrip = pManager->GetPanel(kStripPanel);
        if (pStrip == NULL) {
            return false;
        }

        UI_CONTROL back = {};
        back.nID = kBackControl;
        back.nWidth = header.nWidth;
        back.nHeight = header.nHeight;
        pStrip->m_lControls.AddTail(new StripBack(pStrip, &back, header.nWidth < kStripWidth ? kNarrowOffset * scale : 0));
        for (int i = 0; i < kSlots; i++) {
            CUIControlBase* pAction = pToolbar->GetControl(7 + i);
            if (pAction != NULL) {
                AddButton<SlotButton>(pStrip, i, { "STONSLOT", 0, 0 }, pAction->m_ptOrigin + CPoint(scale, scale), pSlotSize->m_size);
            }
        }
        AddButton<PageButton>(pStrip, kPrevControl, { "GUIBTACT", 48, 49 }, pPrev->m_ptOrigin, pPrev->m_size);
        AddButton<PageButton>(pStrip, kNextControl, { "GUIBTACT", 52, 53 }, pNext->m_ptOrigin, pNext->m_size);
        pStrip->SetActive(FALSE);
        return true;
    }

    // The toolbar's view with the strip on top of the toolbar; -1 when the
    // toolbar is not there.
    LONG ShortenedBottom(const CUIPanel* pStrip, LONG base, CPoint* at)
    {
        const iwd2r::ScreenLayout& layout = iwd2r::CurrentScreenLayout();
        const std::vector<RECT> panels = iwd2r::WorldPanelRects(layout, base);
        if (panels.empty()) {
            return -1;
        }
        const LONG depth = panels[0].bottom - panels[0].top + pStrip->m_size.cy;
        at->x = panels[0].left;
        at->y = panels[0].bottom - depth;
        return layout.screenHeight - iwd2r::ReservedDepth(depth, layout.worldUiScale, layout.worldScale);
    }

    void SetToolbarView(CScreenWorld* pWorld, LONG from, LONG to)
    {
        CInfinity::stru_8E79B8.bottom = to;
        if (pWorld->GetNewViewSize().bottom == from) {
            pWorld->SetNewViewSize(CInfinity::stru_8E79B8, FALSE);
        }
    }

    void Lift(CScreenWorld* pWorld)
    {
        State& s = S();
        if (s.laid) {
            s.laid = false;
            SetToolbarView(pWorld, s.shortened, s.base);
        }
    }

    void Lay(CScreenWorld* pWorld)
    {
        State& s = S();
        CUIPanel* pStrip = StripPanel();
        if (s.laid && CInfinity::stru_8E79B8.bottom == s.shortened) {
            // An area entered since the last tick may still have the other view.
            SetToolbarView(pWorld, s.base, s.shortened);
            return;
        }
        s.laid = false;
        CPoint at;
        const LONG base = CInfinity::stru_8E79B8.bottom;
        const LONG shortened = ShortenedBottom(pStrip, base, &at);
        if (shortened <= 0) {
            return;
        }
        s.base = base;
        s.shortened = shortened;
        s.laid = true;
        pStrip->m_ptOrigin = at;
        pStrip->m_ptBaseOrigin = at;
        SetToolbarView(pWorld, base, shortened);
    }

    // The pile of the item under the mouse, to be shown in the world.
    LONG FindHovered(const CUIPanel* pStrip)
    {
        const CPoint pt = CPoint(g_pBaldurChitin->m_ptPointer) - pStrip->m_ptOrigin;
        if (pStrip->m_bActive) {
            POSITION at = pStrip->m_lControls.GetHeadPosition();
            while (at != NULL) {
                CUIControlBase* pControl = pStrip->m_lControls.GetNext(at);
                Entry entry;
                LONG looter;
                if (pControl->m_nID < static_cast<DWORD>(kSlots) && pControl->IsOver(pt)
                    && EntryAt(static_cast<int>(pControl->m_nID), &entry, &looter)) {
                    return entry.container;
                }
            }
        }
        return CGameObjectArray::INVALID_INDEX;
    }

    void Refresh()
    {
        State& s = S();
        const LONG looter = FindLooter();
        POINT pos = { 0, 0 };
        std::vector<Entry> items;
        if (looter != CGameObjectArray::INVALID_INDEX) {
            items = FindItems(looter, &pos);
        }
        bool changed;
        {
            const std::lock_guard<std::mutex> lock(s.mutex);
            const bool moved = looter != s.looter || pos.x != s.looterPos.x || pos.y != s.looterPos.y;
            const int first = moved ? 0 : ui::ClampFirst(s.first, static_cast<int>(items.size()), kSlots);
            changed = looter != s.looter || first != s.first || items != s.items;
            s.looter = looter;
            s.looterPos = pos;
            s.first = first;
            s.items = std::move(items);
        }
        if (changed) {
            InvalidateStrip();
        }
    }

} // namespace

void ToggleQuickloot()
{
    if (g_enabled) {
        S().on = !S().on;
        TurnPage(-INT_MAX / 2);
    }
}

void SetQuickloot(bool enabled, STRREF strTooltip)
{
    g_tooltip = strTooltip;
    g_enabled = enabled && HasResource(kStripMosaic, kResMos) && HasResource(kToggleBam, kResBam);
}

void ShowQuicklootKey()
{
    for (DWORD nPanel : kCommPanels) {
        CUIPanel* pPanel = g_pBaldurChitin->m_pEngineWorld->GetManager()->GetPanel(nPanel);
        CUIControlBase* pToggle = pPanel != NULL ? pPanel->GetControl(kToggleControl) : NULL;
        if (pToggle != NULL) {
            pToggle->SetToolTipHotKey(0xFFFF, 0xFFFF, QuicklootKeyText());
        }
    }
}

void OnWorldPanelsMade(CScreenWorld* pWorld)
{
    State& s = S();
    if (s.laid) {
        // The views of the game before this one are gone.
        s.laid = false;
        CInfinity::stru_8E79B8.bottom = s.base;
    }
    s.hovered = CGameObjectArray::INVALID_INDEX;
    {
        const std::lock_guard<std::mutex> lock(s.mutex);
        s.items.clear();
        s.first = 0;
        s.looter = CGameObjectArray::INVALID_INDEX;
    }

    CUIManager* pManager = pWorld->GetManager();
    if (g_enabled && pManager->GetPanel(kStripPanel) == NULL && pManager->GetPanel(kToolbarPanel) != NULL && AddStrip(pManager)) {
        AddToggles(pManager);
    }
}

void OnWorldPanelsChange(CScreenWorld* pWorld)
{
    Lift(pWorld);
}

void OnWorldScreenTick(CScreenWorld* pWorld)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CUIManager* pManager = pWorld->GetManager();
    CUIPanel* pStrip = g_enabled ? pManager->GetPanel(kStripPanel) : NULL;
    if (pStrip == NULL || !pGame->m_bGameLoaded || pGame->GetVisibleArea() == NULL) {
        return;
    }

    State& s = S();
    if (!pManager->m_bHidden) {
        if (s.on) {
            Lay(pWorld);
        } else {
            Lift(pWorld);
        }
    }
    if (s.on) {
        Refresh();
    }
    s.hovered = s.laid ? FindHovered(pStrip) : CGameObjectArray::INVALID_INDEX;
}

void OnWorldScreenDraw(CScreenWorld* pWorld)
{
    CUIManager* pManager = pWorld->GetManager();
    CUIPanel* pStrip = g_enabled ? pManager->GetPanel(kStripPanel) : NULL;
    if (pStrip == NULL) {
        return;
    }

    // The strip shows over the toolbar's view only: a dialog, a container and
    // the death screen ask for a view of their own.
    const State& s = S();
    const bool shown = s.laid && pWorld->GetNewViewSize().bottom == s.shortened;
    const bool enabled = shown && (g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode & kInputToolbar) != 0;
    if (pStrip->m_bActive == static_cast<BOOL>(enabled) && pStrip->m_bInactiveRender == static_cast<BOOL>(shown && !enabled)) {
        return;
    }
    pStrip->m_bEnabled = enabled || !shown;
    pStrip->SetActive(enabled);
    pStrip->SetInactiveRender(shown && !enabled);
    pStrip->InvalidateRect(NULL);
}

LONG QuicklootPile()
{
    return S().hovered;
}

} // namespace iwd2ee
