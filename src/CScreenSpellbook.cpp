#include "CScreenSpellbook.h"

#include "CBaldurChitin.h"
#include "CGameSprite.h"
#include "CInfCursor.h"
#include "CInfGame.h"
#include "CScreenWorld.h"
#include "CSpell.h"
#include "CUIControlFactory.h"
#include "CUIControlTextDisplay.h"
#include "CUIPanel.h"
#include "CUtil.h"
#include "CVidInf.h"
#include "CVidPoly.h"

// 0x667EC0
CScreenSpellbook::CScreenSpellbook()
{
    int index;

    SetVideoMode(0);

    m_pVirtualKeys[0] = CKeyInfo(VK_ESCAPE, -1, 0);
    m_pVirtualKeys[1] = CKeyInfo('1', 0, 0);
    m_pVirtualKeys[2] = CKeyInfo('2', 0, 0);
    m_pVirtualKeys[3] = CKeyInfo('3', 0, 0);
    m_pVirtualKeys[4] = CKeyInfo('4', 0, 0);
    m_pVirtualKeys[5] = CKeyInfo('5', 0, 0);
    m_pVirtualKeys[6] = CKeyInfo('6', 0, 0);
    m_pVirtualKeys[7] = CKeyInfo('7', 0, 0);
    m_pVirtualKeys[8] = CKeyInfo('8', 0, 0);
    m_pVirtualKeys[9] = CKeyInfo('9', 0, 0);
    m_pVirtualKeys[10] = CKeyInfo(VK_SPACE, -1, 0);
    m_pVirtualKeys[11] = CKeyInfo('A', 0, 0);
    m_pVirtualKeys[12] = CKeyInfo('B', 0, 0);
    m_pVirtualKeys[13] = CKeyInfo('C', 0, 0);
    m_pVirtualKeys[14] = CKeyInfo('D', 0, 0);
    m_pVirtualKeys[15] = CKeyInfo('E', 0, 0);
    m_pVirtualKeys[16] = CKeyInfo('F', 0, 0);
    m_pVirtualKeys[17] = CKeyInfo('G', 0, 0);
    m_pVirtualKeys[18] = CKeyInfo('H', 0, 0);
    m_pVirtualKeys[19] = CKeyInfo('I', 0, 0);
    m_pVirtualKeys[20] = CKeyInfo('J', 0, 0);
    m_pVirtualKeys[21] = CKeyInfo('K', 0, 0);
    m_pVirtualKeys[22] = CKeyInfo('L', 0, 0);
    m_pVirtualKeys[23] = CKeyInfo('M', 0, 0);
    m_pVirtualKeys[24] = CKeyInfo('N', 0, 0);
    m_pVirtualKeys[25] = CKeyInfo('O', 0, 0);
    m_pVirtualKeys[26] = CKeyInfo('P', 0, 0);
    m_pVirtualKeys[27] = CKeyInfo('Q', 0, 0);
    m_pVirtualKeys[28] = CKeyInfo('R', 0, 0);
    m_pVirtualKeys[29] = CKeyInfo('S', 0, 0);
    m_pVirtualKeys[30] = CKeyInfo('T', 0, 0);
    m_pVirtualKeys[31] = CKeyInfo('U', 0, 0);
    m_pVirtualKeys[32] = CKeyInfo('V', 0, 0);
    m_pVirtualKeys[33] = CKeyInfo('W', 0, 0);
    m_pVirtualKeys[34] = CKeyInfo('X', 0, 0);
    m_pVirtualKeys[35] = CKeyInfo('Y', 0, 0);
    m_pVirtualKeys[36] = CKeyInfo('Z', 0, 0);
    m_pVirtualKeys[37] = CKeyInfo('0', 0, 0);
    m_pVirtualKeys[38] = CKeyInfo(VK_BACK, 0, 0);
    m_pVirtualKeys[39] = CKeyInfo(VK_END, -1, 0);
    m_pVirtualKeys[40] = CKeyInfo(VK_HOME, -1, 0);
    m_pVirtualKeys[41] = CKeyInfo(VK_LEFT, 0, 0);
    m_pVirtualKeys[42] = CKeyInfo(VK_UP, 0, 0);
    m_pVirtualKeys[43] = CKeyInfo(VK_RIGHT, 0, 0);
    m_pVirtualKeys[44] = CKeyInfo(VK_DOWN, 0, 0);
    m_pVirtualKeys[45] = CKeyInfo(VK_SNAPSHOT, -1, 0);
    m_pVirtualKeys[46] = CKeyInfo(VK_INSERT, -1, 0);
    m_pVirtualKeys[47] = CKeyInfo(VK_DELETE, 0, 0);
    m_pVirtualKeys[48] = CKeyInfo(VK_NUMPAD0, -1, 0);
    m_pVirtualKeys[49] = CKeyInfo(VK_NUMPAD1, -1, 0);
    m_pVirtualKeys[50] = CKeyInfo(VK_NUMPAD2, -1, 0);
    m_pVirtualKeys[51] = CKeyInfo(VK_NUMPAD3, -1, 0);
    m_pVirtualKeys[52] = CKeyInfo(VK_NUMPAD4, -1, 0);
    m_pVirtualKeys[53] = CKeyInfo(VK_NUMPAD5, -1, 0);
    m_pVirtualKeys[54] = CKeyInfo(VK_NUMPAD6, -1, 0);
    m_pVirtualKeys[55] = CKeyInfo(VK_NUMPAD7, -1, 0);
    m_pVirtualKeys[56] = CKeyInfo(VK_NUMPAD8, -1, 0);
    m_pVirtualKeys[57] = CKeyInfo(VK_NUMPAD9, -1, 0);
    m_pVirtualKeys[58] = CKeyInfo(VK_MULTIPLY, -1, 0);
    m_pVirtualKeys[59] = CKeyInfo(VK_ADD, -1, 0);
    m_pVirtualKeys[60] = CKeyInfo(VK_SEPARATOR, -1, 0);
    m_pVirtualKeys[61] = CKeyInfo(VK_SUBTRACT, -1, 0);
    m_pVirtualKeys[62] = CKeyInfo(VK_DECIMAL, -1, 0);
    m_pVirtualKeys[63] = CKeyInfo(VK_DIVIDE, -1, 0);
    m_pVirtualKeys[64] = CKeyInfo(VK_F1, -1, 0);
    m_pVirtualKeys[65] = CKeyInfo(VK_F2, -1, 0);
    m_pVirtualKeys[66] = CKeyInfo(VK_F3, -1, 0);
    m_pVirtualKeys[67] = CKeyInfo(VK_F4, -1, 0);
    m_pVirtualKeys[68] = CKeyInfo(VK_F5, -1, 0);
    m_pVirtualKeys[69] = CKeyInfo(VK_F6, -1, 0);
    m_pVirtualKeys[70] = CKeyInfo(VK_F7, -1, 0);
    m_pVirtualKeys[71] = CKeyInfo(VK_F8, -1, 0);
    m_pVirtualKeys[72] = CKeyInfo(VK_F9, -1, 0);
    m_pVirtualKeys[73] = CKeyInfo(VK_F10, -1, 0);
    m_pVirtualKeys[74] = CKeyInfo(VK_F11, -1, 0);
    m_pVirtualKeys[75] = CKeyInfo(VK_F12, -1, 0);
    m_pVirtualKeys[76] = CKeyInfo(VK_NUMLOCK, -1, 0);
    m_pVirtualKeys[77] = CKeyInfo(VK_RETURN, -1, 0);
    m_pVirtualKeys[78] = CKeyInfo(VK_OEM_3, 0, 0);
    m_pVirtualKeys[79] = CKeyInfo(VK_OEM_MINUS, 0, 0);
    m_pVirtualKeys[80] = CKeyInfo(VK_OEM_PLUS, 0, 0);
    m_pVirtualKeys[81] = CKeyInfo(VK_OEM_4, 0, 0);
    m_pVirtualKeys[82] = CKeyInfo(VK_OEM_6, 0, 0);
    m_pVirtualKeys[83] = CKeyInfo(VK_OEM_5, 0, 0);
    m_pVirtualKeys[84] = CKeyInfo(VK_OEM_1, 0, 0);
    m_pVirtualKeys[85] = CKeyInfo(VK_OEM_7, 0, 0);
    m_pVirtualKeys[86] = CKeyInfo(VK_OEM_COMMA, 0, 0);
    m_pVirtualKeys[87] = CKeyInfo(VK_OEM_PERIOD, 0, 0);
    m_pVirtualKeys[88] = CKeyInfo(VK_OEM_2, 0, 0);
    m_pVirtualKeys[89] = CKeyInfo(VK_TAB, -1, 0);
    m_pVirtualKeys[90] = CKeyInfo(VK_PRIOR, -1, 0);
    m_pVirtualKeys[91] = CKeyInfo(VK_NEXT, -1, 0);

    m_nSpellLevel = 0;
    m_nClassIndex = 11;
    m_nNumKnownSpells = 0;
    m_nTopKnownSpell = 0;
    m_pFlashCurrentSpell = NULL;
    m_bFlash = FALSE;
    m_bFlashMemorize = FALSE;
    m_bFlashUnmemorize = FALSE;
    m_nErrorState = 0;
    m_nNumErrorButtons = 0;
    m_bMultiPlayerViewable = FALSE;
    field_582 = 0;
    m_bCtrlKeyDown = FALSE;
    m_pFlashMemorizeSourceSpell = NULL;
    m_pFlashMemorizeDestSpell = NULL;
    field_1488 = 0;

    for (index = 0; index < 24; index++) {
        field_148C[index] = CResRef();
        field_154C[index] = 0;
        field_15AC[index] = 0;
    }

    field_1670 = 0;

    for (index = 0; index < CSPELLLIST_NUM_CLASSES; index++) {
        field_1654[index] = 0;
    }
}

// 0x668C60
CScreenSpellbook::~CScreenSpellbook()
{
}

// 0x49FC40
BOOL CScreenSpellbook::CheckSystemKeyCtrl()
{
    return TRUE;
}

// 0x668C20
void CScreenSpellbook::SetSystemKeyCtrl(BOOLEAN bValue)
{
    m_bCtrlKeyDown = bValue;
}

// 0x668D10
void CScreenSpellbook::EngineActivated()
{
    if (CChitin::byte_8FB950
        && g_pChitin->cNetwork.GetSessionOpen() == TRUE
        && g_pChitin->cNetwork.GetSessionHosting() == TRUE
        && g_pChitin->cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL) {
        g_pBaldurChitin->m_pEngineWorld->TogglePauseGame(0, 1, 0);
    }

    if (m_cUIManager.m_bInitialized) {
        m_preLoadFontRealms.SetResRef(CResRef("REALMS"), FALSE, TRUE);
        m_preLoadFontRealms.RegisterFont();

        m_preLoadFontStnSml.SetResRef(CResRef("STONESML"), FALSE, TRUE);
        m_preLoadFontStnSml.RegisterFont();

        m_preLoadFontTool.SetResRef(CResRef("TOOLFONT"), FALSE, TRUE);
        m_preLoadFontTool.RegisterFont();

        UpdateMainPanel();
        UpdateCursorShape(0);
        CheckEnablePortaits(1);
        CheckEnableLeftPanel();
        m_cUIManager.InvalidateRect(NULL);
    }
}

// 0x668E30
void CScreenSpellbook::EngineDeactivated()
{
    if (CChitin::byte_8FB950) {
        if (g_pChitin->cNetwork.GetSessionOpen() == TRUE
            && g_pChitin->cNetwork.GetSessionHosting() == TRUE
            && g_pChitin->cNetwork.GetServiceProvider() != CNetwork::SERV_PROV_NULL) {
            if (!g_pBaldurChitin->m_pEngineWorld->m_bPaused) {
                g_pBaldurChitin->m_pEngineWorld->TogglePauseGame(0, 1, 0);
            }
        }
    }

    m_preLoadFontRealms.Unload();
    m_preLoadFontStnSml.Unload();
    m_preLoadFontTool.Unload();

    // NOTE: Uninline.
    m_cUIManager.KillCapture();
}

