#define NOMINMAX
#include "render/ui_art.h"

#include <algorithm>
#include <climits>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <mutex>
#include <set>
#include <string>
#include <utility>
#include <vector>

#include "CChitin.h"
#include "CResCell.h"
#include "CResMosaic.h"
#include "CVidCell.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "CVidMosaic.h"
#include "CVidPalette.h"
#include "platform/classic_look.h"
#include "platform/ddraw_shim.h"
#include "platform/portraits.h"
#include "platform/text_layer.h"
#include "platform/ui_layer.h"
#include "render/text_capture.h"

namespace render::ui_art {

namespace {

    using platform::ui_layer::Light;
    using platform::ui_pack::Kind;

    // Pure green is the engine's colour key: a mosaic's holes.
    const uint32_t KEY = 0xFF00FF00u;
    // Realize's flags for a palette whose first entries are colours like the
    // others, and for the grey of the dead.
    const DWORD ALL_ENTRIES = 0x400000;
    const DWORD GREY = 0x80000;
    // FXPrep's and FXBltToBack's flags for a mirrored picture.
    const DWORD MIRRORED = 0x30;
    // The ways of blending the layer does not have: brightest, blended,
    // the reddish grey.
    const DWORD OTHER_BLENDS = 0x8 | 0x200 | 0x2000000;

    struct State {
        std::mutex mutex; // the loading screen draws on its own thread
        CWarp* pEngine = NULL; // the screen the layer holds
        // Whether a piece is the picture the pack was made from.
        std::map<std::pair<Kind, std::string>, std::map<int, bool>> same;
        std::set<std::string> said;
    };

    State& S()
    {
        static State state;
        return state;
    }

    void Say(Kind kind, const std::string& name, int index, const char* why)
    {
        static const bool debug = [] {
            const char* const v = std::getenv("IWD2R_UI_ART_DEBUG");
            return v != nullptr && *v != '\0' && std::strcmp(v, "0") != 0;
        }();
        if (!debug)
            return;
        const std::string line = name + (kind == Kind::Mosaic ? ".MOS" : ".BAM " + std::to_string(index)) + ": " + why;
        const std::lock_guard<std::mutex> lock(S().mutex);
        if (S().said.insert(line).second)
            std::fprintf(stderr, "ui art: %s\n", line.c_str());
    }

    // Another screen draws everything again: what the last one left goes.
    void FollowScreen()
    {
        const std::lock_guard<std::mutex> lock(S().mutex);
        if (S().pEngine != g_pChitin->pActiveEngine) {
            S().pEngine = g_pChitin->pActiveEngine;
            platform::ui_layer::Frame().Clear();
        }
    }

    // What Realize makes of the colours of a palette like this one: it is asked
    // with the 256 greys.
    Light LightOf(const CVidPalette& palette, CVIDIMG_PALETTEAFFECT& affects, DWORD dwFlags)
    {
        RGBQUAD aGreys[256];
        for (int i = 0; i < 256; i++) {
            const BYTE v = static_cast<BYTE>(i);
            aGreys[i] = { v, v, v, 0 };
        }
        CVidPalette probe(CVidPalette::TYPE_RESOURCE);
        probe.SetPalette(aGreys, 256, CVidPalette::TYPE_RESOURCE);
        probe.rgbGlobalTint = palette.rgbGlobalTint;
        probe.m_nAUCounter = palette.m_nAUCounter;
        probe.m_nAUCounterBase = palette.m_nAUCounterBase;
        DWORD aLit[256];
        // Without flags the engine leaves the colours as they are.
        probe.Realize(aLit, 32, dwFlags == 0 ? 0 : (dwFlags & ~GREY) | ALL_ENTRIES, &affects, 255);

        const CVidMode* const pVidMode = g_pChitin->GetCurrentVideoMode();
        Light light;
        light.grey = (dwFlags & GREY) != 0;
        light.plain = !light.grey;
        for (size_t i = 0; i < 256; i++) {
            light.r[i] = static_cast<uint8_t>(aLit[i] >> pVidMode->m_dwRBitShift);
            light.g[i] = static_cast<uint8_t>(aLit[i] >> pVidMode->m_dwGBitShift);
            light.b[i] = static_cast<uint8_t>(aLit[i] >> pVidMode->m_dwBBitShift);
            light.plain = light.plain && light.r[i] == i && light.g[i] == i && light.b[i] == i;
        }
        return light;
    }

