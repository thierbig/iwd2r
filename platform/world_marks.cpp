#define NOMINMAX
#include "platform/world_marks.h"

#include "platform/parallel.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <utility>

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

        // What the clips reach.
        RECT Seen() const
        {
            RECT seen = {};
            for (const RECT& clip : clips)
                seen = IsEmpty(seen) ? clip : RECT { std::min(seen.left, clip.left), std::min(seen.top, clip.top), std::max(seen.right, clip.right), std::max(seen.bottom, clip.bottom) };
            return seen;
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
        const RECT r = Cut(smooth_line::Bounds(path, thickness), canvas.Seen());
        if (path.empty() || IsEmpty(r))
            return;
        if (stroke.closed && stroke.inside != 0)
            canvas.Cover(r, Inside(points, r), stroke.colour, stroke.inside);
        canvas.Cover(r, smooth_line::Cover(path, thickness, r, 1), stroke.colour, stroke.alpha);
    }

    // What share of the output's pixels somebody in front of order has.
    class Front {
    public:
        Front(const Covers& covers, uint16_t order, const Place& place)
            : m_covers(covers)
            , m_order(order)
            , m_place(place)
        {
        }
        float At(LONG x, LONG y) const
        {
            if (m_covers.order.empty())
                return 0;
            const float u = static_cast<float>((x + 0.5 - m_place.left) / m_place.sx - 0.5);
            const float v = static_cast<float>((y + 0.5 - m_place.top) / m_place.sy - 0.5);
            const int ix = static_cast<int>(std::floor(u));
            const int iy = static_cast<int>(std::floor(v));
            const float fx = u - static_cast<float>(ix);
            const float fy = v - static_cast<float>(iy);
            return (Is(ix, iy) * (1 - fx) + Is(ix + 1, iy) * fx) * (1 - fy) + (Is(ix, iy + 1) * (1 - fx) + Is(ix + 1, iy + 1) * fx) * fy;
        }

    private:
        float Is(int x, int y) const
        {
            if (x < 0 || y < 0 || x >= m_covers.width || y >= m_covers.height)
                return 0;
            return m_covers.order[static_cast<size_t>(y) * static_cast<size_t>(m_covers.width) + static_cast<size_t>(x)] > m_order ? 1.0f : 0.0f;
        }
        const Covers& m_covers;
        uint16_t m_order;
        const Place& m_place;
    };

    // The shape on the output's pixels of r: halo's finer pixels, smoothed where
    // one takes several of the output's.
    void Shape(const Halo& halo, const Covers& covers, const Place& place, const RECT& r, std::vector<float>* out)
    {
        const int f = halo.factor;
        const int w = (halo.rect.right - halo.rect.left) * f;
        const int h = (halo.rect.bottom - halo.rect.top) * f;
        thread_local std::vector<float> own;
        own.assign(static_cast<size_t>(w) * static_cast<size_t>(h), 0);
        for (int y = 0; y < h; y++) {
            const int row = halo.rect.top + y / f;
            for (int x = 0; x < w; x++) {
                const size_t i = static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x);
                if (halo.cover[i] == 0)
                    continue;
                const size_t at = static_cast<size_t>(row) * static_cast<size_t>(covers.width) + static_cast<size_t>(halo.rect.left + x / f);
                if (at >= covers.order.size() || covers.order[at] <= halo.order)
                    own[i] = static_cast<float>(halo.cover[i]) / 255;
            }
        }
        const double cellX = place.sx / f;
        const double cellY = place.sy / f;
        if (cellX > 1.2) {
            // The stairs of its pixels become slopes.
            thread_local std::vector<float> soft;
            for (const size_t step : { size_t { 1 }, static_cast<size_t>(w) }) {
                soft = own;
                for (size_t i = step; i + step < own.size(); i++)
                    own[i] = (soft[i - step] + 2 * soft[i] + soft[i + step]) / 4;
            }
        }
        const float gain = static_cast<float>(std::max(1.0, cellX));
        const auto cell = [&](int x, int y) { return x < 0 || y < 0 || x >= w || y >= h ? 0.0f : own[static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x)]; };
        const size_t wide = static_cast<size_t>(r.right - r.left);
        out->assign(wide * static_cast<size_t>(r.bottom - r.top), 0);
        for (LONG y = r.top; y < r.bottom; y++) {
            const float v = static_cast<float>((y + 0.5 - place.top) / cellY - halo.rect.top * f - 0.5);
            const int iy = static_cast<int>(std::floor(v));
            const float fy = v - static_cast<float>(iy);
            if (iy < -1 || iy >= h)
                continue;
            for (LONG x = r.left; x < r.right; x++) {
                const float u = static_cast<float>((x + 0.5 - place.left) / cellX - halo.rect.left * f - 0.5);
                const int ix = static_cast<int>(std::floor(u));
                if (ix < -1 || ix >= w)
                    continue;
                const float fx = u - static_cast<float>(ix);
                const float share = (cell(ix, iy) * (1 - fx) + cell(ix + 1, iy) * fx) * (1 - fy) + (cell(ix, iy + 1) * (1 - fx) + cell(ix + 1, iy + 1) * fx) * fy;
                (*out)[static_cast<size_t>(y - r.top) * wide + static_cast<size_t>(x - r.left)] = std::clamp((share - 0.5f) * gain + 0.5f, 0.0f, 1.0f);
            }
        }
    }

    // A halo on the output's pixels of rect.
    struct Drawn {
        RECT rect = {};
        std::vector<uint8_t> cover;
    };

    Drawn DrawHalo(const Halo& halo, const Covers& covers, const Place& place, const RECT& seen)
    {
        const double thickness = std::max(1.0, halo.thickness * place.unit);
        const LONG more = static_cast<LONG>(std::ceil(thickness)) + 2;
        const RECT r = Cut({ Whole(place.left + halo.rect.left * place.sx) - more, Whole(place.top + halo.rect.top * place.sy) - more,
                               Whole(place.left + halo.rect.right * place.sx) + more, Whole(place.top + halo.rect.bottom * place.sy) + more },
            seen);
        if (IsEmpty(r))
            return {};
        thread_local std::vector<float> shape;
        Shape(halo, covers, place, r, &shape);

        // For each pixel the nearest one of the shape, in two passes.
        struct Step {
            int16_t x;
            int16_t y;
        };
        static constexpr Step kFar { 200, 200 };
        thread_local std::vector<Step> steps;
        const int w = r.right - r.left;
        const int h = r.bottom - r.top;
        steps.assign(shape.size(), kFar);
        for (size_t i = 0; i < shape.size(); i++) {
            if (shape[i] >= 0.5f)
                steps[i] = { 0, 0 };
        }
        const auto reach = [&](int x, int y, int dx, int dy) {
            const int fromX = x + dx;
            const int fromY = y + dy;
            if (fromX < 0 || fromY < 0 || fromX >= w || fromY >= h)
                return;
            const Step& from = steps[static_cast<size_t>(fromY) * static_cast<size_t>(w) + static_cast<size_t>(fromX)];
            if (from.x == kFar.x)
                return;
            Step& own = steps[static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x)];
            const int nx = from.x + dx;
            const int ny = from.y + dy;
            if (nx * nx + ny * ny < own.x * own.x + own.y * own.y)
                own = { static_cast<int16_t>(nx), static_cast<int16_t>(ny) };
        };
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                reach(x, y, -1, 0);
                reach(x, y, -1, -1);
                reach(x, y, 0, -1);
                reach(x, y, 1, -1);
            }
            for (int x = w - 1; x >= 0; x--)
                reach(x, y, 1, 0);
        }
        for (int y = h - 1; y >= 0; y--) {
            for (int x = w - 1; x >= 0; x--) {
                reach(x, y, 1, 0);
                reach(x, y, 1, 1);
                reach(x, y, 0, 1);
                reach(x, y, -1, 1);
            }
            for (int x = 0; x < w; x++)
                reach(x, y, -1, 0);
        }

        std::vector<uint8_t> cover(shape.size(), 0);
        const Front front(covers, halo.order, place);
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                const size_t i = static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x);
                const Step& step = steps[i];
                if (step.x == kFar.x || shape[i] >= 1)
                    continue;
                float share = 1 - shape[i];
                if (step.x != 0 || step.y != 0) {
                    const float edge = shape[static_cast<size_t>(y + step.y) * static_cast<size_t>(w) + static_cast<size_t>(x + step.x)] - 0.5f;
                    const float off = std::sqrt(static_cast<float>(step.x * step.x + step.y * step.y)) - edge;
                    share = std::clamp(static_cast<float>(thickness) + 0.5f - off, 0.0f, share);
                }
                if (share > 0)
                    cover[i] = static_cast<uint8_t>(share * (1 - front.At(r.left + x, r.top + y)) * 255 + 0.5f);
            }
        }
        return { r, std::move(cover) };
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
    std::vector<Drawn> halos(scene.halos.size());
    const RECT seen = canvas.Seen();
    parallel::For(static_cast<int>(halos.size()), [&](int i) { halos[static_cast<size_t>(i)] = DrawHalo(scene.halos[static_cast<size_t>(i)], scene.covers, place, seen); });
    for (size_t i = 0; i < halos.size(); i++) {
        if (!IsEmpty(halos[i].rect))
            canvas.Cover(halos[i].rect, halos[i].cover, scene.halos[i].colour, scene.halos[i].alpha);
    }
    for (const Stroke& stroke : scene.strokes)
        DrawStroke(stroke, place, canvas);
    for (const Bar& bar : scene.bars)
        DrawBar(bar, place, canvas);
}

}