// 0x668ED0
void CScreenSpellbook::EngineGameInit()
{
    m_cUIManager.fInit(this, CResRef("GUISPL"), g_pBaldurChitin->field_4A28);

    CPoint pt;
    if (g_pBaldurChitin->field_4A28) {
        pt.x = CVideo::SCREENWIDTH / 2 - CBaldurChitin::DEFAULT_SCREEN_WIDTH;
        pt.y = CVideo::SCREENHEIGHT / 2 - CBaldurChitin::DEFAULT_SCREEN_HEIGHT;
    } else {
        pt.x = (CVideo::SCREENWIDTH - CBaldurChitin::DEFAULT_SCREEN_WIDTH) / 2;
        pt.y = (CVideo::SCREENHEIGHT - CBaldurChitin::DEFAULT_SCREEN_HEIGHT) / 2;
    }

    m_cUIManager.ShiftPanels(pt);

    for (int side = 0; side < 4; side++) {
        m_cUIManager.AddPanel(&(g_pBaldurChitin->m_aBorderPanels[side]));
    }

    m_nSelectedCharacter = -1;
    m_pCurrentScrollBar = NULL;
    m_nSpellLevel = 0;
    m_bFlash = FALSE;
    m_bFlashMemorize = FALSE;
    m_bFlashUnmemorize = FALSE;
    m_pFlashCurrentSpell = NULL;
    m_spellResRef = "";

    for (int index = 0; index < 24; index++) {
        field_148C[index] = CResRef();
        field_154C[index] = 0;
    }

    m_cUIManager.GetPanel(3)->SetActive(FALSE);
    m_cUIManager.GetPanel(4)->SetActive(FALSE);
    m_cUIManager.GetPanel(5)->SetActive(FALSE);
    m_cUIManager.GetPanel(50)->SetActive(FALSE);

    // NOTE: Uninline.
    m_vcFlash.SetResRef(CResRef("FLASH"), g_pBaldurChitin->field_4A28, TRUE, TRUE);
}

// 0x5D72C0
void CScreenSpellbook::EngineGameUninit()
{
    // NOTE: Uninline.
    m_cUIManager.fUninit();
}

// 0x6692A0
void CScreenSpellbook::OnKeyDown(SHORT nKeysFlags)
{
    CUIControlScrollBarSpellbookKnownSpells* pScrollBar;

    if (!m_bFlashUnmemorize && !m_bFlashMemorize) {
        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

        for (SHORT nKeyFlag = 0; nKeyFlag < nKeysFlags; nKeyFlag++) {
            if (m_cUIManager.OnKeyDown(m_pVirtualKeysFlags[nKeyFlag])) {
                continue;
            }

            switch (m_pVirtualKeysFlags[nKeyFlag]) {
            case VK_TAB:
                m_cUIManager.ForceToolTip();
                break;
            case VK_RETURN:
                if (GetTopPopup() != NULL) {
                    OnDoneButtonClick();
                }
                break;
            case VK_ESCAPE:
                if (GetTopPopup() != NULL) {
                    OnCancelButtonClick();
                } else {
                    SelectEngine(g_pBaldurChitin->m_pEngineWorld);
                }
                break;
            case VK_PRIOR:
                if (GetTopPopup() == NULL) {
                    m_cUIManager.ClearTooltip();

                    pScrollBar = static_cast<CUIControlScrollBarSpellbookKnownSpells*>(m_cUIManager.GetPanel(2)->GetControl(54));
                    if (pScrollBar != NULL) {
                        pScrollBar->OnPageUp(-1);
                    }
                }
                break;
            case VK_NEXT:
                if (GetTopPopup() == NULL) {
                    m_cUIManager.ClearTooltip();

                    pScrollBar = static_cast<CUIControlScrollBarSpellbookKnownSpells*>(m_cUIManager.GetPanel(2)->GetControl(54));
                    if (pScrollBar != NULL) {
                        pScrollBar->OnPageDown(-1);
                    }
                }
                break;
            case VK_SNAPSHOT:
                g_pBaldurChitin->GetCurrentVideoMode()->PrintScreen();
                break;
            case '1':
            case '2':
            case '3':
            case '4':
            case '5':
            case '6':
                if (GetTopPopup() == NULL) {
                    OnPortraitLClick(m_pVirtualKeysFlags[nKeyFlag] - '1');
                }
                break;
            case VK_NUMPAD1:
            case VK_NUMPAD2:
            case VK_NUMPAD3:
            case VK_NUMPAD4:
            case VK_NUMPAD5:
            case VK_NUMPAD6:
            case VK_NUMPAD7:
            case VK_NUMPAD8:
            case VK_NUMPAD9:
                if (GetTopPopup() == NULL) {
                    CUIControlButton* pButton = static_cast<CUIControlButton*>(m_cUIManager.GetPanel(2)->GetControl(m_pVirtualKeysFlags[nKeyFlag] - 42));
                    if (pButton != NULL) {
                        pButton->OnLButtonClick(CPoint(0, 0));
                    }
                }
                break;
            default:
                if (GetTopPopup() == NULL) {
                    for (SHORT index = 0; index < CINFGAME_KEYMAP_SIZE; index++) {
                        // NOTE: Uninline.
                        if (pGame->GetKeymap(index) == m_pVirtualKeysFlags[nKeyFlag]
                            && pGame->GetKeymapFlag(index) == m_bCtrlKeyDown) {
                            switch (index) {
                            case 0:
                                g_pBaldurChitin->GetActiveEngine()->OnLeftPanelButtonClick(5);
                                break;
                            case 1:
                                g_pBaldurChitin->GetActiveEngine()->OnLeftPanelButtonClick(8);
                                break;
                            case 2:
                                g_pBaldurChitin->GetActiveEngine()->OnLeftPanelButtonClick(0);
                                break;
                            case 3:
                                g_pBaldurChitin->GetActiveEngine()->OnLeftPanelButtonClick(6);
                                break;
                            case 4:
                                g_pBaldurChitin->GetActiveEngine()->OnLeftPanelButtonClick(7);
                                break;
                            case 6:
                                g_pBaldurChitin->GetActiveEngine()->OnLeftPanelButtonClick(9);
                                break;
                            case 7:
                                g_pBaldurChitin->GetActiveEngine()->OnLeftPanelButtonClick(13);
                                break;
                            case 29:
                                OnRestButtonClick();
                                break;
                            default:
                                break;
                            }
                            break;
                        }
                    }
                }
                break;
            }
        }
    }
}

// 0x49FC40
BOOL CScreenSpellbook::CheckMouseLButton()
{
    return TRUE;
}

// 0x6696D0
void CScreenSpellbook::OnLButtonDblClk(CPoint pt)
{
    if (!m_bFlashUnmemorize && !m_bFlashMemorize) {
        m_cUIManager.OnLButtonDblClk(pt);
    }
}

// 0x669700
void CScreenSpellbook::OnLButtonDown(CPoint pt)
{
    g_pBaldurChitin->GetObjectCursor()->m_nState = 1;

    if (!m_bFlashUnmemorize && !m_bFlashMemorize) {
        m_cUIManager.OnLButtonDown(pt);
    }
}

// 0x669740
void CScreenSpellbook::OnLButtonUp(CPoint pt)
{
    g_pBaldurChitin->GetObjectCursor()->m_nState = 0;

    if (!m_bFlashUnmemorize && !m_bFlashMemorize) {
        m_cUIManager.OnLButtonUp(pt);
    }
}

// 0x49FC40
BOOL CScreenSpellbook::CheckMouseMove()
{
    return TRUE;
}

// 0x669780
void CScreenSpellbook::OnMouseMove(CPoint pt)
{
    if (!m_bFlashUnmemorize && !m_bFlashMemorize) {
        m_cUIManager.OnMouseMove(pt);
    }
}

// 0x49FC40
BOOL CScreenSpellbook::CheckMouseRButton()
{
    return TRUE;
}

// 0x6697B0
void CScreenSpellbook::OnRButtonDown(CPoint pt)
{
    g_pBaldurChitin->GetObjectCursor()->m_nState = 1;

    if (!m_bFlashUnmemorize && !m_bFlashMemorize) {
        m_cUIManager.OnRButtonDown(pt);
    }
}

// 0x6697F0
void CScreenSpellbook::OnRButtonUp(CPoint pt)
{
    g_pBaldurChitin->GetObjectCursor()->m_nState = 0;

    if (!m_bFlashUnmemorize && !m_bFlashMemorize) {
        m_cUIManager.OnRButtonUp(pt);
    }
}

// 0x686660
SHORT CScreenSpellbook::GetNumVirtualKeys()
{
    return CSCREENSPELLBOOK_VIRTUAL_KEYS;
}

// 0x699610
CKeyInfo* CScreenSpellbook::GetVirtualKeys()
{
    return m_pVirtualKeys;
}

// 0x668C30
BYTE* CScreenSpellbook::GetVirtualKeysFlags()
{
    return m_pVirtualKeysFlags;
}

