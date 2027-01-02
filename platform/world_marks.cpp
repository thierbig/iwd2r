#define NOMINMAX
#include "platform/world_marks.h"

#include <algorithm>
#include <cmath>
#include <cstddef>

namespace platform::world_marks {

namespace {

    bool IsEmpty(const RECT& r) { return r.right <= r.left || r.bottom <= r.top; }

    RECT Cut(const RECT& a, const RECT& b)
    {
        return { std::max(a.left, b.left), std::max(a.top, b.top), std::min(a.right, b.right), std::min(a.bottom, b.bottom) };
    }

    LONG Whole(double v) { return static_cast<LONG>(std::lround(v)); }

    // colour at alpha (0 to 255), premultiplied.
    uint32_t Paint(uint32_t colour, uint32_t alpha)
    {
        const auto part = [&](int shift) { return ((colour >> shift & 0xFF) * alpha + 127) / 255 << shift; };
        return alpha << 24 | part(16) | part(8) | part(0);
    }

    // colour times share, for the light and the shaded edge of a bar.
    uint32_t Shade(uint32_t colour, double share)
    {
        const auto part = [&](int shift) { return static_cast<uint32_t>(std::min(255.0, (colour >> shift & 0xFF) * share)) << shift; };
        return part(16) | part(8) | part(0);
    }

    struct Canvas {
        const std::vector<RECT>& clips;
        text::Overlay& out;
        RECT& drawn;

        // cover is the paint's share of each pixel of r, row by row.
        void Cover(const RECT& r, const std::vector<uint8_t>& cover, uint32_t colour, uint32_t alpha) const
        {
            const size_t wide = static_cast<size_t>(r.right - r.left);
            for (const RECT& clip : clips) {
                const RECT part = Cut(r, clip);
                if (IsEmpty(part))
                    continue;
                for (LONG y = part.top; y < part.bottom; y++) {
                    uint32_t* const row = out.pixels.data() + static_cast<ptrdiff_t>(y) * out.width;
                    const uint8_t* const from = cover.data() + static_cast<size_t>(y - r.top) * wide;
                    for (LONG x = part.left; x < part.right; x++) {
                        if (const uint32_t share = from[x - r.left]; share != 0)
                            row[x] = text::Over(Paint(colour, share * alpha / 255), row[x]);
                    }
                }
                Touched(part);
            }
        }

        void Touched(const RECT& part) const
        {
            drawn = IsEmpty(drawn) ? part : RECT { std::min(drawn.left, part.left), std::min(drawn.top, part.top), std::max(drawn.right, part.right), std::max(drawn.bottom, part.bottom) };
        }

        void Fill(const RECT& r, uint32_t paint) const
        {
            for (const RECT& clip : clips) {
                const RECT part = Cut(r, clip);
                if (IsEmpty(part))
                    continue;
                for (LONG y = part.top; y < part.bottom; y++) {
                    uint32_t* const row = out.pixels.data() + static_cast<ptrdiff_t>(y) * out.width;
                    for (LONG x = part.left; x < part.right; x++)
                        row[x] = text::Over(paint, row[x]);
                }
                Touched(part);
            }
        }
    };

    // The pixels of r whose middle is inside the points' edge.
    std::vector<uint8_t> Inside(const std::vector<smooth_line::Point>& points, const RECT& r)
    {
        const size_t wide = static_cast<size_t>(r.right - r.left);
        std::vector<uint8_t> cover(wide * static_cast<size_t>(r.bottom - r.top));
        std::vector<double> crossings;
        for (LONG y = r.top; y < r.bottom; y++) {
            const double middle = y + 0.5;
            crossings.clear();
            for (size_t i = 0; i < points.size(); i++) {
                const smooth_line::Point& a = points[i];
                const smooth_line::Point& b = points[(i + 1) % points.size()];
                if ((a.y <= middle) != (b.y <= middle))
                    crossings.push_back(a.x + (middle - a.y) / (b.y - a.y) * (b.x - a.x));
            }
            std::sort(crossings.begin(), crossings.end());
            uint8_t* const row = cover.data() + static_cast<size_t>(y - r.top) * wide;
            for (size_t i = 0; i + 1 < crossings.size(); i += 2) {
                const LONG from = static_cast<LONG>(std::ceil(std::clamp<double>(crossings[i] - 0.5, r.left, r.right)));
                const LONG to = static_cast<LONG>(std::ceil(std::clamp<double>(crossings[i + 1] - 0.5, r.left, r.right)));
                std::fill(row + (from - r.left), row + (to - r.left), static_cast<uint8_t>(255));
            }
        }
        return cover;
    }

