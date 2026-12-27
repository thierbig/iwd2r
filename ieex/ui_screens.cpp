// Small things of IWD2EE's screens (IEex_Gui_Patch.lua, by Bubb and the
// IWD2EE team; docs/THIRD_PARTY.md); no code is copied.
#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CScreenInventory.h"
#include "CScreenWorld.h"
#include "CUIControlFactory.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidMode.h"

namespace iwd2ee {
namespace {

    thread_local bool t_effects = false;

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

} // namespace iwd2ee