// 0x669830
void CScreenSpellbook::sub_669830(DWORD nPortrait)
{
    // NOTE: The portrait parameter is unused; the original reads the selected
    // character instead.
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    LONG nCharacterId = pGame->GetCharacterId(m_nSelectedCharacter);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    UINT nLevel = pSprite->m_nLastSpellbookSpellLevel < CSPELLLIST_MAX_LEVELS
        ? pSprite->m_nLastSpellbookSpellLevel
        : 0;
    pSprite->m_nLastSpellbookSpellLevel = static_cast<BYTE>(nLevel);
    m_nSpellLevel = nLevel;

    BOOLEAN bHasSpells = FALSE;
    m_nNumberOfSpellClasses = 0;
    field_1670 = -1;

    for (UINT nIndex = 0; nIndex < CSPELLLIST_NUM_CLASSES; nIndex++) {
        BYTE nClass = pGame->GetSpellcasterClass(nIndex);
        if (pSprite->GetAIType().IsClassValid(nClass) && pSprite->GetNumSpells() > 0) {
            field_1654[m_nNumberOfSpellClasses++] = nClass;

            // Domain spells get their own tab right after the cleric.
            if (nIndex == 1) {
                field_1670 = m_nNumberOfSpellClasses;
                field_1654[m_nNumberOfSpellClasses++] = 7;
            }

            bHasSpells = TRUE;
        }
    }

    if (m_nNumberOfSpellClasses != 0) {
        BYTE nClassIndex = pSprite->m_nLastSpellbookClassIndex < m_nNumberOfSpellClasses
            ? pSprite->m_nLastSpellbookClassIndex
            : 0;
        pSprite->m_nLastSpellbookClassIndex = nClassIndex;
        m_nClassIndex = nClassIndex;
    } else {
        m_nClassIndex = 0;
        pSprite->m_nLastSpellbookClassIndex = 0;
    }

    DWORD nNumberOfSpellClasses = m_nNumberOfSpellClasses;

    field_1488 = 0;
    for (int index = 0; index < 24; index++) {
        field_148C[index] = CResRef();
        field_154C[index] = 0;
        field_15AC[index] = 0;
    }

    if (bHasSpells == TRUE) {
        UINT nSpellLevel = m_nSpellLevel;
        CGameSpriteSpellList* pSpells;
        if (field_1670 == m_nClassIndex) {
            // __FILE__: .\Include\ObjCreature.h
            // __LINE__: 1763
            UTIL_ASSERT(nSpellLevel < CSPELLLIST_MAX_LEVELS);

            pSpells = pSprite->m_domainSpells.GetSpellsAtLevel(nSpellLevel);
        } else {
            BYTE nClass = static_cast<BYTE>(sub_66A010(m_nClassIndex));
            pSpells = pSprite->GetSpellsAtLevel(nClass, nSpellLevel);
        }

        // Collect memorized spells (the ones with a memorized count and not
        // flagged as innate).
        for (UINT nIndex = 0; nIndex < 24; nIndex++) {
            if (nIndex < pSpells->m_List.size()) {
                CGameSpriteSpellListEntry* pEntry = pSpells->Get(nIndex);
                if (pEntry->field_4 != 0 && (pEntry->field_C & 0x1) == 0) {
                    UINT nID = pEntry->m_nID;
                    field_148C[field_1488] = pGame->m_spells.Get(nID);
                    field_154C[field_1488] = pEntry->field_8;
                    field_15AC[field_1488] = pEntry->field_4;
                    field_1488++;
                }
            }
        }
    }

    CString sText;
    BYTE nClassIndex = m_nClassIndex;

    // Class tabs, four at a time.
    DWORD nFirstTab = nClassIndex > 3 ? 4 : 0;

    CUIPanel* pPanel = m_cUIManager.GetPanel(2);

    CUIControlButton3State* pButton = NULL;
    for (DWORD nTab = nFirstTab; nTab < nFirstTab + 4; nTab++) {
        pButton = static_cast<CUIControlButton3State*>(pPanel->GetControl(88 + nTab - nFirstTab));
        pButton->SetSelected(FALSE);

        if (nTab < nNumberOfSpellClasses) {
            pButton->SetEnabled(TRUE);

            if (nTab == static_cast<DWORD>(field_1670)) {
                sText = FetchString(39722);
            } else {
                // __FILE__: .\Include\InfScreenSpellbook.h
                // __LINE__: 76
                UTIL_ASSERT(nTab < CSPELLLIST_NUM_CLASSES);

                pGame->GetRuleTables().GetClassStringMixed(static_cast<BYTE>(field_1654[nTab]),
                    0,
                    0,
                    sText,
                    1);
            }
        } else {
            sText = " ";
            pButton->SetEnabled(FALSE);
        }

        pButton->SetText(sText);
    }

    if (m_nNumberOfSpellClasses != 0) {
        pButton = static_cast<CUIControlButton3State*>(pPanel->GetControl(88 + (nClassIndex > 3 ? nClassIndex - 4 : nClassIndex)));
        pButton->SetSelected(TRUE);
    }

    for (DWORD nLevelButton = 0; nLevelButton < CSPELLLIST_MAX_LEVELS; nLevelButton++) {
        // NOTE: The original enables the last class tab touched above instead
        // of the level button (a stale pointer); kept as is.
        pButton->SetEnabled(m_nNumberOfSpellClasses != 0);
        static_cast<CUIControlButton3State*>(pPanel->GetControl(55 + nLevelButton))->SetSelected(FALSE);
    }

    static_cast<CUIControlButton3State*>(pPanel->GetControl(55 + nLevel))->SetSelected(m_nNumberOfSpellClasses != 0);

    m_nTopKnownSpell = 0;

    CUIControlScrollBar* pScrollBar = static_cast<CUIControlScrollBar*>(pPanel->GetControl(54));

    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 3973
    UTIL_ASSERT(pSpellbook != NULL);

    pScrollBar->AdjustScrollBar(pSpellbook->m_nTopKnownSpell, pSpellbook->m_nNumKnownSpells, 8);

    pGame->GetObjectArray()->ReleaseShare(nCharacterId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// 0x66A010
int CScreenSpellbook::sub_66A010(DWORD nIndex)
{
    // __FILE__: .\Include\InfScreenSpellbook.h
    // __LINE__: 76
    UTIL_ASSERT(nIndex < CSPELLLIST_NUM_CLASSES);

    return field_1654[nIndex];
}

// 0x66A040
void CScreenSpellbook::OnPortraitLClick(DWORD nPortrait)
{
    if (!m_bFlashUnmemorize && !m_bFlashMemorize) {
        // NOTE: Unused.
        CUIPanel* pPanel = m_cUIManager.GetPanel(2);

        // NOTE: Unsigned compare.
        if (nPortrait < static_cast<DWORD>(g_pBaldurChitin->GetObjectGame()->m_nCharacters)) {
            DWORD nOldPortrait = m_nSelectedCharacter;
            m_nSelectedCharacter = nPortrait;

            sub_669830(nPortrait);
            CheckMultiPlayerViewable();

            UpdateCursorShape(0);
            UpdateMainPanel();

            m_cUIManager.GetPanel(2)->InvalidateRect(NULL);

            if (nOldPortrait != -1) {
                m_cUIManager.GetPanel(1)->GetControl(nOldPortrait)->InvalidateRect();
            }

            m_cUIManager.GetPanel(1)->GetControl(m_nSelectedCharacter)->InvalidateRect();
        }
    }
}

// 0x66A100
void CScreenSpellbook::SetSpellLevel(INT nLevel)
{
    if (nLevel < 0 || nLevel >= 9) {
        return;
    }

    m_nSpellLevel = nLevel;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 1182
    UTIL_ASSERT(pGame != NULL);

    LONG nCharacterId = pGame->GetCharacterId(m_nSelectedCharacter);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        pSprite->m_nLastSpellbookSpellLevel = static_cast<BYTE>(nLevel);

        pGame->GetObjectArray()->ReleaseShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x66A1C0
void CScreenSpellbook::SetClassIndex(DWORD nNewClassIndex)
{
    DWORD nNumberOfSpellClasses = m_nNumberOfSpellClasses;
    DWORD nIndex = m_nClassIndex;

    // __FILE__: .\Include\InfScreenSpellbook.h
    // __LINE__: 76
    UTIL_ASSERT(nIndex < CSPELLLIST_NUM_CLASSES);

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 1236
    UTIL_ASSERT(pGame != NULL);

    LONG nCharacterId = pGame->GetCharacterId(m_nSelectedCharacter);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 1252
        UTIL_ASSERT(nNewClassIndex < nNumberOfSpellClasses);

        pSprite->m_nLastSpellbookClassIndex = static_cast<BYTE>(nNewClassIndex);
        m_nClassIndex = static_cast<BYTE>(nNewClassIndex);

        pGame->GetObjectArray()->ReleaseShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x66A2D0
void CScreenSpellbook::UpdateFlash()
{
    if (!m_bFlash) {
        return;
    }

    if (m_vcFlash.m_nCurrentFrame + 1 < m_vcFlash.GetSequenceLength(m_vcFlash.m_nCurrentSequence, FALSE)) {
        m_vcFlash.FrameAdvance();
    } else {
        m_bFlash = FALSE;
    }

    if (m_pFlashCurrentSpell != NULL) {
        m_pFlashCurrentSpell->InvalidateRect();
    }

    if (!m_bFlash) {
        if (m_bFlashUnmemorize) {
            // When unmemorizing the flash appears only in that particular slot.
            m_bFlashUnmemorize = FALSE;
            UpdateMainPanel();
            m_cUIManager.GetPanel(2)->InvalidateRect(NULL);
        } else if (m_bFlashMemorize) {
            // When memorizing spell the flash first appears in "Known spells"
            // slot, than in "Memorized spells".
            if (m_pFlashCurrentSpell == m_pFlashMemorizeSourceSpell) {
                UpdateMainPanel();

                if (m_pFlashCurrentSpell != NULL) {
                    m_pFlashCurrentSpell = m_pFlashMemorizeDestSpell;
                }

                m_bFlash = TRUE;

                m_vcFlash.FrameSet(0);

                if (m_pFlashCurrentSpell != NULL) {
                    m_pFlashCurrentSpell->InvalidateRect();
                }
            } else {
                m_bFlashMemorize = FALSE;
            }
        } else {
            // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
            // __LINE__: 1378
            UTIL_ASSERT(FALSE);
        }
    }
}

// 0x66A400
void CScreenSpellbook::DrawFlash()
{
    CVidInf* pVidInf = static_cast<CVidInf*>(g_pBaldurChitin->GetCurrentVideoMode());

    if (m_pFlashCurrentSpell != NULL) {
        CRect rControlFrame(m_pFlashCurrentSpell->m_pPanel->m_ptOrigin + m_pFlashCurrentSpell->m_ptOrigin,
            m_pFlashCurrentSpell->m_size);

        CSize flashSize;
        m_vcFlash.GetCurrentFrameSize(flashSize, FALSE);

        INT x = m_pFlashCurrentSpell->m_size.cx > flashSize.cx
            ? rControlFrame.left + (m_pFlashCurrentSpell->m_size.cx - flashSize.cx) / 2
            : rControlFrame.left;
        INT y = m_pFlashCurrentSpell->m_size.cy > flashSize.cy
            ? rControlFrame.top + (m_pFlashCurrentSpell->m_size.cy - flashSize.cy) / 2
            : rControlFrame.top;

        CRect rFlash(CPoint(x, y), flashSize);

        CRect rClip;
        rClip.IntersectRect(rFlash, m_pFlashCurrentSpell->m_rDirty);

        // FIXME: Result is ignored.
        pVidInf->BKLock(rClip);

        BOOL bResult = pVidInf->BKRender(&m_vcFlash,
            x - rClip.left,
            y - rClip.top,
            0x8,
            -1);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 1539
        UTIL_ASSERT(bResult);

        pVidInf->BKUnlock();
    }
}

// 0x66A540
void CScreenSpellbook::TimerAsynchronousUpdate()
{
    g_pBaldurChitin->m_pEngineWorld->AsynchronousUpdate(FALSE);
    UpdateCursorShape(0);
    m_cUIManager.TimerAsynchronousUpdate();
    g_pBaldurChitin->GetObjectCursor()->CursorUpdate(pVidMode);
}

// 0x66A580
void CScreenSpellbook::TimerSynchronousUpdate()
{
    g_pBaldurChitin->GetObjectGame()->SynchronousUpdate();
    m_cUIManager.Render();

    // DEVIATION: the exe walks the popup stack with no lock (0x66A5A0), while
    // a click on the AI thread takes a popup off it.
    CSingleLock renderLock(&(m_cUIManager.field_36), FALSE);
    renderLock.Lock(INFINITE);

    for (INT nIndex = 0; nIndex < m_lPopupStack.GetCount(); nIndex++) {
        POSITION pos = m_lPopupStack.FindIndex(nIndex);
        if (pos != NULL) {
            CUIPanel* pPanel = m_lPopupStack.GetAt(pos);
            pPanel->SetActive(TRUE);
            pPanel->SetInactiveRender(TRUE);
            pPanel->InvalidateRect(NULL);

            switch (pPanel->m_nID) {
            case 3:
                // NOTE: Uninline.
                UpdateSpellInfoPanel();
                break;
            case 4:
            case 5:
            case 50:
                break;
            default:
                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
                // __LINE__: 2145
                UTIL_ASSERT(FALSE);
            }
        }
    }

    renderLock.Unlock();

    pVidMode->Flip(TRUE);
    UpdateFlash();
}

// 0x66A750
void CScreenSpellbook::EnableMainPanel(BOOL bEnable)
{
    CUIPanel* pMainPanel = m_cUIManager.GetPanel(2);
    CUIPanel* pLeftPanel = m_cUIManager.GetPanel(0);
    CUIPanel* pRightPanel = m_cUIManager.GetPanel(1);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4222
    UTIL_ASSERT(pMainPanel != NULL);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4223
    UTIL_ASSERT(pLeftPanel != NULL);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4224
    UTIL_ASSERT(pRightPanel != NULL);

    if (bEnable) {
        PlayGUISound(RESREF_SOUND_WINDOWCLOSE);
        m_pCurrentScrollBar = static_cast<CUIControlScrollBar*>(pMainPanel->GetControl(54));
    }

    pMainPanel->SetEnabled(bEnable);
    pLeftPanel->SetEnabled(bEnable);
    pRightPanel->SetEnabled(bEnable);

    if (CVideo::SCREENWIDTH / (g_pBaldurChitin->field_4A28 ? 2 : 1) != CBaldurChitin::DEFAULT_SCREEN_WIDTH) {
        if (m_cUIManager.GetPanel(-5) != NULL) { // iwd2r: no border panel where its margin is zero
            m_cUIManager.GetPanel(-5)->SetEnabled(bEnable);
        }
        if (m_cUIManager.GetPanel(-4) != NULL) { // iwd2r: no border panel where its margin is zero
            m_cUIManager.GetPanel(-4)->SetEnabled(bEnable);
        }
        if (m_cUIManager.GetPanel(-3) != NULL) { // iwd2r: no border panel where its margin is zero
            m_cUIManager.GetPanel(-3)->SetEnabled(bEnable);
        }
        if (m_cUIManager.GetPanel(-2) != NULL) { // iwd2r: no border panel where its margin is zero
            m_cUIManager.GetPanel(-2)->SetEnabled(bEnable);
        }
    }

    CheckEnablePortaits(1);
    CheckEnableLeftPanel();
}

// 0x66A8C0
INT CScreenSpellbook::GetMaxMemorizableSpells(CGameSprite* pSprite)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    const CAIObjectType& typeAI = pSprite->GetAIType();

    BYTE nClass;
    if (field_1670 == m_nClassIndex) {
        nClass = CAIOBJECTTYPE_C_CLERIC;
    } else {
        // __FILE__: .\Include\InfScreenSpellbook.h
        // __LINE__: 76
        UTIL_ASSERT(m_nClassIndex < CSPELLLIST_NUM_CLASSES);

        nClass = static_cast<BYTE>(field_1654[m_nClassIndex]);
    }

    INT nBonus;
    INT nMax = pGame->GetRuleTables().GetMaxKnownSpells(nClass,
        typeAI,
        pSprite->m_derivedStats,
        pSprite->m_baseStats.m_specialization,
        m_nSpellLevel + 1,
        nBonus);
    nMax += nBonus;

    // Domain spells: one slot per level at most.
    if (field_1670 == m_nClassIndex && static_cast<UINT>(nMax) > 0) {
        nMax = 1;
    }

    return nMax;
}

// 0x66A980
void CScreenSpellbook::UpdateMainPanel()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 1803
    UTIL_ASSERT(pGame != NULL);

    LONG nCharacterId = pGame->GetCharacterId(m_nSelectedCharacter);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    // NOTE: Unused.
    pSprite->GetAIType();

    CCreatureFileHeader* pBStats = &(pSprite->m_baseStats);

    BOOL bLocal = g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.m_idLocalPlayer == pSprite->m_remotePlayerID;

    CUIPanel* pPanel = m_cUIManager.GetPanel(2);

    // NOTE: The original also stores the scroll bar into the base engine
    // (offset 0xFA) here.
    CUIControlScrollBar* pScrollBar = static_cast<CUIControlScrollBar*>(pPanel->GetControl(54));

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 1826
    UTIL_ASSERT(pScrollBar != NULL);

    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 3973
    UTIL_ASSERT(pSpellbook != NULL);

    pScrollBar->AdjustScrollBar(pSpellbook->m_nTopKnownSpell, pSpellbook->m_nNumKnownSpells, 8);

    if (pBStats->m_name == -1) {
        UpdateLabel(pPanel, 0xFFFFFFF, "%s", (LPCSTR)pSprite->GetName());
    } else {
        UpdateLabel(pPanel, 0xFFFFFFF, "%s", (LPCSTR)FetchString(pBStats->m_name));
    }

    CUIControlButtonCharacterPortrait* pPortrait = static_cast<CUIControlButtonCharacterPortrait*>(pPanel->GetControl(1));
    pPortrait->SetPortrait(CResRef(pBStats->m_portraitLarge));

    CUIControlButtonSpellbookSpell* pButton;

    if (m_nNumberOfSpellClasses == 0) {
        UpdateLabel(pPanel, 0x10000004, " ");

        for (DWORD nIndex = 0; nIndex < 24; nIndex++) {
            pButton = static_cast<CUIControlButtonSpellbookSpell*>(pPanel->GetControl(6 + nIndex));
            if (pButton->field_676 != FALSE) {
                pButton->field_676 = FALSE;
                pButton->InvalidateRect();
            }
            pButton->SetSpell(CResRef(""));
            pButton->SetEnabled(FALSE);
            UpdateLabel(pPanel, 0x1000003F + nIndex, " ");
        }

        for (DWORD nIndex = 0; nIndex < 8; nIndex++) {
            UpdateLabel(pPanel, 0x10000025 + nIndex, "");
            static_cast<CUIControlButton*>(pPanel->GetControl(46 + nIndex))->SetEnabled(FALSE);
            pButton = static_cast<CUIControlButtonSpellbookSpell*>(pPanel->GetControl(30 + nIndex));
            pButton->SetEnabled(FALSE);
            pButton->SetSpell(CResRef(""));
        }

        m_nNumKnownSpells = 0;
    } else {
        UINT nSpellLevel = m_nSpellLevel;
        CGameSpriteSpellList* pSpells;
        if (field_1670 == m_nClassIndex) {
            // __FILE__: .\Include\ObjCreature.h
            // __LINE__: 1763
            UTIL_ASSERT(nSpellLevel < CSPELLLIST_MAX_LEVELS);

            pSpells = pSprite->m_domainSpells.GetSpellsAtLevel(nSpellLevel);
        } else {
            // __FILE__: .\Include\InfScreenSpellbook.h
            // __LINE__: 76
            UTIL_ASSERT(m_nClassIndex < CSPELLLIST_NUM_CLASSES);

            BYTE nClass = static_cast<BYTE>(field_1654[m_nClassIndex]);
            pSpells = pSprite->GetSpellsAtLevel(nClass, nSpellLevel);
        }

        UINT nSlots = pSpells->field_10;

        // __FILE__: .\Include\InfScreenSpellbook.h
        // __LINE__: 76
        UTIL_ASSERT(m_nClassIndex < CSPELLLIST_NUM_CLASSES);

        INT nClass = field_1654[m_nClassIndex];

        INT nRemaining = GetRemainingSpellSlots();
        if (nRemaining < 0) {
            nRemaining = 0;
        }

        // Bards and sorcerers cast spontaneously: no memorized slots.
        BOOL bMemorizes = TRUE;
        if (nClass == CAIOBJECTTYPE_C_BARD || nClass == CAIOBJECTTYPE_C_SORCERER) {
            bMemorizes = FALSE;
            UpdateLabel(pPanel, 0x10000004, "%d/%d", nRemaining, pSpells->field_14);
        } else {
            UpdateLabel(pPanel, 0x10000004, "%d", nRemaining);
        }

        UINT nCount = static_cast<UINT>(pSpells->m_List.size());

        for (DWORD nIndex = 0; nIndex < 24; nIndex++) {
            if (nIndex < nCount && bMemorizes == TRUE) {
                pButton = static_cast<CUIControlButtonSpellbookSpell*>(pPanel->GetControl(6 + nIndex));

                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
                // __LINE__: 1886
                UTIL_ASSERT(pButton != NULL);

                BOOL bSlot = static_cast<INT>(nIndex) < static_cast<INT>(nSlots)
                    && m_bMultiPlayerViewable
                    && bLocal;
                if (pButton->field_67A != bSlot) {
                    pButton->field_67A = bSlot;
                    pButton->InvalidateRect();
                }

                if (field_148C[nIndex] != CResRef()) {
                    pButton->SetSpell(field_148C[nIndex]);
                    if (pButton->field_676 != TRUE) {
                        pButton->field_676 = TRUE;
                        pButton->InvalidateRect();
                    }
                    pButton->SetEnabled(TRUE);
                    UpdateLabel(pPanel, 0x1000003F + nIndex, "%d/%d", field_154C[nIndex], field_15AC[nIndex]);
                    continue;
                }

                if (pButton->field_676 != FALSE) {
                    pButton->field_676 = FALSE;
                    pButton->InvalidateRect();
                }
            } else {
                pButton = static_cast<CUIControlButtonSpellbookSpell*>(pPanel->GetControl(6 + nIndex));

                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
                // __LINE__: 1912
                UTIL_ASSERT(pButton != NULL);

                if (pButton->field_676 != FALSE) {
                    pButton->field_676 = FALSE;
                    pButton->InvalidateRect();
                }
            }

            pButton->SetSpell(CResRef(""));
            pButton->SetEnabled(FALSE);
            UpdateLabel(pPanel, 0x1000003F + nIndex, " ");
        }

        nCount = static_cast<UINT>(pSpells->m_List.size());

        for (DWORD nIndex = 0; nIndex < 8; nIndex++) {
            UINT nKnown = m_nTopKnownSpell + nIndex;
            if (nKnown < nCount) {
                // __FILE__: .\Include\FileFormat.h
                // __LINE__: 2437
                UTIL_ASSERT(pSpells->m_List.size() > 0);

                // __FILE__: .\Include\FileFormat.h
                // __LINE__: 2438
                UTIL_ASSERT(nKnown < pSpells->m_List.size());

                UINT nID = pSpells->m_List[nKnown].m_nID;
                const CResRef& resRef = pGame->m_spells.Get(nID);

                CSpell cSpell(resRef);
                cSpell.Demand();

                UpdateLabel(pPanel, 0x10000025 + nIndex, "%s", (LPCSTR)FetchString(cSpell.GetGenericName()));

                static_cast<CUIControlButton*>(pPanel->GetControl(46 + nIndex))->SetEnabled(bMemorizes);

                field_160C[nIndex] = resRef;

                pButton = static_cast<CUIControlButtonSpellbookSpell*>(pPanel->GetControl(30 + nIndex));
                pButton->SetSpell(field_160C[nIndex]);
                pButton->SetEnabled(TRUE);

                cSpell.Release();
            } else {
                UpdateLabel(pPanel, 0x10000025 + nIndex, "");
                static_cast<CUIControlButton*>(pPanel->GetControl(46 + nIndex))->SetEnabled(FALSE);
                pButton = static_cast<CUIControlButtonSpellbookSpell*>(pPanel->GetControl(30 + nIndex));
                pButton->SetEnabled(FALSE);
                pButton->SetSpell(CResRef(""));
            }
        }

        m_nNumKnownSpells = nCount;
    }

    pGame->GetObjectArray()->ReleaseShare(nCharacterId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// NOTE: Inlined.
CUIPanel* CScreenSpellbook::GetTopPopup()
{
    return m_lPopupStack.GetTailPosition() != NULL ? m_lPopupStack.GetTail() : NULL;
}

// NOTE: Inlined.
void CScreenSpellbook::ShowPopupPanel(DWORD dwPanelId, BOOL bShow)
{
    CUIPanel* pPanel = m_cUIManager.GetPanel(dwPanelId);

    pPanel->SetActive(bShow);
    pPanel->SetInactiveRender(bShow);

    if (bShow) {
        pPanel->InvalidateRect(NULL);
        PlayGUISound(RESREF_SOUND_WINDOWOPEN);
    }
}

// NOTE: Inlined.
void CScreenSpellbook::EnablePopupPanel(DWORD dwPanelId, BOOL bEnable)
{
    CUIPanel* pPanel = m_cUIManager.GetPanel(dwPanelId);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2064
    UTIL_ASSERT(pPanel != NULL);

    pPanel->SetEnabled(bEnable);
}

// NOTE: Inlined.
void CScreenSpellbook::ResetPopupPanel(DWORD dwPanelId)
{
    CUIPanel* pPanel = m_cUIManager.GetPanel(dwPanelId);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2091
    UTIL_ASSERT(pPanel != NULL);

    switch (pPanel->m_nID) {
    case 3:
        ResetSpellInfoPanel(pPanel);
        break;
    case 4:
    case 5:
    case 50:
        ResetErrorPanel(pPanel);
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2106
        UTIL_ASSERT(FALSE);
    }
}

// NOTE: Uninline.
void CScreenSpellbook::UpdatePopupPanel(DWORD dwPanelId)
{
    switch (dwPanelId) {
    case 3:
        // NOTE: Uninline.
        UpdateSpellInfoPanel();
        break;
    case 4:
    case 5:
    case 50:
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2145
        UTIL_ASSERT(FALSE);
    }
}

// 0x66B3C0
void CScreenSpellbook::SummonPopup(DWORD dwPopupId)
{
    // NOTE: Uninline.
    m_cUIManager.KillCapture();

    if (!m_lPopupStack.IsEmpty()) {
        CUIPanel* pPanel = m_lPopupStack.GetTail();

        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2225
        UTIL_ASSERT(pPanel != NULL);

        // NOTE: Uninline.
        EnablePopupPanel(pPanel->m_nID, FALSE);
    } else {
        // NOTE: Uninline.
        EnableMainPanel(FALSE);
    }

    CUIPanel* pPanel = m_cUIManager.GetPanel(dwPopupId);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2231
    UTIL_ASSERT(pPanel != NULL);

    m_lPopupStack.AddTail(pPanel);

    // NOTE: Uninline.
    ResetPopupPanel(pPanel->m_nID);

    // NOTE: Uninline.
    ShowPopupPanel(pPanel->m_nID, TRUE);

    // NOTE: Uninline.
    EnablePopupPanel(pPanel->m_nID, TRUE);

    // NOTE: Uninline.
    UpdatePopupPanel(pPanel->m_nID);
}

// 0x66B6F0
void CScreenSpellbook::DismissPopup()
{
    // NOTE: Uninline.
    m_cUIManager.KillCapture();

    CUIPanel* pPanel = m_lPopupStack.RemoveTail();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2276
    UTIL_ASSERT(pPanel != NULL);

    // NOTE: Uninline.
    ShowPopupPanel(pPanel->m_nID, FALSE);

    CUIPanel* pMainPanel = m_cUIManager.GetPanel(2);
    pMainPanel->InvalidateRect(NULL);

    if (m_lPopupStack.GetTailPosition() != NULL) {
        CUIPanel* pPanel = m_lPopupStack.GetTail();

        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2293
        UTIL_ASSERT(pPanel != NULL);

        // NOTE: Uninline.
        ShowPopupPanel(pPanel->m_nID, TRUE);

        // NOTE: Uninline.
        EnablePopupPanel(pPanel->m_nID, TRUE);

        // NOTE: Uninline.
        UpdatePopupPanel(pPanel->m_nID);
    } else {
        EnableMainPanel(TRUE);
        UpdateMainPanel();
    }
}

// NOTE: Inlined.
BOOL CScreenSpellbook::IsDoneButtonClickable()
{
    CUIPanel* pPanel = GetTopPopup();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2323
    UTIL_ASSERT(pPanel != NULL);

    switch (pPanel->m_nID) {
    case 3:
    case 4:
    case 5:
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2335
        UTIL_ASSERT(pPanel != NULL);
    }

    return TRUE;
}

// 0x66B960
void CScreenSpellbook::OnDoneButtonClick()
{
    CUIPanel* pPanel = GetTopPopup();
    if (pPanel != NULL) {
        switch (pPanel->m_nID) {
        case 4:
        case 5:
        case 50:
            OnErrorButtonClick(0);
            return;
        }
    }

    CSingleLock renderLock(&(GetManager()->field_36), FALSE);
    renderLock.Lock(INFINITE);

    // NOTE: Uninline.
    if (IsDoneButtonClickable()) {
        CUIPanel* pPanel = GetTopPopup();

        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2388
        UTIL_ASSERT(pPanel != NULL);

        CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2390
        UTIL_ASSERT(pGame != NULL);

        switch (pPanel->m_nID) {
        case 3:
            DismissPopup();
            break;
        default:
            // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
            // __LINE__: 2399
            UTIL_ASSERT(FALSE);
        }
    }

    renderLock.Unlock();
}

// 0x66BB00
void CScreenSpellbook::OnCancelButtonClick()
{
    CSingleLock renderLock(&(GetManager()->field_36), FALSE);
    renderLock.Lock(INFINITE);

    CUIPanel* pPanel = GetTopPopup();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2435
    UTIL_ASSERT(pPanel != NULL);

    switch (pPanel->m_nID) {
    case 3:
    case 4:
    case 5:
    case 50:
        DismissPopup();
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2447
        UTIL_ASSERT(FALSE);
    }

    renderLock.Unlock();
}

// 0x66BBE0
void CScreenSpellbook::OnRestButtonClick()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2485
    UTIL_ASSERT(pGame != NULL);

    CSingleLock renderLock(&(m_cUIManager.field_36), FALSE);
    renderLock.Lock(INFINITE);

    STRREF strError;
    if (pGame->CanRestParty(strError, 0, 0, 0)) {
        m_nErrorState = 1;
        m_dwErrorTextId = 15358;
        m_strErrorButtonText[0] = 17199;
        m_strErrorButtonText[1] = 11596;
        m_strErrorButtonText[2] = 13727;
        SummonPopup(50);
    } else {
        m_nErrorState = 0;
        m_dwErrorTextId = strError;
        m_strErrorButtonText[0] = 11973;
        SummonPopup(4);
    }

    renderLock.Unlock();
}

// 0x66BCF0
void CScreenSpellbook::ResetSpellInfoPanel(CUIPanel* pPanel)
{
    CSpell cSpell;
    cSpell.SetResRef(m_spellResRef, TRUE, TRUE);

    cSpell.Demand();

    STRREF strName = cSpell.GetGenericName();
    UpdateLabel(pPanel, 0x10000000, "%s", (LPCSTR)FetchString(strName));

    CUIControlTextDisplay* pText = static_cast<CUIControlTextDisplay*>(pPanel->GetControl(3));

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2541
    UTIL_ASSERT(pText != NULL);

    pText->RemoveAll();

    STRREF strDescription = cSpell.GetDescription();
    UpdateText(pText, "%s", (LPCSTR)FetchString(strDescription));

    pText->SetTopString(pText->m_plstStrings->FindIndex(0));

    CUIControlButtonSpellbookSpellInfoIcon* pIcon = static_cast<CUIControlButtonSpellbookSpellInfoIcon*>(pPanel->GetControl(2));

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2608
    UTIL_ASSERT(pIcon != NULL);

    pIcon->SetSpell(m_spellResRef);

    cSpell.Release();
}

// NOTE: Inlined.
void CScreenSpellbook::UpdateSpellInfoPanel()
{
    CUIPanel* pPanel = m_cUIManager.GetPanel(3);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2638
    UTIL_ASSERT(pPanel != NULL);

    m_pCurrentScrollBar = static_cast<CUIControlScrollBar*>(pPanel->GetControl(4));

    CUIControlButton* pDone = static_cast<CUIControlButton*>(pPanel->GetControl(5));

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2641
    UTIL_ASSERT(pDone != NULL);

    // NOTE: Uninline.
    pDone->SetEnabled(IsDoneButtonClickable());
}

// 0x66BEE0
void CScreenSpellbook::ResetErrorPanel(CUIPanel* pPanel)
{
    switch (pPanel->m_nID) {
    case 4:
        m_nNumErrorButtons = 1;
        break;
    case 5:
        m_nNumErrorButtons = 2;
        break;
    case 50:
        m_nNumErrorButtons = 3;
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2682
        UTIL_ASSERT(FALSE);
    }

    STR_RES strRes;
    g_pBaldurChitin->GetTlkTable().Fetch(m_dwErrorTextId, strRes);

    strRes.cSound.SetChannel(0, 0);
    strRes.cSound.SetFireForget(TRUE);
    strRes.cSound.Play(FALSE);

    CUIControlTextDisplay* pText = static_cast<CUIControlTextDisplay*>(pPanel->GetControl(3));

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2695
    UTIL_ASSERT(pText != NULL);

    pText->RemoveAll();
    UpdateText(pText, "%s", (LPCSTR)strRes.szText);

    for (INT nButton = 0; nButton < m_nNumErrorButtons; nButton++) {
        CUIControlButton* pButton = static_cast<CUIControlButton*>(pPanel->GetControl(nButton));

        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2704
        UTIL_ASSERT(pButton != NULL);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
        // __LINE__: 2879
        UTIL_ASSERT(0 <= nButton && nButton < CSCREENSPELLBOOK_ERROR_BUTTONS);

        pButton->SetText(FetchString(m_strErrorButtonText[nButton]));
    }
}

// 0x66C0F0
void CScreenSpellbook::OnErrorButtonClick(INT nButton)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2731
    UTIL_ASSERT(0 <= nButton && nButton < GetNumErrorButtons());

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2733
    UTIL_ASSERT(pGame != NULL);

    CSingleLock renderLock(&(GetManager()->field_36), FALSE);
    renderLock.Lock(INFINITE);

    // FIXME: Unncessary access via global var.
    LONG nCharacterId = pGame->GetCharacterId(g_pBaldurChitin->m_pEngineSpellbook->GetSelectedCharacter());

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetDeny(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        switch (m_nErrorState) {
        case 0:
            switch (nButton) {
            case 0:
                DismissPopup();
                break;
            default:
                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
                // __LINE__: 2794
                UTIL_ASSERT(FALSE);
            }
            break;
        case 1:
            switch (nButton) {
            case 0:
                DismissPopup();

                CInfGame::m_bHealPartyOnRest = FALSE;
                pGame->RestParty(1, 0);
                UpdateMainPanel();
                break;
            case 1:
                DismissPopup();

                CInfGame::m_bHealPartyOnRest = TRUE;
                pGame->RestParty(1, 0);
                UpdateMainPanel();
                CInfGame::m_bHealPartyOnRest = FALSE;
                break;
            case 2:
                DismissPopup();
                break;
            default:
                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
                // __LINE__: 2781
                UTIL_ASSERT(FALSE);
            }
            break;
        case 2:
            switch (nButton) {
            case 0:
                DismissPopup();

                UnmemorizeSpell(pSprite, field_582);
                UpdateMainPanel();
                break;
            case 1:
                DismissPopup();
                break;
            default:
                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
                // __LINE__: 2813
                UTIL_ASSERT(FALSE);
            }
            break;
        default:
            // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
            // __LINE__: 2819
            UTIL_ASSERT(FALSE);
        }

        pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    renderLock.Unlock();
}

// 0x66C360
void CScreenSpellbook::CancelEngine()
{
    while (GetTopPopup() != NULL) {
        OnCancelButtonClick();
    }
}

// 0x66C380
void CScreenSpellbook::CheckMultiPlayerViewable()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 2942
    UTIL_ASSERT(pGame != NULL);

    m_bMultiPlayerViewable = TRUE;

    LONG nCharacterId = pGame->GetCharacterId(m_nSelectedCharacter);

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (pSprite->Orderable(1)) {
            // NOTE: Uninline.
            if (pSprite->InControl()) {
                m_bMultiPlayerViewable = TRUE;
            } else {
                if (g_pChitin->cNetwork.GetSessionOpen()) {
                    m_bMultiPlayerViewable = g_pChitin->cNetwork.GetSessionHosting()
                        || pGame->m_singlePlayerPermissions.GetSinglePermission(CGamePermission::LEADER);
                } else {
                    m_bMultiPlayerViewable = FALSE;
                }
            }
        } else {
            m_bMultiPlayerViewable = FALSE;
        }

        pGame->GetObjectArray()->ReleaseShare(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x66C4B0
INT CScreenSpellbook::GetRemainingSpellSlots()
{
    CSingleLock renderLock(&(m_cUIManager.GetPanel(2)->m_pManager->field_36), FALSE);
    renderLock.Lock(INFINITE);

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    LONG nCharacterId = pGame->GetCharacterId(g_pBaldurChitin->m_pEngineSpellbook->GetSelectedCharacter());

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetDeny(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        renderLock.Unlock();
        return 0;
    }

    // __FILE__: .\Include\InfScreenSpellbook.h
    // __LINE__: 76
    UTIL_ASSERT(m_nClassIndex < CSPELLLIST_NUM_CLASSES);

    INT nClass = field_1654[m_nClassIndex];

    UINT nSpellLevel = m_nSpellLevel;
    CGameSpriteSpellList* pSpells;
    if (field_1670 == m_nClassIndex) {
        // __FILE__: .\Include\ObjCreature.h
        // __LINE__: 1763
        UTIL_ASSERT(nSpellLevel < CSPELLLIST_MAX_LEVELS);

        pSpells = pSprite->m_domainSpells.GetSpellsAtLevel(nSpellLevel);
    } else {
        BYTE nSpellClass = static_cast<BYTE>(sub_66A010(m_nClassIndex));
        pSpells = pSprite->GetSpellsAtLevel(nSpellClass, nSpellLevel);
    }

    INT nRemaining;
    if (nClass == CAIOBJECTTYPE_C_BARD || nClass == CAIOBJECTTYPE_C_SORCERER) {
        nRemaining = pSpells->field_18;
    } else {
        INT nMemorized = 0;
        UINT nCount = static_cast<UINT>(pSpells->m_List.size());
        for (UINT nIndex = 0; nIndex < nCount; nIndex++) {
            // __FILE__: .\Include\FileFormat.h
            // __LINE__: 2437
            UTIL_ASSERT(pSpells->m_List.size() > 0);

            // __FILE__: .\Include\FileFormat.h
            // __LINE__: 2438
            UTIL_ASSERT(nIndex < pSpells->m_List.size());

            nMemorized += pSpells->m_List[nIndex].field_4;
        }

        nRemaining = GetMaxMemorizableSpells(pSprite) - nMemorized;
    }

    pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    renderLock.Unlock();

    return nRemaining;
}

// 0x66C790
BOOLEAN CScreenSpellbook::MemorizeSpell(CGameSprite* pSprite, INT nKnownIndex)
{
    UINT nDomainIndex = field_1670;
    UINT nSpellLevel = m_nSpellLevel;
    UINT nClassIndex = m_nClassIndex;
    BOOLEAN bResult = FALSE;

    // __FILE__: .\Include\InfScreenSpellbook.h
    // __LINE__: 76
    UTIL_ASSERT(nClassIndex < CSPELLLIST_NUM_CLASSES);

    BYTE nClass = static_cast<BYTE>(field_1654[nClassIndex]);

    INT nRemaining = GetRemainingSpellSlots();
    if (nRemaining < 0 || nRemaining == 0) {
        return FALSE;
    }

    // NOTE: Unused.
    UINT nLevel = m_nSpellLevel;
    if (field_1670 == m_nClassIndex) {
        // __FILE__: .\Include\ObjCreature.h
        // __LINE__: 1763
        UTIL_ASSERT(nLevel < CSPELLLIST_MAX_LEVELS);

        pSprite->m_domainSpells.GetSpellsAtLevel(nLevel);
    } else {
        BYTE nSpellClass = static_cast<BYTE>(sub_66A010(m_nClassIndex));
        pSprite->GetSpellsAtLevel(nSpellClass, nLevel);
    }

    CResRef resRef = field_160C[nKnownIndex];
    if (resRef != CResRef()) {
        if (nDomainIndex == nClassIndex) {
            bResult = pSprite->AddDomainSpell(nSpellLevel, resRef, 1, 0, 0);
        } else {
            bResult = pSprite->AddKnownSpell(nClass, nSpellLevel, resRef, 1, 0, 0);
        }

        if (bResult) {
            nLevel = m_nSpellLevel;

            CGameSpriteSpellList* pSpells;
            if (field_1670 == m_nClassIndex) {
                // __FILE__: .\Include\ObjCreature.h
                // __LINE__: 1763
                UTIL_ASSERT(nLevel < CSPELLLIST_MAX_LEVELS);

                pSpells = pSprite->m_domainSpells.GetSpellsAtLevel(nLevel);
            } else {
                BYTE nSpellClass = static_cast<BYTE>(sub_66A010(m_nClassIndex));
                pSpells = pSprite->GetSpellsAtLevel(nSpellClass, nLevel);
            }

            UINT nID = 0;
            UINT nIndex = 0;
            if (g_pBaldurChitin->GetObjectGame()->m_spells.Find(resRef, nID) == true
                && pSpells->Find(nID, nIndex)) {
                // __FILE__: .\Include\FileFormat.h
                // __LINE__: 2428
                UTIL_ASSERT(pSpells->m_List.size() > 0);

                // __FILE__: .\Include\FileFormat.h
                // __LINE__: 2429
                UTIL_ASSERT(nIndex < pSpells->m_List.size());

                CGameSpriteSpellListEntry* pEntry = &(pSpells->m_List[nIndex]);

                // Update the memorized slot of this spell, or append one.
                for (UINT nSlot = 0; nSlot < static_cast<UINT>(field_1488); nSlot++) {
                    if (field_148C[nSlot] == resRef) {
                        field_148C[nSlot] = resRef;
                        field_154C[nSlot] = pEntry->field_8;
                        field_15AC[nSlot] = pEntry->field_4;
                        return bResult;
                    }
                }

                field_148C[field_1488] = resRef;
                field_154C[field_1488] = pEntry->field_8;
                field_15AC[field_1488] = pEntry->field_4;
                field_1488++;
            }
        }
    }

    return bResult;
}

// 0x66CAF0
void CScreenSpellbook::UnmemorizeSpell(CGameSprite* pSprite, int a2)
{
    UINT nClassIndex = m_nClassIndex;
    UINT nDomainIndex = field_1670;
    UINT nSpellLevel = m_nSpellLevel;

    // __FILE__: .\Include\InfScreenSpellbook.h
    // __LINE__: 76
    UTIL_ASSERT(nClassIndex < CSPELLLIST_NUM_CLASSES);

    BYTE nClass = static_cast<BYTE>(field_1654[nClassIndex]);

    CUIPanel* pPanel = m_cUIManager.GetPanel(2);

    BOOL bLocal = g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
        || g_pChitin->cNetwork.m_idLocalPlayer == pSprite->m_remotePlayerID;

    CResRef resRef = field_148C[a2];
    if (resRef == CResRef()) {
        return;
    }

    BOOLEAN bRemoved;
    if (nDomainIndex == nClassIndex) {
        bRemoved = pSprite->RemoveDomainSpell(nSpellLevel, resRef, 0, 1, 0);
    } else {
        bRemoved = pSprite->RemoveKnownSpell(nClass, nSpellLevel, resRef, 0, 1, 0);
    }

    if (!bRemoved) {
        return;
    }

    UINT nLevel = m_nSpellLevel;
    CGameSpriteSpellList* pSpells;
    if (field_1670 == m_nClassIndex) {
        // __FILE__: .\Include\ObjCreature.h
        // __LINE__: 1763
        UTIL_ASSERT(nLevel < CSPELLLIST_MAX_LEVELS);

        pSpells = pSprite->m_domainSpells.GetSpellsAtLevel(nLevel);
    } else {
        BYTE nSpellClass = static_cast<BYTE>(sub_66A010(m_nClassIndex));
        pSpells = pSprite->GetSpellsAtLevel(nSpellClass, nLevel);
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    UINT nCount = static_cast<UINT>(pSpells->m_List.size());
    UINT nEntry;
    for (nEntry = 0; nEntry < nCount; nEntry++) {
        // __FILE__: .\Include\FileFormat.h
        // __LINE__: 2428
        UTIL_ASSERT(pSpells->m_List.size() > 0);

        // __FILE__: .\Include\FileFormat.h
        // __LINE__: 2429
        UTIL_ASSERT(nEntry < pSpells->m_List.size());

        UINT nID = pSpells->m_List[nEntry].m_nID;
        if (resRef == pGame->m_spells.Get(nID)) {
            break;
        }
    }

    BOOL bShift = FALSE;

    if (nEntry < nCount) {
        // The spell is still known: refresh its slot, or drop the slot once
        // nothing of it remains memorized.
        // __FILE__: .\Include\FileFormat.h
        // __LINE__: 2428
        UTIL_ASSERT(pSpells->m_List.size() > 0);

        // __FILE__: .\Include\FileFormat.h
        // __LINE__: 2429
        UTIL_ASSERT(nEntry < pSpells->m_List.size());

        for (UINT nSlot = 0; nSlot < 24; nSlot++) {
            if (bShift == TRUE) {
                field_148C[nSlot - 1] = field_148C[nSlot];
                field_154C[nSlot - 1] = field_154C[nSlot];
                field_15AC[nSlot - 1] = field_15AC[nSlot];
                field_148C[nSlot] = CResRef();
                field_154C[nSlot] = 0;
                field_15AC[nSlot] = 0;
            }

            if (field_148C[nSlot] == resRef) {
                // __FILE__: .\Include\FileFormat.h
                // __LINE__: 2428
                UTIL_ASSERT(pSpells->m_List.size() > 0);

                // __FILE__: .\Include\FileFormat.h
                // __LINE__: 2429
                UTIL_ASSERT(nEntry < pSpells->m_List.size());

                CGameSpriteSpellListEntry* pEntry = &(pSpells->m_List[nEntry]);
                unsigned int nMemorized = pEntry->field_4;
                unsigned int nAvailable = pEntry->field_8;

                // The quick spell buttons of this spell lose the memorized
                // copy (an emptied one is cleared).
                CAbilityId abilityId;
                abilityId.m_itemType = 1;
                abilityId.m_res = resRef;
                if (nDomainIndex == nClassIndex) {
                    abilityId.m_nClass = pGame->GetSpellcasterClass(nClassIndex);
                } else {
                    // __FILE__: .\Include\InfScreenSpellbook.h
                    // __LINE__: 76
                    UTIL_ASSERT(nClassIndex < CSPELLLIST_NUM_CLASSES);

                    abilityId.m_nClass = static_cast<BYTE>(field_1654[nClassIndex]);
                }
                abilityId.field_1D = static_cast<BYTE>(nSpellLevel + 1);
                if (abilityId.m_nClass == CAIOBJECTTYPE_C_CLERIC && nDomainIndex == nClassIndex) {
                    abilityId.field_1E = pGame->GetRuleTables().GetSpecializationIndex(CAIOBJECTTYPE_C_CLERIC,
                        pSprite->m_baseStats.m_specialization);
                } else {
                    abilityId.field_1E = 0;
                }
                pSprite->CheckQuickLists(&abilityId, -1, FALSE, TRUE);

                pGame->m_cButtonArray.UpdateButtons();

                if (nAvailable != 0 || nMemorized != 0) {
                    field_148C[nSlot] = resRef;
                    field_154C[nSlot] = pEntry->field_8;
                    field_15AC[nSlot] = pEntry->field_4;
                    bShift = TRUE;
                    break;
                }

                field_148C[nSlot] = CResRef();
                field_154C[nSlot] = 0;
                field_15AC[nSlot] = 0;
                field_1488--;
                bShift = TRUE;
            }
        }

        if (bShift != TRUE) {
            return;
        }
    } else {
        // The spell is gone: drop its slot and pull the following slots up.
        for (UINT nSlot = 0; nSlot < 24; nSlot++) {
            if (bShift == TRUE) {
                field_148C[nSlot - 1] = field_148C[nSlot];
                field_154C[nSlot - 1] = field_154C[nSlot];
                field_15AC[nSlot - 1] = field_15AC[nSlot];
                field_148C[nSlot] = CResRef();
                field_154C[nSlot] = 0;
                field_15AC[nSlot] = 0;

                CUIControlButtonSpellbookSpell* pButton = static_cast<CUIControlButtonSpellbookSpell*>(pPanel->GetControl(nSlot + 6));

                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
                // __LINE__: 3249
                UTIL_ASSERT(pButton != NULL);

                CUIControlButtonSpellbookSpell* pLastButton = static_cast<CUIControlButtonSpellbookSpell*>(pPanel->GetControl(nSlot + 5));

                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
                // __LINE__: 3253
                UTIL_ASSERT(pLastButton != NULL);

                BOOL bSlot = nSlot < static_cast<UINT>(field_1488)
                    && m_bMultiPlayerViewable
                    && bLocal;
                if (pLastButton->field_67A != bSlot) {
                    pLastButton->field_67A = bSlot;
                    pLastButton->InvalidateRect();
                }

                // NOTE: The original gives the previous button the slot just
                // emptied (not the one moved into it), and its label the
                // emptied counts. The caller refreshes the panel right after.
                pLastButton->SetSpell(field_148C[nSlot]);
                if (pLastButton->field_676 != TRUE) {
                    pLastButton->field_676 = TRUE;
                    pLastButton->InvalidateRect();
                }

                UpdateLabel(pPanel, 0x1000003E + nSlot, "%d/%d", field_154C[nSlot], field_15AC[nSlot]);

                if (pButton->field_676 != FALSE) {
                    pButton->field_676 = FALSE;
                    pButton->InvalidateRect();
                }

                pButton->SetSpell(CResRef(""));

                UpdateLabel(pPanel, 0x1000003F + nSlot, " ");
            }

            if (field_148C[nSlot] == resRef) {
                field_148C[nSlot] = CResRef();
                field_154C[nSlot] = 0;
                field_15AC[nSlot] = 0;
                bShift = TRUE;
            }
        }

        if (bShift != TRUE) {
            return;
        }

        field_1488--;
    }

    CUIControlButtonSpellbookSpell* pButton = static_cast<CUIControlButtonSpellbookSpell*>(pPanel->GetControl(a2 + 6));
    m_bFlashUnmemorize = TRUE;
    m_pFlashMemorizeDestSpell = pButton;
    m_pFlashCurrentSpell = pButton;
    m_bFlash = TRUE;
    m_vcFlash.FrameSet(0);
    pButton->InvalidateRect();
    PlayGUISound(CResRef("GAM_24"));
}

// -----------------------------------------------------------------------------

// 0x66D420
CUIControlButtonSpellbookSpell::CUIControlButtonSpellbookSpell(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo)
    : CUIControlButton(panel, controlInfo, LBUTTON | RBUTTON, 1)
{
    m_spellResRef = "";
    m_iconResRef = "";
    field_676 = 1;
    field_67A = 0;
}

// 0x66D500
CUIControlButtonSpellbookSpell::~CUIControlButtonSpellbookSpell()
{
}

// 0x66D5A0
void CUIControlButtonSpellbookSpell::SetSpell(const CResRef& cNewResRef)
{
    CString sIconResRef;

    m_spellResRef = cNewResRef;
    m_iconResRef = "";

    if (m_spellResRef != "") {
        CSpell cSpell;
        cSpell.SetResRef(m_spellResRef, TRUE, TRUE);
        cSpell.Demand();

        if (cSpell.pRes != NULL) {
            RESREF iconResRef;
            cSpell.GetIcon(iconResRef);
            m_iconResRef = iconResRef;

            m_iconResRef.CopyToString(sIconResRef);
            sIconResRef.SetAt(sIconResRef.GetLength() - 1, 'C');
            m_iconResRef = sIconResRef;

            SetToolTipStrRef(cSpell.GetGenericName(), -1, -1);
        }

        cSpell.Release();
    } else {
        SetToolTipStrRef(-1, -1, -1);
    }
}

// 0x66D760
BOOL CUIControlButtonSpellbookSpell::OnLButtonDown(CPoint pt)
{
    if (!m_bActive) {
        return FALSE;
    }

    if ((m_nMouseButtons & LBUTTON) == 0) {
        return FALSE;
    }

    m_cVidCell.FrameSet(m_nPressedFrame);
    m_bPressed = TRUE;

    m_pPanel->m_pManager->SetCapture(this, CUIManager::MOUSELBUTTON);
    InvalidateRect();

    m_pPanel->m_pManager->field_32 = m_nID;
    m_pPanel->m_pManager->field_2D = 0;
    m_pPanel->m_pManager->field_1C = 0;

    return TRUE;
}

// 0x66D7E0
void CUIControlButtonSpellbookSpell::OnLButtonClick(CPoint pt)
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    CSingleLock renderLock(&(m_pPanel->m_pManager->field_36), FALSE);
    renderLock.Lock(INFINITE);

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    LONG nCharacterId = pGame->GetCharacterId(g_pBaldurChitin->m_pEngineSpellbook->GetSelectedCharacter());

    CGameSprite* pSprite;

    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetDeny(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            reinterpret_cast<CGameObject**>(&pSprite),
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc == CGameObjectArray::SUCCESS) {
        if (g_pChitin->cNetwork.GetServiceProvider() == CNetwork::SERV_PROV_NULL
            || g_pChitin->cNetwork.m_idLocalPlayer == pSprite->m_remotePlayerID) {
            DWORD nID = m_nID;
            UINT nClassIndex = pSpellbook->m_nClassIndex;

            // The name buttons next to the known spells act as the spells.
            if (nID > 45 && nID < 54) {
                nID -= 16;
            }

            if (nID >= 30 && nID <= 37) {
                // Known spell: memorize it.
                INT nKnownIndex = nID - 30;
                if (pSpellbook->MemorizeSpell(pSprite, nKnownIndex)) {
                    CResRef resRef = pSpellbook->field_160C[nKnownIndex];
                    CUIControlButtonSpellbookSpell* pDest = NULL;

                    if (resRef != CResRef() && pSpellbook->field_1488 != 0) {
                        DWORD nSlotID = 6;
                        UINT nSlot = 0;
                        do {
                            if (pSpellbook->field_148C[nSlot] == resRef && nSlotID < 30) {
                                pDest = static_cast<CUIControlButtonSpellbookSpell*>(m_pPanel->GetControl(nSlotID));
                                break;
                            }
                            nSlot++;
                        } while (nSlotID++ - 5 < static_cast<UINT>(pSpellbook->field_1488));
                    }

                    // __FILE__: .\Include\InfScreenSpellbook.h
                    // __LINE__: 76
                    UTIL_ASSERT(nClassIndex < CSPELLLIST_NUM_CLASSES);

                    INT nClass = pSpellbook->field_1654[nClassIndex];
                    if (nClass != CAIOBJECTTYPE_C_BARD && nClass != CAIOBJECTTYPE_C_SORCERER) {
                        if (pDest == NULL) {
                            pDest = static_cast<CUIControlButtonSpellbookSpell*>(m_pPanel->GetControl(nID));
                        }

                        CUIControlButtonSpellbookSpell* pSource = static_cast<CUIControlButtonSpellbookSpell*>(m_pPanel->GetControl(nID));
                        pSpellbook->m_bFlashMemorize = TRUE;
                        pSpellbook->m_bFlash = TRUE;
                        pSpellbook->m_pFlashMemorizeDestSpell = pDest;
                        pSpellbook->m_pFlashMemorizeSourceSpell = pSource;
                        pSpellbook->m_pFlashCurrentSpell = pSource;
                        pSpellbook->m_vcFlash.FrameSet(0);
                        InvalidateRect();
                        pSpellbook->PlayGUISound(CResRef("GAM_24"));
                    }
                }
            } else if (nID >= 6 && nID <= 29) {
                // Memorized spell: forget it, asking first when it is still
                // fully memorized.
                INT nSlot = nID - 6;
                if (pSpellbook->field_148C[nSlot] != CResRef()) {
                    if (pSpellbook->field_154C[nSlot] == 0
                        || pSpellbook->field_154C[nSlot] != pSpellbook->field_15AC[nSlot]) {
                        pSpellbook->UnmemorizeSpell(pSprite, nSlot);
                    } else {
                        pSpellbook->field_582 = nSlot;
                        pSpellbook->m_nErrorState = 2;
                        pSpellbook->m_dwErrorTextId = 11824;
                        pSpellbook->m_strErrorButtonText[0] = 17507;
                        pSpellbook->m_strErrorButtonText[1] = 13727;
                        pSpellbook->SummonPopup(5);
                    }
                }
            } else {
                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
                // __LINE__: 3694
                UTIL_ASSERT(FALSE);
            }
        }

        pGame->GetObjectArray()->ReleaseDeny(nCharacterId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        pSpellbook->UpdateMainPanel();
    }

    renderLock.Unlock();
}

// 0x66DB60
void CUIControlButtonSpellbookSpell::OnRButtonClick(CPoint pt)
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 3730
    UTIL_ASSERT(pSpellbook != NULL);

    CSingleLock renderLock(&(pSpellbook->GetManager()->field_36), FALSE);
    renderLock.Lock(INFINITE);

    if (m_spellResRef != "") {
        pSpellbook->m_spellResRef = m_spellResRef;
        pSpellbook->SummonPopup(3);
    }

    renderLock.Unlock();
}

// 0x66DC30
BOOL CUIControlButtonSpellbookSpell::Render(BOOL bForce)
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 3770
    UTIL_ASSERT(pSpellbook != NULL);

    CVidCell vcIcon;

    if (!m_bActive && !m_bInactiveRender) {
        return FALSE;
    }

    if (m_nRenderCount == 0) {
        if (!bForce) {
            return FALSE;
        }
    } else {
        CSingleLock lock(&(m_pPanel->m_pManager->field_56), FALSE);
        lock.Lock(INFINITE);
        m_nRenderCount--;
        lock.Unlock();
    }

    CVidInf* pVidInf = static_cast<CVidInf*>(g_pBaldurChitin->GetCurrentVideoMode());

    if (field_67A || m_iconResRef != "") {
        CRect rControlFrame(m_pPanel->m_ptOrigin + m_ptOrigin, m_size);

        CRect rClip;
        rClip.IntersectRect(rControlFrame, m_rDirty);

        CRect rFX(0, 0, m_size.cx, m_size.cy);
        CPoint ptReference(0, 0);

        pVidInf->FXPrep(rFX, 0x80, rControlFrame.TopLeft(), ptReference, rClip);

        if (!pVidInf->FXLock(rFX, 0x80)) {
            return FALSE;
        }

        if (m_iconResRef != "") {
            // NOTE: Uninline.
            vcIcon.SetResRef(m_iconResRef, m_pPanel->m_pManager->m_bDoubleSize, TRUE, TRUE);

            CSize iconSize;
            vcIcon.GetCurrentFrameSize(iconSize, FALSE);

            CPoint ptCenter;
            vcIcon.GetCurrentCenterPoint(ptCenter, FALSE);

            INT x = m_size.cx > iconSize.cx ? (m_size.cx - iconSize.cx) >> 1 : 0;
            INT y = m_size.cy > iconSize.cy ? (m_size.cy - iconSize.cy) >> 1 : 0;

            if (vcIcon.pRes != NULL) {
                vcIcon.pRes->Demand();
                vcIcon.RealizePalette(1);
                pVidInf->FXRender(&vcIcon, ptCenter.x + x, ptCenter.y + y, rFX, TRUE, 0x80);
                vcIcon.pRes->Release();
            }

            if (field_676 == FALSE) {
                // 0x66DF8B: the icon's frame filled with the colour key
                // (field_24) as a dither (flags 2), so every other pixel
                // shows the background after the blit. NOTE: Unreachable in
                // practice: buttons get an icon only with this flag set.
                CVIDPOLY_VERTEX vertices[4];
                vertices[0].x = static_cast<WORD>(x);
                vertices[0].y = static_cast<WORD>(y);
                vertices[1].x = static_cast<WORD>(x + iconSize.cx);
                vertices[1].y = static_cast<WORD>(y);
                vertices[2].x = static_cast<WORD>(x + iconSize.cx);
                vertices[2].y = static_cast<WORD>(y + iconSize.cy);
                vertices[3].x = static_cast<WORD>(x);
                vertices[3].y = static_cast<WORD>(y + iconSize.cy);

                CVidPoly poly;
                poly.SetPoly(vertices, 4);
                pVidInf->FXRender(&poly, rFX, pVidInf->field_24, 0x2, CPoint(0, 0), FALSE);
            }
        }

        pVidInf->FXUnlock(0x80, NULL, CPoint(0, 0));
        pVidInf->FXBltToBack(rFX, rControlFrame.left, rControlFrame.top, 0, 0, rClip, 0x80);
    }

    if (pSpellbook->m_bFlash && this == pSpellbook->m_pFlashCurrentSpell) {
        pSpellbook->DrawFlash();
    }

    return TRUE;
}

// -----------------------------------------------------------------------------

// 0x66E0B0
CUIControlScrollBarSpellbookKnownSpells::CUIControlScrollBarSpellbookKnownSpells(CUIPanel* panel, UI_CONTROL_SCROLLBAR* controlInfo)
    : CUIControlScrollBar(panel, controlInfo)
{
}

// 0x67F640
CUIControlScrollBarSpellbookKnownSpells::~CUIControlScrollBarSpellbookKnownSpells()
{
}

// 0x66E0D0
void CUIControlScrollBarSpellbookKnownSpells::OnScrollUp()
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 3998
    UTIL_ASSERT(pSpellbook != NULL);

    pSpellbook->m_nTopKnownSpell = max(pSpellbook->m_nTopKnownSpell - 1, 0);

    InvalidateItems();
}

// 0x66E120
void CUIControlScrollBarSpellbookKnownSpells::OnScrollDown()
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4021
    UTIL_ASSERT(pSpellbook != NULL);

    pSpellbook->m_nTopKnownSpell = max(min(pSpellbook->m_nTopKnownSpell + 1, pSpellbook->m_nNumKnownSpells - 8), 0);

    InvalidateItems();
}

// 0x66E190
void CUIControlScrollBarSpellbookKnownSpells::OnPageUp(DWORD nLines)
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4044
    UTIL_ASSERT(pSpellbook != NULL);

    INT nStep = min(nLines, 7);
    pSpellbook->m_nTopKnownSpell = max(pSpellbook->m_nTopKnownSpell - nStep, 0);

    InvalidateItems();
}

