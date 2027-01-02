#define NOMINMAX
#include "render/smooth_creatures.h"

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <functional>
#include <memory>
#include <optional>
#include <string>
#include <utility>

#include "CChitin.h"
#include "CVidCell.h"
#include "CVidInf.h"
#include "CVidPalette.h"
#include "platform/frame_times.h"
#include "platform/pixel_rows.h"
#include "platform/sprite_layer.h"
#include "render/creature_outline.h"
#include "render/lighting.h"
#include "render/smooth_motion.h"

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
    // Whether one of them is not in the pack.
    bool g_missing = false;

    // Smooth limbs: the thing that is drawn, its cells' way from their last
    // poses, and how far along it is.
    int g_subject = -1;
    platform::limb_motion::Poses g_poses;
    std::vector<platform::limb_motion::Moving> g_moving;
    double g_progress = 1;
    // A cell has a new pose and no way to it: the creature stays as it is.
    bool g_leaps = false;
    // A cell has no step to its pose: the whole creature changes half way.
    bool g_cuts = false;
    // When a cell came without a pose before it, as a body does with another
    // action's file, and when the others set off: together they change at once.
    int64_t g_came = -1;
    std::vector<int64_t> g_setOff;
    // The cells of this thing so far: an effect can draw one file many times.
    std::vector<std::string> g_drawn;

    // own gives the cell one of the game's own frames, ownPrint what they are.
    void NoteMoving(const pack::Cell& c, const std::string& name, const pack::File* file, int frame, const std::function<bool(pack::Cell*, int)>& own, const std::function<uint32_t()>& ownPrint)
    {
        namespace limbs = platform::limb_motion;
        limbs::Moving moving;
        if (g_subject >= 0 && limbs::On() && smooth_motion::Drawing()) {
            int64_t tick = 0;
            double tau = 0;
            smooth_motion::Moment(&tick, &tau);
            const auto times = std::count(g_drawn.begin(), g_drawn.end(), name);
            g_drawn.push_back(name);
            const limbs::Poses::Pose& pose = g_poses.At(g_subject, times == 0 ? name : name + '#' + std::to_string(times), frame, tick);
            const double progress = limbs::Progress(pose, tau);
            if (pose.last < 0) {
                g_came = std::max(g_came, pose.since);
            }
            if (progress < 1) {
                const bool packed = file != nullptr && c.pixels != nullptr;
                const bool effect = !packed && c.blend != pack::Blend::Plain && c.blend != pack::Blend::ClearShadow;
                const limbs::File* maps = packed || effect ? limbs::Open(name) : nullptr;
                if (maps != nullptr && !limbs::Fits(*maps, name, packed ? file->Print() : ownPrint())) {
                    maps = nullptr;
                }
                moving.step = maps != nullptr ? maps->Find(pose.last, frame, &moving.reversed) : nullptr;
                const pack::Frame* const last = maps != nullptr && packed ? file->Find(static_cast<size_t>(pose.last)) : nullptr;
                if (last != nullptr) {
                    moving.first = c;
                    moving.first.original.clear();
                    moving.first.frame = *last;
                    moving.first.pixels = pack::Decoded(*file, *last);
                    moving.first.image = file->Id() << 32 | last->offset;
                }
                if (maps != nullptr && effect) {
                    moving.first = c;
                    if (!own(&moving.first, pose.last)) {
                        moving.first = {};
                    }
                }
                if (!moving.Moves()) {
                    g_leaps = true;
                } else {
                    g_cuts = g_cuts || moving.step == nullptr;
                    g_setOff.push_back(pose.since);
                    g_progress = std::min(g_progress, progress);
                    moving.at = progress;
                    smooth_motion::GoesOn(static_cast<double>(pose.since + pose.span));
                }
            }
        }
        g_moving.push_back(std::move(moving));
    }

    // Buffers of the last Capture, for the next.
    std::vector<uint32_t> g_before;
    std::vector<uint32_t> g_after;
    std::vector<uint8_t> g_visible;

    // The frame's palette indices, runs of the transparent index expanded.
    std::vector<uint8_t> Indices(const uint8_t* data, bool compressed, size_t count, uint8_t transparent)
    {
        if (!compressed) {
            return std::vector<uint8_t>(data, data + count);
        }
        std::vector<uint8_t> out(count, transparent);
        for (size_t at = 0; at < count;) {
            const uint8_t index = *data++;
            if (index == transparent) {
                at += static_cast<size_t>(*data++) + 1;
            } else {
                out[at++] = index;
            }
        }
        return out;
    }

    // The cells are also looked at for the light they give (render/lighting.h)
    // and for their shape (render/creature_outline.h).
    bool Noting() { return platform::sprites::Drawing() || render::lighting::Drawing() || render::creature_outline::Wanted(); }

    bool Note(CVidCell& cell, int x, int y, DWORD dwFlags, int nTransVal, const DWORD* rgbPalette)
    {
        // Doubled frames are left to the smoothing.
        if (cell.m_pFrame == NULL || cell.m_bDoubleSize || g_pChitin->cVideo.m_nBpp != 32) {
            return false;
        }
        CResCell* const pRes = cell.pRes;
        const FRAMEENTRY& own = *cell.m_pFrame;
        if (pRes->m_pFrames == NULL) {
            return false;
        }
        if (own.nWidth == 0 || own.nHeight == 0) {
            return true;
        }
        const std::shared_ptr<const pack::File> file = platform::sprites::Drawing() ? pack::Open(std::string(cell.GetResRef().GetResRefStr())) : nullptr;
        const pack::Frame* frame = file == nullptr ? nullptr : file->Find(static_cast<size_t>(cell.m_pFrame - pRes->m_pFrames));
        if (frame != nullptr
            && (frame->width1 != own.nWidth || frame->height1 != own.nHeight || frame->centerX1 != own.nCenterX || frame->centerY1 != own.nCenterY)) {
            frame = nullptr;
        }

        pack::Cell c;
        c.x = x;
        c.y = y;
        if (frame != nullptr) {
            c.frame = *frame;
            c.pixels = pack::Decoded(*file, *frame);
        }
        if (c.pixels != nullptr) {
            c.scale = file->Scale();
            c.mixed = file->Mixed();
            c.packTransparent = file->Transparent();
            c.image = file->Id() << 32 | frame->offset;
        } else {
            c.frame = {};
            c.frame.width1 = own.nWidth;
            c.frame.height1 = own.nHeight;
            c.frame.centerX1 = own.nCenterX;
            c.frame.centerY1 = own.nCenterY;
            g_missing = true;
        }
        const BYTE* const pData = pRes->GetFrameData(cell.m_pFrame, FALSE);
        if (pData == NULL) {
            return false;
        }
        const BAMHEADER* const pHeader = pRes->m_bCacheHeader ? pRes->m_pBamHeaderCopy : pRes->m_pBamHeader;
        const bool compressed = pRes->GetCompressed(cell.m_pFrame, FALSE) != FALSE;
        c.transparent = pHeader->nTransparentColor;
        c.original = Indices(pData, compressed, static_cast<size_t>(own.nWidth) * static_cast<size_t>(own.nHeight), c.transparent);
        c.key = static_cast<uint32_t>(g_pChitin->GetCurrentVideoMode()->field_24);
        // In the order of CVidCell::Render.
        if ((dwFlags & 0x200) != 0 && CVidCell::TRANSLUCENT_BLTS_ON) {
            c.blend = pack::Blend::Glow;
            // CVidCell::sub_7D1190 has a palette of its own.
            DWORD rgbOwn[256];
            cell.m_cPalette.Realize(rgbOwn, 32, dwFlags, &cell.m_paletteAffects, 255);
            if (!cell.m_bShadowOn) {
                rgbOwn[CVidPalette::SHADOW_ENTRY] = g_pChitin->GetCurrentVideoMode()->field_24;
            }
            c.palette.assign(rgbOwn, rgbOwn + 256);
        } else if ((dwFlags & CVIDIMG_TRANSLUCENT) != 0) {
            c.blend = pack::Blend::Translucent;
            c.trans = nTransVal;
        } else if ((dwFlags & CVIDCELL_BRIGHTEST) != 0) {
            c.blend = pack::Blend::Brightest;
            c.skipDark = compressed;
        } else if ((dwFlags & 0x4) != 0 && CVidCell::TRANSLUCENT_SHADOWS_ON && cell.m_bShadowOn) {
            c.blend = pack::Blend::ClearShadow;
        }
        if (c.palette.empty()) {
            c.palette.assign(rgbPalette, rgbPalette + 256);
        }
        NoteMoving(c, std::string(cell.GetResRef().GetResRefStr()), file.get(), static_cast<int>(cell.m_pFrame - pRes->m_pFrames), [&](pack::Cell* to, int which) {
            FRAMEENTRY* const last = pRes->m_pFrames + which;
            const BYTE* const data = last->nWidth != 0 && last->nHeight != 0 ? pRes->GetFrameData(last, FALSE) : NULL;
            if (data == NULL) {
                return false;
            }
            to->frame.width1 = last->nWidth;
            to->frame.height1 = last->nHeight;
            to->frame.centerX1 = last->nCenterX;
            to->frame.centerY1 = last->nCenterY;
            to->original = Indices(data, pRes->GetCompressed(last, FALSE) != FALSE, static_cast<size_t>(last->nWidth) * static_cast<size_t>(last->nHeight), c.transparent);
            return true;
        },
            [&] { return platform::limb_motion::OwnPrint(pRes->m_pFrames, pHeader->nFrames * sizeof(FRAMEENTRY)); });
        g_cells.push_back(std::move(c));
        return true;
    }

}

