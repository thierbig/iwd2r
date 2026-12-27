// Fog of war without the dither ("Transparent Fog of War" of the IEex Options
// menu): what the party does not see is darker, and what it never saw black,
// both with a soft edge that stands still while the view scrolls.
//
// When it is drawn and how dark it is are IEex's (IEex_Render_Patch.lua:20-90,
// by Bubb and the IWD2EE team; docs/THIRD_PARTY.md); no code is copied. IEex
// keeps the edges in steps of half a tile, with a dither in the corners; here
// they fade, as in the original's own 3D renderer.
#include <algorithm>
#include <array>
#include <vector>

#include "Iwd2eeUi.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameObject.h"
#include "CGameObjectArray.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "CVisibility.h"
#include "platform/ddraw_shim.h"
#include "platform/map_layer.h"
#include "platform/sprite_layer.h"

namespace iwd2ee {
namespace {

    constexpr int kStep = 32; // the visibility map's
    constexpr int kFog = 102; // of 256: 60% of the light stays
    constexpr int kBlack = 255;

    // How far the way from one corner to the next is at each pixel, of 256:
    // slow at both ends, so that no crease shows where two squares meet.
    std::array<int, kStep> MakeEase()
    {
        std::array<int, kStep> ease {};
        for (int i = 0; i < kStep; i++) {
            const int at = 2 * i + 1; // of 2 * kStep
            ease[static_cast<size_t>(i)] = at * at * (6 * kStep - 2 * at) * 256 / (8 * kStep * kStep * kStep);
        }
        return ease;
    }

    int FloorDiv(int a, int b) { return a >= 0 ? a / b : -((b - 1 - a) / b); }

    // The corners of the squares from (left, top) on that are to be dark.
    std::vector<int> DarkCorners(CVisibilityMap& map, int left, int top, int nAcross, int nDown, bool unexplored)
    {
        std::vector<int> dark(static_cast<size_t>(nAcross) * static_cast<size_t>(nDown));
        CSingleLock lock(&(map.m_critSect), FALSE);
        lock.Lock(INFINITE);
        for (int y = 0; y < nDown; y++) {
            const LONG row = std::clamp<LONG>(top + y, 0, map.m_nHeight - 1);
            for (int x = 0; x < nAcross; x++) {
                const LONG tile = row * map.m_nWidth + std::clamp<LONG>(left + x, 0, map.m_nWidth - 1);
                const bool lit = (unexplored ? map.IsTileExplored(tile) : map.IsTileVisible(tile)) != FALSE;
                dark[static_cast<size_t>(y) * static_cast<size_t>(nAcross) + static_cast<size_t>(x)] = lit ? 0 : 1;
            }
        }
        lock.Unlock();
        return dark;
    }