    uint32_t Opaque(const RGBQUAD& c)
    {
        return 0xFF000000u | static_cast<uint32_t>(c.rgbRed) << 16 | static_cast<uint32_t>(c.rgbGreen) << 8 | c.rgbBlue;
    }

    // The picture in other colours: the game's palette from became the realized
    // one to, and each pixel goes as the nearest colour of from did.
    std::vector<uint32_t> Recoloured(const std::vector<uint32_t>& pixels, const RGBQUAD* from, const DWORD* to, BYTE nTransparent)
    {
        const CVidMode* const pVidMode = g_pChitin->GetCurrentVideoMode();
        std::vector<int> nearest(4096, -1); // by the upper four bits of each channel
        std::vector<uint32_t> out(pixels.size());
        for (size_t i = 0; i < pixels.size(); i++) {
            const uint32_t c = pixels[i];
            if (c >> 24 == 0)
                continue;
            const int r = static_cast<int>(c >> 16 & 0xFF);
            const int g = static_cast<int>(c >> 8 & 0xFF);
            const int b = static_cast<int>(c & 0xFF);
            int& entry = nearest[static_cast<size_t>((r >> 4) << 8 | (g >> 4) << 4 | b >> 4)];
            if (entry < 0) {
                int least = INT_MAX;
                for (int k = 0; k < 256; k++) {
                    const int dr = from[k].rgbRed - r;
                    const int dg = from[k].rgbGreen - g;
                    const int db = from[k].rgbBlue - b;
                    const int away = dr * dr + dg * dg + db * db;
                    if (k != nTransparent && away < least) {
                        least = away;
                        entry = k;
                    }
                }
            }
            const DWORD rgb = to[entry];
            out[i] = (c & 0xFF000000u) | (rgb >> pVidMode->m_dwRBitShift & 0xFF) << 16 | (rgb >> pVidMode->m_dwGBitShift & 0xFF) << 8 | (rgb >> pVidMode->m_dwBBitShift & 0xFF);
        }
        return out;
    }

    // Whether the pack has a picture of just this piece; pixels() gives the
    // game's, asked once.
    template <typename Pixels>
    bool Same(Kind kind, const std::string& name, int index, int width, int height, Pixels pixels)
    {
        {
            const std::lock_guard<std::mutex> lock(S().mutex);
            const auto& known = S().same[{ kind, name }];
            const auto it = known.find(index);
            if (it != known.end())
                return it->second;
        }
        platform::ui_pack::Piece piece;
        const bool has = platform::ui_pack::Find(kind, name, index, &piece);
        const bool same = has && piece.width == width && piece.height == height && piece.check == platform::ui_pack::Check(pixels());
        if (!same)
            Say(kind, name, index, has ? "not the picture the pack was made from" : "not in the pack");
        const std::lock_guard<std::mutex> lock(S().mutex);
        S().same[{ kind, name }][index] = same;
        return same;
    }

    CSize TileSize(const CResMosaic& res, int nTile)
    {
        const int nSize = res.m_pHeader->nTileSize;
        const int nAcross = res.m_pHeader->nXTiles;
        return CSize(std::min(nSize, res.m_pHeader->nWidth - nTile % nAcross * nSize), std::min(nSize, res.m_pHeader->nHeight - nTile / nAcross * nSize));
    }

    // The pack's picture of a tile; null when it has none.
    std::shared_ptr<const platform::ui_pack::Picture> TilePicture(CResMosaic& res, const std::string& name, int nTile)
    {
        const CSize size = TileSize(res, nTile);
        const bool same = Same(Kind::Mosaic, name, nTile, size.cx, size.cy, [&] {
            const RGBQUAD* const pPalette = res.GetTilePalette(static_cast<UINT>(nTile));
            const BYTE* const pData = res.GetTileData(static_cast<UINT>(nTile), FALSE);
            std::vector<uint32_t> pixels(static_cast<size_t>(size.cx) * static_cast<size_t>(size.cy));
            for (size_t i = 0; i < pixels.size(); i++) {
                const uint32_t c = Opaque(pPalette[pData[i]]);
                pixels[i] = c == KEY ? 0u : c;
            }
            return pixels;
        });
        return same ? platform::ui_pack::Load(Kind::Mosaic, name, nTile) : nullptr;
    }

