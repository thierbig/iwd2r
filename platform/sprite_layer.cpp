#define NOMINMAX
#include "platform/sprite_layer.h"

#include "platform/classic_look.h"
#include "platform/parallel.h"
#include "platform/pixel_rows.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <thread>

namespace platform::sprites {

namespace {

    const uint32_t kRgb = 0x00FFFFFF;
    // Keys: 0 is "not the creature", kColour | rgb its pixels, kShadow the
    // see-through shadow (the ground at half brightness).
    const uint32_t kColour = 0x01000000;
    const uint32_t kShadow = 0x02000000;

    std::atomic<bool> g_enabled { false };
    std::atomic<std::thread::id> g_thread; // the last to call SetEnabled
    std::atomic<int> g_pauses { 0 };
    std::atomic<bool> g_direct { false };

    uint32_t Half(uint32_t rgb) { return (rgb >> 1) & 0x007F7F7F; }

    // Whether after is before at half brightness, give or take rounding.
    bool IsShadow(uint32_t before, uint32_t after)
    {
        const uint32_t half = Half(before);
        for (int shift = 0; shift < 24; shift += 8) {
            const int d = static_cast<int>((half >> shift) & 0xFF) - static_cast<int>((after >> shift) & 0xFF);
            if (d < -1 || d > 1)
                return false;
        }
        return true;
    }

    // What CVidPoly's see-through fill (DrawHLineShaded32) makes of a pixel:
    // the darkest and the brightest are left alone.
    uint32_t Tinted(uint32_t ground, uint32_t colour)
    {
        const auto part = [](uint32_t rgb, int shift) { return rgb >> shift & 0xFF; };
        const uint32_t share = (part(colour, 16) + part(colour, 8) + part(colour, 0)) / 3;
        const uint32_t sum = part(ground, 16) + part(ground, 8) + part(ground, 0);
        if (sum <= 31 || sum >> 3 > share)
            return ground;
        uint32_t out = 0;
        for (int shift = 0; shift < 24; shift += 8)
            out |= (part(colour, shift) * share + part(ground, shift) * (255 - share)) >> 8 << shift;
        return out;
    }

    // colour over ground, share of 255 of it.
    uint32_t Mix(uint32_t ground, uint32_t colour, uint32_t share)
    {
        const uint32_t s = share + (share >> 7);
        const uint32_t rb = ((ground & 0x00FF00FF) * (256 - s) + (colour & 0x00FF00FF) * s) >> 8;
        const uint32_t g = ((ground & 0x0000FF00) * (256 - s) + (colour & 0x0000FF00) * s) >> 8;
        return (rb & 0x00FF00FF) | (g & 0x0000FF00);
    }

    bool Empty(const RECT& r) { return r.right <= r.left || r.bottom <= r.top; }

    // Where each frame pixel of an axis is in the output, from to to - 1, and
    // which of its finer pixels each of those output pixels shows, most a pixel.
    struct Axis {
        std::vector<LONG> from;
        std::vector<LONG> to;
        std::vector<uint8_t> finer;
        size_t most = 0;
    };
    Axis AxisOf(float start, float scale, LONG first, LONG end, int count, LONG low, LONG high, int factor)
    {
        Axis a;
        a.from.resize(static_cast<size_t>(count));
        a.to.resize(static_cast<size_t>(count));
        a.most = static_cast<size_t>(std::ceil(scale)) + 2;
        a.finer.resize(static_cast<size_t>(count) * a.most);
        for (LONG i = std::max<LONG>(first, 0); i < std::min<LONG>(end, count); i++) {
            const size_t at = static_cast<size_t>(i);
            const float origin = start + static_cast<float>(i - first) * scale;
            a.from[at] = std::max(low, static_cast<LONG>(std::lround(origin)));
            a.to[at] = std::min(high, static_cast<LONG>(std::lround(origin + scale)));
            for (LONG o = a.from[at]; o < a.to[at]; o++)
                a.finer[at * a.most + static_cast<size_t>(o - a.from[at])] = static_cast<uint8_t>(std::clamp(static_cast<int>((static_cast<float>(o) + 0.5f - origin) / scale * static_cast<float>(factor)), 0, factor - 1));
        }
        return a;
    }

