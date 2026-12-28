// Small things of IWD2EE's screens (IEex_Gui_Patch.lua, by Bubb and the
// IWD2EE team; docs/THIRD_PARTY.md); no code is copied.
#include "Iwd2eeUi.h"

#include <string>

#include "CBaldurChitin.h"
#include "CInfGame.h"
#include "CScreenInventory.h"
#include "CScreenLoad.h"
#include "CScreenWorld.h"
#include "CUIControlFactory.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidMode.h"

namespace iwd2ee {
namespace {

    thread_local bool t_effects = false;

    // The load screen's own question panel; its text id also tells the
    // answers apart from those of "delete this game?".
    constexpr DWORD kQuestionPanel = 1;
    constexpr DWORD kLoad = 15590; // "Load"
    constexpr DWORD kCancel = 13727; // "Cancel"
    constexpr const char* kCounter = "EX_CONSTANT_ID";
    // Five lines fit.
    constexpr const char* kForeignSave = "This game was saved without IWD2EE, whose rules will not fit its characters. "
                                         "A new game is better. Load this one all the same?";

    // The player chose to load it all the same.
    bool g_agreed = false;

    CString GamFile(const CString& sSave)
    {
        return g_pBaldurChitin->GetObjectGame()->GetDirSaveRoot() + sSave + "\\ICEWIND2.GAM";
    }

} // namespace

bool TakesDoubleClick(CUIControlButton* pButton)
{
    return dynamic_cast<CUIControlButtonAction*>(pButton) != NULL
        || dynamic_cast<CUIControlButtonWorldContainerSlot*>(pButton) != NULL
        || dynamic_cast<CUIControlButtonDialog*>(pButton) != NULL;
}

bool IsUnderPopup(CUIControlButton* pButton)
{
    if (g_pBaldurChitin == NULL || g_pBaldurChitin->m_pEngineInventory == NULL
        || g_pBaldurChitin->pActiveEngine != g_pBaldurChitin->m_pEngineInventory
        || g_pBaldurChitin->m_pEngineInventory->m_lPopupStack.IsEmpty()) {
        return false;
    }
    return dynamic_cast<CUIControlPortraitInventory*>(pButton) != NULL || dynamic_cast<CUIControlButton77DCC0*>(pButton) != NULL;
}

void InEffectList(bool in)
{
    t_effects = in;
}

bool KeepsTooltip()
{
    return t_effects;
}

BYTE TakeGamma(const CUIPanel& panel)
{
    CVidMode* pVidMode = panel.m_pManager->m_pWarp->pVidMode;
    if (panel.m_nID != 0 || panel.m_pManager->m_cResRef != "GUICONN" || pVidMode == NULL) {
        return 0;
    }
    const BYTE nGamma = pVidMode->m_nGammaCorrection;
    pVidMode->m_nGammaCorrection = 0;
    return nGamma;
}

void GiveGamma(const CUIPanel& panel, BYTE nGamma)
{
    if (nGamma != 0) {
        panel.m_pManager->m_pWarp->pVidMode->m_nGammaCorrection = nGamma;
    }
}

bool IsForeignSave(const CString& sGamFile)
{
    HANDLE hFile = CreateFileA(sGamFile, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hFile == INVALID_HANDLE_VALUE) {
        return false;
    }
    std::string bytes;
    char part[0x4000];
    DWORD nRead = 0;
    while (ReadFile(hFile, part, sizeof(part), &nRead, NULL) && nRead != 0) {
        bytes.append(part, nRead);
    }
    CloseHandle(hFile);
    return bytes.compare(0, 4, "GAME") == 0 && bytes.find(kCounter) == std::string::npos;
}

bool IsQuickSaveForeign()
{
    // The one QuickLoadGame takes.
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    return IsForeignSave(GamFile(pGame->SaveGameExists(CInfGame::QUICK_SAVE_NAME) ? CInfGame::QUICK_SAVE_NAME : CInfGame::QUICK_SAVE_BACKUP_NAME));
}

bool AsksForeignSave(CScreenLoad* pLoad, INT nGameSlot)
{
    if (g_agreed) {
        g_agreed = false;
        return false;
    }
    if (!IsForeignSave(GamFile(pLoad->m_aGameSlots[nGameSlot]->m_sFileName))) {
        return false;
    }
    CSingleLock renderLock(&(pLoad->GetManager()->field_36), FALSE);
    renderLock.Lock(INFINITE);
    pLoad->m_nCurrentGameSlot = nGameSlot;
    pLoad->m_dwErrorTextId = kLoad;
    pLoad->m_strErrorButtonText[0] = kLoad;
    pLoad->m_strErrorButtonText[1] = kCancel;
    pLoad->SummonPopup(kQuestionPanel);
    CUIControlTextDisplay* pText = static_cast<CUIControlTextDisplay*>(pLoad->GetManager()->GetPanel(kQuestionPanel)->GetControl(0));
    pText->RemoveAll();
    CBaldurEngine::UpdateText(pText, "%s", kForeignSave);
    renderLock.Unlock();
    return true;
}

bool AnswersForeignSave(CScreenLoad* pLoad, INT nButton)
{
    if (pLoad->m_dwErrorTextId != kLoad) {
        return false;
    }
    pLoad->DismissPopup();
    if (nButton == 0) {
        g_agreed = true;
        pLoad->LoadGame(pLoad->m_nCurrentGameSlot - pLoad->m_nTopGameSlot);
    }
    return true;
}

} // namespace iwd2ee
