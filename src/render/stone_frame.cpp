#define NOMINMAX
#include "render/stone_frame.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <mutex>

#include "CBaldurChitin.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "CVidMosaic.h"
#include "ScreenLayout.h"
#include "platform/ddraw_shim.h"
#include "platform/ui_layer.h"
#include "platform/ui_pack.h"
#include "render/ui_art.h"

namespace render::stone_frame {

namespace {

    // The mosaics' parts: the bands along the screen's edges, whose inner
    // side is a rim of its own, and the 600 rows of the side ones between
    // the corners. Of a picture n times the original's size, n times as long.
    struct Sizes {
        explicit Sizes(int times)
            : n(times)
            , side(112 * n)
            , top(84 * n)
            , sideRim(34 * n)
            , topRim(28 * n)
            , uiWidth(800 * n)
            , uiHeight(600 * n)
            , column(90 * n)
        {
        }
        int n;
        int side;
        int top;
        int sideRim;
        int topRim;
        int uiWidth;
        int uiHeight;
        int column; // the narrowest side with a rim and slate; a narrower one shows a part of the band
    };
    // The part of GUIJRNL (800x433) without its edges.
    const RECT kSlate = { 70, 90, 716, 360 };

    // How an axis with this much room beside the UI is filled.
    struct Axis {
        int cut; // of the band, off the screen
        bool rim; // round the UI, with slate up to the band
    };

    Axis Fill(int room, int band, int rim)
    {
        return room >= band + rim ? Axis { 0, true } : Axis { band - room, false };
    }

    void Put(Picture& to, const Picture& from, int x, int y, const RECT& part)
    {
        const int left = std::max(x, 0);
        const int right = std::min<int>(x + part.right - part.left, to.width);
        const int bottom = std::min<int>(y + part.bottom - part.top, to.height);
        for (int row = std::max(y, 0); row < bottom && left < right; row++) {
            std::copy_n(from.pixels.begin() + static_cast<ptrdiff_t>(row - y + part.top) * from.width + (left - x + part.left), right - left,
                to.pixels.begin() + static_cast<ptrdiff_t>(row) * to.width + left);
        }
    }

    // A number that looks like chance, the same for the same place.
    uint32_t Chance(int a, int b, int c)
    {
        uint32_t v = static_cast<uint32_t>(a) * 0x9E3779B1u ^ static_cast<uint32_t>(b) * 0x85EBCA77u ^ static_cast<uint32_t>(c) * 0xC2B2AE3Du;
        v = (v ^ v >> 15) * 0x2C1B3C6Du;
        v = (v ^ v >> 12) * 0x297A2D39u;
        return v ^ v >> 15;
    }

    float Smooth(float t)
    {
        t = std::clamp(t, 0.0f, 1.0f);
        return t * t * (3 - 2 * t);
    }