// 0x66E200
void CUIControlScrollBarSpellbookKnownSpells::OnPageDown(DWORD nLines)
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4073
    UTIL_ASSERT(pSpellbook != NULL);

    INT nStep = min(nLines, 7);
    pSpellbook->m_nTopKnownSpell = max(min(pSpellbook->m_nTopKnownSpell + nStep, pSpellbook->m_nNumKnownSpells - 8), 0);

    InvalidateItems();
}

// 0x66E280
void CUIControlScrollBarSpellbookKnownSpells::OnScroll()
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4098
    UTIL_ASSERT(pSpellbook != NULL);

    pSpellbook->m_nTopKnownSpell = max(field_144 * (pSpellbook->m_nNumKnownSpells - 8), 0) / field_142;

    if (pSpellbook->m_nNumKnownSpells < 8) {
        field_144 = 0;
    }

    InvalidateItems();
}

// 0x66E300
void CUIControlScrollBarSpellbookKnownSpells::InvalidateItems()
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4156
    UTIL_ASSERT(pSpellbook != NULL);

    CSingleLock renderLock(&(pSpellbook->GetManager()->field_36), FALSE);
    renderLock.Lock(INFINITE);

    pSpellbook->UpdateMainPanel();

    renderLock.Unlock();
}

// -----------------------------------------------------------------------------