    // The pixels of row y that a creature changed: those its original frames
    // cover, which show the ground where the finer ones have nothing, and those
    // the finer ones do. Beyond them the pixel is as it was.
    creature_pack::Paints::Span Touched(const creature_pack::Paints& coarse, const creature_pack::Paints& fine, int factor, int y)
    {
        creature_pack::Paints::Span span = coarse.rows[static_cast<size_t>(y)];
        for (int f = 0; f < factor; f++) {
            const creature_pack::Paints::Span& one = fine.rows[static_cast<size_t>(y * factor + f)];
            if (one.from >= one.to)
                continue;
            const creature_pack::Paints::Span pixels { one.from / factor, (one.to + factor - 1) / factor };
            span = span.from >= span.to ? pixels : creature_pack::Paints::Span { std::min(span.from, pixels.from), std::max(span.to, pixels.to) };
        }
        return span;
    }

    // A picture with fewer pixels is made sooner than the other threads begin.
    constexpr int64_t kAlone = 500'000;

    bool Inside(const RECT& r, LONG x, LONG y) { return x >= r.left && x < r.right && y >= r.top && y < r.bottom; }

    void Grow(RECT* r, const RECT& add)
    {
        if (Empty(add))
            return;
        if (Empty(*r)) {
            *r = add;
            return;
        }
        r->left = std::min(r->left, add.left);
        r->top = std::min(r->top, add.top);
        r->right = std::max(r->right, add.right);
        r->bottom = std::max(r->bottom, add.bottom);
    }

}

void Epx(const std::vector<uint32_t>& in, int w, int h, std::vector<uint32_t>* out)
{
    out->assign(static_cast<size_t>(w) * static_cast<size_t>(h) * 4, 0u);
    const auto at = [&](int x, int y) {
        return x < 0 || y < 0 || x >= w || y >= h ? 0u : in[static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x)];
    };
    const size_t row = static_cast<size_t>(w) * 2;
    for (int y = 0; y < h; y++) {
        for (int x = 0; x < w; x++) {
            const uint32_t p = at(x, y);
            const uint32_t a = at(x, y - 1);
            const uint32_t b = at(x + 1, y);
            const uint32_t c = at(x - 1, y);
            const uint32_t d = at(x, y + 1);
            uint32_t* o = out->data() + static_cast<size_t>(y) * 2 * row + static_cast<size_t>(x) * 2;
            o[0] = c == a && c != d && a != b ? a : p;
            o[1] = a == b && a != c && b != d ? b : p;
            o[row] = d == c && d != b && c != a ? c : p;
            o[row + 1] = b == d && b != a && d != c ? d : p;
        }
    }
}

Layer::Layer(int factor)
    : m_factor(factor)
{
}

void Layer::SetFactor(int factor)
{
    m_factor = factor;
    m_w = 0;
    m_h = 0;
    m_touched.clear();
}

void Layer::BeginFrame()
{
    m_touched.clear();
    m_stamp++;
    if (m_stamp == 0) {
        std::fill(m_stamps.begin(), m_stamps.end(), 0u);
        m_stamp = 1;
    }
}

void Layer::Fit(int frameW, int frameH)
{
    if (m_w == frameW && m_h == frameH)
        return;
    m_w = frameW;
    m_h = frameH;
    const size_t n = static_cast<size_t>(frameW) * static_cast<size_t>(frameH);
    m_stamps.assign(n, 0u);
    m_expected.assign(n, 0u);
    m_fine.assign(n * static_cast<size_t>(m_factor) * static_cast<size_t>(m_factor), 0u);
    m_touched.clear();
    m_stamp = 1;
}

bool Layer::Behind(size_t p, uint32_t was)
{
    if (m_stamps[p] == m_stamp && m_expected[p] == was)
        return true;
    if (m_map == nullptr || m_map->Factor() != m_factor)
        return false;
    const size_t cell = static_cast<size_t>(m_factor) * static_cast<size_t>(m_factor);
    return m_map->Under(static_cast<int>(p % static_cast<size_t>(m_w)), static_cast<int>(p / static_cast<size_t>(m_w)), was, m_fine.data() + p * cell);
}

void Layer::Stamp(size_t p, uint32_t colour)
{
    if (m_stamps[p] != m_stamp)
        m_touched.push_back(static_cast<uint32_t>(p));
    m_stamps[p] = m_stamp;
    m_expected[p] = colour;
}