    // The columns from to end - 1 of a side: slate, dark at the rim and at the
    // screen's edge. The slate is smaller than a side, and repeated or turned
    // over it would show: here patches of it from places of chance lie half
    // over each other. Each is laid on by how far it is from the slate's mean
    // colour, so the stone is as rough where two mix as in the middle of one.
    void Slate(const Sizes& k, Picture& to, const Picture& slate, int from, int end, bool leftSide)
    {
        const int half = 64 * k.n;
        const int patch = 2 * half;
        const int across = end - from;
        const int down = to.height;
        if (across <= 0 || slate.width <= patch || slate.height <= patch) {
            return;
        }

        std::array<double, 3> total {};
        for (const uint32_t c : slate.pixels) {
            for (int i = 0; i < 3; i++) {
                total[static_cast<size_t>(i)] += c >> (8 * i) & 0xFF;
            }
        }
        std::array<float, 3> mean;
        for (size_t i = 0; i < 3; i++) {
            mean[i] = static_cast<float>(total[i] / static_cast<double>(slate.pixels.size()));
        }

        std::vector<float> weight(static_cast<size_t>(patch));
        for (int i = 0; i < patch; i++) {
            weight[static_cast<size_t>(i)] = Smooth(1 - std::abs(static_cast<float>(i) + 0.5f - static_cast<float>(half)) / static_cast<float>(half));
        }

        // Of each colour the distance from the mean, and the weights' squares.
        std::vector<std::array<float, 4>> sum(static_cast<size_t>(across) * static_cast<size_t>(down));
        for (int py = -1; py * half < down; py++) {
            for (int px = -1; px * half < across; px++) {
                const uint32_t chance = Chance(px, py, leftSide ? 1 : 2);
                // In the original's pixels: the same places at every size.
                const int sx = static_cast<int>(chance % static_cast<uint32_t>((slate.width - patch) / k.n)) * k.n;
                const int sy = static_cast<int>((chance >> 12) % static_cast<uint32_t>((slate.height - patch) / k.n)) * k.n;
                const bool turned = (chance >> 31) != 0;
                for (int y = std::max(-py * half, 0); y < std::min(patch, down - py * half); y++) {
                    const uint32_t* const row = slate.pixels.data() + static_cast<ptrdiff_t>(sy + y) * slate.width + sx;
                    std::array<float, 4>* const out = sum.data() + static_cast<ptrdiff_t>(py * half + y) * across + px * half;
                    for (int x = std::max(-px * half, 0); x < std::min(patch, across - px * half); x++) {
                        const uint32_t c = row[turned ? patch - 1 - x : x];
                        const float w = weight[static_cast<size_t>(y)] * weight[static_cast<size_t>(x)];
                        for (size_t i = 0; i < 3; i++) {
                            out[x][i] += w * (static_cast<float>(c >> (8 * i) & 0xFF) - mean[i]);
                        }
                        out[x][3] += w * w;
                    }
                }
            }
        }

        for (int x = 0; x < across; x++) {
            const float away = (static_cast<float>(leftSide ? across - x : x + 1) - 0.5f) / static_cast<float>(across);
            const float shadow = 0.35f + 0.65f * Smooth(away * static_cast<float>(across) / static_cast<float>(12 * k.n));
            const float light = shadow * Smooth(1 - away);
            for (int y = 0; y < down; y++) {
                const std::array<float, 4>& s = sum[static_cast<size_t>(y) * static_cast<size_t>(across) + static_cast<size_t>(x)];
                const float scale = 1 / std::sqrt(std::max(s[3], 1e-6f));
                // The steps of so dark a fade would show: up or down by chance.
                const uint32_t chance = Chance(x, y, 3);
                const float dither = (static_cast<float>(chance & 0xFFFF) + static_cast<float>(chance >> 16)) / 65536.0f - 1;
                uint32_t c = 0;
                for (size_t i = 0; i < 3; i++) {
                    const float v = (mean[i] + s[i] * scale) * light + 0.5f * dither;
                    c |= static_cast<uint32_t>(std::clamp(static_cast<int>(std::lround(v)), 0, 255)) << (8 * i);
                }
                to.pixels[static_cast<size_t>(y) * static_cast<size_t>(to.width) + static_cast<size_t>(from + x)] = c;
            }
        }
    }

    // Beside a UI as high as the screen, its left and right edge at left and
    // right: the bands' rim along it, and slate that goes to black.
    Picture Sides(const Sizes& k, const Art& art, int width, int height, int left, int right, int y)
    {
        Picture p;
        p.width = width;
        p.height = height;
        p.pixels.assign(static_cast<size_t>(width) * height, 0u);
        Slate(k, p, art.slate, 0, left - k.sideRim, true);
        Slate(k, p, art.slate, right + k.sideRim, width, false);
        for (int at = y > 0 ? y - k.uiHeight : y; at < height; at += k.uiHeight) {
            Put(p, art.left, left - k.sideRim, at, { k.side - k.sideRim, k.top, k.side, k.top + k.uiHeight });
            Put(p, art.right, right, at, { 0, k.top, k.sideRim, k.top + k.uiHeight });
        }
        return p;
    }

