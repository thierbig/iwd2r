// The "IEex Options" menu, opened from the options screen, and what its
// switches turn on that has no file of its own.
//
// The menu, its texts, its keys in icewind2.ini and their defaults are IEex's
// (IEex_Gui_State.lua:2257-2372, 2618-2645, 3006-3240 and 3698-3830,
// IEex_Render_State.lua:65-105, by Bubb and the IWD2EE team;
// docs/THIRD_PARTY.md); no code is copied. IEex shows no help until a row is
// clicked; here too, and Enter is Done, which stops the game there.
#include <atomic>

#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CInfGame.h"
#include "CScreenOptions.h"
#include "CUIControlButton3State.h"
#include "CUIControlFactory.h"
#include "CUIControlLabel.h"
#include "CUIControlScrollBar.h"
#include "CUIControlTextDisplay.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "ieex/engine_host.h"
#include "ieex/runtime.h"

namespace iwd2ee {
namespace {

    constexpr DWORD kMainPanel = 2;
    constexpr DWORD kReturnControl = 11;
    constexpr DWORD kOpenControl = 15;
    constexpr DWORD kPanel = 14;
    constexpr DWORD kTitleControl = 0;
    constexpr DWORD kDoneControl = 1;
    constexpr DWORD kCancelControl = 2;
    constexpr DWORD kTextControl = 3;
    constexpr DWORD kScrollControl = 4;
    constexpr DWORD kFirstRowControl = 5; // a label and a switch each
    constexpr DWORD kFirstAreaControl = 20; // the labels' clicks
    constexpr STRREF kDone = 11973;
    constexpr STRREF kCancel = 13727;
    constexpr STRREF kNone = static_cast<STRREF>(-1);
    const char* const kSection = "IEex Options";
    const char* const kIni = ".\\Icewind2.ini";

    struct Row {
        const char* key;
        bool byDefault;
        const char* label; // in IEex_TRA.LUA
        const char* help;
        WORD labelY;
        WORD switchY;
    };
    // By ModOption.
    constexpr Row kRows[] = {
        { "Transparent Fog of War", false, "ex_tra_55902", "ex_tra_55903", 124, 122 },
        { "Action Indicators", true, "ex_tra_55905", "ex_tra_55906", 70, 67 },
        { "Highlight Empty Containers in Gray", true, "ex_tra_55907", "ex_tra_55908", 97, 95 },
        { "Prevent Equipping Armor During Combat", false, "ex_tra_55931", "ex_tra_55932", 151, 150 },
    };
    constexpr int kRowCount = static_cast<int>(sizeof(kRows) / sizeof(kRows[0]));

    // The game thread sets them, the world is drawn on the main thread.
    std::atomic<bool> g_on[kRowCount];
    STRREF g_strTitle = kNone;
    STRREF g_strLabels[kRowCount];
    STRREF g_strHelps[kRowCount];

    DWORD SwitchId(int nRow) { return kFirstRowControl + static_cast<DWORD>(nRow) * 2 + 1; }

    CUIPanel* Panel(CScreenOptions* pOptions) { return pOptions->GetManager()->GetPanel(kPanel); }

    void Open(CScreenOptions* pOptions)
    {
        CUIManager* pManager = pOptions->GetManager();
        CUIPanel* pPanel = pManager->GetPanel(kPanel);
        CSingleLock lock(&(pManager->field_36), FALSE);
        lock.Lock(INFINITE);
        for (int nRow = 0; nRow < kRowCount; nRow++) {
            if (CUIControlBase* pSwitch = pPanel->GetControl(SwitchId(nRow))) {
                static_cast<CUIControlButton3State*>(pSwitch)->SetSelected(g_on[nRow] ? TRUE : FALSE);
            }
        }
        static_cast<CUIControlTextDisplay*>(pPanel->GetControl(kTextControl))->RemoveAll();

        // As CScreenOptions::SummonPopup, which knows its own panels only.
        pManager->KillCapture();
        pOptions->EnableMainPanel(FALSE);
        pOptions->m_lPopupStack.AddTail(pPanel);
        pOptions->ShowPopupPanel(kPanel, TRUE);
        pOptions->EnablePopupPanel(kPanel, TRUE);
        pOptions->m_pCurrentScrollBar = static_cast<CUIControlScrollBar*>(pPanel->GetControl(kScrollControl));
        lock.Unlock();
    }