void Layer::AddGlow(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after,
    const std::vector<uint8_t>& visible, const std::vector<glow::Picture>& pictures)
{
    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    if (w <= 0 || h <= 0 || rect.left < 0 || rect.top < 0 || rect.right > frameW || rect.bottom > frameH)
        return;
    const size_t count = static_cast<size_t>(w) * static_cast<size_t>(h);
    if (before.size() < count || after.size() < count || visible.size() < count)
        return;
    Fit(frameW, frameH);
    const int f = m_factor;
    const size_t cell = static_cast<size_t>(f) * static_cast<size_t>(f);
    enum : uint8_t {
        Untouched,
        Flat, // the ground had no finer pixels
        Fine,
        Drawn,
    };
    std::vector<uint8_t>& state = m_state;
    state.assign(count, Untouched);
    const auto at = [&](int x, int y) { return static_cast<size_t>(rect.top + y) * static_cast<size_t>(m_w) + static_cast<size_t>(rect.left + x); };
    // One picture after the other: a wound's drops are dozens of small ones.
    for (const glow::Picture& p : pictures) {
        const int x0 = std::max(p.left, 0);
        const int y0 = std::max(p.top, 0);
        const int x1 = std::min(p.left + p.width, w * f);
        const int y1 = std::min(p.top + p.height, h * f);
        if (x0 >= x1)
            continue;
        const pixel_rows::Rule rule = p.Rule();
        // The rows of the picture in one of the frame, 0 where it has none.
        const int firstX = x0 / f;
        const int endX = (x1 + f - 1) / f;
        const size_t across = static_cast<size_t>(endX - firstX) * static_cast<size_t>(f);
        m_rows.resize(across * static_cast<size_t>(f));
        m_blocks.resize(across * static_cast<size_t>(f));
        m_showing.resize(static_cast<size_t>(endX - firstX));
        for (int y = y0; y < y1;) {
            const int fy = y / f;
            const int endY = std::min((fy + 1) * f, y1);
            std::fill(m_rows.begin(), m_rows.end(), 0u);
            for (; y < endY; y++)
                std::copy_n(p.Row(x0, y, x1 - x0, &m_mirrored), x1 - x0, m_rows.begin() + static_cast<ptrdiff_t>(y - fy * f) * static_cast<ptrdiff_t>(across) + (x0 - firstX * f));
            pixel_rows::Blocks(m_blocks.data(), m_rows.data(), across, f, m_showing.size());
            pixel_rows::Showing(m_blocks.data(), m_showing.size(), cell, rule, m_showing.data());
            for (int fx = firstX; fx < endX; fx++) {
                const uint8_t showing = m_showing[static_cast<size_t>(fx - firstX)];
                // The dark around a glow draws nothing. Only where the pixel has
                // finer ones of this frame does it matter what is behind it.
                if (showing == 0 || (showing == 1 && m_stamps[at(fx, fy)] != m_stamp))
                    continue;
                const size_t i = static_cast<size_t>(fy) * static_cast<size_t>(w) + static_cast<size_t>(fx);
                if (visible[i] != 1 && visible[i] != 3)
                    continue;
                uint32_t* const o = m_fine.data() + at(fx, fy) * cell;
                if (state[i] == Untouched) {
                    const uint32_t was = before[i] & kRgb;
                    state[i] = Behind(at(fx, fy), was) ? Fine : Flat;
                    if (state[i] == Flat)
                        std::fill_n(o, cell, was);
                }
                if (pixel_rows::PutOver(o, m_blocks.data() + static_cast<size_t>(fx - firstX) * cell, cell, rule, visible[i] == 3))
                    state[i] = Drawn;
            }
        }
    }
    m_changed.resize(static_cast<size_t>(w));
    for (int y = 0; y < h; y++) {
        const size_t row = static_cast<size_t>(y) * static_cast<size_t>(w);
        pixel_rows::Differ(before.data() + row, after.data() + row, static_cast<size_t>(w), m_changed.data());
        for (int x = 0; x < w; x++) {
            const size_t i = row + static_cast<size_t>(x);
            const bool changed = m_changed[static_cast<size_t>(x)] != 0 && (visible[i] == 1 || visible[i] == 3);
            if (!changed && state[i] != Drawn)
                continue;
            const uint32_t was = before[i] & kRgb;
            // One that only the game's own frame reaches shows the ground.
            if (state[i] == Untouched && !Behind(at(x, y), was))
                std::fill_n(m_fine.data() + at(x, y) * cell, cell, was);
            Stamp(at(x, y), after[i] & kRgb);
        }
    }
}

