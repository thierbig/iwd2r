#define NOMINMAX
#include "platform/map_layer.h"

#include "platform/classic_look.h"
#include "platform/pixel_rows.h"
#include "platform/sprite_layer.h"

#include <algorithm>
#include <atomic>
#include <cmath>
#include <iterator>
#include <thread>
#include <utility>

namespace platform::map_layer {

namespace {

    const uint32_t kRgb = 0x00FFFFFF;

    std::atomic<bool> g_enabled { false };
    std::atomic<std::thread::id> g_thread; // the last to call SetEnabled

    bool IsEmpty(const RECT& r) { return r.right <= r.left || r.bottom <= r.top; }

    RECT Cut(const RECT& a, const RECT& b)
    {
        return { std::max(a.left, b.left), std::max(a.top, b.top), std::min(a.right, b.right), std::min(a.bottom, b.bottom) };
    }

    // The parts of the rectangles that hole does not cover.
    std::vector<RECT> Without(const std::vector<RECT>& rects, const RECT& hole)
    {
        std::vector<RECT> out;
        for (const RECT& r : rects) {
            const RECT h = Cut(r, hole);
            if (IsEmpty(h)) {
                out.push_back(r);
                continue;
            }
            for (const RECT& part : { RECT { r.left, r.top, r.right, h.top }, RECT { r.left, h.bottom, r.right, r.bottom },
                     RECT { r.left, h.top, h.left, h.bottom }, RECT { h.right, h.top, r.right, h.bottom } }) {
                if (!IsEmpty(part))
                    out.push_back(part);
            }
        }
        return out;
    }

    bool Inside(const RECT& r, LONG x, LONG y) { return x >= r.left && x < r.right && y >= r.top && y < r.bottom; }

    // Where one frame pixel's edges fall in the output, for a run of them.
    std::vector<LONG> Edges(float start, float step, int first, int count, LONG low, LONG high)
    {
        std::vector<LONG> edges(static_cast<size_t>(count) + 1);
        for (int i = 0; i <= count; i++)
            edges[static_cast<size_t>(i)] = std::clamp(static_cast<LONG>(std::lround(start + static_cast<float>(first + i) * step)), low, high);
        return edges;
    }

    // The bits from first up to, not including, end; at least one.
    uint64_t Span(int first, int end) { return ~uint64_t { 0 } >> (64 - (end - first)) << first; }

    // Whether have (XRGB8888, X ignored) holds the colours of want.
    bool Same(const uint32_t* have, const uint32_t* want, size_t count)
    {
        uint32_t other = 0;
        for (size_t i = 0; i < count; i++)
            other |= (have[i] & kRgb) ^ want[i];
        return other == 0;
    }

    // By both amounts of a pixel's shade.
    uint32_t Shaded(uint32_t rgb, uint32_t shade) { return Darker(Blacker(rgb, shade & 0xFF), shade >> 8); }

    // Shaded for count pixels of from.
    void ShadeRow(const uint32_t* from, const uint32_t* shades, size_t count, uint32_t* to)
    {
        uint32_t early = 0;
        for (size_t i = 0; i < count; i++)
            early |= shades[i] & 0xFF;
        if (early == 0) { // nearly always
            for (size_t i = 0; i < count; i++)
                to[i] = Darker(from[i], shades[i] >> 8);
            return;
        }
        for (size_t i = 0; i < count; i++)
            to[i] = Shaded(from[i], shades[i]);
    }

    // FogSquare's.
    std::unordered_map<uint64_t, std::vector<uint8_t>> g_fogSquares;

    double Smooth(double low, double high, double at)
    {
        const double t = std::clamp((at - low) / (high - low), 0.0, 1.0);
        return t * t * (3 - 2 * t);
    }

    // Averages side x side blocks of n x n pixels of from.
    void Average(const std::vector<uint32_t>& from, int side, int n, std::vector<uint32_t>* out)
    {
        const size_t s = static_cast<size_t>(side);
        const size_t step = static_cast<size_t>(n);
        const uint32_t count = static_cast<uint32_t>(n * n);
        out->resize(s * s);
        for (size_t y = 0; y < s; y++) {
            for (size_t x = 0; x < s; x++) {
                uint32_t rb = 0;
                uint32_t g = 0;
                for (size_t sy = 0; sy < step; sy++) {
                    const uint32_t* const p = from.data() + (y * step + sy) * s * step + x * step;
                    for (size_t sx = 0; sx < step; sx++) {
                        rb += p[sx] & 0x00FF00FF;
                        g += p[sx] >> 8 & 0xFF;
                    }
                }
                const uint32_t r = ((rb >> 16) + count / 2) / count;
                const uint32_t b = ((rb & 0xFFFF) + count / 2) / count;
                (*out)[y * s + x] = r << 16 | (g + count / 2) / count << 8 | b;
            }
        }
    }

