// The description of a spell or innate ability of the action bar, in a panel
// of its own over the world: right click on its button.
//
// What it shows and does is IEex's (IEex_Gui_State.lua:1210-1255, 1370-1392,
// 1460-1475, 1577-1596 and 3307-3412, IEex_Gui_Patch.lua:736-840, by Bubb and
// the IWD2EE team; docs/THIRD_PARTY.md); no code is copied. IEex leaves the
// panel open whatever happens in the world; here it closes when the player
// loses the game's input (a dialog, a cut scene).
#include <algorithm>
#include <iterator>

#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CButtonData.h"
#include "CGameButtonList.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CScreenSpellbook.h"
#include "CScreenWorld.h"
#include "CSpell.h"
#include "CUIControlButton.h"
#include "CUIControlLabel.h"
#include "CUIControlScrollBar.h"
#include "CUIControlTextDisplay.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "ScreenLayout.h"

namespace iwd2ee {
namespace {

    constexpr DWORD kPanel = 50;
    constexpr DWORD kNameControl = 1;
    constexpr DWORD kIconControl = 2;
    constexpr DWORD kTextControl = 3;
    constexpr DWORD kScrollControl = 4;
    constexpr DWORD kDoneControl = 5;
    constexpr DWORD kBackControl = 6;
    constexpr WORD kWidth = 429;
    constexpr WORD kHeight = 446;
    constexpr STRREF kTitle = 16189; // "Spell Information"
    constexpr STRREF kDone = 11973;
    constexpr int kResMos = 1004;
    const char* const kMosaic = "GUISPLHB";
    // The action bar's lists of spells and innate abilities, to choose one for
    // a quick button (102, 107) and to use one (103, 106), and their buttons.
    constexpr INT kListStates[] = { 102, 103, 106, 107 };
    constexpr INT kFirstListButton = 21;
    constexpr INT kLastListButton = 32;

    bool g_enabled = false;

    void Close(CUIPanel* pPanel)
    {
        if (pPanel != NULL && pPanel->m_bActive) {
            pPanel->SetActive(FALSE);
            pPanel->m_pManager->InvalidateRect(NULL);
        }
    }

    // Behind the other controls: a click beside them goes no further.
    class Back : public CUIControlBase {
    public:
        Back(CUIPanel* pPanel, UI_CONTROL* pInfo)
            : CUIControlBase(pPanel, pInfo, 1)
        {
        }
        BOOL OnLButtonDown(CPoint) override { return TRUE; }
        BOOL OnLButtonDblClk(CPoint) override { return TRUE; }
        BOOL OnRButtonDown(CPoint) override { return TRUE; }
        void TimerAsynchronousUpdate(BOOLEAN) override { }
        void InvalidateRect() override { }
        BOOL NeedRender() override { return FALSE; }
        BOOL Render(BOOL) override { return FALSE; }
    };

    class DoneButton : public CUIControlButton {
    public:
        DoneButton(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo)
            : CUIControlButton(pPanel, pInfo, LBUTTON, 1)
        {
            SetText(CBaldurEngine::FetchString(kDone));
        }
        void OnLButtonClick(CPoint) override { Close(m_pPanel); }
    };

    UI_CONTROL Place(DWORD nId, WORD x, WORD y, WORD nWidth, WORD nHeight)
    {
        UI_CONTROL info = {};
        info.nID = nId;
        info.x = x;
        info.y = y;
        info.nWidth = nWidth;
        info.nHeight = nHeight;
        return info;
    }

    void AddLabel(CUIPanel* pPanel, DWORD nId, WORD y, STRREF strText)
    {
        UI_CONTROL_LABEL info = {};
        info.base = Place(nId, 22, y, 343, 20);
        info.nText = strText;
        CResRef("NORMAL").GetResRef(info.refTextFont);
        info.nForegroundColor = RGB(255, 255, 255);
        info.nTextFlags = 0x45; // in its colour, in the middle
        pPanel->m_lControls.AddTail(new CUIControlLabel(pPanel, &info));
    }