void Layer::AddChange(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after)
{
    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    if (w <= 0 || h <= 0 || rect.left < 0 || rect.top < 0 || rect.right > frameW || rect.bottom > frameH)
        return;
    const size_t count = static_cast<size_t>(w) * static_cast<size_t>(h);
    if (before.size() < count || after.size() < count)
        return;
    Fit(frameW, frameH);
    const size_t cell = static_cast<size_t>(m_factor) * static_cast<size_t>(m_factor);
    glow::EnlargeChange(before, after, w, h, m_factor, [&](size_t i, const int16_t* add) {
        const size_t x = i % static_cast<size_t>(w);
        const size_t y = i / static_cast<size_t>(w);
        const uint32_t was = before[i] & kRgb;
        const size_t p = (static_cast<size_t>(rect.top) + y) * static_cast<size_t>(m_w) + static_cast<size_t>(rect.left) + x;
        uint32_t* const o = m_fine.data() + p * cell;
        if (!Behind(p, was))
            std::fill_n(o, cell, was);
        pixel_rows::Add(o, add, cell);
        Stamp(p, after[i] & kRgb);
    });
}

void Layer::AddPainted(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after,
    const std::vector<uint8_t>& visible, const std::vector<creature_pack::Paint>& fine)
{
    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    if (w <= 0 || h <= 0 || rect.left < 0 || rect.top < 0 || rect.right > frameW || rect.bottom > frameH)
        return;
    const size_t count = static_cast<size_t>(w) * static_cast<size_t>(h);
    const size_t f = static_cast<size_t>(m_factor);
    if (before.size() < count || after.size() < count || visible.size() < count || fine.size() < count * f * f)
        return;
    Fit(frameW, frameH);

    for (int y = 0; y < h; y++)
        AddPaintedRow(rect, y, 0, w, before.data(), after.data(), visible.data(), fine.data());
}

void Layer::AddPainted(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after,
    const std::vector<uint8_t>& visible, const creature_pack::Paints& coarse, const creature_pack::Paints& fine)
{
    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    if (w <= 0 || h <= 0 || rect.left < 0 || rect.top < 0 || rect.right > frameW || rect.bottom > frameH)
        return;
    Fit(frameW, frameH);
    for (int y = 0; y < h; y++) {
        const creature_pack::Paints::Span span = Touched(coarse, fine, m_factor, y);
        AddPaintedRow(rect, y, span.from, span.to, before.data(), after.data(), visible.data(), fine.at.data());
    }
}

void Layer::AddPaintedRow(const RECT& rect, int row, int from, int to, const uint32_t* before, const uint32_t* after, const uint8_t* visible, const creature_pack::Paint* fine)
{
    const size_t f = static_cast<size_t>(m_factor);
    const size_t w = static_cast<size_t>(rect.right - rect.left);
    const size_t fineRow = w * f;
    const size_t y = static_cast<size_t>(row);
    for (size_t x = static_cast<size_t>(from); x < static_cast<size_t>(to); x++) {
        const size_t i = y * w + x;
        if (visible[i] != 1 && visible[i] != 3)
            continue;
        const creature_pack::Paint* paint = fine + y * f * fineRow + x * f;
        const uint32_t was = before[i] & kRgb;
        if (was == (after[i] & kRgb) && pixel_rows::AllNothing(paint, fineRow, m_factor))
            continue;
        const size_t p = (static_cast<size_t>(rect.top) + y) * static_cast<size_t>(m_w) + static_cast<size_t>(rect.left) + x;
        uint32_t* const o = m_fine.data() + p * f * f;
        const bool half = visible[i] == 3;
        // Finer pixels already there show behind this one, unless it hides them.
        if ((!half && pixel_rows::AllHide(paint, fineRow, m_factor)) || !Behind(p, was))
            std::fill_n(o, f * f, was);
        pixel_rows::PaintBlock(o, paint, fineRow, m_factor, half);
        Stamp(p, after[i] & kRgb);
    }
}