    void DrawStroke(const Stroke& stroke, const Place& place, const Canvas& canvas)
    {
        std::vector<smooth_line::Point> points;
        for (const smooth_line::Point& p : stroke.points)
            points.push_back({ place.left + p.x * place.sx, place.top + p.y * place.sy });
        smooth_line::Path path;
        smooth_line::AddLines(points, stroke.closed, &path);
        const double thickness = stroke.thickness * place.unit;
        RECT seen = {};
        for (const RECT& clip : canvas.clips)
            seen = IsEmpty(seen) ? clip : RECT { std::min(seen.left, clip.left), std::min(seen.top, clip.top), std::max(seen.right, clip.right), std::max(seen.bottom, clip.bottom) };
        const RECT r = Cut(smooth_line::Bounds(path, thickness), seen);
        if (path.empty() || IsEmpty(r))
            return;
        if (stroke.closed && stroke.inside != 0)
            canvas.Cover(r, Inside(points, r), stroke.colour, stroke.inside);
        canvas.Cover(r, smooth_line::Cover(path, thickness, r, 1), stroke.colour, stroke.alpha);
    }

    void DrawBar(const Bar& bar, const Place& place, const Canvas& canvas)
    {
        // Whole pixels, so that the edges are sharp: a frame around a strip.
        const LONG edge = std::max<LONG>(1, Whole(place.unit / 2));
        const LONG tall = std::max<LONG>(3, Whole(place.unit * 2.5));
        const LONG wide = std::max<LONG>(12, Whole(bar.width * place.sx));
        const LONG left = Whole(place.left + bar.x * place.sx - wide / 2.0);
        const LONG bottom = Whole(place.top + bar.y * place.sy);
        const LONG top = bottom - tall;
        canvas.Fill({ left - edge, top - edge, left + wide + edge, bottom + edge }, Paint(0x0A0A0A, 190));

        const LONG end = left + std::clamp<LONG>(Whole(wide * bar.filled), bar.filled > 0 ? 1 : 0, wide);
        const LONG light = std::max<LONG>(1, tall / 3);
        canvas.Fill({ left, top, end, top + light }, Paint(Shade(bar.colour, 1.25), 255));
        canvas.Fill({ left, top + light, end, bottom - light }, Paint(bar.colour, 255));
        canvas.Fill({ left, bottom - light, end, bottom }, Paint(Shade(bar.colour, 0.72), 255));
        const LONG gap = std::max<LONG>(1, Whole(place.unit / 2));
        for (int i = 1; i < bar.pieces; i++) {
            const LONG at = left + Whole(static_cast<double>(wide) * i / bar.pieces) - gap / 2;
            if (at < end)
                canvas.Fill({ at, top, at + gap, bottom }, Paint(0x0A0A0A, 255));
        }
    }

}

void Draw(const Scene& scene, const Place& place, const std::vector<RECT>& clips, text::Overlay* out, RECT* drawn)
{
    const Canvas canvas { clips, *out, *drawn };
    for (const Stroke& stroke : scene.strokes)
        DrawStroke(stroke, place, canvas);
    for (const Bar& bar : scene.bars)
        DrawBar(bar, place, canvas);
}

}