    // The slate everywhere, every second copy turned over so that no seam
    // shows, and the bands along the edges. The bands' studs and knots line
    // up with a UI at (x, y).
    Picture Bands(const Sizes& k, const Art& art, int width, int height, int x, int y, int cutX, int cutY)
    {
        Picture p;
        p.width = width;
        p.height = height;
        p.pixels.resize(static_cast<size_t>(width) * height);
        const auto turned = [](int at, int size) {
            at %= 2 * size;
            return at < size ? at : 2 * size - 1 - at;
        };
        for (int row = 0; row < height; row++) {
            const uint32_t* const from = art.slate.pixels.data() + static_cast<ptrdiff_t>(turned(row, art.slate.height)) * art.slate.width;
            for (int column = 0; column < width; column++) {
                p.pixels[static_cast<size_t>(row) * width + column] = from[turned(column, art.slate.width)];
            }
        }

        iwd2r::ForEachMosaicTile(x, 0, k.uiWidth, k.top, 0, 0, width, 1, [&](int at, int) {
            Put(p, art.top, at, -cutY, { 0, 0, k.uiWidth, k.top });
            Put(p, art.bottom, at, height - k.top + cutY, { 0, 0, k.uiWidth, k.top });
        });
        const int right = width - k.side + cutX;
        iwd2r::ForEachMosaicTile(0, y, k.side, k.uiHeight, 0, 0, 1, height, [&](int, int at) {
            Put(p, art.left, -cutX, at, { 0, k.top, k.side, k.top + k.uiHeight });
            Put(p, art.right, right, at, { 0, k.top, k.side, k.top + k.uiHeight });
        });
        const RECT upper = { 0, 0, k.side, k.top };
        const RECT lower = { 0, k.top + k.uiHeight, k.side, 2 * k.top + k.uiHeight };
        Put(p, art.left, -cutX, -cutY, upper);
        Put(p, art.right, right, -cutY, upper);
        Put(p, art.left, -cutX, height - k.top + cutY, lower);
        Put(p, art.right, right, height - k.top + cutY, lower);
        return p;
    }

    struct State {
        std::mutex mutex; // the loading screen draws on its own thread
        bool tried = false;
        bool loaded = false;
        Art art;
        Picture full;
        // The same at platform::ui_layer::kFine times the size, from the HD
        // pack; empty without one. A mosaic the pack lacks is the game's.
        Art fineArt;
        Picture fine;
    };

    State& S()
    {
        static State state;
        return state;
    }

