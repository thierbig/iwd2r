#define NOMINMAX
#include "platform/smooth_line.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>

namespace platform::smooth_line {

void AddLines(const std::vector<Point>& points, bool closed, Path* path)
{
    for (size_t i = 1; i < points.size(); i++)
        path->push_back({ points[i - 1], points[i] });
    if (closed && points.size() > 2)
        path->push_back({ points.back(), points.front() });
}

std::vector<Point> Arc(Point centre, double radiusX, double radiusY, double from, double to)
{
    // The middle of a line is this far inside the curve at most.
    const double kOff = 0.02;
    const double radius = std::max({ radiusX, radiusY, 1.0 });
    const int count = std::clamp(static_cast<int>(std::ceil(std::abs(to - from) / (2 * std::acos(1 - kOff / radius)))), 1, 4096);
    std::vector<Point> points;
    points.reserve(static_cast<size_t>(count) + 1);
    for (int i = 0; i <= count; i++) {
        const double angle = from + (to - from) * i / count;
        points.push_back({ centre.x + radiusX * std::cos(angle), centre.y + radiusY * std::sin(angle) });
    }
    return points;
}

RECT Bounds(const Path& path, double thickness)
{
    if (path.empty())
        return {};
    double left = path.front().a.x;
    double right = left;
    double top = path.front().a.y;
    double bottom = top;
    for (const Segment& s : path) {
        left = std::min({ left, s.a.x, s.b.x });
        right = std::max({ right, s.a.x, s.b.x });
        top = std::min({ top, s.a.y, s.b.y });
        bottom = std::max({ bottom, s.a.y, s.b.y });
    }
    const double reach = thickness / 2 + 1;
    return { static_cast<LONG>(std::floor(left - reach)), static_cast<LONG>(std::floor(top - reach)),
        static_cast<LONG>(std::ceil(right + reach)), static_cast<LONG>(std::ceil(bottom + reach)) };
}

std::vector<uint8_t> Cover(const Path& path, double thickness, const RECT& rect, int factor)
{
    const int width = std::max<int>(rect.right - rect.left, 0) * factor;
    const int height = std::max<int>(rect.bottom - rect.top, 0) * factor;
    std::vector<uint8_t> cover(static_cast<size_t>(width) * static_cast<size_t>(height));
    // In finer pixels from here on.
    const float f = static_cast<float>(factor);
    const float half = static_cast<float>(thickness) * f / 2;
    const float reach = half + 0.5f;
    for (const Segment& s : path) {
        const float ax = static_cast<float>(s.a.x - rect.left) * f;
        const float ay = static_cast<float>(s.a.y - rect.top) * f;
        const float dx = static_cast<float>(s.b.x - s.a.x) * f;
        const float dy = static_cast<float>(s.b.y - s.a.y) * f;
        const float squared = dx * dx + dy * dy;
        const int top = std::max(static_cast<int>(std::floor(std::min(ay, ay + dy) - reach)), 0);
        const int bottom = std::min(static_cast<int>(std::ceil(std::max(ay, ay + dy) + reach)), height);
        for (int y = top; y < bottom; y++) {
            const float py = static_cast<float>(y) + 0.5f - ay;
            // Where the line is while it crosses this row, give or take its reach.
            float low = std::min(0.0f, dx);
            float high = std::max(0.0f, dx);
            if (std::abs(dy) > 1) {
                const float from = std::clamp((py - reach) / dy, 0.0f, 1.0f) * dx;
                const float to = std::clamp((py + reach) / dy, 0.0f, 1.0f) * dx;
                low = std::min(from, to);
                high = std::max(from, to);
            }
            const int left = std::max(static_cast<int>(std::floor(ax + low - reach)), 0);
            const int right = std::min(static_cast<int>(std::ceil(ax + high + reach)), width);
            uint8_t* const row = cover.data() + static_cast<size_t>(y) * static_cast<size_t>(width);
            for (int x = left; x < right; x++) {
                const float px = static_cast<float>(x) + 0.5f - ax;
                const float at = squared > 0 ? std::clamp((px * dx + py * dy) / squared, 0.0f, 1.0f) : 0.0f;
                const float ox = px - at * dx;
                const float oy = py - at * dy;
                const float share = std::min(reach - std::sqrt(ox * ox + oy * oy), 1.0f);
                if (share > 0)
                    row[x] = std::max(row[x], static_cast<uint8_t>(share * 255 + 0.5f));
            }
        }
    }
    return cover;
}

const std::vector<uint8_t>& CoverKept(const Path& path, double thickness, const RECT& rect, int factor)
{
    struct Kept {
        Path path;
        double thickness = 0;
        RECT rect = {};
        int factor = 0;
        std::vector<uint8_t> cover;
    };
    static std::array<Kept, 64> kept;
    static size_t next = 0;
    const auto same = [](const Segment& a, const Segment& b) { return std::memcmp(&a, &b, sizeof(Segment)) == 0; };
    for (const Kept& k : kept) {
        if (k.factor == factor && EqualRect(&k.rect, &rect) && std::memcmp(&k.thickness, &thickness, sizeof(double)) == 0 && std::equal(k.path.begin(), k.path.end(), path.begin(), path.end(), same))
            return k.cover;
    }
    Kept& k = kept[next++ % kept.size()];
    k = { path, thickness, rect, factor, Cover(path, thickness, rect, factor) };
    return k.cover;
}

}