void StartCreature()
{
    if (!Noting()) {
        return;
    }
    g_cells.clear();
    g_moving.clear();
    g_progress = 1;
    g_leaps = false;
    g_cuts = false;
    g_came = -1;
    g_setOff.clear();
    g_noted = false;
    g_missing = false;
    g_open = true;
    g_tint.reset();
}

Subject::Subject(int id)
{
    if (platform::limb_motion::On()) {
        g_subject = id;
        g_drawn.clear();
    }
}
Subject::~Subject() { g_subject = -1; }

void NoteTint(uint32_t rgb) { g_tint = rgb; }

void NoteCell(CVidCell& cell, int x, int y, DWORD dwFlags, int nTransVal, const DWORD* rgbPalette)
{
    if (!Noting() || !g_open) {
        return;
    }
    if (!platform::sprites::Drawing() && !render::creature_outline::Wanted() && (dwFlags & (0x200 | CVIDCELL_BRIGHTEST)) == 0) {
        // Only what shines is wanted.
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
        platform::limb_motion::BeginFrame();
    }
}

Capture::Capture(IDirectDrawSurface** pSurfaces, SIZE size, int x, int y, int nRefPointX, int nRefPointY, const RECT& clip, DWORD dwFlags)
{
    if (pSurfaces == NULL || pSurfaces[CVIDINF_SURFACE_BACK] == NULL) {
        return;
    }
    if (render::creature_outline::Wanted() && g_open && g_noted && !platform::glow::Needed(g_cells)) {
        m_shape = g_cells;
    }
    const bool drawing = platform::sprites::Drawing();
    if (!drawing) {
        if (render::lighting::Drawing() && g_open && platform::glow::Needed(g_cells)) {
            render::lighting::Effect(g_cells, size, x, y, nRefPointX, nRefPointY, dwFlags);
        }
        g_cells.clear();
        g_open = false;
        if (m_shape.empty()) {
            return;
        }
    }
    IDirectDrawSurface* const pBack = pSurfaces[CVIDINF_SURFACE_BACK];

    m_cells.swap(g_cells);
    m_glow = platform::glow::Needed(m_cells);
    if (m_glow && render::lighting::Drawing()) {
        render::lighting::Effect(m_cells, size, x, y, nRefPointX, nRefPointY, dwFlags);
    }
    // Nothing but dots and polygons.
    m_soft = g_open && !g_noted && !g_tint;
    m_noted = g_noted && (m_glow || !g_missing);
    if (!m_noted) {
        m_cells.clear();
    }
    g_leaps = g_leaps || std::find(g_setOff.begin(), g_setOff.end(), g_came) != g_setOff.end();
    // The cells of an effect are on their way each for itself.
    if (m_noted && (m_glow || !g_leaps) && g_progress < 1 && g_moving.size() == m_cells.size()) {
        m_moving.swap(g_moving);
        m_progress = g_progress;
        if (g_cuts && !m_glow) {
            for (platform::limb_motion::Moving& moving : m_moving) {
                moving.step = nullptr;
            }
        }
    }
    g_cells.clear();
    g_noted = false;
    g_open = false;
    if ((m_glow || m_soft) && platform::sprites::Direct()) {
        // Their finer pixels average to what the engine drew.
        return;
    }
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
        RECT reach = pack::Reach(m_cells);
        for (const platform::limb_motion::Moving& moving : m_moving) {
            if (!moving.Moves()) {
                continue;
            }
            // Between two poses a limb can be outside both; a blade far more.
            const RECT one = pack::Reach({ moving.first });
            const int more = moving.step != nullptr && moving.step->stiff ? 16 : 4;
            reach = { std::min(reach.left, one.left - more), std::min(reach.top, one.top - more), std::max(reach.right, one.right + more), std::max(reach.bottom, one.bottom + more) };
        }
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
    m_before.swap(g_before);
    if (!Read(&m_before)) {
        m_pBack = nullptr;
    }
}