    // The main thread draws the area (AreaBegins); the pointer is drawn on
    // whichever thread moves it.
    thread_local bool t_area = false;
    thread_local bool t_pointer = false;
    thread_local bool t_aside = false;
    thread_local platform::ui_layer::Layer* t_elsewhere = nullptr;

    // A surface, locked for reading while this lives.
    class Pixels {
    public:
        explicit Pixels(INT nSurface)
            : m_pSurface(g_pChitin->GetCurrentVideoMode()->pSurfaces[nSurface])
        {
            m_desc.dwSize = sizeof(m_desc);
            if (m_pSurface != NULL && m_pSurface->Lock(NULL, &m_desc, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK)
                m_pSurface = NULL;
        }
        ~Pixels()
        {
            if (m_pSurface != NULL)
                m_pSurface->Unlock(m_desc.lpSurface);
        }
        Pixels(const Pixels&) = delete;
        Pixels& operator=(const Pixels&) = delete;
        explicit operator bool() const { return m_pSurface != NULL; }
        const uint32_t* Data() const { return static_cast<const uint32_t*>(m_desc.lpSurface); }
        int Width() const { return static_cast<int>(m_desc.dwWidth); }
        int Height() const { return static_cast<int>(m_desc.dwHeight); }
        int Pitch() const { return static_cast<int>(m_desc.lPitch / 4); }
        // Where p is on it. False when it is elsewhere.
        bool At(const void* p, POINT& pt) const
        {
            const auto first = reinterpret_cast<uintptr_t>(Data());
            const auto at = reinterpret_cast<uintptr_t>(p);
            if (at < first || at >= first + static_cast<size_t>(Pitch()) * static_cast<size_t>(Height()) * 4)
                return false;
            pt.x = static_cast<LONG>((at - first) / 4 % static_cast<size_t>(Pitch()));
            pt.y = static_cast<LONG>((at - first) / 4 / static_cast<size_t>(Pitch()));
            return true;
        }

    private:
        IDirectDrawSurface* m_pSurface;
        DDSURFACEDESC m_desc = {};
    };

    platform::ui_layer::Layer& LayerOf(INT nSurface)
    {
        return nSurface == CVIDINF_SURFACE_2 ? platform::ui_layer::Fx() : t_elsewhere != nullptr ? *t_elsewhere
                                                                                                 : platform::ui_layer::Frame();
    }

    const BAMHEADER* Header(const CResCell& res) { return res.m_bCacheHeader ? res.m_pBamHeaderCopy : res.m_pBamHeader; }

    // The frame the cell draws next, chosen as CVidCell::GetFrame does.
    FRAMEENTRY* CurrentFrame(const CVidCell& cell)
    {
        CResCell& res = *cell.pRes;
        const BAMHEADER* const pHeader = Header(res);
        if (pHeader == NULL || res.m_pSequences == NULL || pHeader->nSequences == 0)
            return NULL;
        const WORD nSequence = static_cast<WORD>(static_cast<WORD>(cell.m_nCurrentSequence) < pHeader->nSequences ? cell.m_nCurrentSequence : 0);
        const int nFrames = res.m_pSequences[nSequence].nFrames;
        if (nFrames <= 0)
            return NULL;
        int nFrame = cell.m_nCurrentFrame;
        if (nFrame < 0 || nFrame >= nFrames)
            nFrame = cell.field_C8 ? (nFrame % nFrames + nFrames) % nFrames : nFrame < 0 ? 0
                                                                                         : nFrames - 1;
        return res.GetFrame(nSequence, static_cast<WORD>(nFrame), FALSE);
    }