    void AddControls(CUIPanel* pPanel)
    {
        UI_CONTROL back = Place(kBackControl, 0, 0, kWidth, kHeight);
        pPanel->m_lControls.AddTail(new Back(pPanel, &back));

        AddLabel(pPanel, 0, 22, kTitle);
        AddLabel(pPanel, kNameControl, 52, static_cast<STRREF>(-1));

        UI_CONTROL_BUTTON icon = {};
        icon.base = Place(kIconControl, 375, 22, 32, 32);
        pPanel->m_lControls.AddTail(new CUIControlButtonSpellbookSpellInfoIcon(pPanel, &icon));

        UI_CONTROL_TEXTDISPLAY text = {};
        text.base = Place(kTextControl, 23, 83, 363, 312);
        CResRef("NORMAL").GetResRef(text.refTextFont);
        CResRef("NORMAL").GetResRef(text.refLabelFont);
        text.nTextColor = RGB(255, 255, 255);
        text.nLabelColor = RGB(255, 255, 255);
        text.nScrollBarID = kScrollControl;
        pPanel->m_lControls.AddTail(new CUIControlTextDisplay(pPanel, &text, TRUE));

        UI_CONTROL_SCROLLBAR scroll = {};
        scroll.base = Place(kScrollControl, 396, 82, 12, 313);
        CResRef("GBTNSCRL").GetResRef(scroll.refBam);
        scroll.nScrollUpPressedFrame = 1;
        scroll.nScrollDownNormalFrame = 2;
        scroll.nScrollDownPressedFrame = 3;
        scroll.nTrackFrame = 4;
        scroll.nThumbFrame = 5;
        scroll.nTextDisplayID = kTextControl;
        pPanel->m_lControls.AddTail(new CUIControlScrollBar(pPanel, &scroll));

        UI_CONTROL_BUTTON done = {};
        done.base = Place(kDoneControl, 135, 402, 156, 24);
        CResRef("GBTNMED").GetResRef(done.refBam);
        done.nNormalFrame = 1;
        done.nPressedFrame = 2;
        done.nDisabledFrame = 3;
        pPanel->m_lControls.AddTail(new DoneButton(pPanel, &done));
    }

    CUIPanel* Panel(CScreenWorld* pWorld)
    {
        return g_enabled ? pWorld->GetManager()->GetPanel(kPanel) : NULL;
    }

