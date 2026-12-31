#define NOMINMAX
#include "platform/ui_layer.h"
#include "platform/parallel.h"
#include "platform/pixel_rows.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <utility>

namespace platform::ui_layer {

namespace {

    const uint32_t kRgb = 0xFFFFFFu;
    // Changed frame pixels that are not worth waking the other threads for.
    constexpr LONG kAlone = 20000;

    bool Empty(const RECT& r) { return r.left >= r.right || r.top >= r.bottom; }

    RECT Meet(const RECT& a, const RECT& b)
    {
        return { std::max(a.left, b.left), std::max(a.top, b.top), std::min(a.right, b.right), std::min(a.bottom, b.bottom) };
    }

    RECT Join(const RECT& a, const RECT& b)
    {
        if (Empty(a))
            return b;
        if (Empty(b))
            return a;
        return { std::min(a.left, b.left), std::min(a.top, b.top), std::max(a.right, b.right), std::max(a.bottom, b.bottom) };
    }

    uint32_t On(const Light& light, uint32_t c)
    {
        uint32_t r = c >> 16 & 0xFF;
        uint32_t g = c >> 8 & 0xFF;
        uint32_t b = c & 0xFF;
        if (light.grey)
            r = g = b = (r + g + b) >> 2;
        return (c & 0xFF000000u) | static_cast<uint32_t>(light.r[r]) << 16 | static_cast<uint32_t>(light.g[g]) << 8 | light.b[b];
    }

    // from over to, a of 255.
    uint32_t Mix(uint32_t from, uint32_t to, uint32_t a)
    {
        const uint32_t rb = (from & 0xFF00FF) * a + (to & 0xFF00FF) * (255 - a) + 0x800080;
        const uint32_t g = (from >> 8 & 0xFF) * a + (to >> 8 & 0xFF) * (255 - a) + 0x80;
        return ((rb + (rb >> 8 & 0xFF00FF)) >> 8 & 0xFF00FF) | ((g + (g >> 8)) >> 8 & 0xFF) << 8;
    }

    // The bits first to last - 1 of a row.
    uint32_t Bits(int first, int last)
    {
        const uint32_t upTo = last >= 32 ? 0xFFFFFFFFu : (1u << last) - 1;
        return upTo & ~((1u << first) - 1);
    }

    bool SamePlacements(const std::vector<text::Placement>& a, const std::vector<text::Placement>& b)
    {
        return std::equal(a.begin(), a.end(), b.begin(), b.end(), [](const text::Placement& p, const text::Placement& q) {
            return EqualRect(&p.frame, &q.frame) && EqualRect(&p.clip, &q.clip)
                && std::memcmp(&p.x, &q.x, sizeof(float)) == 0 && std::memcmp(&p.y, &q.y, sizeof(float)) == 0
                && std::memcmp(&p.sx, &q.sx, sizeof(float)) == 0 && std::memcmp(&p.sy, &q.sy, sizeof(float)) == 0;
        });
    }

    // For one output pixel of an axis: the frame pixel its centre is on and the
    // finer pixels it covers, with their shares of 256.
    struct Cover {
        int owner = 0;
        int first = 0;
        int count = 0;
        std::array<uint32_t, 6> share {};
    };

