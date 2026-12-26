#define NOMINMAX
#include "platform/map_layer.h"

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

    bool Inside(const RECT& r, LONG x, LONG y) { return x >= r.left && x < r.right && y >= r.top && y < r.bottom; }

    // Where one frame pixel's edges fall in the output, for a run of them.
    std::vector<LONG> Edges(float start, float step, int first, int count, LONG low, LONG high)
    {
        std::vector<LONG> edges(static_cast<size_t>(count) + 1);
        for (int i = 0; i <= count; i++)
            edges[static_cast<size_t>(i)] = std::clamp(static_cast<LONG>(std::lround(start + static_cast<float>(first + i) * step)), low, high);
        return edges;
    }

}

void Layer::SetFactor(int factor)
{
    m_factor = factor;
    m_w = 0;
    m_h = 0;
    m_cells.clear();
    m_lit.clear();
}

void Layer::BeginFrame(int frameW, int frameH, const Light& light)
{
    m_cells.clear();
    m_frame++;
    if (!(m_light == light)) {
        m_lit.clear();
        m_light = light;
    }
    // Tiles the view left some frames ago.
    for (auto it = m_lit.begin(); it != m_lit.end();)
        it = m_frame - it->second.frame > 30 ? m_lit.erase(it) : std::next(it);
    const size_t n = static_cast<size_t>(std::max(frameW, 0)) * static_cast<size_t>(std::max(frameH, 0));
    if (m_w != frameW || m_h != frameH) {
        m_w = std::max(frameW, 0);
        m_h = std::max(frameH, 0);
        m_ids.assign(n, uint16_t { 0 });
        m_expected.assign(n, 0u);
    } else {
        std::fill(m_ids.begin(), m_ids.end(), uint16_t { 0 });
    }
}

const std::vector<uint32_t>& Layer::LitPixels(std::shared_ptr<const area_pack::Tile> tile)
{
    Lit& lit = m_lit[tile.get()];
    if (lit.tile == nullptr) {
        lit.pixels.resize(tile->pixels.size());
        for (size_t i = 0; i < lit.pixels.size(); i++)
            lit.pixels[i] = 0xFF000000u | m_light.On(tile->pixels[i]);
        lit.tile = std::move(tile);
    }
    lit.frame = m_frame;
    return lit.pixels;
}

void Layer::Add(int x, int y, const RECT& clip, const uint32_t* drawn, std::shared_ptr<const area_pack::Tile> tile, const uint32_t* frame, int pitchPixels)
{
    const int side = area_pack::kTile;
    const RECT whole = { 0, 0, m_w, m_h };
    const RECT rect = Cut(Cut({ x, y, x + side, y + side }, clip), whole);
    if (IsEmpty(rect) || m_factor == 0 || tile == nullptr || tile->factor != m_factor || m_cells.size() >= 0xFFFF)
        return;
    const uint16_t id = static_cast<uint16_t>(m_cells.size() + 1);
    for (LONG fy = rect.top; fy < rect.bottom; fy++) {
        const uint32_t* const have = frame + static_cast<size_t>(fy) * static_cast<size_t>(pitchPixels);
        const uint32_t* const want = drawn + static_cast<size_t>(fy - y) * static_cast<size_t>(side);
        const size_t row = static_cast<size_t>(fy) * static_cast<size_t>(m_w);
        for (LONG fx = rect.left; fx < rect.right; fx++) {
            const uint32_t is = have[fx] & kRgb;
            const size_t p = row + static_cast<size_t>(fx);
            m_ids[p] = is == (want[fx - x] & kRgb) ? id : uint16_t { 0 };
            m_expected[p] = is;
        }
    }
    m_cells.push_back({ x, y, rect, &LitPixels(std::move(tile)) });
}

bool Layer::Under(int fx, int fy, uint32_t colour, uint32_t* fine) const
{
    if (m_cells.empty() || fx < 0 || fy < 0 || fx >= m_w || fy >= m_h)
        return false;
    const size_t p = static_cast<size_t>(fy) * static_cast<size_t>(m_w) + static_cast<size_t>(fx);
    if (m_ids[p] == 0 || m_expected[p] != (colour & kRgb))
        return false;
    const Cell& cell = m_cells[static_cast<size_t>(m_ids[p]) - 1];
    const size_t f = static_cast<size_t>(m_factor);
    const size_t side = static_cast<size_t>(area_pack::kTile) * f;
    const uint32_t* from = cell.lit->data() + static_cast<size_t>(fy - cell.y) * f * side + static_cast<size_t>(fx - cell.x) * f;
    for (size_t sy = 0; sy < f; sy++) {
        for (size_t sx = 0; sx < f; sx++)
            *fine++ = from[sy * side + sx] & kRgb;
    }
    return true;
}

