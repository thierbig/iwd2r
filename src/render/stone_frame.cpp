#define NOMINMAX
#include "render/stone_frame.h"

#include <algorithm>
#include <array>
#include <cstring>
#include <mutex>

#include "CBaldurChitin.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "CVidMosaic.h"
#include "ScreenLayout.h"
#include "platform/ddraw_shim.h"

namespace render::stone_frame {

namespace {

    // The mosaics' parts: the bands along the screen's edges, whose inner
    // side is a rim of its own, and the 600 rows of the side ones between
    // the corners.
    const int kSide = 112;
    const int kTop = 84;
    const int kSideRim = 34;
    const int kTopRim = 28;
    const int kUiWidth = 800;
    const int kUiHeight = 600;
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

    // The narrowest side filled with whole bands; a narrower one shows a part.
    const int kColumn = 90;

    // Rows of a side mosaic between its corners, the first at row y, across
    // the columns left to right: as many bands side by side as fit best, each
    // a little wider or narrower than the original's.
    void Columns(Picture& to, const Picture& from, int left, int right, int y)
    {
        const int room = right - left;
        const int count = std::max((room + kSide / 2) / kSide, 1);
        for (int column = 0; column < room; column++) {
            const int band = column * count / room;
            const int start = (band * room + count - 1) / count;
            const int width = ((band + 1) * room + count - 1) / count - start;
            // In 1/256 of a pixel.
            const int at = std::clamp(((2 * (column - start) + 1) * kSide * 128) / width - 128, 0, (kSide - 1) * 256);
            const int x = at / 256;
            const int next = std::min(x + 1, kSide - 1);
            const uint32_t part = static_cast<uint32_t>(at % 256);
            for (int row = 0; row < to.height; row++) {
                const int source = kTop + ((row - y) % kUiHeight + kUiHeight) % kUiHeight;
                const uint32_t* const pixels = from.pixels.data() + static_cast<ptrdiff_t>(source) * from.width;
                uint32_t mixed = 0;
                for (int shift = 0; shift < 24; shift += 8) {
                    const uint32_t a = pixels[x] >> shift & 0xFF;
                    const uint32_t b = pixels[next] >> shift & 0xFF;
                    mixed |= (a * (256 - part) + b * part) / 256 << shift;
                }
                to.pixels[static_cast<size_t>(row) * to.width + left + column] = mixed;
            }
        }
    }

    Picture Sides(const Art& art, int width, int height, int left, int right, int y)
    {
        Picture p;
        p.width = width;
        p.height = height;
        p.pixels.assign(static_cast<size_t>(width) * height, 0u);
        Columns(p, art.left, 0, left, y);
        Columns(p, art.right, right, width, y);
        return p;
    }

    // The slate everywhere, every second copy turned over so that no seam
    // shows, and the bands along the edges. The bands' studs and knots line
    // up with a UI at (x, y).
    Picture Bands(const Art& art, int width, int height, int x, int y, int cutX, int cutY)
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

        iwd2r::ForEachMosaicTile(x, 0, kUiWidth, kTop, 0, 0, width, 1, [&](int at, int) {
            Put(p, art.top, at, -cutY, { 0, 0, kUiWidth, kTop });
            Put(p, art.bottom, at, height - kTop + cutY, { 0, 0, kUiWidth, kTop });
        });
        const int right = width - kSide + cutX;
        iwd2r::ForEachMosaicTile(0, y, kSide, kUiHeight, 0, 0, 1, height, [&](int, int at) {
            Put(p, art.left, -cutX, at, { 0, kTop, kSide, kTop + kUiHeight });
            Put(p, art.right, right, at, { 0, kTop, kSide, kTop + kUiHeight });
        });
        const RECT upper = { 0, 0, kSide, kTop };
        const RECT lower = { 0, kTop + kUiHeight, kSide, 2 * kTop + kUiHeight };
        Put(p, art.left, -cutX, -cutY, upper);
        Put(p, art.right, right, -cutY, upper);
        Put(p, art.left, -cutX, height - kTop + cutY, lower);
        Put(p, art.right, right, height - kTop + cutY, lower);
        return p;
    }

    struct State {
        std::mutex mutex; // the loading screen draws on its own thread
        bool tried = false;
        bool loaded = false;
        Art art;
        Picture full;
        Picture world;
    };

    State& S()
    {
        static State state;
        return state;
    }

    bool Read(const char* name, int width, int height, const RECT& part, Picture& picture)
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
        }
        pRes->Release();
        return ok;
    }

}

