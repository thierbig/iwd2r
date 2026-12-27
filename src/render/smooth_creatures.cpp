#define NOMINMAX
#include "render/smooth_creatures.h"

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <memory>
#include <optional>
#include <string>
#include <utility>

#include "CChitin.h"
#include "CVidCell.h"
#include "CVidInf.h"
#include "CVidPalette.h"
#include "platform/frame_times.h"
#include "platform/sprite_layer.h"

namespace render::smooth_creatures {

namespace pack = platform::creature_pack;
namespace times = platform::frame_times;

namespace {

    // The creature being composed: every cell so far, or none once a cell has
    // no usable frame in the pack.
    std::vector<pack::Cell> g_cells;
    bool g_open = false;
    // Set while the picture that is put together is a see-through fill.
    std::optional<uint32_t> g_tint;
    // Whether any cell was noted, a blank one too.
    bool g_noted = false;

    // The frame's palette indices, runs of the transparent index expanded.
    std::vector<uint8_t> Indices(const uint8_t* data, bool compressed, size_t count, uint8_t transparent)
    {
        std::vector<uint8_t> out;
        if (!compressed) {
            out.assign(data, data + count);
            return out;
        }
        out.reserve(count);
        while (out.size() < count) {
            const uint8_t index = *data++;
            size_t n = 1;
            if (index == transparent) {
                n = std::min<size_t>(static_cast<size_t>(*data++) + 1, count - out.size());
            }
            out.insert(out.end(), n, index);
        }
        return out;
    }

