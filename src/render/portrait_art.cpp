#define NOMINMAX
#include "render/portrait_art.h"

#include <array>
#include <climits>
#include <string>

#include "CChitin.h"
#include "CVidBitmap.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "CVidPalette.h"
#include "platform/ddraw_shim.h"
#include "platform/portraits.h"

namespace render::portrait_art {

namespace {

    CWarp* g_pEngine = NULL; // the screen the portraits are on

    bool SameEngine() { return g_pChitin != NULL && g_pChitin->pActiveEngine == g_pEngine; }

    // Another screen draws everything again: what the last one left goes. It
    // would count as the new one's as soon as that draws a portrait, and its
    // black pixels would show on an area's black (#419).
    void FollowScreen()
    {
        if (g_pEngine != g_pChitin->pActiveEngine) {
            g_pEngine = g_pChitin->pActiveEngine;
            platform::portraits::Forget({ 0, 0, INT_MAX, INT_MAX });
        }
    }

    // Whether the resource comes from the game's archives: the ids of files
    // in a folder (override, portraits) start at 0xFC000000 (CDimm.cpp).
    bool FromArchive(CRes& res) { return res.GetID() < 0xFC000000; }

    // The drawings of a portrait: plain, tinted (0x20000: white in good health,
    // red where hurt), and grey as well for the dead (0x80000).
    const DWORD TINT = 0x20000;
    const DWORD GREY = 0x80000;

    // What CVidBitmap::BltBmp24To32Tint does to a pixel without key.
    platform::portraits::Light LightOf(CVidBitmap& bitmap, DWORD dwFlags)
    {
        DWORD aTint[3] = { 255, 255, 255 };
        DWORD aAdd[3] = { 1, 1, 1 };
        INT aLight[3] = { 1 << CVidPalette::LIGHT_SCALE, 1 << CVidPalette::LIGHT_SCALE, 1 << CVidPalette::LIGHT_SCALE };
        INT nTintShift = 0;
        INT nAddShift = 0;
        const BOOL bTint = bitmap.GetTint(aTint[0], aTint[1], aTint[2], nTintShift, dwFlags);
        const BOOL bAdd = bitmap.GetAdd(aAdd[0], aAdd[1], aAdd[2], nAddShift, dwFlags);
        const BOOL bLight = bitmap.GetLight(aLight[0], aLight[1], aLight[2], dwFlags);

        platform::portraits::Light light;
        light.grey = (dwFlags & GREY) != 0;
        std::array<uint8_t, 256>* const aTables[3] = { &light.r, &light.g, &light.b };
        for (int channel = 0; channel < 3; channel++) {
            for (DWORD i = 0; i < 256; i++) {
                DWORD v = i;
                if (bTint) {
                    v = (v * aTint[channel]) >> nTintShift;
                }
                if (bAdd) {
                    v = (((v ^ 0xFF) * aAdd[channel]) >> nAddShift) ^ 0xFF;
                }
                if (bLight) {
                    v = (v * aLight[channel]) >> CVidPalette::LIGHT_SCALE;
                }
                (*aTables[channel])[i] = static_cast<uint8_t>(v > 255 ? 255 : v);
            }
        }
        return light;
    }

}

void Covered(const RECT& rDirty)
{
    FollowScreen();
    if (!platform::portraits::Any()) {
        return;
    }
    IDirectDrawSurface* pBack = g_pChitin->GetCurrentVideoMode()->pSurfaces[CVIDINF_SURFACE_BACK];
    DDSURFACEDESC ddsd = {};
    ddsd.dwSize = sizeof(ddsd);
    if (g_pChitin->cVideo.m_nBpp != 32 || pBack == NULL || pBack->Lock(NULL, &ddsd, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
        platform::portraits::Forget(rDirty);
        return;
    }
    platform::portraits::Covered(rDirty, static_cast<const uint32_t*>(ddsd.lpSurface), static_cast<int>(ddsd.dwWidth),
        static_cast<int>(ddsd.dwHeight), static_cast<int>(ddsd.lPitch / 4));
    pBack->Unlock(ddsd.lpSurface);
}

void Drawn(CVidBitmap& bitmap, INT nSurface, INT x, INT y, const RECT& rDrawn, DWORD dwFlags)
{
    if (nSurface != CVIDINF_SURFACE_BACK || !platform::portraits::Available()) {
        return;
    }
    FollowScreen();
    platform::portraits::Forget(rDrawn);

    // Any other drawing (keyed, for one) stays the original.
    const std::string name(bitmap.cResRef.GetResRefStr());
    if ((dwFlags & ~(TINT | GREY)) != 0 || (dwFlags != 0 && bitmap.m_nBitCount != 24) || g_pChitin->cVideo.m_nBpp != 32 || !platform::portraits::Has(name) || !FromArchive(*bitmap.pRes)) {
        return;
    }

    CSize size;
    const int nScale = bitmap.m_bDoubleSize ? 2 : 1;
    const auto game = platform::portraits::Small(name) ? platform::portraits::kGameSmall : platform::portraits::kGameLarge;
    if (!bitmap.GetImageDimensions(size, FALSE) || size.cx != game.width * nScale || size.cy != game.height * nScale) {
        return;
    }

    CVidMode* pVidMode = g_pChitin->GetCurrentVideoMode();
    IDirectDrawSurface* pBack = pVidMode->pSurfaces[CVIDINF_SURFACE_BACK];
    DDSURFACEDESC ddsd = {};
    ddsd.dwSize = sizeof(ddsd);
    if (pBack == NULL || pBack->Lock(NULL, &ddsd, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
        return;
    }
    platform::portraits::Put(name, { x, y, x + size.cx, y + size.cy }, rDrawn, static_cast<const uint32_t*>(ddsd.lpSurface),
        static_cast<int>(ddsd.dwWidth), static_cast<int>(ddsd.dwHeight), static_cast<int>(ddsd.lPitch / 4), LightOf(bitmap, dwFlags), &SameEngine);
    pBack->Unlock(ddsd.lpSurface);
}

}