    bool Read(const char* name, int width, int height, const RECT& part, Picture& picture, Picture& fine, bool& hd)
    {
        CVidMosaic mosaic;
        mosaic.SetResRef(CResRef(name), FALSE, TRUE);
        CResMosaic* const pRes = mosaic.pRes;
        if (pRes == NULL || pRes->Demand() == NULL) {
            return false;
        }

        const MOSAICHEADER& header = *pRes->m_pHeader;
        const int size = header.nTileSize;
        const bool ok = header.nWidth == width && header.nHeight == height && size > 0 && header.nXTiles == (width + size - 1) / size && header.nYTiles == (height + size - 1) / size;
        if (ok) {
            Picture all;
            all.width = width;
            all.height = height;
            all.pixels.resize(static_cast<size_t>(width) * height);
            for (int y = 0; y < height; y++) {
                for (int x = 0; x < width; x++) {
                    const UINT nTile = static_cast<UINT>(y / size * header.nXTiles + x / size);
                    const int across = std::min(size, width - x / size * size);
                    const RGBQUAD& c = pRes->GetTilePalette(nTile)[pRes->GetTileData(nTile, FALSE)[y % size * across + x % size]];
                    all.pixels[static_cast<size_t>(y) * width + x] = static_cast<uint32_t>(c.rgbRed) << 16 | static_cast<uint32_t>(c.rgbGreen) << 8 | c.rgbBlue;
                }
            }
            picture.width = part.right - part.left;
            picture.height = part.bottom - part.top;
            picture.pixels.assign(static_cast<size_t>(picture.width) * picture.height, 0u);
            Put(picture, all, 0, 0, part);
            if (platform::ui_pack::Available()) {
                const int n = platform::ui_layer::kFine;
                Picture big { width * n, height * n, ui_art::Whole(mosaic) };
                hd = hd || !big.pixels.empty();
                if (big.pixels.empty()) {
                    big.pixels.resize(all.pixels.size() * n * n);
                    for (size_t i = 0; i < big.pixels.size(); i++) {
                        big.pixels[i] = all.pixels[i / big.width / n * width + i % big.width / n];
                    }
                }
                fine.width = picture.width * n;
                fine.height = picture.height * n;
                fine.pixels.assign(static_cast<size_t>(fine.width) * fine.height, 0u);
                Put(fine, big, 0, 0, { part.left * n, part.top * n, part.right * n, part.bottom * n });
            }
        }
        pRes->Release();
        return ok;
    }

}

Picture Compose(const Art& art, int width, int height, const RECT& ui, int times)
{
    const Sizes k(times);
    const int x = ui.left;
    const int y = ui.top;
    if (y < k.topRim && x >= k.column) {
        return Sides(k, art, width, height, x, x + k.uiWidth, y);
    }

    Axis across = Fill(x, k.side, k.sideRim);
    Axis down = Fill(y, k.top, k.topRim);
    // A band cut on one axis is cut as much on the other, so its corners meet.
    if (across.rim && !down.rim) {
        across.cut = std::clamp(down.cut, 0, k.side - k.sideRim);
    } else if (down.rim && !across.rim) {
        down.cut = std::clamp(across.cut, 0, k.top - k.topRim);
    }

    Picture p = Bands(k, art, width, height, x, y, across.cut, down.cut);
    const RECT left = { k.side - k.sideRim, k.top, k.side, k.top + k.uiHeight };
    const RECT right = { 0, k.top, k.sideRim, k.top + k.uiHeight };
    if (across.rim) {
        Put(p, art.left, x - k.sideRim, y, left);
        Put(p, art.right, x + k.uiWidth, y, right);
    }
    if (down.rim) {
        Put(p, art.top, x, y - k.topRim, { 0, k.top - k.topRim, k.uiWidth, k.top });
        Put(p, art.bottom, x, y + k.uiHeight, { 0, 0, k.uiWidth, k.topRim });
    }
    if (across.rim && down.rim) {
        const int lower = k.top + k.uiHeight;
        Put(p, art.left, x - k.sideRim, y - k.topRim, { left.left, k.top - k.topRim, left.right, k.top });
        Put(p, art.right, x + k.uiWidth, y - k.topRim, { right.left, k.top - k.topRim, right.right, k.top });
        Put(p, art.left, x - k.sideRim, y + k.uiHeight, { left.left, lower, left.right, lower + k.topRim });
        Put(p, art.right, x + k.uiWidth, y + k.uiHeight, { right.left, lower, right.right, lower + k.topRim });
    }
    return p;
}

void Load()
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    if (s.tried) {
        return;
    }
    s.tried = true;
    const Sizes k(1);
    const RECT side = { 0, 0, k.side, 2 * k.top + k.uiHeight };
    const RECT band = { 0, 0, k.uiWidth, k.top };
    bool hd = false;
    s.loaded = Read("STON10L", side.right, side.bottom, side, s.art.left, s.fineArt.left, hd)
        && Read("STON10R", side.right, side.bottom, side, s.art.right, s.fineArt.right, hd)
        && Read("STON10T", band.right, band.bottom, band, s.art.top, s.fineArt.top, hd)
        && Read("STON10B", band.right, band.bottom, band, s.art.bottom, s.fineArt.bottom, hd)
        && Read("GUIJRNL", 800, 433, kSlate, s.art.slate, s.fineArt.slate, hd);
    if (!hd) {
        s.fineArt = {};
    }
}