void Layer::Add(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after)
{
    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    if (w <= 0 || h <= 0 || rect.left < 0 || rect.top < 0 || rect.right > frameW || rect.bottom > frameH)
        return;
    const size_t count = static_cast<size_t>(w) * static_cast<size_t>(h);
    if (before.size() < count || after.size() < count)
        return;
    const size_t f = static_cast<size_t>(m_factor);
    const size_t cell = f * f;
    Fit(frameW, frameH);

    std::vector<uint32_t> keys(count);
    for (size_t i = 0; i < count; i++) {
        const uint32_t was = before[i] & kRgb;
        const uint32_t is = after[i] & kRgb;
        keys[i] = was == is ? 0u : IsShadow(was, is) ? kShadow
                                                     : kColour | is;
    }
    std::vector<uint32_t> fine;
    Epx(keys, w, h, &fine);
    if (m_factor == 4) {
        std::vector<uint32_t> twice;
        Epx(fine, w * 2, h * 2, &twice);
        fine.swap(twice);
    }

    const size_t fineRow = static_cast<size_t>(w) * f;
    for (int y = 0; y < h; y++) {
        for (int x = 0; x < w; x++) {
            const size_t i = static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x);
            const uint32_t* k = fine.data() + static_cast<size_t>(y) * f * fineRow + static_cast<size_t>(x) * f;
            bool uniform = true;
            for (size_t sy = 0; sy < f && uniform; sy++) {
                for (size_t sx = 0; sx < f; sx++)
                    uniform = uniform && k[sy * fineRow + sx] == keys[i];
            }
            // Not touched by this creature: what was there stays.
            if (uniform && keys[i] == 0)
                continue;
            const size_t p = static_cast<size_t>(rect.top + y) * static_cast<size_t>(m_w) + static_cast<size_t>(rect.left + x);
            const uint32_t was = before[i] & kRgb;
            // Finer pixels already there show behind this one.
            const bool behind = Behind(p, was);
            // One flat colour is what the frame already shows.
            if (uniform && (keys[i] != kShadow || !behind)) {
                m_stamps[p] = 0;
                continue;
            }
            uint32_t* o = m_fine.data() + p * cell;
            for (size_t sy = 0; sy < f; sy++) {
                for (size_t sx = 0; sx < f; sx++) {
                    const uint32_t key = k[sy * fineRow + sx];
                    uint32_t& dst = o[sy * f + sx];
                    const uint32_t ground = behind ? dst : was;
                    dst = key == 0 ? ground : key == kShadow ? Half(ground)
                                                             : key & kRgb;
                }
            }
            m_stamps[p] = m_stamp;
            m_expected[p] = after[i] & kRgb;
            m_touched.push_back(static_cast<uint32_t>(p));
        }
    }
}

void Layer::AddTint(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, uint32_t colour)
{
    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    if (w <= 0 || h <= 0 || rect.left < 0 || rect.top < 0 || rect.right > frameW || rect.bottom > frameH)
        return;
    const size_t count = static_cast<size_t>(w) * static_cast<size_t>(h);
    if (before.size() < count || after.size() < count)
        return;
    const size_t cell = static_cast<size_t>(m_factor) * static_cast<size_t>(m_factor);
    Fit(frameW, frameH);
    const auto changed = [&](int x, int y) {
        const size_t i = static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x);
        return ((before[i] ^ after[i]) & kRgb) != 0;
    };
    for (int y = 0; y < h; y++) {
        for (int x = 0; x < w; x++) {
            const size_t i = static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x);
            const uint32_t was = before[i] & kRgb;
            // One that the fill left alone because it is too dark or too bright
            // is inside when one beside it is.
            const bool inside = changed(x, y)
                || (Tinted(was, colour) == was
                    && ((x > 0 && changed(x - 1, y)) || (x + 1 < w && changed(x + 1, y)) || (y > 0 && changed(x, y - 1)) || (y + 1 < h && changed(x, y + 1))));
            const size_t p = static_cast<size_t>(rect.top + y) * static_cast<size_t>(m_w) + static_cast<size_t>(rect.left + x);
            if (!inside || !Behind(p, was))
                continue;
            for (size_t s = 0; s < cell; s++)
                m_fine[p * cell + s] = Tinted(m_fine[p * cell + s] & kRgb, colour);
            Stamp(p, after[i] & kRgb);
        }
    }
}

void Layer::AddLine(int frameW, int frameH, const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after,
    const std::vector<uint8_t>& cover, uint32_t colour)
{
    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    if (w <= 0 || h <= 0 || rect.left < 0 || rect.top < 0 || rect.right > frameW || rect.bottom > frameH)
        return;
    const size_t count = static_cast<size_t>(w) * static_cast<size_t>(h);
    const size_t f = static_cast<size_t>(m_factor);
    if (before.size() < count || after.size() < count || cover.size() < count * f * f)
        return;
    Fit(frameW, frameH);
    const size_t fineRow = static_cast<size_t>(w) * f;
    std::vector<uint8_t> any(fineRow); // of the finer rows of a pixel's
    for (size_t i = 0; i < count; i++) {
        const uint8_t* const share = cover.data() + i / static_cast<size_t>(w) * f * fineRow + i % static_cast<size_t>(w) * f;
        const size_t x = i % static_cast<size_t>(w);
        if (x == 0) {
            std::fill(any.begin(), any.end(), uint8_t { 0 });
            for (size_t s = 0; s < f; s++) {
                for (size_t b = 0; b < fineRow; b++)
                    any[b] |= share[s * fineRow + b];
            }
        }
        const uint32_t was = before[i] & kRgb;
        // A pixel only the engine's line is in shows what is behind it.
        if (was == (after[i] & kRgb) && std::all_of(any.begin() + static_cast<ptrdiff_t>(x * f), any.begin() + static_cast<ptrdiff_t>((x + 1) * f), [](uint8_t a) { return a == 0; }))
            continue;
        const size_t p = (static_cast<size_t>(rect.top) + i / static_cast<size_t>(w)) * static_cast<size_t>(m_w) + static_cast<size_t>(rect.left) + i % static_cast<size_t>(w);
        const bool behind = Behind(p, was);
        uint32_t* const o = m_fine.data() + p * f * f;
        for (size_t s = 0; s < f * f; s++)
            o[s] = Mix(behind ? o[s] : was, colour, share[s / f * fineRow + s % f]);
        Stamp(p, after[i] & kRgb);
    }
}