// 0x66E3A0
CUIControlButtonSpellbookSpellInfoIcon::CUIControlButtonSpellbookSpellInfoIcon(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo)
    : CUIControlButton(panel, controlInfo, 0, 1)
{
    m_spellResRef = "";
    m_iconResRef = "";
}

// 0x66E460
CUIControlButtonSpellbookSpellInfoIcon::~CUIControlButtonSpellbookSpellInfoIcon()
{
}

// 0x66E500
void CUIControlButtonSpellbookSpellInfoIcon::SetSpell(const CResRef& cNewResRef)
{
    CString sIconResRef;

    m_spellResRef = cNewResRef;
    m_iconResRef = "";

    if (m_spellResRef != "") {
        CSpell cSpell;
        cSpell.SetResRef(m_spellResRef, TRUE, TRUE);
        cSpell.Demand();

        if (cSpell.pRes != NULL) {
            RESREF iconResRef;
            cSpell.GetIcon(iconResRef);
            m_iconResRef = iconResRef;

            m_iconResRef.CopyToString(sIconResRef);
            sIconResRef.SetAt(sIconResRef.GetLength() - 1, 'B');
            m_iconResRef = sIconResRef;
        }

        cSpell.Release();
    }
}

// 0x66E6A0
BOOL CUIControlButtonSpellbookSpellInfoIcon::Render(BOOL bForce)
{
    CVidCell vcIcon;

    if (!m_bActive && !m_bInactiveRender) {
        return FALSE;
    }

    if (m_nRenderCount == 0 && !bForce) {
        return FALSE;
    }

    if (m_nRenderCount != 0) {
        CSingleLock lock(&(m_pPanel->m_pManager->field_56), FALSE);
        lock.Lock(INFINITE);
        m_nRenderCount--;
        lock.Unlock();
    }

    if (m_iconResRef == "") {
        return FALSE;
    }

    CRect rControlFrame(m_pPanel->m_ptOrigin + m_ptOrigin, m_size);

    CRect rClip;
    rClip.IntersectRect(rControlFrame, m_rDirty);

    // NOTE: Uninline.
    vcIcon.SetResRef(m_iconResRef, m_pPanel->m_pManager->m_bDoubleSize, TRUE, TRUE);

    if (vcIcon.pRes == NULL) {
        return FALSE;
    }

    CSize iconSize;
    vcIcon.GetCurrentFrameSize(iconSize, FALSE);

    INT x = m_size.cx > iconSize.cx
        ? rControlFrame.left + (m_size.cx - iconSize.cx) / 2
        : rControlFrame.left;
    INT y = m_size.cy > iconSize.cy
        ? rControlFrame.top + (m_size.cy - iconSize.cy) / 2
        : rControlFrame.top;

    BOOL bResult = vcIcon.Render(0, x, y, rClip, NULL, 0, 0, -1);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4341
    UTIL_ASSERT(bResult);

    return TRUE;
}