Capture::~Capture()
{
    Finish();
    g_before.swap(m_before);
}

void Capture::Finish()
{
    std::vector<uint32_t>& after32 = g_after;
    if (m_pBack == nullptr || !Read(&after32)) {
        return;
    }
    const std::vector<uint32_t>& before32 = m_before;
    if (!m_shape.empty()) {
        creature_outline::Take(m_shape, Seen(), m_rect, m_width, m_height, before32, after32, [this](int factor) { return Between(factor); });
        if (!platform::sprites::Drawing()) {
            return;
        }
    }
    if (m_glow || m_soft) {
        const times::Scope timed(times::Part::Layer);
        if (!m_glow || !PaintGlow(before32, after32)) {
            platform::sprites::WorldLayer().AddChange(m_width, m_height, m_rect, before32, after32);
        }
        return;
    }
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

// The rectangle in the FX surface, where a mirrored creature is unmirrored.
pack::Place Capture::Seen() const
{
    return { static_cast<int>(m_mirrorX ? m_size.cx - (m_rect.right - m_left) : m_rect.left - m_left), static_cast<int>(m_mirrorY ? m_size.cy - (m_rect.bottom - m_top) : m_rect.top - m_top),
        static_cast<int>(m_rect.right - m_rect.left), static_cast<int>(m_rect.bottom - m_rect.top), m_mirrorX, m_mirrorY };
}

const pack::Paints* Capture::Between(int factor) const
{
    if (m_moving.empty()) {
        return nullptr;
    }
    const times::Scope timed(times::Part::Fine);
    return &platform::limb_motion::Paint(m_cells, m_moving, m_progress, factor, Seen());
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
    // Before KeepPainted, which takes the cells.
    const pack::Paints* const between = Between(platform::sprites::Direct() ? 1 : layer.Factor());
    pack::Painted& painted = pack::KeepPainted(m_cells, Seen());
    const pack::Paints* coarse = nullptr;
    {
        const times::Scope timed(times::Part::Coarse);
        coarse = &painted.CoarseOnes();
    }
    bool shown = false;
    {
        const times::Scope timed(times::Part::Visible);
        if (!pack::Judge(*coarse, before, *after, w, h, &g_visible, &shown)) {
            return false;
        }
    }
    if (!shown) {
        return true;
    }
    const bool direct = platform::sprites::Direct();
    const int factor = direct ? 1 : layer.Factor();
    const pack::Paints* fine = nullptr;
    {
        const times::Scope timed(times::Part::Fine);
        fine = between != nullptr ? between : &painted.FineOnes(factor);
    }
    {
        const times::Scope timed(times::Part::Visible);
        pack::Spread(*coarse, *fine, factor, w, h, &g_visible);
    }
    const times::Scope timed(times::Part::Layer);
    if (direct) {
        platform::sprites::Layer::AveragePainted(w, h, before, after, g_visible, *coarse, *fine);
    } else {
        layer.AddPainted(m_width, m_height, m_rect, before, *after, g_visible, *coarse, *fine);
    }
    return true;
}

// The cells of an effect over what is there; false to smooth what they changed.
bool Capture::PaintGlow(const std::vector<uint32_t>& before, const std::vector<uint32_t>& after)
{
    platform::sprites::Layer& layer = platform::sprites::WorldLayer();
    const int w = m_rect.right - m_rect.left;
    const int h = m_rect.bottom - m_rect.top;
    const platform::glow::View view = { m_mirrorX ? m_size.cx - (m_rect.right - m_left) : m_rect.left - m_left,
        m_mirrorY ? m_size.cy - (m_rect.bottom - m_top) : m_rect.top - m_top, w, h, m_mirrorX, m_mirrorY };
    const std::vector<uint32_t> made = platform::glow::Coarse(m_cells, view, before);
    // What the cells do to each pixel: they put a colour there, or nothing.
    static pack::Paints coarse;
    static std::vector<uint8_t> changed;
    coarse.Reset(w, h);
    changed.resize(made.size());
    for (size_t y = 0; y < static_cast<size_t>(h); y++) {
        const size_t row = y * static_cast<size_t>(w);
        if (platform::pixel_rows::Differ(before.data() + row, made.data() + row, static_cast<size_t>(w), changed.data() + row) == 0) {
            continue;
        }
        int from = 0;
        int to = w;
        while (changed[row + static_cast<size_t>(from)] == 0) {
            from++;
        }
        while (changed[row + static_cast<size_t>(to) - 1] == 0) {
            to--;
        }
        coarse.rows[y] = { from, to };
        for (size_t i = row + static_cast<size_t>(from); i < row + static_cast<size_t>(to); i++) {
            const auto part = [&made, i](int shift) { return static_cast<uint16_t>((made[i] >> shift & 0xFF) << 8); };
            coarse.at[i] = changed[i] != 0 ? pack::Paint { 0, part(16), part(8), part(0) } : pack::Paint {};
        }
    }
    if (!pack::Visible(coarse, before, after, w, h, &g_visible)) {
        return false;
    }
    layer.AddGlow(m_width, m_height, m_rect, before, after, g_visible, platform::glow::Pictures(m_cells, view, layer.Factor(), m_moving));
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

bool Capture::Read(std::vector<uint32_t>* pixels)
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