void Layer::Darken(const RECT& area, const uint8_t* amounts, int pitch)
{
    if (m_touched.empty() || area.left < 0 || area.top < 0 || area.right > m_w || area.bottom > m_h)
        return;
    const size_t cell = static_cast<size_t>(m_factor) * static_cast<size_t>(m_factor);
    for (LONG y = area.top; y < area.bottom; y++) {
        const uint8_t* const from = amounts + static_cast<ptrdiff_t>(y - area.top) * pitch;
        for (LONG x = area.left; x < area.right; x++) {
            const size_t p = static_cast<size_t>(y) * static_cast<size_t>(m_w) + static_cast<size_t>(x);
            const uint32_t amount = from[x - area.left];
            if (m_stamps[p] != m_stamp || amount == 0)
                continue;
            m_expected[p] = map_layer::Darker(m_expected[p], amount);
            for (size_t i = p * cell; i < (p + 1) * cell; i++)
                m_fine[i] = map_layer::Darker(m_fine[i], amount);
        }
    }
}

RECT Layer::Draw(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements, text::Overlay* out) const
{
    const RECT whole = { 0, 0, out->width, out->height };
    RECT drawn = {};
    if (m_map != nullptr)
        drawn = m_map->Draw(frame, frameW, frameH, pitchPixels, placements, out);
    const int f = m_factor;
    if (frame != nullptr && frameW == m_w && frameH == m_h) {
        for (const text::Placement& p : placements) {
            if (p.ui || p.sx <= 1.0f || p.sy <= 1.0f)
                continue;
            const Axis across = AxisOf(p.x, p.sx, p.frame.left, p.frame.right, m_w, std::max(p.clip.left, whole.left), std::min(p.clip.right, whole.right), f);
            const Axis down = AxisOf(p.y, p.sy, p.frame.top, p.frame.bottom, m_h, std::max(p.clip.top, whole.top), std::min(p.clip.bottom, whole.bottom), f);
            uint32_t rowAt = 0; // the last pixel's row, and its first one's index
            LONG fy = 0;
            for (const uint32_t index : m_touched) {
                if (index - rowAt >= static_cast<uint32_t>(m_w)) {
                    fy = static_cast<LONG>(index / static_cast<uint32_t>(m_w));
                    rowAt = static_cast<uint32_t>(fy) * static_cast<uint32_t>(m_w);
                }
                const LONG fx = static_cast<LONG>(index - rowAt);
                if (m_stamps[index] != m_stamp || !Inside(p.frame, fx, fy)
                    || (frame[static_cast<size_t>(fy) * static_cast<size_t>(pitchPixels) + static_cast<size_t>(fx)] & kRgb) != m_expected[index])
                    continue;
                const RECT box = { across.from[static_cast<size_t>(fx)], down.from[static_cast<size_t>(fy)], across.to[static_cast<size_t>(fx)], down.to[static_cast<size_t>(fy)] };
                if (Empty(box))
                    continue;
                bool covered = false;
                for (const text::Placement& q : placements)
                    covered = covered || (q.ui && (Inside(q.frame, fx, fy) || Inside(q.clip, box.left, box.top)));
                if (covered)
                    continue;
                const uint32_t* fine = m_fine.data() + static_cast<size_t>(index) * static_cast<size_t>(f * f);
                for (LONG y = box.top; y < box.bottom; y++) {
                    const int sy = down.finer[static_cast<size_t>(fy) * down.most + static_cast<size_t>(y - box.top)];
                    uint32_t* row = out->pixels.data() + static_cast<size_t>(y) * static_cast<size_t>(out->width);
                    const uint8_t* const sx = across.finer.data() + static_cast<size_t>(fx) * across.most;
                    for (LONG x = box.left; x < box.right; x++)
                        row[x] = 0xFF000000u | fine[sy * f + sx[x - box.left]];
                }
                Grow(&drawn, box);
            }
        }
    }
    return drawn;
}