bool Draw(int nSurface, const RECT& rClip)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    if (!s.loaded || nSurface != CVIDINF_SURFACE_BACK || g_pChitin->cVideo.m_nBpp != 32 || g_pChitin->cVideo.Is3dAccelerated()) {
        return false;
    }

    const iwd2r::ScreenLayout& l = iwd2r::CurrentScreenLayout();
    // The part of the frame that is shown: the picture is made for it.
    const RECT shown = iwd2r::FullUiView();
    const int width = shown.right - shown.left;
    const int height = shown.bottom - shown.top;
    // Where the UI has a scale of its own and the menus are not fitted, it is
    // shown alone; and at 1:1 there is nothing finer to see.
    const bool larger = width < l.screenWidth || height < l.screenHeight || (l.fullUiScale == l.worldScale && l.worldScale > 1);
    Picture& picture = s.full;
    if (picture.width != width || picture.height != height) {
        const int x = l.fullUiRect.left - shown.left;
        const int y = l.fullUiRect.top - shown.top;
        const Sizes k(1);
        picture = Compose(s.art, width, height, { x, y, x + k.uiWidth, y + k.uiHeight }, 1);
        s.fine = {};
        if (larger && !s.fineArt.left.pixels.empty()) {
            const int n = platform::ui_layer::kFine;
            s.fine = Compose(s.fineArt, width * n, height * n, { x * n, y * n, (x + k.uiWidth) * n, (y + k.uiHeight) * n }, n);
        }
    }

    CVidMode* pVidMode = g_pChitin->GetCurrentVideoMode();
    std::array<DWORD, 256> light;
    for (int i = 0; i < 256; i++) {
        light[i] = GetRValue(pVidMode->ApplyBrightnessContrast(RGB(i, i, i)));
    }

    IDirectDrawSurface* pBack = pVidMode->pSurfaces[nSurface];
    DDSURFACEDESC ddsd = {};
    ddsd.dwSize = sizeof(ddsd);
    if (pBack == NULL || pBack->Lock(NULL, &ddsd, DDLOCK_WAIT, NULL) != DD_OK) {
        return false;
    }
    const int left = static_cast<int>(std::max<LONG>({ rClip.left, shown.left, 0 }));
    const int end = static_cast<int>(std::min<LONG>({ rClip.right, shown.right, static_cast<LONG>(ddsd.dwWidth) }));
    const int bottom = static_cast<int>(std::min<LONG>({ rClip.bottom, shown.bottom, static_cast<LONG>(ddsd.dwHeight) }));
    for (int y = static_cast<int>(std::max<LONG>({ rClip.top, shown.top, 0 })); y < bottom; y++) {
        const uint32_t* const from = picture.pixels.data() + static_cast<ptrdiff_t>(y - shown.top) * picture.width;
        DWORD* const to = reinterpret_cast<DWORD*>(static_cast<BYTE*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(y) * ddsd.lPitch);
        for (int x = left; x < end; x++) {
            const uint32_t c = from[x - shown.left];
            to[x] = light[c >> 16 & 0xFF] << pVidMode->m_dwRBitShift | light[c >> 8 & 0xFF] << pVidMode->m_dwGBitShift | light[c & 0xFF] << pVidMode->m_dwBBitShift;
        }
    }
    if (platform::ui_pack::Available()) {
        ui_art::Composed(s.fine.pixels, picture.width, picture.height, shown.left, shown.top, rClip, light.data());
    }
    pBack->Unlock(ddsd.lpSurface);
    return true;
}

}