void Layer::DrawCell(const Cell& cell, uint16_t id, const uint32_t* frame, int pitchPixels, const std::vector<text::Placement>& placements, const text::Placement& p, text::Overlay* out, RECT* drawn) const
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
    const size_t side = static_cast<size_t>(area_pack::kTile) * static_cast<size_t>(f);
    const bool panels = std::any_of(placements.begin(), placements.end(), [&rect](const text::Placement& q) { return q.ui && !IsEmpty(Cut(q.frame, rect)); });
    // The tile's column for each output column.
    std::vector<int> columns(static_cast<size_t>(xs.back() - xs.front()));
    const float x0 = p.x + static_cast<float>(cell.x - p.frame.left) * p.sx;
    const float y0 = p.y + static_cast<float>(cell.y - p.frame.top) * p.sy;
    for (size_t i = 0; i < columns.size(); i++)
        columns[i] = std::clamp(static_cast<int>((static_cast<float>(xs.front() + static_cast<LONG>(i)) + 0.5f - x0) / p.sx * static_cast<float>(f)), 0, static_cast<int>(side) - 1);

    const bool oneToOne = columns.back() - columns.front() == static_cast<int>(columns.size()) - 1 && std::adjacent_find(columns.begin(), columns.end(), [](int a, int b) { return b != a + 1; }) == columns.end();

    // Runs of frame pixels that show the map.
    std::vector<std::pair<LONG, LONG>> runs;
    for (int row = 0; row < h; row++) {
        const LONG top = ys[static_cast<size_t>(row)];
        const LONG bottom = ys[static_cast<size_t>(row) + 1];
        if (top == bottom)
            continue;
        const LONG fy = rect.top + row;
        const uint32_t* const have = frame + static_cast<size_t>(fy) * static_cast<size_t>(pitchPixels) + static_cast<size_t>(rect.left);
        const size_t at = static_cast<size_t>(fy) * static_cast<size_t>(m_w) + static_cast<size_t>(rect.left);
        runs.clear();
        for (int i = 0; i < w; i++) {
            const size_t u = static_cast<size_t>(i);
            if (m_ids[at + u] != id || (have[i] & kRgb) != m_expected[at + u])
                continue;
            if (panels && std::any_of(placements.begin(), placements.end(), [&](const text::Placement& q) { return q.ui && Inside(q.frame, rect.left + i, fy); }))
                continue;
            if (!runs.empty() && runs.back().second == xs[u])
                runs.back().second = xs[u + 1];
            else
                runs.emplace_back(xs[u], xs[u + 1]);
        }
        for (LONG y = top; y < bottom; y++) {
            const int sy = std::clamp(static_cast<int>((static_cast<float>(y) + 0.5f - y0) / p.sy * static_cast<float>(f)), 0, static_cast<int>(side) - 1);
            const uint32_t* const from = cell.lit->data() + static_cast<size_t>(sy) * side;
            uint32_t* const to = out->pixels.data() + static_cast<size_t>(y) * static_cast<size_t>(out->width);
            for (const auto& [left, right] : runs) {
                const int* const column = columns.data() + (left - xs.front());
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
        for (size_t i = 0; i < m_cells.size(); i++)
            DrawCell(m_cells[i], static_cast<uint16_t>(i + 1), frame, pitchPixels, placements, p, out, &drawn);
    }
    // A panel shown larger than in the frame covers more of the world.
    for (const text::Placement& q : placements) {
        const RECT box = q.ui ? Cut(q.clip, drawn) : RECT {};
        for (LONG y = box.top; y < box.bottom && box.left < box.right; y++)
            std::fill_n(out->pixels.begin() + static_cast<ptrdiff_t>(y) * out->width + box.left, box.right - box.left, 0u);
    }
    return drawn;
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

bool Drawing() { return g_enabled && g_thread.load() == std::this_thread::get_id() && !sprites::Paused(); }

bool Toggle()
{
    SetEnabled(!g_enabled && area_pack::Available() && World().Factor() != 0);
    return g_enabled;
}

}