Picture Compose(const Art& art, int width, int height, const RECT& ui)
{
    const int x = ui.left;
    const int y = ui.top;
    if (y < kTopRim && x >= kColumn) {
        return Sides(art, width, height, x, x + kUiWidth, y);
    }

    Axis across = Fill(x, kSide, kSideRim);
    Axis down = Fill(y, kTop, kTopRim);
    // A band cut on one axis is cut as much on the other, so its corners meet.
    if (across.rim && !down.rim) {
        across.cut = std::clamp(down.cut, 0, kSide - kSideRim);
    } else if (down.rim && !across.rim) {
        down.cut = std::clamp(across.cut, 0, kTop - kTopRim);
    }

    Picture p = Bands(art, width, height, x, y, across.cut, down.cut);
    const RECT left = { kSide - kSideRim, kTop, kSide, kTop + kUiHeight };
    const RECT right = { 0, kTop, kSideRim, kTop + kUiHeight };
    if (across.rim) {
        Put(p, art.left, x - kSideRim, y, left);
        Put(p, art.right, x + kUiWidth, y, right);
    }
    if (down.rim) {
        Put(p, art.top, x, y - kTopRim, { 0, kTop - kTopRim, kUiWidth, kTop });
        Put(p, art.bottom, x, y + kUiHeight, { 0, 0, kUiWidth, kTopRim });
    }
    if (across.rim && down.rim) {
        const int lower = kTop + kUiHeight;
        Put(p, art.left, x - kSideRim, y - kTopRim, { left.left, kTop - kTopRim, left.right, kTop });
        Put(p, art.right, x + kUiWidth, y - kTopRim, { right.left, kTop - kTopRim, right.right, kTop });
        Put(p, art.left, x - kSideRim, y + kUiHeight, { left.left, lower, left.right, lower + kTopRim });
        Put(p, art.right, x + kUiWidth, y + kUiHeight, { right.left, lower, right.right, lower + kTopRim });
    }
    return p;
}

Picture ComposeWorld(const Art& art, int width, int height, int left, int right)
{
    if (std::min(left, width - right) >= kColumn) {
        return Sides(art, width, height, left, right, height - kUiHeight);
    }
    // The bands without their outer rim, which is as much as the bottom ones
    // show round a UI at 1280x720.
    const int cut = kTop - 60;
    return Bands(art, width, height, left, height - kUiHeight, std::max(cut, kSide - left), cut);
}

void Load()
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    if (s.tried) {
        return;
    }
    s.tried = true;
    const RECT side = { 0, 0, kSide, 2 * kTop + kUiHeight };
    const RECT band = { 0, 0, kUiWidth, kTop };
    s.loaded = Read("STON10L", side.right, side.bottom, side, s.art.left)
        && Read("STON10R", side.right, side.bottom, side, s.art.right)
        && Read("STON10T", band.right, band.bottom, band, s.art.top)
        && Read("STON10B", band.right, band.bottom, band, s.art.bottom)
        && Read("GUIJRNL", 800, 433, kSlate, s.art.slate);
}

bool Draw(int nSurface, const RECT& rClip, bool bWorld)
{
    State& s = S();
    const std::lock_guard<std::mutex> lock(s.mutex);
    if (!s.loaded || nSurface != CVIDINF_SURFACE_BACK || g_pChitin->cVideo.m_nBpp != 32 || g_pChitin->cVideo.Is3dAccelerated()) {
        return false;
    }

    const iwd2r::ScreenLayout& l = iwd2r::CurrentScreenLayout();
    const iwd2r::BorderPanelLayout& right = l.worldBorderPanels[iwd2r::BORDER_RIGHT];
    // The part of the frame that is shown: the picture is made for it.
    const RECT shown = bWorld ? RECT { 0, 0, right.x + right.width, l.screenHeight } : iwd2r::FullUiView();
    const int width = shown.right - shown.left;
    const int height = shown.bottom - shown.top;
    Picture& picture = bWorld ? s.world : s.full;
    if (picture.width != width || picture.height != height) {
        const int x = l.fullUiRect.left - shown.left;
        const int y = l.fullUiRect.top - shown.top;
        picture = bWorld ? ComposeWorld(s.art, width, height, l.worldBorderPanels[iwd2r::BORDER_LEFT].width, right.x)
                         : Compose(s.art, width, height, { x, y, x + kUiWidth, y + kUiHeight });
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
    pBack->Unlock(ddsd.lpSurface);
    return true;
}

}