void Layer::Picture(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const RECT& part, int detail, uint32_t* out, int outPitch) const
{
    static const map_layer::Layer kNone;
    const map_layer::Layer& map = m_map != nullptr ? *m_map : kNone;
    map.PrepareTiles(part, detail);
    // Each band has whole rows of the picture, so nobody writes where another
    // does.
    const LONG rows = part.bottom - part.top;
    const int64_t pixels = static_cast<int64_t>(part.right - part.left) * rows * detail * detail;
    const int bands = pixels < kAlone ? 1 : parallel::Width() * 2;
    parallel::For(bands, [&](int i) {
        const RECT band = { part.left, part.top + static_cast<LONG>(static_cast<int64_t>(rows) * i / bands), part.right, part.top + static_cast<LONG>(static_cast<int64_t>(rows) * (i + 1) / bands) };
        uint32_t* const to = out + static_cast<ptrdiff_t>(band.top - part.top) * detail * outPitch;
        map.Picture(frame, frameW, frameH, pitchPixels, band, detail, to, outPitch);
        if (frameW == m_w && frameH == m_h)
            PictureCreatures(frame, pitchPixels, band, detail, to, outPitch);
    });
}

void Layer::PictureCreatures(const uint32_t* frame, int pitchPixels, const RECT& part, int detail, uint32_t* out, int outPitch) const
{
    const size_t f = static_cast<size_t>(m_factor);
    const size_t d = static_cast<size_t>(detail);
    const size_t n = f / d;
    const uint32_t count = static_cast<uint32_t>(n * n);
    const size_t outRow = static_cast<size_t>(outPitch);
    const uint32_t first = static_cast<uint32_t>(std::max<LONG>(part.top, 0)) * static_cast<uint32_t>(m_w);
    const uint32_t end = static_cast<uint32_t>(std::max<LONG>(part.bottom, 0)) * static_cast<uint32_t>(m_w);
    for (const uint32_t index : m_touched) {
        if (index < first || index >= end)
            continue;
        const LONG x = static_cast<LONG>(index % static_cast<uint32_t>(m_w));
        const LONG y = static_cast<LONG>(index / static_cast<uint32_t>(m_w));
        if (m_stamps[index] != m_stamp || !Inside(part, x, y) || (frame[static_cast<ptrdiff_t>(y) * pitchPixels + x] & kRgb) != m_expected[index])
            continue;
        const uint32_t* const fine = m_fine.data() + static_cast<size_t>(index) * f * f;
        uint32_t* const to = out + static_cast<size_t>(y - part.top) * d * outRow + static_cast<size_t>(x - part.left) * d;
        for (size_t oy = 0; oy < d; oy++) {
            for (size_t ox = 0; ox < d; ox++) {
                uint32_t rb = 0;
                uint32_t g = 0;
                for (size_t i = 0; i < n * n; i++) {
                    const uint32_t colour = fine[(oy * n + i / n) * f + ox * n + i % n];
                    rb += colour & 0x00FF00FF;
                    g += colour >> 8 & 0xFF;
                }
                to[oy * outRow + ox] = 0xFF000000u | ((rb >> 16) + count / 2) / count << 16 | (g + count / 2) / count << 8 | ((rb & 0xFFFF) + count / 2) / count;
            }
        }
    }
}

void Layer::Average(int factor, int w, int h, const std::vector<uint32_t>& before, std::vector<uint32_t>* after)
{
    static Layer one;
    if (one.m_factor != factor)
        one.SetFactor(factor);
    one.BeginFrame();
    one.Add(w, h, { 0, 0, w, h }, before, *after);
    std::vector<uint32_t> out(after->size());
    one.Picture(after->data(), w, h, w, { 0, 0, w, h }, 1, out.data(), w);
    after->swap(out);
}

void Layer::AveragePainted(int w, int h, const std::vector<uint32_t>& before, std::vector<uint32_t>* after,
    const std::vector<uint8_t>& visible, const std::vector<creature_pack::Paint>& fine)
{
    const size_t count = static_cast<size_t>(w) * static_cast<size_t>(h);
    if (before.size() < count || after->size() < count || visible.size() < count || fine.size() < count)
        return;
    pixel_rows::PaintOver(fine.data(), before.data(), visible.data(), count, after->data());
}