    void Close(CScreenOptions* pOptions, bool save)
    {
        CUIManager* pManager = pOptions->GetManager();
        CUIPanel* pPanel = pManager->GetPanel(kPanel);
        CSingleLock lock(&(pManager->field_36), FALSE);
        lock.Lock(INFINITE);
        for (int nRow = 0; save && nRow < kRowCount; nRow++) {
            if (CUIControlBase* pSwitch = pPanel->GetControl(SwitchId(nRow))) {
                g_on[nRow] = static_cast<CUIControlButton3State*>(pSwitch)->m_bSelected != FALSE;
                WritePrivateProfileStringA(kSection, kRows[nRow].key, g_on[nRow] ? "1" : "0", kIni);
            }
        }
        pOptions->DismissPopup();
        lock.Unlock();
        if (save) {
            TellRules();
        }
    }

    // Open, Done and Cancel.
    class MenuButton : public CUIControlButton {
    public:
        MenuButton(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo, STRREF strText)
            : CUIControlButton(pPanel, pInfo, LBUTTON, 1)
        {
            SetText(CBaldurEngine::FetchString(strText));
        }
        void OnLButtonClick(CPoint) override
        {
            CScreenOptions* pOptions = g_pBaldurChitin->m_pEngineOptions;
            if (m_nID == kOpenControl) {
                Open(pOptions);
            } else {
                Close(pOptions, m_nID == kDoneControl);
            }
        }
    };

    class Switch : public CUIControlButton3State {
    public:
        Switch(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo)
            : CUIControlButton3State(pPanel, pInfo, LBUTTON, 1)
        {
            m_nNotSelectedFrame = 1;
            m_nSelectedFrame = 3;
        }
    };

    // Over a label: a click shows what the switch does.
    class Help : public CUIControlButtonHotArea {
    public:
        Help(CUIPanel* pPanel, UI_CONTROL_BUTTON* pInfo)
            : CUIControlButtonHotArea(pPanel, pInfo)
        {
        }
        void OnHotAreaClick(CPoint) override
        {
            g_pBaldurChitin->m_pEngineOptions->UpdateHelp(kPanel, kTextControl, g_strHelps[m_nID - kFirstAreaControl]);
        }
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

    UI_CONTROL_BUTTON ButtonAt(DWORD nId, WORD x, WORD y, WORD nWidth, WORD nHeight, const char* szBam)
    {
        UI_CONTROL_BUTTON info = {};
        info.base = Place(nId, x, y, nWidth, nHeight);
        CResRef(szBam).GetResRef(info.refBam);
        info.nNormalFrame = 1;
        info.nPressedFrame = 2;
        info.nDisabledFrame = 3;
        return info;
    }

    void AddLabel(CUIPanel* pPanel, const UI_CONTROL& place, const char* szFont, USHORT nFlags, STRREF strText)
    {
        UI_CONTROL_LABEL info = {};
        info.base = place;
        info.nText = strText;
        CResRef(szFont).GetResRef(info.refTextFont);
        info.nForegroundColor = RGB(0xF6, 0xFF, 0xFF);
        info.nTextFlags = nFlags;
        pPanel->m_lControls.AddTail(new CUIControlLabel(pPanel, &info));
    }

    void AddTextButton(CUIPanel* pPanel, DWORD nId, WORD x, STRREF strText)
    {
        UI_CONTROL_BUTTON info = ButtonAt(nId, x, 338, 117, 25, "GBTNSTD");
        pPanel->m_lControls.AddTail(new MenuButton(pPanel, &info, strText));
    }