    // The output pixels from to end - 1 along an axis: frame pixel 0 is at
    // origin and takes scale of them. first is where the finer pixels start, in
    // frame pixels, and count how many there are.
    std::vector<Cover> Covers(LONG from, LONG end, double origin, double scale, int first, int count)
    {
        std::vector<Cover> all;
        all.reserve(static_cast<size_t>(std::max<LONG>(end - from, 0)));
        for (LONG at = from; at < end; at++) {
            Cover c;
            c.owner = static_cast<int>(std::floor((at + 0.5 - origin) / scale));
            const double a = std::clamp(((at - origin) / scale - first) * kFine, 0.0, count - 0.01);
            const double b = std::clamp(((at + 1 - origin) / scale - first) * kFine, a + 0.01, static_cast<double>(count));
            c.first = static_cast<int>(a);
            const int last = std::min({ static_cast<int>(std::ceil(b - 1e-4)), count, c.first + static_cast<int>(c.share.size()) });
            c.count = std::max(last - c.first, 1);
            uint32_t given = 0;
            int largest = 0;
            for (int i = 0; i < c.count; i++) {
                const double part = std::min<double>(b, c.first + i + 1) - std::max<double>(a, c.first + i);
                const uint32_t share = static_cast<uint32_t>(std::lround(std::max(part, 0.0) / (b - a) * 256));
                c.share[static_cast<size_t>(i)] = share;
                given += share;
                if (share > c.share[static_cast<size_t>(largest)])
                    largest = i;
            }
            c.share[static_cast<size_t>(largest)] += 256 - given;
            all.push_back(c);
        }
        return all;
    }

}

std::vector<uint32_t> WithShadow(const uint32_t* pixels, int w, int h, const std::vector<uint8_t>& at, uint32_t shadow, int share)
{
    const int across = w * kFine;
    std::vector<uint32_t> out(pixels, pixels + static_cast<size_t>(across) * static_cast<size_t>(h) * kFine);
    const auto isShadow = [&](int x, int y) {
        return x >= 0 && y >= 0 && x < w && y < h && at[static_cast<size_t>(y * w + x)] == 1;
    };
    const auto off = [&](uint32_t c, int shift) { return std::abs(static_cast<int>(c >> shift & 0xFF) - static_cast<int>(shadow >> shift & 0xFF)); };
    for (int y = 0; y < h; y++) {
        for (int x = 0; x < w; x++) {
            bool beside = isShadow(x, y);
            if (!beside && at[static_cast<size_t>(y * w + x)] == 0) {
                for (int i = 0; i < 9 && !beside; i++)
                    beside = isShadow(x + i % 3 - 1, y + i / 3 - 1);
            }
            if (!beside)
                continue;
            for (int f = 0; f < kFine * kFine; f++) {
                uint32_t& c = out[static_cast<size_t>((y * kFine + f / kFine) * across + x * kFine + f % kFine)];
                // Between the shadow's colour and the thing's it is part of both.
                const int thing = std::clamp(std::max({ off(c, 16), off(c, 8), off(c, 0) }) - 16, 0, 48);
                const int kept = share + (255 - share) * thing / 48;
                c = (c & kRgb) | (c >> 24) * static_cast<uint32_t>(kept) / 255 << 24;
            }
        }
    }
    return out;
}

void Layer::Fit(int frameW, int frameH)
{
    if (m_w == frameW && m_h == frameH)
        return;
    m_w = frameW;
    m_h = frameH;
    m_across = (frameW + kBlock - 1) / kBlock;
    m_down = (frameH + kBlock - 1) / kBlock;
    const size_t blocks = static_cast<size_t>(m_across) * static_cast<size_t>(m_down);
    m_panels.clear();
    m_panels.resize(blocks);
    m_pointer.clear();
    m_pointer.resize(blocks);
    m_seen.assign(blocks, Seen {});
    m_placements.clear(); // the overlay is made again
}

void Layer::ClearPlane(Plane& plane)
{
    for (size_t i = 0; i < plane.size(); i++) {
        if (plane[i]) {
            plane[i] = nullptr;
            m_seen[i].touched.fill(0xFFFFFFFFu);
        }
    }
}

void Layer::Clear()
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    ClearPlane(m_panels);
    ClearPlane(m_pointer);
}

void Layer::ClearPointer()
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    ClearPlane(m_pointer);
}

void Layer::Forget(const RECT& rect)
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    const RECT r = Meet(rect, { 0, 0, m_w, m_h });
    if (Empty(r))
        return;
    for (int by = r.top / kBlock; by <= (r.bottom - 1) / kBlock; by++) {
        for (int bx = r.left / kBlock; bx <= (r.right - 1) / kBlock; bx++) {
            const size_t at = static_cast<size_t>(by * m_across + bx);
            if (!m_panels[at])
                continue;
            const RECT in = Meet(r, { bx * kBlock, by * kBlock, (bx + 1) * kBlock, (by + 1) * kBlock });
            if (in.right - in.left == kBlock && in.bottom - in.top == kBlock) {
                m_panels[at] = nullptr;
                m_seen[at].touched.fill(0xFFFFFFFFu);
                continue;
            }
            for (LONG y = in.top; y < in.bottom; y++) {
                const auto row = m_panels[at]->left.begin() + (y - by * kBlock) * kBlock - bx * kBlock;
                std::fill(row + in.left, row + in.right, kNone);
            }
        }
    }
}

void Layer::ForgetBlack(const RECT& rect)
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    const RECT r = Meet(rect, { 0, 0, m_w, m_h });
    if (Empty(r))
        return;
    for (int by = r.top / kBlock; by <= (r.bottom - 1) / kBlock; by++) {
        for (int bx = r.left / kBlock; bx <= (r.right - 1) / kBlock; bx++) {
            const auto& block = m_panels[static_cast<size_t>(by * m_across + bx)];
            if (!block)
                continue;
            const RECT in = Meet(r, { bx * kBlock, by * kBlock, (bx + 1) * kBlock, (by + 1) * kBlock });
            for (LONG y = in.top; y < in.bottom; y++) {
                const auto row = block->left.begin() + (y - by * kBlock) * kBlock - bx * kBlock;
                std::replace(row + in.left, row + in.right, 0u, kNone);
            }
        }
    }
}

void Layer::Shade(const RECT& rect, const uint32_t* frame, int pitch)
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    const RECT r = Meet(rect, { 0, 0, m_w, m_h });
    const size_t line = static_cast<size_t>(kBlock) * kFine;
    for (LONG y = r.top; y < r.bottom; y++) {
        const int row = y % kBlock;
        for (LONG x = r.left; x < r.right; x++) {
            const size_t at = static_cast<size_t>(y / kBlock * m_across + x / kBlock);
            if (!m_panels[at])
                continue;
            const int column = x % kBlock;
            uint32_t& left = m_panels[at]->left[static_cast<size_t>(row * kBlock + column)];
            const uint32_t now = frame[static_cast<ptrdiff_t>(y) * pitch + x] & kRgb;
            if (left != now) {
                left = kNone;
                continue;
            }
            left = Half(now);
            uint32_t* const fine = m_panels[at]->fine.data() + (static_cast<size_t>(row) * line + static_cast<size_t>(column)) * kFine;
            for (size_t f = 0; f < kFine; f++)
                std::transform(fine + f * line, fine + f * line + kFine, fine + f * line, Half);
            Touch(at, row, 1u << column);
        }
    }
}