void Layer::AveragePainted(int w, int h, const std::vector<uint32_t>& before, std::vector<uint32_t>* after,
    const std::vector<uint8_t>& visible, const creature_pack::Paints& coarse, const creature_pack::Paints& fine)
{
    for (int y = 0; y < h; y++) {
        const creature_pack::Paints::Span span = Touched(coarse, fine, 1, y);
        const size_t at = static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(span.from);
        pixel_rows::PaintOver(fine.at.data() + at, before.data() + at, visible.data() + at, static_cast<size_t>(span.to - span.from), after->data() + at);
    }
}

void Layer::AverageLine(int factor, const std::vector<uint32_t>& before, std::vector<uint32_t>* after,
    const std::vector<uint8_t>& cover, uint32_t colour, int w)
{
    const size_t f = static_cast<size_t>(factor);
    const size_t across = static_cast<size_t>(w);
    const size_t count = before.size();
    if (f == 0 || across == 0 || after->size() < count || cover.size() < count * f * f)
        return;
    std::vector<uint32_t> sums(across);
    for (size_t row = 0; row * across < count; row++) {
        std::fill(sums.begin(), sums.end(), 0u);
        for (size_t s = 0; s < f; s++) {
            const uint8_t* const share = cover.data() + (row * f + s) * across * f;
            for (size_t x = 0; x < across * f; x++)
                sums[x / f] += share[x];
        }
        const size_t at = row * across;
        for (size_t x = 0; x < std::min(across, count - at); x++) {
            const uint32_t ground = before[at + x] & kRgb;
            // Most of the rectangle is beside the line.
            (*after)[at + x] = sums[x] == 0 ? ground : Mix(ground, colour, static_cast<uint32_t>((sums[x] + f * f / 2) / (f * f)));
        }
    }
}

bool Layer::Compose(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements,
    int outW, int outH, const text::Overlay* text, const RECT& textDrawn)
{
    text::Overlay& o = m_overlay;
    const RECT out = { 0, 0, std::max(outW, 0), std::max(outH, 0) };
    const bool resized = o.width != out.right || o.height != out.bottom;
    if (resized) {
        o.width = out.right;
        o.height = out.bottom;
        o.pixels.assign(static_cast<size_t>(o.width) * static_cast<size_t>(o.height), 0u);
        // Far from the text overlay's own versions: a backend that switches
        // between the two never takes one for the other.
        if (o.version == 0)
            o.version = 1ull << 40;
    } else {
        for (LONG y = m_drawn.top; y < m_drawn.bottom; y++)
            std::fill_n(o.pixels.begin() + static_cast<ptrdiff_t>(y) * o.width + m_drawn.left, m_drawn.right - m_drawn.left, 0u);
    }

    RECT drawn = Draw(frame, frameW, frameH, pitchPixels, placements, &o);
    const bool any = !Empty(drawn);

    if (text != nullptr && !text->empty && text->width == o.width && text->height == o.height) {
        for (LONG y = textDrawn.top; y < textDrawn.bottom; y++) {
            const size_t row = static_cast<size_t>(y) * static_cast<size_t>(o.width);
            const size_t at = row + static_cast<size_t>(textDrawn.left);
            if (textDrawn.left < textDrawn.right)
                pixel_rows::LayOver(o.pixels.data() + at, text->pixels.data() + at, static_cast<size_t>(textDrawn.right - textDrawn.left));
        }
        Grow(&drawn, textDrawn);
    }

    if (resized) {
        o.dirty = out;
    } else {
        o.dirty = drawn;
        Grow(&o.dirty, m_drawn);
    }
    m_drawn = drawn;
    o.empty = Empty(drawn);
    o.version++;
    return any;
}

Layer& WorldLayer()
{
    static Layer layer;
    return layer;
}

void SetEnabled(bool enabled)
{
    WorldLayer().BeginFrame();
    g_thread = std::this_thread::get_id();
    g_enabled = enabled;
}

bool Enabled() { return g_enabled; }

bool Drawing() { return g_enabled && !classic_look::Drawn() && g_thread.load() == std::this_thread::get_id() && !Paused(); }

bool Paused() { return g_pauses != 0; }

void SetDirect(bool direct) { g_direct = direct; }
bool Direct() { return g_direct; }

Pause::Pause() { g_pauses++; }
Pause::~Pause() { g_pauses--; }

bool Toggle()
{
    SetEnabled(!g_enabled && WorldLayer().Factor() != 0);
    return g_enabled;
}

int FactorFor(int worldScale)
{
    return worldScale <= 1 ? 0 : worldScale == 2 ? 2
                                                 : 4;
}

}