    void Open(CUIPanel* pPanel, const CResRef& cResRef)
    {
        CSpell cSpell;
        cSpell.SetResRef(cResRef, TRUE, TRUE);
        if (cSpell.pRes == NULL || !cSpell.Demand()) {
            return;
        }
        const CString sName = CBaldurEngine::FetchString(cSpell.GetGenericName());
        const CString sText = CBaldurEngine::FetchString(cSpell.GetDescription());
        cSpell.Release();

        CUIManager* pManager = pPanel->m_pManager;
        CSingleLock lock(&(pManager->field_36), FALSE);
        lock.Lock(INFINITE);
        static_cast<CUIControlLabel*>(pPanel->GetControl(kNameControl))->SetText(sName);
        static_cast<CUIControlButtonSpellbookSpellInfoIcon*>(pPanel->GetControl(kIconControl))->SetSpell(cResRef);
        pPanel->SetActive(TRUE);
        CUIControlTextDisplay* pText = static_cast<CUIControlTextDisplay*>(pPanel->GetControl(kTextControl));
        pText->RemoveAll();
        CBaldurEngine::UpdateText(pText, "%s", static_cast<LPCSTR>(sText));
        pText->SetTopString(pText->m_plstStrings->FindIndex(0));
        lock.Unlock();
    }

} // namespace

void SetSpellInfo(bool enabled)
{
    g_enabled = enabled && g_pBaldurChitin->cDimm.m_cKeyTable.FindKey(CResRef(kMosaic), kResMos, FALSE) != NULL;
}

void AddSpellInfoPanel(CScreenWorld* pWorld)
{
    iwd2r::SetFloatingPanel({ 0, 0, 0, 0 });
    CUIManager* pManager = pWorld->GetManager();
    if (!g_enabled || pManager->GetPanel(kPanel) != NULL) {
        return;
    }
    UI_PANELHEADER header = {};
    header.nPanelID = kPanel;
    header.nWidth = kWidth;
    header.nHeight = kHeight;
    header.nType = 1;
    CResRef(kMosaic).GetResRef(header.refMosaic);
    pManager->AddPanel(&header);
    CUIPanel* pPanel = pManager->GetPanel(kPanel);
    if (pPanel != NULL) {
        AddControls(pPanel);
        pPanel->SetActive(FALSE);
    }
}

void OnActionButtonRightClick(INT nState, INT nButtonType, const CGameButtonList* pList, INT nFirst)
{
    CUIPanel* pPanel = Panel(g_pBaldurChitin->m_pEngineWorld);
    if (pPanel == NULL || pList == NULL || nButtonType < kFirstListButton || nButtonType > kLastListButton
        || std::find(std::begin(kListStates), std::end(kListStates), nState) == std::end(kListStates)) {
        return;
    }
    const INT nIndex = nFirst + nButtonType - kFirstListButton;
    const POSITION pos = nIndex >= 0 && nIndex < pList->GetCount() ? pList->FindIndex(nIndex) : NULL;
    const CButtonData* pData = pos != NULL ? pList->GetAt(pos) : NULL;
    if (pData != NULL) {
        Open(pPanel, pData->m_abilityId.m_res);
    }
}

bool CloseSpellInfo(CScreenWorld* pWorld)
{
    CUIPanel* pPanel = Panel(pWorld);
    if (pPanel == NULL || !pPanel->m_bActive) {
        return false;
    }
    Close(pPanel);
    return true;
}

void CheckSpellInfo(CScreenWorld* pWorld)
{
    if ((g_pBaldurChitin->GetObjectGame()->GetGameSave()->m_mode & 0x1) == 0) {
        CloseSpellInfo(pWorld);
    }
}

void PlaceSpellInfo(CScreenWorld* pWorld)
{
    CUIPanel* pPanel = Panel(pWorld);
    if (pPanel == NULL) {
        return;
    }
    if (!pPanel->m_bActive || pWorld->GetManager()->m_bHidden) {
        iwd2r::SetFloatingPanel({ 0, 0, 0, 0 });
        return;
    }
    const LONG nBottom = pWorld->GetNewViewSize().bottom > 1 ? pWorld->GetNewViewSize().bottom : CInfinity::stru_8E79B8.bottom;
    const CPoint at((iwd2r::CurrentScreenLayout().screenWidth - pPanel->m_size.cx) / 2, (std::max<LONG>)(0, (nBottom - pPanel->m_size.cy) / 2));
    pPanel->m_ptOrigin = at;
    pPanel->m_ptBaseOrigin = at;
    iwd2r::SetFloatingPanel(CRect(at, pPanel->m_size));
    pWorld->m_pCurrentScrollBar = static_cast<CUIControlScrollBar*>(pPanel->GetControl(kScrollControl));
}

void DrawSpellInfo(CScreenWorld* pWorld)
{
    CUIPanel* pPanel = Panel(pWorld);
    CUIManager* pManager = pWorld->GetManager();
    if (pPanel == NULL || !pPanel->m_bActive || pManager->m_bHidden || !pManager->m_bInitialized || pManager->field_18 == 0) {
        return;
    }
    CSingleLock lock(&(pManager->field_36), FALSE);
    lock.Lock(INFINITE);
    pPanel->InvalidateRect(NULL);
    pPanel->Render();
    lock.Unlock();
}

} // namespace iwd2ee