void Layer::CopyPixel(const Plane& from, size_t fromBlock, size_t fromPixel, Plane& to, LONG x, LONG y)
{
    const size_t at = static_cast<size_t>(y / kBlock * m_across + x / kBlock);
    if (!to[at])
        to[at] = std::make_unique<Block>();
    const int row = y % kBlock;
    const int column = x % kBlock;
    const size_t pixel = static_cast<size_t>(row * kBlock + column);
    to[at]->left[pixel] = from[fromBlock]->left[fromPixel];
    if (to[at]->sheer)
        to[at]->sheer->under[pixel] = kNone;
    const size_t line = static_cast<size_t>(kBlock) * kFine;
    const size_t source = (fromPixel / kBlock * line + fromPixel % kBlock) * kFine;
    const size_t corner = (static_cast<size_t>(row) * line + static_cast<size_t>(column)) * kFine;
    for (size_t f = 0; f < kFine; f++)
        std::copy_n(from[fromBlock]->fine.begin() + static_cast<ptrdiff_t>(source + f * line), kFine, to[at]->fine.begin() + static_cast<ptrdiff_t>(corner + f * line));
    Touch(at, row, 1u << column);
}

void Layer::Copy(Layer& from, const RECT& src, POINT to, int w, int h)
{
    const std::scoped_lock lock(m_mutex, from.m_mutex);
    Fit(w, h);
    const RECT r = Meet(Meet(src, { 0, 0, from.m_w, from.m_h }), { src.left - to.x, src.top - to.y, src.left - to.x + w, src.top - to.y + h });
    for (LONG y = r.top; y < r.bottom; y++) {
        for (LONG x = r.left; x < r.right; x++) {
            const size_t block = static_cast<size_t>(y / kBlock * from.m_across + x / kBlock);
            const size_t pixel = static_cast<size_t>(y % kBlock * kBlock + x % kBlock);
            if (from.m_panels[block] && from.m_panels[block]->left[pixel] != kNone)
                CopyPixel(from.m_panels, block, pixel, m_panels, x - src.left + to.x, y - src.top + to.y);
        }
    }
}

void Layer::Take(Layer& from, const uint32_t* fromPixels, int fromPitch, uint32_t key, const RECT& src, POINT to, bool pointer)
{
    const std::scoped_lock lock(m_mutex, from.m_mutex);
    const RECT r = Meet(src, { src.left - to.x, src.top - to.y, src.left - to.x + m_w, src.top - to.y + m_h });
    Plane& plane = pointer ? m_pointer : m_panels;
    for (LONG y = r.top; y < r.bottom; y++) {
        const LONG ty = y - src.top + to.y;
        for (LONG x = r.left; x < r.right; x++) {
            const uint32_t colour = fromPixels[static_cast<ptrdiff_t>(y) * fromPitch + x] & kRgb;
            if (colour == (key & kRgb))
                continue;
            const LONG tx = x - src.left + to.x;
            if (x < from.m_w && y < from.m_h) {
                const size_t block = static_cast<size_t>(y / kBlock * from.m_across + x / kBlock);
                const size_t pixel = static_cast<size_t>(y % kBlock * kBlock + x % kBlock);
                if (from.m_panels[block] && from.m_panels[block]->left[pixel] == colour) {
                    CopyPixel(from.m_panels, block, pixel, plane, tx, ty);
                    continue;
                }
            }
            const size_t at = static_cast<size_t>(ty / kBlock * m_across + tx / kBlock);
            if (plane[at])
                plane[at]->left[static_cast<size_t>(ty % kBlock * kBlock + tx % kBlock)] = kNone;
        }
    }
}

void Layer::Before(const RECT& rect, const uint32_t* frame, int frameW, int frameH, int pitch)
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    m_beforeRect = Meet(rect, { 0, 0, frameW, frameH });
    m_before.clear();
    if (Empty(m_beforeRect))
        return;
    for (LONG y = m_beforeRect.top; y < m_beforeRect.bottom; y++) {
        const uint32_t* const row = frame + static_cast<ptrdiff_t>(y) * pitch;
        m_before.insert(m_before.end(), row + m_beforeRect.left, row + m_beforeRect.right);
    }
}