    // Each of count pixels detail times as wide.
    void Widen(const uint32_t* from, size_t count, size_t detail, uint32_t* to)
    {
        if (detail == 1) {
            std::copy_n(from, count, to);
        } else if (detail == 2) {
            for (size_t i = 0; i < count; i++) {
                to[2 * i] = from[i];
                to[2 * i + 1] = from[i];
            }
        } else {
            for (size_t i = 0; i < count; i++)
                std::fill_n(to + i * detail, detail, from[i]);
        }
    }

}

const std::vector<uint8_t>& FogSquare(int factor, uint16_t unexplored, uint16_t unseen)
{
    std::vector<uint8_t>& square = g_fogSquares[static_cast<uint64_t>(factor) << 32 | static_cast<uint32_t>(unexplored) << 16 | unseen];
    if (!square.empty())
        return square;
    const size_t side = static_cast<size_t>(kFogSquare * factor);
    square.resize(side * side);
    // The corners' weights along one axis: a cubic B-spline, which has no
    // crease where two squares meet and draws a row of steps as a line.
    std::vector<std::array<double, 4>> weights(side);
    for (size_t i = 0; i < side; i++) {
        const double t = (static_cast<double>(i) + 0.5) / static_cast<double>(side);
        const double u = 1 - t;
        weights[i] = { u * u * u / 6, (4 - 6 * t * t + 3 * t * t * t) / 6, (4 - 6 * u * u + 3 * u * u * u) / 6, t * t * t / 6 };
    }
    const auto columns = [](uint16_t corners, const std::array<double, 4>& down) {
        std::array<double, 4> sums {};
        for (size_t i = 0; i < 16; i++)
            sums[i % 4] += (corners >> i & 1) != 0 ? down[i / 4] : 0;
        return sums;
    };
    const auto along = [](const std::array<double, 4>& sums, const std::array<double, 4>& across) {
        return sums[0] * across[0] + sums[1] * across[1] + sums[2] * across[2] + sums[3] * across[3];
    };
    for (size_t y = 0; y < side; y++) {
        const std::array<double, 4> never = columns(unexplored, weights[y]);
        const std::array<double, 4> now = columns(unseen, weights[y]);
        for (size_t x = 0; x < side; x++) {
            // Whole at the least a corner can have that ends a square of dark
            // ones, as the engine draws no ground in those; about as deep into
            // the light as the dots of FOGOWAR.BAM.
            const double black = Smooth(0.48, 0.69, along(never, weights[x]));
            const double grey = Smooth(0.41, 0.8, along(now, weights[x])) / 2;
            square[y * side + x] = static_cast<uint8_t>(std::lround((1 - (1 - black) * (1 - grey)) * 255));
        }
    }
    return square;
}

void Layer::SetFactor(int factor)
{
    m_factor = factor;
    m_w = 0;
    m_h = 0;
    Clear();
    m_lit.clear();
}

void Layer::BeginFrame(int frameW, int frameH, const Light& light)
{
    Clear();
    m_frame++;
    m_helds = 0;
    if (g_fogSquares.size() > 2048)
        g_fogSquares.clear();
    if (!(m_light == light)) {
        for (auto& [tile, lit] : m_lit) {
            lit.drawn.clear();
            lit.pixels.clear();
            lit.averagedLit.clear();
        }
        m_light = light;
    }
    // Tiles the view left some frames ago.
    for (auto it = m_lit.begin(); it != m_lit.end();)
        it = m_frame - it->second.frame > 30 ? m_lit.erase(it) : std::next(it);
    m_w = std::max(frameW, 0);
    m_h = std::max(frameH, 0);
    m_across = (m_w + area_pack::kTile - 1) / area_pack::kTile;
    m_squares.resize(static_cast<size_t>(m_across) * static_cast<size_t>((m_h + area_pack::kTile - 1) / area_pack::kTile));
    for (std::vector<uint16_t>& square : m_squares)
        square.clear();
}

const std::vector<uint32_t>& Layer::LitPixels(Lit& lit) const
{
    if (lit.pixels.empty()) {
        lit.pixels.resize(lit.tile->pixels.size());
        for (size_t i = 0; i < lit.pixels.size(); i++)
            lit.pixels[i] = 0xFF000000u | m_light.On(lit.tile->pixels[i]);
    }
    return lit.pixels;
}

// The light falls on the averages: it is nearly linear, so that is what the
// average of the lit pixels is, and a change of the light costs less.
const std::vector<uint32_t>& Layer::Averaged(Lit& lit, int detail) const
{
    if (detail == m_factor)
        return LitPixels(lit);
    if (lit.detail != detail) {
        Average(lit.tile->pixels, area_pack::kTile * detail, m_factor / detail, &lit.averaged);
        lit.averagedLit.clear();
        lit.detail = detail;
    }
    if (lit.averagedLit.empty()) {
        lit.averagedLit.resize(lit.averaged.size());
        for (size_t i = 0; i < lit.averaged.size(); i++)
            lit.averagedLit[i] = 0xFF000000u | m_light.On(lit.averaged[i]);
    }
    return lit.averagedLit;
}

bool Layer::Knows(const area_pack::Tile& tile) const
{
    const auto known = m_lit.find(&tile);
    return known != m_lit.end() && !known->second.drawn.empty();
}

Layer::Lit* Layer::Entry(const uint32_t* drawn, std::shared_ptr<const area_pack::Tile> tile)
{
    if (drawn == nullptr && !Knows(*tile))
        return nullptr;
    Lit& lit = m_lit[tile.get()];
    if (lit.drawn.empty()) {
        lit.drawn.assign(drawn, drawn + static_cast<size_t>(area_pack::kTile) * static_cast<size_t>(area_pack::kTile));
        for (uint32_t& colour : lit.drawn)
            colour &= kRgb;
    }
    if (lit.tile == nullptr)
        lit.tile = std::move(tile);
    lit.frame = m_frame;
    return &lit;
}

void Layer::Lay(int x, int y, const RECT& clip, const uint32_t* drawn, std::shared_ptr<const area_pack::Tile> tile, uint32_t* frame, int pitchPixels, const Fog* fog)
{
    const int side = area_pack::kTile;
    const RECT rect = Cut({ x, y, x + side, y + side }, clip);
    if (IsEmpty(rect) || m_factor == 0 || tile == nullptr || tile->factor != m_factor)
        return;
    Lit* const lit = Entry(drawn, std::move(tile));
    if (lit == nullptr)
        return;
    const std::vector<uint32_t>& averaged = Averaged(*lit, 1);
    std::array<const uint8_t*, 4> shades {};
    for (size_t q = 0; fog != nullptr && q < shades.size(); q++) {
        if (fog->dots[q])
            shades[q] = FogSquare(1, fog->unexplored[q], fog->unseen[q]).data();
    }
    const LONG end = rect.right - x;
    for (LONG fy = rect.top; fy < rect.bottom; fy++) {
        const LONG row = fy - y;
        const uint32_t* const want = lit->drawn.data() + row * side;
        const uint32_t* const from = averaged.data() + row * side;
        uint32_t* const have = frame + static_cast<ptrdiff_t>(fy) * pitchPixels + x;
        // By the squares of the fog, or all of it at once.
        for (LONG column = rect.left - x; column < end;) {
            const size_t q = static_cast<size_t>(row / kFogSquare * 2 + column / kFogSquare);
            const LONG next = fog == nullptr ? end : std::min<LONG>((column / kFogSquare + 1) * kFogSquare, end);
            const size_t count = static_cast<size_t>(next - column);
            if (shades[q] != nullptr)
                pixel_rows::Darken(have + column, from + column, shades[q] + row % kFogSquare * kFogSquare + column % kFogSquare, count);
            else if (fog == nullptr || !fog->black[q])
                pixel_rows::Take(have + column, want + column, from + column, count);
            column = next;
        }
    }
}

void Layer::Add(int x, int y, const RECT& clip, const uint32_t* drawn, std::shared_ptr<const area_pack::Tile> tile, uint32_t* frame, int pitchPixels, const Fog* fog)
{
    const int side = area_pack::kTile;
    const RECT whole = { 0, 0, m_w, m_h };
    const RECT rect = Cut(Cut({ x, y, x + side, y + side }, clip), whole);
    if (IsEmpty(rect) || m_factor == 0 || tile == nullptr || tile->factor != m_factor || m_cells.size() >= 0xFFFF)
        return;
    Lit* const lit = Entry(drawn, std::move(tile));
    if (lit == nullptr)
        return;
    Cell cell;
    cell.x = x;
    cell.y = y;
    cell.rect = rect;
    cell.lit = lit;
    if (fog != nullptr) {
        cell.held = static_cast<int>(m_helds++);
        if (m_held.size() < m_helds)
            m_held.emplace_back(static_cast<size_t>(side) * static_cast<size_t>(side));
        for (size_t q = 0; q < cell.fog.size(); q++) {
            if (fog->dots[q])
                cell.fog[q] = FogSquare(m_factor, fog->unexplored[q], fog->unseen[q]).data();
        }
    }
    const size_t count = static_cast<size_t>(rect.right - rect.left);
    const int first = static_cast<int>(rect.left) - x;
    const uint64_t all = Span(first, static_cast<int>(rect.right) - x);
    for (LONG fy = rect.top; fy < rect.bottom; fy++) {
        uint32_t* const have = frame + static_cast<ptrdiff_t>(fy) * pitchPixels + rect.left;
        const uint32_t* const want = lit->drawn.data() + static_cast<size_t>(fy - y) * static_cast<size_t>(side) + static_cast<size_t>(first);
        uint64_t left = all;
        if (fog != nullptr) {
            uint32_t* const held = m_held[static_cast<size_t>(cell.held)].data() + static_cast<size_t>(fy - y) * static_cast<size_t>(side) + static_cast<size_t>(first);
            for (size_t i = 0; i < count; i++) {
                if ((have[i] & kRgb) == 0 && cell.fog[static_cast<size_t>((fy - y) / kFogSquare * 2) + (static_cast<size_t>(first) + i) / static_cast<size_t>(kFogSquare)] != nullptr)
                    have[i] |= kDot;
                held[i] = have[i] & kRgb;
            }
            for (int column = 0; column < 2; column++) {
                if (fog->black[static_cast<size_t>((fy - y) / kFogSquare * 2 + column)])
                    left &= ~Span(column * kFogSquare, (column + 1) * kFogSquare);
            }
            for (size_t i = 0; i < count; i++) {
                if (held[i] != want[i] && cell.fog[static_cast<size_t>((fy - y) / kFogSquare * 2) + (static_cast<size_t>(first) + i) / static_cast<size_t>(kFogSquare)] == nullptr)
                    left &= ~(uint64_t { 1 } << (static_cast<size_t>(first) + i));
            }
        } else if (!Same(have, want, count)) {
            for (size_t i = 0; i < count; i++) {
                if ((have[i] & kRgb) != want[i])
                    left &= ~(uint64_t { 1 } << (static_cast<size_t>(first) + i));
            }
        }
        cell.left[static_cast<size_t>(fy - y)] = left;
    }
    const uint16_t id = static_cast<uint16_t>(m_cells.size());
    for (LONG row = rect.top / side; row <= (rect.bottom - 1) / side; row++) {
        for (LONG column = rect.left / side; column <= (rect.right - 1) / side; column++) {
            std::vector<uint16_t>& square = m_squares[static_cast<size_t>(row) * static_cast<size_t>(m_across) + static_cast<size_t>(column)];
            // A tile put over another one takes its place.
            for (const uint16_t before : square) {
                Cell& under = m_cells[before];
                const RECT both = Cut(under.rect, rect);
                for (LONG fy = both.top; fy < both.bottom && both.left < both.right; fy++)
                    under.left[static_cast<size_t>(fy - under.y)] &= ~Span(static_cast<int>(both.left) - under.x, static_cast<int>(both.right) - under.x);
            }
            square.push_back(id);
        }
    }
    m_cells.push_back(cell);
}

void Layer::Darken(const RECT& area, const uint8_t* amounts, int pitch, bool late)
{
    if (m_cells.empty() || area.left < 0 || area.top < 0 || area.right > m_w || area.bottom > m_h)
        return;
    if (m_shade.empty())
        m_shade.assign(static_cast<size_t>(m_w) * static_cast<size_t>(m_h), uint16_t { 0 });
    const int shift = late ? 8 : 0;
    for (LONG y = area.top; y < area.bottom; y++) {
        uint16_t* const to = m_shade.data() + static_cast<size_t>(y) * static_cast<size_t>(m_w);
        const uint8_t* const from = amounts + static_cast<ptrdiff_t>(y - area.top) * pitch;
        for (LONG x = area.left; x < area.right; x++)
            to[x] = static_cast<uint16_t>(to[x] | from[x - area.left] << shift);
    }
}

const uint16_t* Layer::Shade(LONG fx, LONG fy, size_t count) const
{
    if (m_shade.empty())
        return nullptr;
    const uint16_t* const at = m_shade.data() + static_cast<size_t>(fy) * static_cast<size_t>(m_w) + static_cast<size_t>(fx);
    uint16_t any = 0;
    for (size_t i = 0; i < count; i++)
        any |= at[i];
    return any != 0 ? at : nullptr;
}

bool Layer::Shows(const Cell& cell, LONG fx, LONG fy, uint32_t colour) const
{
    const size_t row = static_cast<size_t>(fy - cell.y);
    const size_t column = static_cast<size_t>(fx - cell.x);
    if ((cell.left[row] >> column & 1) == 0)
        return false;
    const uint32_t want = Held(cell)[row * static_cast<size_t>(area_pack::kTile) + column];
    const uint16_t* const shade = Shade(fx, fy, 1);
    return (shade != nullptr ? Shaded(want, *shade) : want) == colour;
}

void Layer::FogRow(const Cell& cell, size_t row, uint8_t* to) const
{
    const size_t square = static_cast<size_t>(kFogSquare) * static_cast<size_t>(m_factor);
    for (size_t column = 0; column < 2; column++) {
        const uint8_t* const from = cell.fog[row / square * 2 + column];
        if (from != nullptr)
            std::copy_n(from + row % square * square, square, to + column * square);
        else
            std::fill_n(to + column * square, square, uint8_t { 0 });
    }
}

bool Layer::Under(int fx, int fy, uint32_t colour, uint32_t* fine) const
{
    if (m_cells.empty() || fx < 0 || fy < 0 || fx >= m_w || fy >= m_h)
        return false;
    // No more than one shows in a pixel: Add takes it from those before.
    const auto shows = [&](size_t id) { return Inside(m_cells[id].rect, fx, fy) && Shows(m_cells[id], fx, fy, colour & kRgb); };
    if (m_under >= m_cells.size() || !shows(m_under)) {
        const std::vector<uint16_t>& square = m_squares[static_cast<size_t>(fy / area_pack::kTile) * static_cast<size_t>(m_across) + static_cast<size_t>(fx / area_pack::kTile)];
        const auto found = std::find_if(square.begin(), square.end(), shows);
        if (found == square.end())
            return false;
        m_under = *found;
    }
    const Cell& cell = m_cells[m_under];
    const size_t f = static_cast<size_t>(m_factor);
    const size_t side = static_cast<size_t>(area_pack::kTile) * f;
    // At the widest views nothing else needs the whole tile under the light.
    const bool lit = !cell.lit->pixels.empty();
    const uint32_t* from = (lit ? cell.lit->pixels : cell.lit->tile->pixels).data() + static_cast<size_t>(fy - cell.y) * f * side + static_cast<size_t>(fx - cell.x) * f;
    const uint16_t* const shade = Shade(fx, fy, 1);
    const int row = fy - cell.y;
    const int column = fx - cell.x;
    const uint8_t* const fog = cell.fog[static_cast<size_t>(row / kFogSquare * 2 + column / kFogSquare)];
    for (size_t sy = 0; sy < f; sy++) {
        for (size_t sx = 0; sx < f; sx++) {
            uint32_t rgb = lit ? from[sy * side + sx] & kRgb : m_light.On(from[sy * side + sx]);
            if (fog != nullptr)
                rgb = Darker(rgb, fog[(static_cast<size_t>(row % kFogSquare) * f + sy) * (side / 2) + static_cast<size_t>(column % kFogSquare) * f + sx]);
            *fine++ = shade != nullptr ? Shaded(rgb, *shade) : rgb;
        }
    }
    return true;
}

void Layer::DrawCell(const Cell& cell, const uint32_t* frame, int pitchPixels, const std::vector<text::Placement>& placements, const text::Placement& p, text::Overlay* out, RECT* drawn) const
{
    const RECT rect = Cut(cell.rect, p.frame);
    if (IsEmpty(rect))
        return;
    const RECT clip = Cut(p.clip, { 0, 0, out->width, out->height });
    if (IsEmpty(clip))
        return;
    const int w = rect.right - rect.left;
    const int h = rect.bottom - rect.top;
    const std::vector<LONG> xs = Edges(p.x, p.sx, rect.left - p.frame.left, w, clip.left, clip.right);
    const std::vector<LONG> ys = Edges(p.y, p.sy, rect.top - p.frame.top, h, clip.top, clip.bottom);
    if (xs.front() == xs.back() || ys.front() == ys.back())
        return;

    const int f = m_factor;
    const std::vector<uint32_t>& lit = LitPixels(*cell.lit);
    const size_t side = static_cast<size_t>(area_pack::kTile) * static_cast<size_t>(f);
    const bool panels = std::any_of(placements.begin(), placements.end(), [&rect](const text::Placement& q) { return q.ui && !IsEmpty(Cut(q.frame, rect)); });
    // The tile's column for each output column.
    std::vector<int> columns(static_cast<size_t>(xs.back() - xs.front()));
    const float x0 = p.x + static_cast<float>(cell.x - p.frame.left) * p.sx;
    const float y0 = p.y + static_cast<float>(cell.y - p.frame.top) * p.sy;
    for (size_t i = 0; i < columns.size(); i++)
        columns[i] = std::clamp(static_cast<int>((static_cast<float>(xs.front() + static_cast<LONG>(i)) + 0.5f - x0) / p.sx * static_cast<float>(f)), 0, static_cast<int>(side) - 1);

    const bool oneToOne = columns.back() - columns.front() == static_cast<int>(columns.size()) - 1 && std::adjacent_find(columns.begin(), columns.end(), [](int a, int b) { return b != a + 1; }) == columns.end();

    // And its frame pixel, counted from rect's edge.
    std::vector<int> pixel(m_shade.empty() ? 0 : columns.size());
    for (int i = 0; i < w && !pixel.empty(); i++)
        std::fill(pixel.begin() + (xs[static_cast<size_t>(i)] - xs.front()), pixel.begin() + (xs[static_cast<size_t>(i) + 1] - xs.front()), i);

    std::vector<uint8_t> fog(cell.held < 0 ? 0 : side);

    // Runs of frame pixels that show the map.
    std::vector<std::pair<LONG, LONG>> runs;
    for (int row = 0; row < h; row++) {
        const LONG top = ys[static_cast<size_t>(row)];
        const LONG bottom = ys[static_cast<size_t>(row) + 1];
        if (top == bottom)
            continue;
        const LONG fy = rect.top + row;
        const uint32_t* const have = frame + static_cast<size_t>(fy) * static_cast<size_t>(pitchPixels) + static_cast<size_t>(rect.left);
        const uint16_t* const shade = Shade(rect.left, fy, static_cast<size_t>(w));
        // A bit for each pixel of the row that shows the map.
        uint64_t shows = 0;
        if (shade == nullptr) {
            const size_t in = static_cast<size_t>(fy - cell.y);
            const size_t first = static_cast<size_t>(rect.left - cell.x);
            const uint32_t* const want = Held(cell) + in * static_cast<size_t>(area_pack::kTile) + first;
            const size_t low = std::min(static_cast<size_t>(w), size_t { 32 });
            shows = pixel_rows::Alike(have, want, low);
            if (low < static_cast<size_t>(w))
                shows |= static_cast<uint64_t>(pixel_rows::Alike(have + low, want + low, static_cast<size_t>(w) - low)) << 32;
            shows &= cell.left[in] >> first;
        } else {
            for (int i = 0; i < w; i++)
                shows |= static_cast<uint64_t>(Shows(cell, rect.left + i, fy, have[i] & kRgb)) << i;
        }
        for (size_t q = 0; panels && q < placements.size(); q++) {
            const RECT under = placements[q].ui ? Cut(placements[q].frame, { rect.left, fy, rect.right, fy + 1 }) : RECT {};
            if (!IsEmpty(under))
                shows &= ~Span(static_cast<int>(under.left - rect.left), static_cast<int>(under.right - rect.left));
        }
        runs.clear();
        for (int i = 0; i < w; i++) {
            if ((shows >> i & 1) == 0)
                continue;
            const int start = i;
            while (i + 1 < w && (shows >> (i + 1) & 1) != 0)
                i++;
            runs.emplace_back(xs[static_cast<size_t>(start)], xs[static_cast<size_t>(i) + 1]);
        }
        for (LONG y = top; y < bottom; y++) {
            const int sy = std::clamp(static_cast<int>((static_cast<float>(y) + 0.5f - y0) / p.sy * static_cast<float>(f)), 0, static_cast<int>(side) - 1);
            const uint32_t* const from = lit.data() + static_cast<size_t>(sy) * side;
            uint32_t* const to = out->pixels.data() + static_cast<size_t>(y) * static_cast<size_t>(out->width);
            if (!fog.empty() && !runs.empty())
                FogRow(cell, static_cast<size_t>(sy), fog.data());
            for (const auto& [left, right] : runs) {
                const int* const column = columns.data() + (left - xs.front());
                if (!fog.empty() && shade == nullptr && oneToOne) {
                    if (left < right)
                        pixel_rows::Darken(to + left, from + column[0], fog.data() + column[0], static_cast<size_t>(right - left), 0xFF000000u);
                    continue;
                }
                if (!fog.empty()) {
                    for (LONG x = left; x < right; x++) {
                        const size_t at = static_cast<size_t>(column[x - left]);
                        const uint32_t rgb = Darker(from[at], fog[at]);
                        to[x] = shade != nullptr ? Shaded(rgb, shade[pixel[static_cast<size_t>(x - xs.front())]]) : rgb;
                    }
                    continue;
                }
                if (shade != nullptr) {
                    for (LONG x = left; x < right; x++)
                        to[x] = Shaded(from[column[x - left]], shade[pixel[static_cast<size_t>(x - xs.front())]]);
                    continue;
                }
                if (oneToOne) {
                    std::copy_n(from + column[0], right - left, to + left);
                    continue;
                }
                for (LONG x = left; x < right; x++)
                    to[x] = from[column[x - left]];
            }
        }
    }
    const RECT box = { xs.front(), ys.front(), xs.back(), ys.back() };
    *drawn = IsEmpty(*drawn) ? box : RECT { std::min(drawn->left, box.left), std::min(drawn->top, box.top), std::max(drawn->right, box.right), std::max(drawn->bottom, box.bottom) };
}

RECT Layer::Draw(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const std::vector<text::Placement>& placements, text::Overlay* out) const
{
    RECT drawn = {};
    if (frame == nullptr || frameW != m_w || frameH != m_h || m_cells.empty())
        return drawn;
    for (const text::Placement& p : placements) {
        if (p.ui || p.sx <= 1.0f || p.sy <= 1.0f)
            continue;
        for (const Cell& cell : m_cells)
            DrawCell(cell, frame, pitchPixels, placements, p, out, &drawn);
    }
    // A panel shown larger than in the frame covers more of the world.
    for (const text::Placement& q : placements) {
        const RECT box = q.ui ? Cut(q.clip, drawn) : RECT {};
        for (LONG y = box.top; y < box.bottom && box.left < box.right; y++)
            std::fill_n(out->pixels.begin() + static_cast<ptrdiff_t>(y) * out->width + box.left, box.right - box.left, 0u);
    }
    return drawn;
}

void Layer::Picture(const uint32_t* frame, int frameW, int frameH, int pitchPixels, const RECT& part, int detail, uint32_t* out, int outPitch) const
{
    const size_t d = static_cast<size_t>(detail);
    const size_t outRow = static_cast<size_t>(outPitch);
    const auto at = [&](LONG x, LONG y) { return out + static_cast<size_t>(y - part.top) * d * outRow + static_cast<size_t>(x - part.left) * d; };
    const auto pixels = [&](LONG x, LONG y) { return frame + static_cast<ptrdiff_t>(y) * pitchPixels + x; };

    // What no tile covers.
    std::vector<RECT> rest = { part };
    const bool map = frameW == m_w && frameH == m_h && m_factor > 0;
    for (size_t i = 0; map && i < m_cells.size(); i++)
        rest = Without(rest, m_cells[i].rect);
    for (const RECT& r : rest) {
        const size_t count = static_cast<size_t>(r.right - r.left);
        for (LONG y = r.top; y < r.bottom; y++) {
            for (size_t i = 0; i < d; i++)
                Widen(pixels(r.left, y), count, d, at(r.left, y) + i * outRow);
        }
    }
    if (!map)
        return;

    const size_t side = static_cast<size_t>(area_pack::kTile) * d;
    std::array<uint32_t, area_pack::kTile> shows {};
    std::vector<uint32_t> showsWide(side);
    std::vector<uint32_t> haveWide(side);
    std::array<uint32_t, area_pack::kTile> darker {};
    std::array<uint32_t, area_pack::kTile> shades {};
    std::vector<uint32_t> shadesWide(side);
    std::vector<uint8_t> fog(static_cast<size_t>(area_pack::kTile) * static_cast<size_t>(m_factor));
    std::vector<uint32_t> foggy(side * d);
    for (const Cell& cell : m_cells) {
        const RECT r = Cut(cell.rect, part);
        if (IsEmpty(r))
            continue;
        const std::vector<uint32_t>& lit = Averaged(*cell.lit, detail);
        const size_t count = static_cast<size_t>(r.right - r.left);
        for (LONG y = r.top; y < r.bottom; y++) {
            const uint32_t* const have = pixels(r.left, y);
            const uint32_t* from = lit.data() + static_cast<size_t>(y - cell.y) * d * side + static_cast<size_t>(r.left - cell.x) * d;
            if (cell.held >= 0) {
                // One finer pixel's shade stands for those averaged with it.
                const size_t n = static_cast<size_t>(m_factor) / d;
                for (size_t sy = 0; sy < d; sy++) {
                    FogRow(cell, (static_cast<size_t>(y - cell.y) * d + sy) * n + n / 2, fog.data());
                    const size_t first = static_cast<size_t>(r.left - cell.x) * d;
                    if (n == 1) {
                        pixel_rows::Darken(foggy.data() + sy * side, from + sy * side, fog.data() + first, count * d, 0xFF000000u);
                        continue;
                    }
                    for (size_t i = 0; i < count * d; i++)
                        foggy[sy * side + i] = Darker(from[sy * side + i], fog[(first + i) * n + n / 2]);
                }
                from = foggy.data();
            }
            uint32_t* const to = at(r.left, y);
            // Nearly always the whole row is the map's.
            const uint64_t span = Span(static_cast<int>(r.left) - cell.x, static_cast<int>(r.right) - cell.x);
            const size_t row = static_cast<size_t>(y - cell.y);
            const uint32_t* want = Held(cell) + row * static_cast<size_t>(area_pack::kTile) + static_cast<size_t>(r.left - cell.x);
            const uint16_t* const shade = Shade(r.left, y, count);
            if (shade != nullptr) {
                std::copy_n(shade, count, shades.begin());
                ShadeRow(want, shades.data(), count, darker.data());
                Widen(shades.data(), count, d, shadesWide.data());
                want = darker.data();
            }
            if ((cell.left[row] & span) == span && Same(have, want, count)) {
                for (size_t i = 0; i < d; i++) {
                    if (shade != nullptr)
                        ShadeRow(from + i * side, shadesWide.data(), count * d, to + i * outRow);
                    else
                        std::copy_n(from + i * side, count * d, to + i * outRow);
                }
                continue;
            }
            // Fog is a dither over the map: every other pixel. All of a pixel's
            // bits are set where the map shows, and none where it does not.
            const uint64_t left = cell.left[row] >> (r.left - cell.x);
            for (size_t i = 0; i < count; i++)
                shows[i] = (have[i] & kRgb) == want[i] ? ~0u : 0u;
            for (size_t i = 0; (cell.left[row] & span) != span && i < count; i++)
                shows[i] &= 0u - static_cast<uint32_t>(left >> i & 1);
            Widen(shows.data(), count, d, showsWide.data());
            Widen(have, count, d, haveWide.data());
            for (size_t sy = 0; sy < d; sy++) {
                const uint32_t* const fine = from + sy * side;
                uint32_t* const line = to + sy * outRow;
                if (shade != nullptr) {
                    for (size_t i = 0; i < count * d; i++)
                        line[i] = (Shaded(fine[i], shadesWide[i]) & showsWide[i]) | (haveWide[i] & ~showsWide[i]);
                    continue;
                }
                for (size_t i = 0; i < count * d; i++)
                    line[i] = (fine[i] & showsWide[i]) | (haveWide[i] & ~showsWide[i]);
            }
        }
    }
}

void Layer::PrepareTiles(const RECT& part, int detail) const
{
    for (const Cell& cell : m_cells) {
        if (!IsEmpty(Cut(cell.rect, part)))
            Averaged(*cell.lit, detail);
    }
}

Layer& World()
{
    static Layer layer;
    return layer;
}

void SetEnabled(bool enabled)
{
    World().Clear();
    g_thread = std::this_thread::get_id();
    g_enabled = enabled;
}

bool Enabled() { return g_enabled; }

bool Drawing() { return g_enabled && !classic_look::Drawn() && g_thread.load() == std::this_thread::get_id() && !sprites::Paused(); }

bool Toggle()
{
    SetEnabled(!g_enabled && area_pack::Available() && World().Factor() != 0);
    return g_enabled;
}

}
