#define NOMINMAX
#include "render/portrait_art.h"

#include <array>
#include <string>

#include "CChitin.h"
#include "CVidBitmap.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "platform/ddraw_shim.h"
#include "platform/portraits.h"

namespace render::portrait_art {

namespace {

    CWarp* g_pEngine = NULL; // the screen the portraits are on

    bool SameEngine() { return g_pChitin != NULL && g_pChitin->pActiveEngine == g_pEngine; }

    // Whether the resource comes from the game's archives: the ids of files
    // in a folder (override, portraits) start at 0xFC000000 (CDimm.cpp).
    bool FromArchive(CRes& res) { return res.GetID() < 0xFC000000; }

}

void Covered(const RECT& rDirty)
{
    if (platform::portraits::Available()) {
        platform::portraits::Forget(rDirty);
    }
}

void Drawn(CVidBitmap& bitmap, INT nSurface, INT x, INT y, const RECT& rDrawn, DWORD dwFlags)
{
    if (nSurface != CVIDINF_SURFACE_BACK || !platform::portraits::Available()) {
        return;
    }
    platform::portraits::Forget(rDrawn);

    // A tinted or keyed one stays the original.
    const std::string name(bitmap.cResRef.GetResRefStr());
    if (dwFlags != 0 || g_pChitin->cVideo.m_nBpp != 32 || !platform::portraits::Has(name) || !FromArchive(*bitmap.pRes)) {
        return;
    }

    CSize size;
    const int nScale = bitmap.m_bDoubleSize ? 2 : 1;
    if (!bitmap.GetImageDimensions(size, FALSE) || size.cx * 2 != platform::portraits::kWidth * nScale || size.cy * 2 != platform::portraits::kHeight * nScale) {
        return;
    }

    CVidMode* pVidMode = g_pChitin->GetCurrentVideoMode();
    std::array<uint8_t, 256> light {};
    for (size_t i = 0; i < light.size(); i++) {
        light[i] = GetRValue(pVidMode->ApplyBrightnessContrast(RGB(static_cast<BYTE>(i), static_cast<BYTE>(i), static_cast<BYTE>(i))));
    }

    IDirectDrawSurface* pBack = pVidMode->pSurfaces[CVIDINF_SURFACE_BACK];
    DDSURFACEDESC ddsd = {};
    ddsd.dwSize = sizeof(ddsd);
    if (pBack == NULL || pBack->Lock(NULL, &ddsd, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
        return;
    }
    g_pEngine = g_pChitin->pActiveEngine;
    platform::portraits::Put(name, { x, y, x + size.cx, y + size.cy }, rDrawn, static_cast<const uint32_t*>(ddsd.lpSurface),
        static_cast<int>(ddsd.dwWidth), static_cast<int>(ddsd.dwHeight), static_cast<int>(ddsd.lPitch / 4), light, &SameEngine);
    pBack->Unlock(ddsd.lpSurface);
}

}