void Layer::PutOpaque(Plane& plane, const Draw& draw, const RECT& part, const uint32_t* frame, int pitch)
{
    const size_t each = static_cast<size_t>(draw.width) * kFine;
    std::array<uint32_t, static_cast<size_t>(kBlock) * kFine> lit;
    const bool plain = draw.light == nullptr || draw.light->plain;
    for (LONG y = part.top; y < part.bottom; y++) {
        const int by = y / kBlock;
        const int row = y % kBlock;
        for (LONG x = part.left; x < part.right;) {
            const int bx = x / kBlock;
            const int column = x % kBlock;
            const int count = static_cast<int>(std::min<LONG>(part.right - x, kBlock - column));
            const size_t at = static_cast<size_t>(by * m_across + bx);
            if (!plane[at])
                plane[at] = std::make_unique<Block>();
            Block& block = *plane[at];
            const uint32_t* const now = frame + static_cast<ptrdiff_t>(y) * pitch + x;
            uint32_t* const left = block.left.data() + row * kBlock + column;
            for (int i = 0; i < count; i++)
                left[i] = now[i] & kRgb;
            if (block.sheer)
                std::fill_n(block.sheer->under.data() + row * kBlock + column, count, kNone);
            for (int f = 0; f < kFine; f++) {
                const uint32_t* from = draw.pixels + static_cast<size_t>((y - draw.y) * kFine + f) * each + (x - draw.x) * kFine;
                uint32_t* const to = block.fine.data() + (row * kFine + f) * kBlock * kFine + column * kFine;
                const size_t pixels = static_cast<size_t>(count) * kFine;
                if (!plain) {
                    for (size_t i = 0; i < pixels; i++)
                        lit[i] = On(*draw.light, from[i]);
                    from = lit.data();
                }
                if (std::memcmp(to, from, pixels * 4) != 0) {
                    std::memcpy(to, from, pixels * 4);
                    Touch(at, row, Bits(column, column + count));
                }
            }
            x += count;
        }
    }
}

void Layer::PutOver(Plane& plane, const Draw& draw, const RECT& part, const uint32_t* frame, int pitch)
{
    const RECT known = Meet(part, m_beforeRect);
    const bool have = EqualRect(&known, &part) && !m_before.empty();
    const ptrdiff_t beforeRow = m_beforeRect.right - m_beforeRect.left;
    const size_t each = static_cast<size_t>(draw.width) * kFine;
    const bool plain = draw.light == nullptr || draw.light->plain;
    for (LONG y = part.top; y < part.bottom; y++) {
        for (LONG x = part.left; x < part.right; x++) {
            const uint32_t* const from = draw.pixels + static_cast<size_t>((y - draw.y) * kFine) * each + (x - draw.x) * kFine;
            uint32_t any = 0;
            for (size_t f = 0; f < kFine; f++) {
                for (size_t i = 0; i < kFine; i++)
                    any |= from[f * each + i];
            }
            const uint32_t now = frame[static_cast<ptrdiff_t>(y) * pitch + x] & kRgb;
            const uint32_t was = have ? m_before[static_cast<size_t>((y - m_beforeRect.top) * beforeRow + x - m_beforeRect.left)] & kRgb : now;
            if (any >> 24 == 0 && now == was)
                continue;

            const size_t at = static_cast<size_t>(y / kBlock * m_across + x / kBlock);
            const int row = y % kBlock;
            const int column = x % kBlock;
            const size_t pixel = static_cast<size_t>(row * kBlock + column);
            const size_t corner = static_cast<size_t>(row * kFine * kBlock * kFine + column * kFine);
            if (!plane[at])
                plane[at] = std::make_unique<Block>();
            Block& block = *plane[at];
            // What is behind it: finer pixels that still showed, or the frame's.
            const uint32_t* behind = nullptr;
            const bool again = block.left[pixel] == was;
            if (again)
                behind = block.fine.data() + corner;
            else if (&plane != &m_panels && m_panels[at] && m_panels[at]->left[pixel] == was)
                behind = m_panels[at]->fine.data() + corner;
            std::array<uint32_t, static_cast<size_t>(kFine) * kFine> made;
            // The pointer lies on the world: there its edges are kept as they are.
            const bool more = again && block.sheer && block.sheer->under[pixel] != kNone;
            const bool sheer = &plane == &m_pointer && (behind == nullptr || more);
            std::array<uint32_t, static_cast<size_t>(kFine) * kFine> alone {};
            for (size_t f = 0; f < kFine; f++) {
                for (size_t i = 0; i < kFine; i++) {
                    const uint32_t c = plain ? from[f * each + i] : On(*draw.light, from[f * each + i]);
                    const uint32_t under = behind != nullptr ? behind[f * kBlock * kFine + i] : was;
                    const uint32_t a = (c >> 24) * static_cast<uint32_t>(draw.alpha) / 255;
                    made[f * kFine + i] = 0xFF000000u | Mix(c, under, a);
                    if (sheer)
                        alone[f * kFine + i] = text::Over(a << 24 | Mix(c, 0, a), more ? block.sheer->fine[corner + f * kBlock * kFine + i] : 0);
                }
            }
            block.left[pixel] = now;
            if (sheer) {
                if (!block.sheer)
                    block.sheer = std::make_unique<Sheer>();
                if (!more)
                    block.sheer->under[pixel] = was;
                for (size_t f = 0; f < kFine; f++)
                    std::copy_n(alone.begin() + static_cast<ptrdiff_t>(f * kFine), kFine, block.sheer->fine.begin() + static_cast<ptrdiff_t>(corner + f * kBlock * kFine));
            } else if (block.sheer) {
                block.sheer->under[pixel] = kNone;
            }
            for (size_t f = 0; f < kFine; f++)
                std::copy_n(made.begin() + static_cast<ptrdiff_t>(f * kFine), kFine, block.fine.begin() + static_cast<ptrdiff_t>(corner + f * kBlock * kFine));
            Touch(at, row, 1u << column);
        }
    }
}

