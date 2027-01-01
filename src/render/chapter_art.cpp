#define NOMINMAX
#include "render/chapter_art.h"

#include <algorithm>
#include <string>
#include <vector>

#include "CBaldurChitin.h"
#include "CScreenChapter.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "platform/backdrop.h"
#include "platform/classic_look.h"
#include "platform/ddraw_shim.h"

namespace render::chapter_art {

void Draw(CUIPanel* pPanel, const RECT& rDirty)
{
    if (!platform::backdrop::Available() || platform::classic_look::Drawn() || g_pBaldurChitin == NULL || g_pChitin->cVideo.m_nBpp != 32) {
        return;
    }

    CScreenChapter* pChapter = g_pBaldurChitin->m_pEngineChapter;
    if (pChapter == NULL || g_pChitin->pActiveEngine != pChapter || pPanel->m_pManager != pChapter->GetManager()
        || pChapter->m_pMainPanel == NULL) {
        return;
    }

    // The stone border panels show the picture of the chapter's own panel.
    if (!platform::backdrop::Show(std::string(pChapter->m_pMainPanel->m_mosBackground.GetResRef().GetResRefStr()))) {
        return;
    }

    IDirectDrawSurface* pBack = pChapter->pVidMode->pSurfaces[CVIDINF_SURFACE_BACK];
    DDSURFACEDESC surfaceDesc = {};
    surfaceDesc.dwSize = sizeof(surfaceDesc);
    if (pBack == NULL || pBack->Lock(NULL, &surfaceDesc, DDLOCK_WAIT, NULL) != DD_OK) {
        return;
    }

    const int nWidth = static_cast<int>(surfaceDesc.dwWidth);
    const int nHeight = static_cast<int>(surfaceDesc.dwHeight);
    const std::vector<uint32_t>& art = platform::backdrop::Coarse(nWidth, nHeight);
    const int left = std::max(static_cast<int>(rDirty.left), 0);
    const int right = std::min(static_cast<int>(rDirty.right), nWidth);
    for (int y = std::max(static_cast<int>(rDirty.top), 0); y < std::min(static_cast<int>(rDirty.bottom), nHeight) && left < right; y++) {
        DWORD* pRow = reinterpret_cast<DWORD*>(static_cast<BYTE*>(surfaceDesc.lpSurface) + static_cast<ptrdiff_t>(y) * surfaceDesc.lPitch);
        std::copy_n(art.begin() + static_cast<ptrdiff_t>(y) * nWidth + left, right - left, pRow + left);
    }

    pBack->Unlock(surfaceDesc.lpSurface);
}

void VoiceStarts() { platform::backdrop::VoiceStarts(); }

void KeepEven(CUIManager& rManager)
{
    if (platform::backdrop::TakeUneven()) {
        rManager.InvalidateRect(NULL);
    }
}

void Hide() { platform::backdrop::Hide(); }

}