    bool Note(CVidCell& cell, int x, int y, DWORD dwFlags, int nTransVal, const DWORD* rgbPalette)
    {
        // The glow and the brightest-pixel blends (0x200, 0x8) and doubled
        // frames are left to the smoothing.
        if (cell.m_pFrame == NULL || cell.m_bDoubleSize || g_pChitin->cVideo.m_nBpp != 32
            || (dwFlags & CVIDCELL_BRIGHTEST) != 0 || ((dwFlags & 0x200) != 0 && CVidCell::TRANSLUCENT_BLTS_ON)) {
            return false;
        }
        CResCell* const pRes = cell.pRes;
        const std::shared_ptr<const pack::File> file = pack::Open(std::string(cell.GetResRef().GetResRefStr()));
        if (file == nullptr || pRes->m_pFrames == NULL) {
            return false;
        }
        const pack::Frame* const frame = file->Find(static_cast<size_t>(cell.m_pFrame - pRes->m_pFrames));
        if (frame == nullptr || frame->width1 != cell.m_pFrame->nWidth || frame->height1 != cell.m_pFrame->nHeight
            || frame->centerX1 != cell.m_pFrame->nCenterX || frame->centerY1 != cell.m_pFrame->nCenterY) {
            return false;
        }
        if (frame->width1 == 0 || frame->height1 == 0) {
            return true;
        }

        pack::Cell c;
        c.x = x;
        c.y = y;
        c.frame = *frame;
        c.pixels = pack::Decoded(*file, *frame);
        const BYTE* const pData = pRes->GetFrameData(cell.m_pFrame, FALSE);
        if (c.pixels == nullptr || pData == NULL) {
            return false;
        }
        c.scale = file->Scale();
        c.mixed = file->Mixed();
        c.packTransparent = file->Transparent();
        const BAMHEADER* const pHeader = pRes->m_bCacheHeader ? pRes->m_pBamHeaderCopy : pRes->m_pBamHeader;
        c.transparent = pHeader->nTransparentColor;
        c.original = Indices(pData, pRes->GetCompressed(cell.m_pFrame, FALSE) != FALSE,
            static_cast<size_t>(frame->width1) * static_cast<size_t>(frame->height1), c.transparent);
        c.palette.assign(rgbPalette, rgbPalette + 256);
        c.key = static_cast<uint32_t>(g_pChitin->GetCurrentVideoMode()->field_24);
        if ((dwFlags & CVIDIMG_TRANSLUCENT) != 0) {
            c.blend = pack::Blend::Translucent;
            c.trans = nTransVal;
        } else if ((dwFlags & 0x4) != 0 && CVidCell::TRANSLUCENT_SHADOWS_ON && cell.m_bShadowOn) {
            c.blend = pack::Blend::ClearShadow;
        }
        g_cells.push_back(std::move(c));
        return true;
    }

}

void StartCreature()
{
    if (!platform::sprites::Drawing()) {
        return;
    }
    g_cells.clear();
    g_noted = false;
    g_open = pack::HasFolder();
    g_tint.reset();
}

void NoteTint(uint32_t rgb) { g_tint = rgb; }

void NoteCell(CVidCell& cell, int x, int y, DWORD dwFlags, int nTransVal, const DWORD* rgbPalette)
{
    if (!platform::sprites::Drawing() || !g_open) {
        return;
    }
    const times::Scope timed(times::Part::Note);
    g_noted = Note(cell, x, y, dwFlags, nTransVal, rgbPalette);
    if (!g_noted) {
        g_cells.clear();
        g_open = false;
    }
}

void BeginFrame()
{
    if (platform::sprites::Drawing()) {
        platform::sprites::WorldLayer().BeginFrame();
        pack::BeginFrame();
    }
}

Capture::Capture(IDirectDrawSurface** pSurfaces, SIZE size, int x, int y, int nRefPointX, int nRefPointY, const RECT& clip, DWORD dwFlags)
{
    if (!platform::sprites::Drawing() || pSurfaces == NULL || pSurfaces[CVIDINF_SURFACE_BACK] == NULL) {
        return;
    }
    IDirectDrawSurface* const pBack = pSurfaces[CVIDINF_SURFACE_BACK];

    m_cells.swap(g_cells);
    m_noted = g_noted;
    g_cells.clear();
    g_noted = false;
    g_open = false;
    m_size = size;
    m_mirrorX = (dwFlags & 0x10) != 0;
    m_mirrorY = (dwFlags & 0x20) != 0;
    int left = x - ((dwFlags & 0x10) != 0 ? size.cx - nRefPointX : nRefPointX);
    int top = y - ((dwFlags & 0x20) != 0 ? size.cy - nRefPointY : nRefPointY);

    m_left = left;
    m_top = top;
    int right = left + size.cx;
    int bottom = top + size.cy;
    if (!m_cells.empty()) {
        // A redrawn creature can be larger than the original.
        const RECT reach = pack::Reach(m_cells);
        left = std::min<int>(left, m_left + (m_mirrorX ? size.cx - reach.right : reach.left));
        right = std::max<int>(right, m_left + (m_mirrorX ? size.cx - reach.left : reach.right));
        top = std::min<int>(top, m_top + (m_mirrorY ? size.cy - reach.bottom : reach.top));
        bottom = std::max<int>(bottom, m_top + (m_mirrorY ? size.cy - reach.top : reach.bottom));
    }

    DDSURFACEDESC ddsd;
    if (pBack->Lock(NULL, &ddsd, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
        return;
    }
    m_width = static_cast<int>(ddsd.dwWidth);
    m_height = static_cast<int>(ddsd.dwHeight);
    pBack->Unlock(NULL);

    m_rect.left = std::max(std::max<LONG>(clip.left, 0), static_cast<LONG>(left));
    m_rect.top = std::max(std::max<LONG>(clip.top, 0), static_cast<LONG>(top));
    m_rect.right = std::min(std::min<LONG>(clip.right, m_width), static_cast<LONG>(right));
    m_rect.bottom = std::min(std::min<LONG>(clip.bottom, m_height), static_cast<LONG>(bottom));
    if (m_rect.right <= m_rect.left || m_rect.bottom <= m_rect.top) {
        return;
    }

    m_pBack = pBack;
    if (!Read(&m_before)) {
        m_pBack = nullptr;
    }
}

Capture::~Capture()
{
    std::vector<DWORD> after;
    if (m_pBack == nullptr || !Read(&after)) {
        return;
    }
    const std::vector<uint32_t> before32(m_before.begin(), m_before.end());
    std::vector<uint32_t> after32(after.begin(), after.end());
    const bool direct = platform::sprites::Direct();
    const bool painted = Paint(before32, &after32);
    pack::Count(painted);
    if (direct) {
        if (!painted) {
            platform::sprites::Layer::Average(platform::sprites::WorldLayer().Factor(), m_rect.right - m_rect.left, m_rect.bottom - m_rect.top, before32, &after32);
        }
        Write(after32);
        return;
    }
    if (painted) {
        return;
    }
    if (g_tint) {
        platform::sprites::WorldLayer().AddTint(m_width, m_height, m_rect, before32, after32, *g_tint);
        return;
    }
    platform::sprites::WorldLayer().Add(m_width, m_height, m_rect, before32, after32);
}

// The creature from the pack; false to have it smoothed instead.
bool Capture::Paint(const std::vector<uint32_t>& before, std::vector<uint32_t>* after)
{
    if (!m_noted) {
        return false;
    }
    platform::sprites::Layer& layer = platform::sprites::WorldLayer();
    const int w = m_rect.right - m_rect.left;
    const int h = m_rect.bottom - m_rect.top;
    // The rectangle in the FX surface, where a mirrored creature is unmirrored.
    const int left = m_mirrorX ? m_size.cx - (m_rect.right - m_left) : m_rect.left - m_left;
    const int top = m_mirrorY ? m_size.cy - (m_rect.bottom - m_top) : m_rect.top - m_top;
    const auto mirror = [this](std::vector<pack::Paint>* paints, int width, int height) {
        for (int y = 0; m_mirrorX && y < height; y++) {
            std::reverse(paints->begin() + static_cast<ptrdiff_t>(y) * width, paints->begin() + static_cast<ptrdiff_t>(y + 1) * width);
        }
        for (int y = 0; m_mirrorY && y < height / 2; y++) {
            std::swap_ranges(paints->begin() + static_cast<ptrdiff_t>(y) * width, paints->begin() + static_cast<ptrdiff_t>(y + 1) * width,
                paints->begin() + static_cast<ptrdiff_t>(height - 1 - y) * width);
        }
    };

    std::vector<pack::Paint> coarse;
    {
        const times::Scope timed(times::Part::Coarse);
        coarse = pack::Coarse(m_cells, left, top, w, h);
        mirror(&coarse, w, h);
    }
    std::vector<uint8_t> visible;
    {
        const times::Scope timed(times::Part::Visible);
        visible = pack::Visible(coarse, before, *after, w, h);
    }
    if (visible.empty()) {
        return false;
    }
    if (std::none_of(visible.begin(), visible.end(), [](uint8_t v) { return v == 1 || v == 3; })) {
        return true;
    }
    const bool direct = platform::sprites::Direct();
    const int factor = direct ? 1 : layer.Factor();
    std::vector<pack::Paint> fine;
    {
        const times::Scope timed(times::Part::Fine);
        fine = pack::Fine(m_cells, factor, left, top, w, h);
        mirror(&fine, w * factor, h * factor);
    }
    const times::Scope timed(times::Part::Layer);
    if (direct) {
        platform::sprites::Layer::AveragePainted(w, h, before, after, visible, fine);
    } else {
        layer.AddPainted(m_width, m_height, m_rect, before, *after, visible, fine);
    }
    return true;
}

void Capture::Write(const std::vector<uint32_t>& pixels)
{
    const times::Scope timed(times::Part::Layer);
    DDSURFACEDESC ddsd;
    if (m_pBack->Lock(&m_rect, &ddsd, DDLOCK_WAIT, NULL) != DD_OK) {
        return;
    }
    const size_t w = static_cast<size_t>(m_rect.right - m_rect.left);
    const size_t h = static_cast<size_t>(m_rect.bottom - m_rect.top);
    for (size_t y = 0; y < h; y++) {
        std::memcpy(static_cast<BYTE*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(y) * ddsd.lPitch, pixels.data() + y * w, w * sizeof(DWORD));
    }
    m_pBack->Unlock(NULL);
}

bool Capture::Read(std::vector<DWORD>* pixels)
{
    const times::Scope timed(times::Part::Read);
    DDSURFACEDESC ddsd;
    if (m_pBack->Lock(&m_rect, &ddsd, DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
        return false;
    }
    const size_t w = static_cast<size_t>(m_rect.right - m_rect.left);
    const size_t h = static_cast<size_t>(m_rect.bottom - m_rect.top);
    pixels->resize(w * h);
    for (size_t y = 0; y < h; y++) {
        std::memcpy(pixels->data() + y * w, static_cast<const BYTE*>(ddsd.lpSurface) + static_cast<ptrdiff_t>(y) * ddsd.lPitch, w * sizeof(DWORD));
    }
    m_pBack->Unlock(NULL);
    return true;
}

}