    void AddControls(CUIPanel* pPanel)
    {
        AddLabel(pPanel, Place(kTitleControl, 279, 23, 242, 30), "STONEBIG", 0x44, g_strTitle);
        AddTextButton(pPanel, kDoneControl, 614, kDone);
        AddTextButton(pPanel, kCancelControl, 491, kCancel);

        UI_CONTROL_TEXTDISPLAY text = {};
        text.base = Place(kTextControl, 438, 71, 270, 253);
        CResRef("NORMAL").GetResRef(text.refTextFont);
        CResRef("NORMAL").GetResRef(text.refLabelFont);
        text.nTextColor = RGB(255, 255, 255);
        text.nLabelColor = RGB(255, 255, 255);
        text.nScrollBarID = kScrollControl;
        pPanel->m_lControls.AddTail(new CUIControlTextDisplay(pPanel, &text, TRUE));

        UI_CONTROL_SCROLLBAR scroll = {};
        scroll.base = Place(kScrollControl, 717, 69, 12, 257);
        CResRef("GBTNSCRL").GetResRef(scroll.refBam);
        scroll.nScrollUpPressedFrame = 1;
        scroll.nScrollDownNormalFrame = 2;
        scroll.nScrollDownPressedFrame = 3;
        scroll.nTrackFrame = 4;
        scroll.nThumbFrame = 5;
        scroll.nTextDisplayID = kTextControl;
        pPanel->m_lControls.AddTail(new CUIControlScrollBar(pPanel, &scroll));

        for (int nRow = 0; nRow < kRowCount; nRow++) {
            if (g_strLabels[nRow] == kNone) {
                continue; // an IWD2EE before this option
            }
            const DWORD nLabel = SwitchId(nRow) - 1;
            const UI_CONTROL label = Place(nLabel, 74, kRows[nRow].labelY, 308, 18);
            AddLabel(pPanel, label, "NORMAL", 0x51, g_strLabels[nRow]);
            UI_CONTROL_BUTTON area = ButtonAt(kFirstAreaControl + static_cast<DWORD>(nRow), label.x, label.y, label.nWidth, label.nHeight, "GBTNOPT3");
            pPanel->m_lControls.AddTail(new Help(pPanel, &area));
            UI_CONTROL_BUTTON info = ButtonAt(nLabel + 1, 394, kRows[nRow].switchY, 23, 24, "GBTNOPT3");
            pPanel->m_lControls.AddTail(new Switch(pPanel, &info));
        }
    }

} // namespace

void ReadModOptions(STRREF (*text)(const char*))
{
    g_strTitle = text("ex_tra_55901");
    for (int nRow = 0; nRow < kRowCount; nRow++) {
        g_strLabels[nRow] = text(kRows[nRow].label);
        g_strHelps[nRow] = text(kRows[nRow].help);
        // An IWD2EE before this option has no text to refuse an armor with.
        g_on[nRow] = g_strLabels[nRow] != kNone
            && GetPrivateProfileIntA(kSection, kRows[nRow].key, kRows[nRow].byDefault ? 1 : 0, kIni) != 0;
    }
}

void TellRules()
{
    if (EngineRuntime() != nullptr && RulesOn() && AsyncReady()) {
        EngineRuntime()->call_global(1, "iwd2r_SetNoArmorInCombat", { ModOptionOn(ModOption::NoArmorInCombat) ? 1u : 0u });
    }
}

bool ModOptionOn(ModOption option)
{
    return g_on[static_cast<int>(option)];
}

void AddOptionsMenu(CScreenOptions* pOptions)
{
    CUIManager* pManager = pOptions->GetManager();
    CUIPanel* pMain = pManager->GetPanel(kMainPanel);
    CUIControlBase* pReturn = pMain != NULL ? pMain->GetControl(kReturnControl) : NULL;
    if (g_strTitle == kNone || pReturn == NULL || pManager->GetPanel(kPanel) != NULL) {
        return;
    }
    UI_PANELHEADER header = {};
    header.nPanelID = kPanel;
    header.nWidth = 800;
    header.nHeight = 433;
    header.nType = 1;
    CResRef("GOPPAUB").GetResRef(header.refMosaic);
    pManager->AddPanel(&header);
    CUIPanel* pPanel = pManager->GetPanel(kPanel);
    if (pPanel == NULL) {
        return;
    }
    pPanel->m_ptOrigin = pMain->m_ptOrigin;
    pPanel->m_ptBaseOrigin = pMain->m_ptBaseOrigin;
    AddControls(pPanel);
    pPanel->SetActive(FALSE);

    const int nScale = pManager->m_bDoubleSize ? 2 : 1;
    pReturn->m_ptOrigin = CPoint(612 * nScale, 338 * nScale); // to make room
    AddTextButton(pMain, kOpenControl, 497, g_strTitle);
}

bool IsOptionsMenu(DWORD nPanel)
{
    return nPanel == kPanel;
}

bool OptionsMenuKey(CScreenOptions* pOptions, BYTE nKey)
{
    if ((nKey != VK_ESCAPE && nKey != VK_RETURN) || pOptions->m_lPopupStack.IsEmpty() || pOptions->m_lPopupStack.GetTail() == NULL
        || pOptions->m_lPopupStack.GetTail()->m_nID != kPanel) {
        return false;
    }
    Close(pOptions, nKey == VK_RETURN);
    return true;
}

void GraysEmptyContainer(CGameContainer& container, COLORREF& rgbPicked, COLORREF& rgbAction, COLORREF& rgbDrawPoly)
{
    if (!ModOptionOn(ModOption::GrayContainers) || !container.m_lstItems.IsEmpty()) {
        return;
    }
    const CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    // Under the thieving cursor, where the other gray would not stand out.
    const bool thieving = container.m_pArea->m_iPicked == container.m_id && pGame->m_nState == 2 && pGame->m_iconIndex == 36
        && ((container.m_trapActivated != 0 && container.m_trapDetected != 0) || (container.m_dwFlags & 0x1) != 0);
    rgbPicked = RGB(0xA6, 0xA6, 0xA6);
    rgbDrawPoly = rgbPicked;
    rgbAction = thieving ? rgbPicked : RGB(0x80, 0x80, 0x80);
}

} // namespace iwd2ee