    void Draw(CGameArea& area, CVidMode* pVidMode, INT nSurface, bool unexplored)
    {
        static const std::array<int, kStep> kEase = MakeEase();
        CInfinity& view = *area.GetInfinity();
        IDirectDrawSurface* const pSurface = pVidMode->pSurfaces[nSurface];
        DDSURFACEDESC ddsd = {};
        ddsd.dwSize = sizeof(ddsd);
        if (area.m_visibility.m_pMap == NULL || pSurface == NULL || pSurface->Lock(NULL, &ddsd, DDLOCK_WAIT, NULL) != DD_OK) {
            return;
        }
        const CRect port = view.rViewPort;
        const RECT part = { (std::max<LONG>)(port.left, 0), (std::max<LONG>)(port.top, 0),
            (std::min<LONG>)(port.right, static_cast<LONG>(ddsd.dwWidth)), (std::min<LONG>)(port.bottom, static_cast<LONG>(ddsd.dwHeight)) };
        // The world's place of the surface's corner.
        const int worldX = view.nCurrentX - port.left;
        const int worldY = view.nCurrentY - port.top;
        const int left = FloorDiv(worldX + part.left, kStep);
        const int top = FloorDiv(worldY + part.top, kStep);
        const int nAcross = (std::max)(FloorDiv(worldX + part.right - 1, kStep) - left + 2, 0);
        const int nDown = (std::max)(FloorDiv(worldY + part.bottom - 1, kStep) - top + 2, 0);
        const std::vector<int> dark = DarkCorners(area.m_visibility, left, top, nAcross, nDown, unexplored);

        const int nMost = unexplored ? kBlack : kFog;
        const bool map = nSurface == CVIDINF_SURFACE_BACK && platform::map_layer::Drawing();
        const bool creatures = !unexplored && nSurface == CVIDINF_SURFACE_BACK && platform::sprites::Drawing();
        std::array<uint8_t, static_cast<size_t>(kStep) * kStep> amounts {};
        for (int y = 0; y + 1 < nDown; y++) {
            for (int x = 0; x + 1 < nAcross; x++) {
                const int* const corner = dark.data() + static_cast<ptrdiff_t>(y) * nAcross + x;
                const int nw = corner[0];
                const int ne = corner[1];
                const int sw = corner[nAcross];
                const int se = corner[nAcross + 1];
                if (nw + ne + sw + se == 0) {
                    continue;
                }
                const LONG squareX = (left + x) * kStep - worldX;
                const LONG squareY = (top + y) * kStep - worldY;
                const RECT square = { (std::max)(squareX, part.left), (std::max)(squareY, part.top),
                    (std::min)(squareX + kStep, part.right), (std::min)(squareY + kStep, part.bottom) };
                for (LONG py = square.top; py < square.bottom; py++) {
                    const int v = kEase[static_cast<size_t>(py - squareY)];
                    const int west = nw * (256 - v) + sw * v;
                    const int east = ne * (256 - v) + se * v;
                    uint8_t* const amount = amounts.data() + static_cast<size_t>(py - square.top) * kStep;
                    uint32_t* const line = reinterpret_cast<uint32_t*>(static_cast<BYTE*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(py) * static_cast<ptrdiff_t>(ddsd.lPitch));
                    for (LONG px = square.left; px < square.right; px++) {
                        const int u = kEase[static_cast<size_t>(px - squareX)];
                        amount[px - square.left] = static_cast<uint8_t>((west * (256 - u) + east * u) * nMost >> 16);
                    }
                    for (LONG px = square.left; px < square.right; px++) {
                        const uint32_t n = amount[px - square.left];
                        line[px] = unexplored ? platform::map_layer::Blacker(line[px], n) : platform::map_layer::Darker(line[px], n);
                    }
                }
                if (map) {
                    platform::map_layer::World().Darken(square, amounts.data(), kStep, !unexplored);
                }
                if (creatures) {
                    platform::sprites::WorldLayer().Darken(square, amounts.data(), kStep);
                }
            }
        }
        pSurface->Unlock(ddsd.lpSurface);
    }

    // The texts over heads of the area being drawn, which wait for the fog.
    // The main thread draws the world, the AI thread a save's picture.
    thread_local bool t_texts = false;
    thread_local std::vector<LONG> t_waiting;

    // The area's tiles keep the fog they were drawn with.
    bool g_tilesAreSoft = false;

} // namespace

bool SoftFog()
{
    return ModOptionOn(ModOption::SoftFog) && g_pChitin->cVideo.m_nBpp == 32 && !g_pChitin->cVideo.Is3dAccelerated();
}

void BeforeAreaDraw(CGameArea& area)
{
    if (SoftFog() != g_tilesAreSoft) {
        g_tilesAreSoft = !g_tilesAreSoft;
        if (area.GetInfinity()->pVRPool != NULL) {
            area.GetInfinity()->pVRPool->ClearAll();
        }
    }
}

void DrawUnexplored(CGameArea& area, CVidMode* pVidMode, INT nSurface)
{
    if (SoftFog()) {
        Draw(area, pVidMode, nSurface, true);
        t_waiting.clear();
        t_texts = true;
    }
}

void DrawFog(CGameArea& area, CVidMode* pVidMode, INT nSurface)
{
    if (!t_texts) {
        return;
    }
    t_texts = false;
    Draw(area, pVidMode, nSurface, false);
    CGameObjectArray* pObjects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    for (const LONG id : t_waiting) {
        CGameObject* pText;
        BYTE rc;
        do {
            rc = pObjects->GetShare(id, CGameObjectArray::THREAD_1, &pText, INFINITE);
        } while (rc == CGameObjectArray::DENIED);
        if (rc == CGameObjectArray::SUCCESS) {
            pText->Render(&area, pVidMode, nSurface);
            pObjects->ReleaseShare(id, CGameObjectArray::THREAD_1, INFINITE);
        }
    }
}

bool TextWaitsForFog(const CGameObject& text)
{
    if (t_texts) {
        t_waiting.push_back(text.m_id);
    }
    return t_texts;
}

} // namespace iwd2ee