// -----------------------------------------------------------------------------

// 0x66E9E0
CUIControlButtonSpellbookPopupDone::CUIControlButtonSpellbookPopupDone(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo)
    : CUIControlButton(panel, controlInfo, LBUTTON, 1)
{
    SetText(CBaldurEngine::FetchString(11973));
}

// 0x66EA90
CUIControlButtonSpellbookPopupDone::~CUIControlButtonSpellbookPopupDone()
{
}

// 0x66EB30
void CUIControlButtonSpellbookPopupDone::OnLButtonClick(CPoint pt)
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4398
    UTIL_ASSERT(pSpellbook != NULL);

    pSpellbook->OnDoneButtonClick();
}

// -----------------------------------------------------------------------------

// 0x66EB70
CUIControlButtonSpellbookError::CUIControlButtonSpellbookError(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo)
    : CUIControlButton(panel, controlInfo, LBUTTON, 1)
{
}

// 0x66EBC0
CUIControlButtonSpellbookError::~CUIControlButtonSpellbookError()
{
}

// 0x66EC60
void CUIControlButtonSpellbookError::OnLButtonClick(CPoint pt)
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfScreenSpellbook.cpp
    // __LINE__: 4450
    UTIL_ASSERT(pSpellbook != NULL);

    pSpellbook->OnErrorButtonClick(m_nID);
}