void Layer::Put(const Draw& draw, const uint32_t* frame, int frameW, int frameH, int pitch)
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    const RECT part = Meet(Meet({ draw.x, draw.y, draw.x + draw.width, draw.y + draw.height }, draw.clip), { 0, 0, frameW, frameH });
    if (Empty(part) || draw.pixels == nullptr)
        return;
    Fit(frameW, frameH);
    Plane& plane = draw.pointer ? m_pointer : m_panels;
    if (draw.opaque && draw.alpha >= 255)
        PutOpaque(plane, draw, part, frame, pitch);
    else
        PutOver(plane, draw, part, frame, pitch);
}

RECT Layer::Render(const RECT& part, size_t placement, const uint32_t* frame, int pitch, LONG top, LONG bottom)
{
    const text::Placement& at = m_placements[placement];
    const RECT view = Meet(at.frame, { 0, 0, m_w, m_h });
    // An output pixel at the edge of a changed one reaches into its neighbour.
    const RECT r = Meet({ part.left - 1, part.top - 1, part.right + 1, part.bottom + 1 }, view);
    if (Empty(r))
        return {};
    const double sx = at.sx;
    const double sy = at.sy;
    const double originX = at.x - at.frame.left * sx;
    const double originY = at.y - at.frame.top * sy;
    const RECT out = Meet(Meet({ static_cast<LONG>(std::ceil(originX + r.left * sx - 0.5)), static_cast<LONG>(std::ceil(originY + r.top * sy - 0.5)),
                                   static_cast<LONG>(std::ceil(originX + r.right * sx - 0.5)), static_cast<LONG>(std::ceil(originY + r.bottom * sy - 0.5)) },
                              at.clip),
        { 0, top, m_overlay.width, bottom });
    if (Empty(out))
        return {};

    // The finer pixels of r and one frame pixel round it, as far as these
    // lines need them.
    const RECT l = Meet({ r.left - 1, std::max(r.top - 1, static_cast<LONG>(std::floor((out.top - originY) / sy)) - 1), r.right + 1,
                            std::min(r.bottom + 1, static_cast<LONG>(std::ceil((out.bottom - originY) / sy)) + 1) },
        view);
    if (Empty(l))
        return {};
    const int w = (l.right - l.left) * kFine;
    const int h = (l.bottom - l.top) * kFine;
    thread_local std::vector<uint32_t> local;
    thread_local std::vector<uint32_t> across4;
    local.resize(static_cast<size_t>(w) * static_cast<size_t>(h));
    for (LONG y = l.top; y < l.bottom; y++) {
        uint32_t* const rows = local.data() + static_cast<size_t>((y - l.top) * kFine) * static_cast<size_t>(w);
        const uint32_t* const now = frame + static_cast<ptrdiff_t>(y) * pitch;
        const int row = y % kBlock;
        for (LONG x = l.left; x < l.right;) {
            const int column = x % kBlock;
            const int count = static_cast<int>(std::min<LONG>(l.right - x, kBlock - column));
            const size_t b = static_cast<size_t>(y / kBlock * m_across + x / kBlock);
            uint32_t* const to = rows + (x - l.left) * kFine;
            const Block* const panel = m_panels[b].get();
            const Block* const pointer = m_pointer[b].get();
            if (panel != nullptr) {
                for (int f = 0; f < kFine; f++)
                    std::memcpy(to + f * w, panel->fine.data() + (row * kFine + f) * kBlock * kFine + column * kFine, static_cast<size_t>(count) * kFine * 4);
            }
            for (int i = 0; i < count; i++) {
                const size_t pixel = static_cast<size_t>(row * kBlock + column + i);
                const uint32_t colour = now[x + i] & kRgb;
                const bool over = pointer != nullptr && pointer->left[pixel] == colour;
                if (!over && panel != nullptr && panel->left[pixel] != kNone)
                    continue;
                for (int f = 0; f < kFine; f++) {
                    if (over)
                        std::copy_n(pointer->fine.data() + (row * kFine + f) * kBlock * kFine + (column + i) * kFine, kFine, to + f * w + i * kFine);
                    else
                        std::fill_n(to + f * w + i * kFine, kFine, colour);
                }
            }
            x += count;
        }
    }

    const std::vector<Cover> columns = Covers(out.left, out.right, originX, sx, l.left, w);
    const std::vector<Cover> lines = Covers(out.top, out.bottom, originY, sy, l.top, h);
    const size_t ow = columns.size();
    const int firstLine = lines.front().first;
    const int lastLine = lines.back().first + lines.back().count;
    across4.resize(static_cast<size_t>(lastLine - firstLine) * ow);
    for (int y = firstLine; y < lastLine; y++) {
        const uint32_t* const from = local.data() + static_cast<size_t>(y) * static_cast<size_t>(w);
        uint32_t* const to = across4.data() + static_cast<size_t>(y - firstLine) * ow;
        for (size_t x = 0; x < ow; x++) {
            const Cover& c = columns[x];
            uint32_t rb = 0x800080;
            uint32_t g = 0x80;
            for (int i = 0; i < c.count; i++) {
                const uint32_t p = from[c.first + i];
                rb += (p & 0xFF00FF) * c.share[static_cast<size_t>(i)];
                g += (p >> 8 & 0xFF) * c.share[static_cast<size_t>(i)];
            }
            to[x] = (rb >> 8 & 0xFF00FF) | (g & 0xFF00);
        }
    }

    std::vector<std::pair<LONG, LONG>> above;
    std::vector<uint32_t> line(ow);
    std::vector<uint32_t> rb(ow);
    std::vector<uint32_t> g(ow);
    for (LONG y = out.top; y < out.bottom; y++) {
        const Cover& c = lines[static_cast<size_t>(y - out.top)];
        std::fill(rb.begin(), rb.end(), 0x800080u);
        std::fill(g.begin(), g.end(), 0x80u);
        for (int i = 0; i < c.count; i++) {
            const uint32_t* const from = across4.data() + static_cast<size_t>(c.first + i - firstLine) * ow;
            const uint32_t share = c.share[static_cast<size_t>(i)];
            for (size_t x = 0; x < ow; x++) {
                rb[x] += (from[x] & 0xFF00FF) * share;
                g[x] += (from[x] >> 8 & 0xFF) * share;
            }
        }
        for (size_t x = 0; x < ow; x++)
            line[x] = 0xFF000000u | (rb[x] >> 8 & 0xFF00FF) | (g[x] & 0xFF00);
        uint32_t* const to = m_overlay.pixels.data() + static_cast<size_t>(y) * static_cast<size_t>(m_overlay.width) + out.left;
        // What a later region lies over is that one's: the world goes on under
        // panels that are shown larger than it.
        above.clear();
        for (size_t i = placement + 1; i < m_placements.size(); i++) {
            const RECT& clip = m_placements[i].clip;
            if (y >= clip.top && y < clip.bottom)
                above.push_back({ clip.left - out.left, clip.right - out.left });
        }
        for (size_t x = 0; x < ow; x++) {
            if (std::any_of(above.begin(), above.end(), [x](const std::pair<LONG, LONG>& span) { return static_cast<LONG>(x) >= span.first && static_cast<LONG>(x) < span.second; }))
                continue;
            const int fx = columns[x].owner;
            const bool shown = fx >= 0 && fx < m_w && c.owner >= 0 && c.owner < m_h
                && (m_seen[static_cast<size_t>(c.owner / kBlock * m_across + fx / kBlock)].shown[static_cast<size_t>(c.owner % kBlock)] >> (fx % kBlock) & 1) != 0;
            to[x] = shown ? line[x] : 0u;
        }
    }
    return out;
}