    // What draws each of a frame's pixels, -1 for none: the transparent index is
    // followed by how many more of it there are.
    std::vector<int> Indices(CResCell& res, FRAMEENTRY* pFrame)
    {
        std::vector<int> out(static_cast<size_t>(pFrame->nWidth) * static_cast<size_t>(pFrame->nHeight), -1);
        const BAMHEADER* const pHeader = Header(res);
        const BYTE* pData = res.GetFrameData(pFrame, FALSE);
        if (pHeader == NULL || pData == NULL)
            return {};
        const bool packed = res.GetCompressed(pFrame, FALSE) != FALSE;
        for (size_t at = 0; at < out.size();) {
            const BYTE index = *pData++;
            if (index != pHeader->nTransparentColor)
                out[at++] = index;
            else
                at += packed ? static_cast<size_t>(*pData++) + 1 : 1;
        }
        return out;
    }

    std::vector<uint32_t> Decode(CResCell& res, FRAMEENTRY* pFrame)
    {
        if (res.m_pPalette == NULL)
            return {};
        const std::vector<int> indices = Indices(res, pFrame);
        std::vector<uint32_t> out(indices.size(), 0u);
        for (size_t i = 0; i < out.size(); i++) {
            if (indices[i] >= 0)
                out[i] = Opaque(res.m_pPalette[indices[i]]);
        }
        return out;
    }

