#define NOMINMAX
#include "platform/light_walls.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <utility>

namespace platform::lighting {

namespace {

    // A wall shorter than this is a pillar, a cupboard or a tree: light goes
    // around it.
    constexpr int kSmall = 30;
    constexpr float kSmallStop = 0.35f;
    // What one cannot walk on and nobody is hidden by: a pit, a table, and the
    // black between two caves, which is many squares wide.
    constexpr float kThinStop = 0.12f;
    constexpr float kBarsStop = 0.15f;
    // The tallest face, in squares.
    constexpr int kTall = 16;
    // From here on there is less light, and none from there on.
    constexpr float kClear = 0.2f;
    constexpr float kFull = 1.0f;

    struct Grid {
        int width;
        int height;
        bool Has(int x, int y) const { return x >= 0 && y >= 0 && x < width && y < height; }
        size_t At(int x, int y) const { return static_cast<size_t>(y) * static_cast<size_t>(width) + static_cast<size_t>(x); }
    };

    // The squares a polygon covers, a good third of each at least; cover gets
    // how many of a square's 16 points are inside.
    template <class Each>
    void Covered(const std::vector<POINT>& polygon, const Grid& grid, const Each& each)
    {
        if (polygon.size() < 3)
            return;
        int x0 = INT32_MAX;
        int x1 = INT32_MIN;
        int y0 = INT32_MAX;
        int y1 = INT32_MIN;
        for (const POINT& p : polygon) {
            x0 = std::min<int>(x0, p.x);
            x1 = std::max<int>(x1, p.x);
            y0 = std::min<int>(y0, p.y);
            y1 = std::max<int>(y1, p.y);
        }
        const int left = std::clamp(x0 / Walls::kCellX, 0, grid.width);
        const int right = std::clamp(x1 / Walls::kCellX + 1, left, grid.width);
        const int top = std::clamp(y0 / Walls::kCellY, 0, grid.height);
        const int bottom = std::clamp(y1 / Walls::kCellY + 1, top, grid.height);
        std::vector<int> inside(static_cast<size_t>(right - left));
        std::vector<float> cuts;
        for (int row = top; row < bottom; row++) {
            std::fill(inside.begin(), inside.end(), 0);
            for (int part = 0; part < 4; part++) {
                const float y = static_cast<float>(row * Walls::kCellY) + 3.0f * static_cast<float>(part) + 1.5f;
                cuts.clear();
                for (size_t i = 0; i < polygon.size(); i++) {
                    const POINT& a = polygon[i];
                    const POINT& b = polygon[(i + 1) % polygon.size()];
                    const float ay = static_cast<float>(a.y);
                    const float by = static_cast<float>(b.y);
                    if ((ay <= y) == (by <= y))
                        continue;
                    cuts.push_back(static_cast<float>(a.x) + static_cast<float>(b.x - a.x) * (y - ay) / (by - ay));
                }
                std::sort(cuts.begin(), cuts.end());
                for (size_t i = 0; i + 1 < cuts.size(); i += 2) {
                    // The points are 4 pixels apart, from 2 on.
                    const int from = std::max(static_cast<int>(std::ceil((cuts[i] - 2) / 4)), left * 4);
                    const int to = std::min(static_cast<int>(std::floor((cuts[i + 1] - 2) / 4)), right * 4 - 1);
                    for (int at = from; at <= to; at++)
                        inside[static_cast<size_t>(at / 4 - left)]++;
                }
            }
            for (int x = left; x < right; x++) {
                if (inside[static_cast<size_t>(x - left)] >= 6)
                    each(x, row);
            }
        }
    }

}

Walls MakeWalls(int width, int height, const std::vector<Ground>& ground, const std::vector<std::vector<POINT>>& polygons)
{
    Walls walls;
    const Grid grid { width, height };
    const size_t squares = static_cast<size_t>(std::max(width, 0)) * static_cast<size_t>(std::max(height, 0));
    if (squares == 0 || ground.size() < squares)
        return walls;
    walls.width = width;
    walls.height = height;
    walls.stop.assign(squares, 0);
    walls.foot.resize(squares);
    const auto shut = [&](int x, int y) { return ground[grid.At(x, y)] != Ground::Open; };

    // The faces: every square a polygon covers, with that polygon's lowest one
    // in the same column. Of two, the one in front is seen.
    std::vector<uint8_t> face(squares, 0);
    for (int y = 0; y < height; y++) {
        for (int x = 0; x < width; x++)
            walls.foot[grid.At(x, y)] = static_cast<int16_t>(y);
    }
    std::vector<int> low(static_cast<size_t>(width));
    std::vector<std::pair<int, int>> mine;
    for (const std::vector<POINT>& polygon : polygons) {
        mine.clear();
        Covered(polygon, grid, [&](int x, int y) {
            mine.emplace_back(x, y);
            low[static_cast<size_t>(x)] = y; // the rows come from the top
        });
        for (const auto& [x, y] : mine) {
            int16_t& foot = walls.foot[grid.At(x, y)];
            foot = static_cast<int16_t>(std::max<int>(foot, std::min(low[static_cast<size_t>(x)], y + kTall)));
            face[grid.At(x, y)] = 1;
        }
    }

    // A wall is solid ground with a face on it or beside it.
    std::vector<uint8_t> wall(squares, 0);
    for (int y = 0; y < height; y++) {
        for (int x = 0; x < width; x++) {
            if (!shut(x, y))
                continue;
            walls.stop[grid.At(x, y)] = ground[grid.At(x, y)] == Ground::Door ? 1.0f : ground[grid.At(x, y)] == Ground::Bars ? kBarsStop
                                                                                                                             : kThinStop;
            if (ground[grid.At(x, y)] != Ground::Solid)
                continue;
            for (int ny = y - 1; ny <= y + 1; ny++) {
                for (int nx = x - 1; nx <= x + 1; nx++) {
                    if (grid.Has(nx, ny) && face[grid.At(nx, ny)] != 0)
                        wall[grid.At(x, y)] = 1;
                }
            }
        }
    }
    // And a long one.
    std::vector<size_t> piece;
    for (size_t start = 0; start < squares; start++) {
        if (wall[start] != 1)
            continue;
        piece.assign(1, start);
        wall[start] = 2;
        for (size_t i = 0; i < piece.size(); i++) {
            const int px = static_cast<int>(piece[i] % static_cast<size_t>(width));
            const int py = static_cast<int>(piece[i] / static_cast<size_t>(width));
            for (int ny = py - 1; ny <= py + 1; ny++) {
                for (int nx = px - 1; nx <= px + 1; nx++) {
                    if (grid.Has(nx, ny) && wall[grid.At(nx, ny)] == 1) {
                        wall[grid.At(nx, ny)] = 2;
                        piece.push_back(grid.At(nx, ny));
                    }
                }
            }
        }
        for (const size_t at : piece)
            walls.stop[at] = piece.size() < static_cast<size_t>(kSmall) ? kSmallStop : 1.0f;
    }

    // From a face's lowest square on down to the floor in front of it.
    for (int x = 0; x < width; x++) {
        for (int y = 0; y < height; y++) {
            const bool faced = face[grid.At(x, y)] != 0;
            if (!faced && !shut(x, y))
                continue;
            int at = walls.foot[grid.At(x, y)];
            const int last = std::min(at + (faced ? 4 : kTall), height - 1);
            // A face can end a little over the wall it belongs to.
            for (int next = at; faced && next <= std::min(at + 2, last); next++) {
                if (shut(x, next))
                    at = next;
            }
            while (at < last && shut(x, at))
                at++;
            walls.foot[grid.At(x, y)] = static_cast<int16_t>(shut(x, at) ? -1 : at);
        }
    }
    return walls;
}

Reach Spread(const Walls& walls, float x, float y, float radius, float through)
{
    Reach reach;
    const Grid grid { walls.width, walls.height };
    if (walls.width <= 0 || !(radius > 0))
        return reach;
    // The square it stands on: its own, or the floor in front of the wall it
    // hangs on, or the nearest floor.
    const int ownX = std::clamp(static_cast<int>(std::floor(x / Walls::kCellX)), 0, grid.width - 1);
    const int ownY = std::clamp(static_cast<int>(std::floor(y / Walls::kCellY)), 0, grid.height - 1);
    int sx = ownX;
    int sy = walls.foot[grid.At(ownX, ownY)];
    if (sy < 0 || walls.stop[grid.At(sx, sy)] > 0) {
        float nearest = 1e9f;
        sy = -1;
        for (int ny = std::max(ownY - 5, 0); ny <= std::min(ownY + 9, grid.height - 1); ny++) {
            for (int nx = std::max(ownX - 5, 0); nx <= std::min(ownX + 5, grid.width - 1); nx++) {
                const float away = std::hypot(static_cast<float>(nx - ownX), 0.75f * static_cast<float>(ny - ownY));
                if (away < nearest && walls.stop[grid.At(nx, ny)] <= 0) {
                    nearest = away;
                    sx = nx;
                    sy = ny;
                }
            }
        }
        if (sy < 0)
            return reach;
    }

    const int across = static_cast<int>(std::ceil(radius / Walls::kCellX)) + 2;
    const int down = static_cast<int>(std::ceil(radius / 1.33f / Walls::kCellY)) + 2;
    reach.left = std::max(std::min(sx, ownX) - across, 0);
    reach.top = std::max(std::min(sy, ownY) - down, 0);
    reach.width = std::min(std::max(sx, ownX) + across + 1, grid.width) - reach.left;
    reach.height = std::min(std::max(sy, ownY) + down + 1, grid.height) - reach.top;
    const Grid own { reach.width, reach.height };
    const size_t squares = static_cast<size_t>(own.width) * static_cast<size_t>(own.height);
    // What is lost on the way to each square: what was lost up to the one
    // before it, and its own. Ring by ring from the light, so that the one
    // before is known.
    std::vector<float> lost(squares, 0);
    const int cx = sx - reach.left;
    const int cy = sy - reach.top;
    const auto visit = [&](int px, int py) {
        if (!own.Has(px, py))
            return;
        const int dx = px - cx;
        const int dy = py - cy;
        const int far = std::max(std::abs(dx), std::abs(dy));
        const bool sideways = std::abs(dx) >= std::abs(dy);
        const float minor = static_cast<float>(sideways ? dy : dx) * (1 - 1 / static_cast<float>(far));
        const float whole = std::floor(minor);
        const float part = minor - whole;
        const int a = static_cast<int>(whole);
        const int b = part > 0 ? a + 1 : a;
        const int major = (sideways ? dx : dy) > 0 ? far - 1 : 1 - far;
        const float before = sideways ? lost[own.At(cx + major, cy + a)] * (1 - part) + lost[own.At(cx + major, cy + b)] * part
                                      : lost[own.At(cx + a, cy + major)] * (1 - part) + lost[own.At(cx + b, cy + major)] * part;
        const float way = std::hypot(static_cast<float>(dx), static_cast<float>(dy)) / static_cast<float>(far);
        lost[own.At(px, py)] = before + way * walls.stop[grid.At(reach.left + px, reach.top + py)];
    };
    const int rings = std::max({ cx, own.width - 1 - cx, cy, own.height - 1 - cy });
    for (int ring = 1; ring <= rings; ring++) {
        for (int i = -ring; i <= ring; i++) {
            visit(cx + i, cy - ring);
            visit(cx + i, cy + ring);
        }
        for (int i = 1 - ring; i < ring; i++) {
            visit(cx - ring, cy + i);
            visit(cx + ring, cy + i);
        }
    }

    // A face has what its foot has.
    std::vector<float> has(squares);
    for (int py = 0; py < own.height; py++) {
        for (int px = 0; px < own.width; px++) {
            const int foot = walls.foot[grid.At(reach.left + px, reach.top + py)] - reach.top;
            const float less = lost[own.At(px, foot >= 0 && foot < own.height ? foot : py)];
            const float t = std::clamp((kFull - less) / (kFull - kClear), 0.0f, 1.0f);
            has[own.At(px, py)] = through + (1 - through) * t * t * (3 - 2 * t);
        }
    }
    // Soft edges.
    std::vector<float> wide(squares);
    for (int py = 0; py < own.height; py++) {
        for (int px = 0; px < own.width; px++)
            wide[own.At(px, py)] = 0.25f * has[own.At(std::max(px - 1, 0), py)] + 0.5f * has[own.At(px, py)] + 0.25f * has[own.At(std::min(px + 1, own.width - 1), py)];
    }
    reach.part.resize(squares);
    for (int py = 0; py < own.height; py++) {
        for (int px = 0; px < own.width; px++)
            reach.part[own.At(px, py)] = 0.3f * wide[own.At(px, std::max(py - 1, 0))] + 0.4f * wide[own.At(px, py)] + 0.3f * wide[own.At(px, std::min(py + 1, own.height - 1))];
    }
    return reach;
}

float Reach::At(float x, float y) const
{
    float one = 1;
    Row(x, y, 0, 1, &one);
    return one;
}

void Reach::Row(float x, float y, float step, int count, float* to) const
{
    if (part.empty()) {
        std::fill(to, to + count, 1.0f);
        return;
    }
    const float row = std::clamp(y / Walls::kCellY - 0.5f - static_cast<float>(top), 0.0f, static_cast<float>(height - 1));
    const int above = std::min(static_cast<int>(row), std::max(height - 2, 0));
    const float down = row - static_cast<float>(above);
    const float* const a = part.data() + static_cast<size_t>(above) * static_cast<size_t>(width);
    const float* const b = height > 1 ? a + width : a;
    const float last = static_cast<float>(width - 1);
    const int most = std::max(width - 2, 0);
    for (int i = 0; i < count; i++) {
        const float at = std::clamp((x + step * static_cast<float>(i)) / Walls::kCellX - 0.5f - static_cast<float>(left), 0.0f, last);
        const int k = std::min(static_cast<int>(at), most);
        const int next = std::min(k + 1, width - 1);
        const float part1 = at - static_cast<float>(k);
        const float upper = a[k] + (a[next] - a[k]) * part1;
        const float lower = b[k] + (b[next] - b[k]) * part1;
        to[i] = upper + (lower - upper) * down;
    }
}

}