const text::Overlay* Layer::Compose(const uint32_t* frame, int frameW, int frameH, int pitch, const std::vector<text::Placement>& placements, int outW, int outH)
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    if (frame == nullptr || outW <= 0 || outH <= 0 || m_w != frameW || m_h != frameH || m_panels.empty())
        return nullptr;

    m_changed = {};
    if (m_overlay.width != outW || m_overlay.height != outH || !SamePlacements(placements, m_placements)) {
        m_placements = placements;
        m_overlay.width = outW;
        m_overlay.height = outH;
        m_overlay.pixels.assign(static_cast<size_t>(outW) * static_cast<size_t>(outH), 0u);
        m_changed = { 0, 0, outW, outH };
        for (Seen& s : m_seen) {
            s.shown.fill(0);
            s.touched.fill(0xFFFFFFFFu);
        }
    }

    // Which pixels show, and the parts of the frame where that or the finer
    // pixels changed.
    std::vector<RECT> parts;
    bool any = false;
    for (int by = 0; by < m_down; by++) {
        for (int bx = 0; bx < m_across; bx++) {
            const size_t at = static_cast<size_t>(by * m_across + bx);
            Seen& seen = m_seen[at];
            const Block* const panel = m_panels[at].get();
            const Block* const pointer = m_pointer[at].get();
            RECT part = {};
            const int width = std::min(kBlock, m_w - bx * kBlock);
            const int height = std::min(kBlock, m_h - by * kBlock);
            for (int y = 0; y < height; y++) {
                const uint32_t* const now = frame + static_cast<ptrdiff_t>(by * kBlock + y) * pitch + bx * kBlock;
                uint32_t shown = 0;
                for (const Block* const block : { panel, pointer }) {
                    if (block == nullptr)
                        continue;
                    shown |= pixel_rows::Alike(now, block->left.data() + y * kBlock, static_cast<size_t>(width));
                }
                uint32_t& was = seen.shown[static_cast<size_t>(y)];
                uint32_t& touched = seen.touched[static_cast<size_t>(y)];
                const uint32_t changed = (shown ^ was) | (shown & touched);
                was = shown;
                touched = 0;
                any = any || shown != 0;
                if (changed == 0)
                    continue;
                int first = 0;
                while ((changed >> first & 1) == 0)
                    first++;
                int last = kBlock;
                while ((changed >> (last - 1) & 1) == 0)
                    last--;
                part = Join(part, { bx * kBlock + first, by * kBlock + y, bx * kBlock + last, by * kBlock + y + 1 });
            }
            if (Empty(part))
                continue;
            RECT* const before = parts.empty() ? nullptr : &parts.back();
            if (before != nullptr && before->right == part.left && before->top / kBlock == by)
                *before = Join(*before, part);
            else
                parts.push_back(part);
        }
    }
    // Each of the bands has whole lines of the output, so nobody writes where
    // another does.
    LONG area = 0;
    for (const RECT& part : parts)
        area += (part.right - part.left) * (part.bottom - part.top);
    const int bands = area < kAlone ? 1 : parallel::Width() * 2;
    std::vector<RECT> changed(static_cast<size_t>(bands));
    parallel::For(bands, [&](int band) {
        const LONG top = static_cast<LONG>(static_cast<int64_t>(outH) * band / bands);
        const LONG bottom = static_cast<LONG>(static_cast<int64_t>(outH) * (band + 1) / bands);
        for (const RECT& part : parts) {
            for (size_t i = 0; i < m_placements.size(); i++) {
                // At one output pixel a frame pixel there is nothing finer to show.
                if (m_placements[i].sx > 1.001f && m_placements[i].sy > 1.001f)
                    changed[static_cast<size_t>(band)] = Join(changed[static_cast<size_t>(band)], Render(part, i, frame, pitch, top, bottom));
            }
        }
    });
    for (const RECT& r : changed)
        m_changed = Join(m_changed, r);

    if (!Empty(m_changed)) {
        m_overlay.dirty = m_changed;
        m_overlay.version = m_overlay.version == 0 ? 1ull << 45 : m_overlay.version + 1;
    }
    m_overlay.empty = !any;
    return any || !Empty(m_changed) ? &m_overlay : nullptr;
}