    // How strong the engine draws a cell's shadow, of 255: half where it lets
    // what is behind through, not at all for a cell without one.
    int ShadowShare(const CVidCell& cell, DWORD dwFlags)
    {
        if (!cell.m_bShadowOn)
            return 0;
        return (dwFlags & 0x4) != 0 && CVidCell::TRANSLUCENT_SHADOWS_ON ? 128 : 255;
    }

}

bool Usable()
{
    return platform::ui_pack::Available() && !t_area && !t_aside && g_pChitin->cVideo.m_nBpp == 32 && !g_pChitin->cVideo.m_bIs3dAccelerated;
}

void Aside(bool on) { t_aside = on; }

void Drawn(CVidMosaic& mosaic, INT nSurface, INT x, INT y, const RECT& rMosaic, const RECT& rClip, DWORD dwFlags)
{
    if (nSurface != CVIDINF_SURFACE_BACK || !Usable())
        return;
    FollowScreen();
    CResMosaic& res = *mosaic.pRes;
    const std::string name(mosaic.GetResRef().GetResRefStr());
    // The engine draws whole tiles, those rMosaic touches.
    platform::ui_layer::Layer& layer = platform::ui_layer::Frame();
    if (mosaic.m_bDoubleSize || !platform::ui_pack::Has(Kind::Mosaic, name)) {
        Say(Kind::Mosaic, name, 0, "not in the pack");
        CRect rDrawn(rMosaic);
        rDrawn.OffsetRect(x, y);
        rDrawn.IntersectRect(rDrawn, CRect(rClip));
        layer.Forget(rDrawn);
        return;
    }

    const int nSize = res.m_pHeader->nTileSize;
    const int nAcross = res.m_pHeader->nXTiles;
    const int nDown = res.m_pHeader->nYTiles;
    const Light light = LightOf(mosaic.m_cPalette, mosaic.m_paletteAffects, dwFlags);
    const Pixels back(CVIDINF_SURFACE_BACK);
    if (!back || nSize <= 0)
        return;
    // What was there before is not known any more. It is only asked for at the
    // rim of a hole, where the engine's own colour does.
    layer.Before({}, back.Data(), back.Width(), back.Height(), back.Pitch());
    std::vector<int> shown;
    for (int nRow = std::max(static_cast<int>(rMosaic.top), 0) / nSize; nRow < nDown && nRow * nSize < rMosaic.bottom; nRow++) {
        for (int nColumn = std::max(static_cast<int>(rMosaic.left), 0) / nSize; nColumn < nAcross && nColumn * nSize < rMosaic.right; nColumn++) {
            const CRect rTile(CPoint(x + nColumn * nSize, y + nRow * nSize), TileSize(res, nRow * nAcross + nColumn));
            CRect rShown;
            if (rShown.IntersectRect(rTile, CRect(rClip)))
                shown.push_back(nRow * nAcross + nColumn);
        }
    }
    platform::ui_pack::Prepare(Kind::Mosaic, name, shown);
    for (int nRow = std::max(static_cast<int>(rMosaic.top), 0) / nSize; nRow < nDown && nRow * nSize < rMosaic.bottom; nRow++) {
        for (int nColumn = std::max(static_cast<int>(rMosaic.left), 0) / nSize; nColumn < nAcross && nColumn * nSize < rMosaic.right; nColumn++) {
            const int nTile = nRow * nAcross + nColumn;
            const CSize size = TileSize(res, nTile);
            const CRect rTile(x + nColumn * nSize, y + nRow * nSize, x + nColumn * nSize + size.cx, y + nRow * nSize + size.cy);
            CRect rShown;
            if (!rShown.IntersectRect(rTile, CRect(rClip)))
                continue;
            const auto picture = TilePicture(res, name, nTile);
            if (picture == nullptr) {
                CRect rGone(rTile);
                rGone.IntersectRect(rGone, CRect(rClip));
                layer.Forget(rGone);
                continue;
            }
            platform::ui_layer::Draw draw;
            draw.pixels = picture->pixels.data();
            draw.width = size.cx;
            draw.height = size.cy;
            draw.opaque = picture->opaque;
            draw.x = rTile.left;
            draw.y = rTile.top;
            draw.clip = rClip;
            draw.light = &light;
            layer.Put(draw, back.Data(), back.Width(), back.Height(), back.Pitch());
        }
    }
}

std::vector<uint32_t> Whole(CVidMosaic& mosaic)
{
    if (!platform::ui_pack::Available())
        return {};
    CResMosaic& res = *mosaic.pRes;
    const std::string name(mosaic.GetResRef().GetResRefStr());
    const int nSize = res.m_pHeader->nTileSize;
    const int nAcross = res.m_pHeader->nXTiles;
    const int nTiles = nAcross * res.m_pHeader->nYTiles;
    const int nFine = platform::ui_layer::kFine;
    const size_t nRow = static_cast<size_t>(res.m_pHeader->nWidth) * nFine;
    std::vector<uint32_t> out(nRow * static_cast<size_t>(res.m_pHeader->nHeight) * nFine);
    for (int nTile = 0; nTile < nTiles; nTile++) {
        const auto picture = TilePicture(res, name, nTile);
        if (picture == nullptr)
            return {};
        const size_t nWidth = static_cast<size_t>(picture->width) * nFine;
        const size_t nTo = static_cast<size_t>(nTile / nAcross * nSize * nFine) * nRow + static_cast<size_t>(nTile % nAcross * nSize * nFine);
        for (size_t y = 0; y < static_cast<size_t>(picture->height) * nFine; y++)
            std::copy_n(picture->pixels.begin() + static_cast<ptrdiff_t>(y * nWidth), nWidth, out.begin() + static_cast<ptrdiff_t>(nTo + y * nRow));
    }
    return out;
}

void Composed(const std::vector<uint32_t>& pixels, int width, int height, int x, int y, const RECT& rClip, const DWORD* light)
{
    if (!Usable())
        return;
    FollowScreen();
    if (pixels.empty()) {
        platform::ui_layer::Frame().Forget(rClip);
        return;
    }
    Light all;
    for (size_t i = 0; i < 256; i++) {
        all.r[i] = all.g[i] = all.b[i] = static_cast<uint8_t>(light[i]);
        all.plain = all.plain && light[i] == i;
    }
    const Pixels back(CVIDINF_SURFACE_BACK);
    if (!back)
        return;
    platform::ui_layer::Draw draw;
    draw.pixels = pixels.data();
    draw.width = width;
    draw.height = height;
    draw.x = x;
    draw.y = y;
    draw.clip = rClip;
    draw.light = &all;
    platform::ui_layer::Frame().Put(draw, back.Data(), back.Width(), back.Height(), back.Pitch());
}

struct Cell::Noted {
    std::shared_ptr<const platform::ui_pack::Picture> picture;
    platform::ui_layer::Draw draw;
    Light light;
    std::vector<uint32_t> recoloured;
    std::vector<uint32_t> shadowed;
    INT nSurface = CVIDINF_SURFACE_BACK;
};

Cell::Cell(CVidCell& cell, INT nSurface, INT x, INT y, const RECT& rClip, DWORD dwFlags, INT nTransVal)
{
    // The pointer goes straight to the front buffer in a window.
    if (Usable() && (nSurface == CVIDINF_SURFACE_BACK || t_pointer))
        Note(cell, nSurface, x, y, rClip, dwFlags, nTransVal);
}

Cell::Cell(CVidCell& cell, const void* pSurface, LONG lPitch, INT x, INT y, const RECT* pClip, DWORD dwFlags, INT nTransVal)
{
    if (!Usable())
        return;
    for (const INT nSurface : { CVIDINF_SURFACE_BACK, CVIDINF_SURFACE_2 }) {
        POINT pt;
        const Pixels pixels(nSurface);
        if (!pixels || lPitch / 4 != pixels.Pitch() || !pixels.At(pSurface, pt))
            continue;
        CRect rClip(0, 0, pixels.Width(), pixels.Height());
        const DDSURFACEDESC& locked = static_cast<CVidInf*>(g_pChitin->GetCurrentVideoMode())->m_SurfaceDesc;
        if (pClip != NULL) {
            rClip = *pClip;
            rClip.OffsetRect(pt.x, pt.y);
        } else if (locked.lpSurface == pSurface && locked.lPitch == lPitch) {
            // The engine writes from the locked part's first pixel to its last
            // (CVidCell::SurfaceExtent): nothing above it, and of its first and
            // last row nothing outside it.
            rClip.top = pt.y;
            rClip.bottom = std::min<LONG>(rClip.bottom, pt.y + static_cast<LONG>(locked.dwHeight));
            const CRect rLocked(pt.x, rClip.top, pt.x + static_cast<LONG>(locked.dwWidth), rClip.bottom);
            Note(cell, nSurface, pt.x + x, pt.y + y, rClip, dwFlags, nTransVal, &rLocked);
            return;
        }
        Note(cell, nSurface, pt.x + x, pt.y + y, rClip, dwFlags, nTransVal);
        return;
    }
}

void Cell::Note(CVidCell& cell, INT nSurface, INT x, INT y, const RECT& rClip, DWORD dwFlags, INT nTransVal, const RECT* pLocked)
{
    if (cell.pRes == NULL)
        return;
    const std::string name(cell.GetResRef().GetResRefStr());
    if (!platform::ui_pack::Has(Kind::Cell, name)) {
        Say(Kind::Cell, name, 0, "not in the pack");
        return;
    }
    if (cell.m_bDoubleSize || (dwFlags & OTHER_BLENDS) != 0) {
        Say(Kind::Cell, name, 0, "blended");
        return;
    }
    FollowScreen();

    CResCell& res = *cell.pRes;
    if (res.Demand() == NULL)
        return;
    FRAMEENTRY* const pFrame = CurrentFrame(cell);
    if (pFrame != NULL && res.m_pFrames != NULL) {
        const int nIndex = static_cast<int>(pFrame - res.m_pFrames);
        if (Same(Kind::Cell, name, nIndex, pFrame->nWidth, pFrame->nHeight, [&] { return Decode(res, pFrame); })) {
            const Pixels back(nSurface);
            auto noted = std::make_unique<Noted>();
            noted->picture = platform::ui_pack::Load(Kind::Cell, name, nIndex);
            if (back && noted->picture != nullptr) {
                noted->nSurface = nSurface;
                platform::ui_layer::Draw& draw = noted->draw;
                draw.pixels = noted->picture->pixels.data();
                if (cell.m_bPaletteChanged) {
                    // A palette of its own: digits, the colour samples.
                    DWORD aColours[256];
                    cell.m_cPalette.Realize(aColours, 32, dwFlags, &cell.m_paletteAffects, 255);
                    noted->recoloured = Recoloured(noted->picture->pixels, res.m_pPalette, aColours, Header(res)->nTransparentColor);
                    draw.pixels = noted->recoloured.data();
                } else {
                    noted->light = LightOf(cell.m_cPalette, cell.m_paletteAffects, dwFlags);
                    draw.light = &noted->light;
                }
                const int nShadow = ShadowShare(cell, dwFlags);
                if (nShadow < 255) {
                    const std::vector<int> indices = Indices(res, pFrame);
                    std::vector<uint8_t> at(indices.size());
                    std::transform(indices.begin(), indices.end(), at.begin(), [](int i) { return static_cast<uint8_t>(i < 0 ? 0 : i == CVidPalette::SHADOW_ENTRY ? 1
                                                                                                                                                                  : 2); });
                    if (std::find(at.begin(), at.end(), static_cast<uint8_t>(1)) != at.end()) {
                        const RGBQUAD& shadow = res.m_pPalette[CVidPalette::SHADOW_ENTRY];
                        noted->shadowed = platform::ui_layer::WithShadow(draw.pixels, pFrame->nWidth, pFrame->nHeight, at, Opaque(shadow), nShadow);
                        draw.pixels = noted->shadowed.data();
                    }
                }
                draw.pointer = t_pointer && nSurface != CVIDINF_SURFACE_2;
                draw.width = pFrame->nWidth;
                draw.height = pFrame->nHeight;
                draw.opaque = noted->picture->opaque && noted->shadowed.empty();
                draw.x = x - pFrame->nCenterX;
                draw.y = y - pFrame->nCenterY;
                draw.clip = rClip;
                if (pLocked != NULL && draw.x < pLocked->left)
                    draw.clip.top = std::max<LONG>(draw.clip.top, pLocked->top + 1);
                if (pLocked != NULL && draw.x + draw.width > pLocked->right)
                    draw.clip.bottom = std::min<LONG>(draw.clip.bottom, pLocked->bottom - 1);
                // nTransVal is the share of what is behind, of 256.
                draw.alpha = (dwFlags & CVIDIMG_TRANSLUCENT) != 0 && nTransVal >= 0 ? std::clamp(256 - static_cast<int>(nTransVal), 0, 255) : 255;
                if (!draw.opaque || draw.alpha < 255) {
                    CRect rCell(draw.x, draw.y, draw.x + draw.width, draw.y + draw.height);
                    rCell.IntersectRect(rCell, CRect(draw.clip));
                    LayerOf(nSurface).Before(rCell, back.Data(), back.Width(), back.Height(), back.Pitch());
                }
                m_noted = std::move(noted);
            }
        }
    }
    res.Release();
}

Cell::~Cell()
{
    if (m_noted == nullptr)
        return;
    const Pixels back(m_noted->nSurface);
    if (back)
        LayerOf(m_noted->nSurface).Put(m_noted->draw, back.Data(), back.Width(), back.Height(), back.Pitch());
}

Pointer::Pointer()
{
    if (!platform::ui_pack::Available())
        return;
    t_pointer = true;
    platform::ui_layer::Frame().ClearPointer();
}

Pointer::~Pointer()
{
    if (platform::ui_pack::Available())
        t_pointer = false;
}

Elsewhere::Elsewhere(platform::ui_layer::Layer& layer) { t_elsewhere = &layer; }

Elsewhere::~Elsewhere() { t_elsewhere = nullptr; }

void FxPrepared(const RECT& rFx, const POINT& pt, const RECT& rClip, DWORD dwFlags)
{
    if (text_capture::Installed())
        text_capture::FxPrepared();
    if (!Usable())
        return;
    platform::ui_layer::Fx().Clear();
    if ((dwFlags & CVIDCELL_FXPREP_COPYFROMBACK) == 0 || (dwFlags & MIRRORED) != 0)
        return;
    const Pixels fx(CVIDINF_SURFACE_2);
    CRect rSource(pt.x, pt.y, pt.x + rFx.right - rFx.left, pt.y + rFx.bottom - rFx.top);
    if (!fx || !rSource.IntersectRect(rSource, CRect(rClip)))
        return;
    platform::ui_layer::Fx().Copy(platform::ui_layer::Frame(), rSource, { rSource.left - pt.x, rSource.top - pt.y }, fx.Width(), fx.Height());
}

void FxDrawn(const RECT& rSrc, const POINT& pt, DWORD dwFlags)
{
    if (text_capture::Installed())
        text_capture::FxDrawn(rSrc, pt);
    if (!Usable() || rSrc.right <= rSrc.left || rSrc.bottom <= rSrc.top)
        return;
    if ((dwFlags & MIRRORED) != 0) {
        platform::ui_layer::Frame().Forget({ pt.x, pt.y, pt.x + rSrc.right - rSrc.left, pt.y + rSrc.bottom - rSrc.top });
        return;
    }
    const Pixels fx(CVIDINF_SURFACE_2);
    if (fx && rSrc.left >= 0 && rSrc.top >= 0 && rSrc.right <= fx.Width() && rSrc.bottom <= fx.Height())
        platform::ui_layer::Frame().Take(platform::ui_layer::Fx(), fx.Data(), fx.Pitch(), g_pChitin->GetCurrentVideoMode()->field_24, rSrc, pt, t_pointer);
}

bool Shade(const RECT& rClip, bool bOurs)
{
    if (!(Usable() || bOurs) || platform::classic_look::Drawn())
        return false;
    IDirectDrawSurface* const pBack = g_pChitin->GetCurrentVideoMode()->pSurfaces[CVIDINF_SURFACE_BACK];
    DDSURFACEDESC desc = {};
    desc.dwSize = sizeof(desc);
    if (pBack == NULL || pBack->Lock(NULL, &desc, DDLOCK_WAIT, NULL) != DD_OK)
        return false;
    uint32_t* const pPixels = static_cast<uint32_t*>(desc.lpSurface);
    const int nPitch = static_cast<int>(desc.lPitch / 4);
    CRect r;
    r.IntersectRect(CRect(rClip), CRect(0, 0, static_cast<int>(desc.dwWidth), static_cast<int>(desc.dwHeight)));
    // Panels that are off lie over one another on some screens, with little of
    // their own: what the last one made dark stays as it is.
    static std::vector<uint32_t> dark; // the RGB left here
    static DWORD dwWidth = 0;
    if (dwWidth != desc.dwWidth || dark.size() != static_cast<size_t>(desc.dwWidth) * desc.dwHeight) {
        dwWidth = desc.dwWidth;
        dark.assign(static_cast<size_t>(desc.dwWidth) * desc.dwHeight, 0xFFFFFFFFu);
    }
    for (LONG y = r.top; y < r.bottom; y++) {
        uint32_t* const pRow = pPixels + static_cast<ptrdiff_t>(y) * nPitch;
        uint32_t* const pDark = dark.data() + static_cast<size_t>(y) * desc.dwWidth;
        const auto fresh = [&](LONG x) { return (pRow[x] & 0xFFFFFF) != pDark[x] || pDark[x] == 0; };
        for (LONG x = r.left; x < r.right; x++) {
            if (!fresh(x)) {
                continue;
            }
            const LONG nFrom = x;
            while (x < r.right && fresh(x)) {
                x++;
            }
            const RECT rRun = { nFrom, y, x, y + 1 };
            platform::ui_layer::Frame().Shade(rRun, pPixels, nPitch);
            platform::portraits::Shade(rRun, pPixels, nPitch);
            for (LONG i = nFrom; i < x; i++) {
                pRow[i] = platform::ui_layer::Half(pRow[i]);
                pDark[i] = pRow[i] & 0xFFFFFF;
            }
        }
    }
    platform::text::BackLayer().Shade(r, pPixels, nPitch);
    pBack->Unlock(desc.lpSurface);
    return true;
}

void AreaBegins(const RECT& rPanels)
{
    if (!platform::ui_pack::Available())
        return;
    t_area = true;
    platform::ui_layer::Layer& layer = platform::ui_layer::Frame();
    layer.ForgetBlack({ 0, 0, INT_MAX, rPanels.top });
    layer.ForgetBlack({ 0, rPanels.top, rPanels.left, rPanels.bottom });
    layer.ForgetBlack({ rPanels.right, rPanels.top, INT_MAX, rPanels.bottom });
}

void AreaEnds()
{
    if (platform::ui_pack::Available())
        t_area = false;
}

}