// -----------------------------------------------------------------------------

// 0x66ECA0
CUIControlButtonSpellbookLevelSelection::CUIControlButtonSpellbookLevelSelection(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo)
    : CUIControlButton3State(panel, controlInfo, LBUTTON, 1)
{
    m_nSelectedFrame = 0;
}

// 0x66ED00
CUIControlButtonSpellbookLevelSelection::~CUIControlButtonSpellbookLevelSelection()
{
}

// 0x66EDA0
void CUIControlButtonSpellbookLevelSelection::OnLButtonClick(CPoint pt)
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    pSpellbook->SetSpellLevel(m_nID - 55);
    pSpellbook->sub_669830(pSpellbook->GetSelectedCharacter());
    pSpellbook->UpdateMainPanel();
}

// 0x66EE20
void CUIControlButtonSpellbookLevelSelection::OnLButtonDoubleClick(CPoint pt)
{
    OnLButtonClick(pt);
}

// -----------------------------------------------------------------------------

// 0x66EDE0
CUIControlButtonSpellbookClassSelection::CUIControlButtonSpellbookClassSelection(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo)
    : CUIControlButton3State(panel, controlInfo, LBUTTON, 1)
{
    m_nSelectedFrame = 0;
}

// 0x66EE60
CUIControlButtonSpellbookClassSelection::~CUIControlButtonSpellbookClassSelection()
{
}