void Layer::DrawOver(const uint32_t* frame, int frameW, int frameH, int pitch, const std::vector<uint32_t>& copy, const RECT& view, const RECT& part,
    const text::Placement& at, const std::vector<RECT>& hidden, text::Overlay& over, RECT* drawn) const
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    const RECT all = Meet(part, { 0, 0, m_w, m_h });
    // At one output pixel a frame pixel there is nothing finer to show.
    if (m_w != frameW || m_h != frameH || Empty(all) || at.sx <= 1.001f || at.sy <= 1.001f)
        return;
    const double originX = at.x - at.frame.left * static_cast<double>(at.sx);
    const double originY = at.y - at.frame.top * static_cast<double>(at.sy);
    const LONG side = view.right - view.left;
    const auto copied = [&](LONG x, LONG y) { return copy[static_cast<size_t>((y - view.top) * side + x - view.left)]; };
    // What of a frame pixel's colour lies over the world: nothing where it is
    // the copy, a shade where that is half as bright.
    const auto lying = [](uint32_t colour, uint32_t was) { return colour == was ? 0u : colour == (was >> 1 & 0x7F7F7F) ? 0x80000000u
                                                                                                                       : 0xFF000000u | colour; };
    // The output pixels whose centre is on r.
    const auto shown = [&](const RECT& r) {
        const auto first = [](double origin, LONG pixel, float scale) { return static_cast<LONG>(std::ceil(origin + pixel * static_cast<double>(scale) - 0.5)); };
        const RECT box { first(originX, r.left, at.sx), first(originY, r.top, at.sy), first(originX, r.right, at.sx), first(originY, r.bottom, at.sy) };
        return Meet(Meet(box, at.clip), { 0, 0, over.width, over.height });
    };
    std::vector<uint32_t> local;
    for (int by = all.top / kBlock; by <= (all.bottom - 1) / kBlock; by++) {
        for (int bx = all.left / kBlock; bx <= (all.right - 1) / kBlock; bx++) {
            const size_t b = static_cast<size_t>(by * m_across + bx);
            if (!m_pointer[b] && !m_panels[b])
                continue;
            // Null for a pixel whose colour is not the layer's any more. What
            // a panel left is the world again where that has its colour.
            const auto shows = [&](LONG x, LONG y) -> const Block* {
                const size_t block = static_cast<size_t>(y / kBlock * m_across + x / kBlock);
                const size_t pixel = static_cast<size_t>(y % kBlock * kBlock + x % kBlock);
                const uint32_t now = frame[static_cast<ptrdiff_t>(y) * pitch + x] & kRgb;
                if (m_pointer[block] && m_pointer[block]->left[pixel] == now)
                    return m_pointer[block].get();
                return m_panels[block] && m_panels[block]->left[pixel] == now && now != copied(x, y) ? m_panels[block].get() : nullptr;
            };
            const RECT in = Meet(all, { bx * kBlock, by * kBlock, (bx + 1) * kBlock, (by + 1) * kBlock });
            const RECT square = shown(in);
            if (std::any_of(hidden.begin(), hidden.end(), [&](const RECT& r) { return square.left >= r.left && square.right <= r.right && square.top >= r.top && square.bottom <= r.bottom; }))
                continue; // the interface's own panels
            RECT found = {};
            for (LONG y = in.top; y < in.bottom; y++) {
                for (LONG x = in.left; x < in.right; x++) {
                    if (shows(x, y) != nullptr)
                        found = Join(found, { x, y, x + 1, y + 1 });
                }
            }
            if (Empty(found))
                continue;

            // The finer pixels of found and one frame pixel round it.
            const RECT l = Meet({ found.left - 1, found.top - 1, found.right + 1, found.bottom + 1 }, all);
            const int w = (l.right - l.left) * kFine;
            const int h = (l.bottom - l.top) * kFine;
            local.resize(static_cast<size_t>(w) * static_cast<size_t>(h));
            for (LONG y = l.top; y < l.bottom; y++) {
                for (LONG x = l.left; x < l.right; x++) {
                    const Block* const block = shows(x, y);
                    const size_t pixel = static_cast<size_t>(y % kBlock * kBlock + x % kBlock);
                    const size_t corner = static_cast<size_t>((y % kBlock * kFine * kBlock + x % kBlock) * kFine);
                    const uint32_t under = block != nullptr && block->sheer ? block->sheer->under[pixel] : kNone;
                    const uint32_t behind = under != kNone ? lying(under, copied(x, y)) : 0u;
                    const uint32_t flat = block == nullptr ? lying(frame[static_cast<ptrdiff_t>(y) * pitch + x] & kRgb, copied(x, y)) : 0u;
                    for (int f = 0; f < kFine * kFine; f++) {
                        const size_t from = corner + static_cast<size_t>(f / kFine * kBlock * kFine + f % kFine);
                        uint32_t c = flat;
                        if (under != kNone)
                            c = text::Over(block->sheer->fine[from], behind);
                        else if (block != nullptr)
                            c = 0xFF000000u | block->fine[from];
                        local[static_cast<size_t>(((y - l.top) * kFine + f / kFine) * w + (x - l.left) * kFine + f % kFine)] = c;
                    }
                }
            }

            const RECT out = shown(found);
            if (Empty(out))
                continue;
            const std::vector<Cover> columns = Covers(out.left, out.right, originX, at.sx, l.left, w);
            const std::vector<Cover> lines = Covers(out.top, out.bottom, originY, at.sy, l.top, h);
            for (LONG y = out.top; y < out.bottom; y++) {
                const Cover& line = lines[static_cast<size_t>(y - out.top)];
                for (LONG x = out.left; x < out.right; x++) {
                    const Cover& column = columns[static_cast<size_t>(x - out.left)];
                    if (column.owner < all.left || column.owner >= all.right || line.owner < all.top || line.owner >= all.bottom || shows(column.owner, line.owner) == nullptr
                        || std::any_of(hidden.begin(), hidden.end(), [&](const RECT& r) { return x >= r.left && x < r.right && y >= r.top && y < r.bottom; }))
                        continue;
                    std::array<uint32_t, 4> sum = { 0x8000, 0x8000, 0x8000, 0x8000 };
                    for (int i = 0; i < line.count; i++) {
                        const uint32_t* const from = local.data() + static_cast<size_t>(line.first + i) * static_cast<size_t>(w) + column.first;
                        for (int k = 0; k < column.count; k++) {
                            const uint32_t share = line.share[static_cast<size_t>(i)] * column.share[static_cast<size_t>(k)];
                            for (size_t c = 0; c < 4; c++)
                                sum[c] += (from[k] >> (8 * c) & 0xFF) * share;
                        }
                    }
                    over.pixels[static_cast<size_t>(y) * static_cast<size_t>(over.width) + static_cast<size_t>(x)] = sum[0] >> 16 | (sum[1] >> 16) << 8 | (sum[2] >> 16) << 16 | (sum[3] >> 16) << 24;
                }
            }
            *drawn = Join(*drawn, out);
        }
    }
}

size_t Layer::HeldBytes() const
{
    const std::lock_guard<std::mutex> lock(m_mutex);
    size_t blocks = 0;
    for (const Plane* const plane : { &m_panels, &m_pointer })
        blocks += static_cast<size_t>(std::count_if(plane->begin(), plane->end(), [](const std::unique_ptr<Block>& b) { return b != nullptr; }));
    return blocks * sizeof(Block) + m_overlay.pixels.size() * 4;
}

Layer& Frame()
{
    static Layer layer;
    return layer;
}

Layer& Fx()
{
    static Layer layer;
    return layer;
}

}