// 0x66EF00
void CUIControlButtonSpellbookClassSelection::OnLButtonClick(CPoint pt)
{
    CScreenSpellbook* pSpellbook = g_pBaldurChitin->m_pEngineSpellbook;

    DWORD nClassIndex = pSpellbook->m_nClassIndex;
    DWORD nNewClassIndex = m_nID - 88;

    switch (m_nID) {
    case 88:
    case 89:
    case 90:
    case 91:
        if (nClassIndex >= 4) {
            nNewClassIndex += 4;
        }

        if (nNewClassIndex < pSpellbook->m_nNumberOfSpellClasses) {
            pSpellbook->SetClassIndex(nNewClassIndex);
            pSpellbook->sub_669830(pSpellbook->GetSelectedCharacter());
        }

        pSpellbook->UpdateMainPanel();
        break;
    case 92:
        // Scroll class tabs left.
        if (nClassIndex >= 4) {
            pSpellbook->SetClassIndex(nClassIndex - 4);
            pSpellbook->sub_669830(pSpellbook->GetSelectedCharacter());
            pSpellbook->UpdateMainPanel();
        }
        break;
    case 93:
        // Scroll class tabs right.
        if (nClassIndex < 4 && pSpellbook->m_nNumberOfSpellClasses > 4) {
            nNewClassIndex = min(nClassIndex + 4, pSpellbook->m_nNumberOfSpellClasses - 1);
            pSpellbook->SetClassIndex(nNewClassIndex);
            pSpellbook->sub_669830(pSpellbook->GetSelectedCharacter());
            pSpellbook->UpdateMainPanel();
        }
        break;
    }
}

// 0x66EE20
void CUIControlButtonSpellbookClassSelection::OnLButtonDoubleClick(CPoint pt)
{
    OnLButtonClick(pt);
}
