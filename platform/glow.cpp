#define NOMINMAX
#include "platform/glow.h"

#include "platform/sprite_layer.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <list>
#include <map>
#include <tuple>
#include <utility>

namespace platform::glow {

namespace pack = platform::creature_pack;

namespace {

    const size_t kPictureBytes = size_t { 64 } << 20;
    const uint32_t kRgb = 0x00FFFFFF;

    using Pixels = std::shared_ptr<const std::vector<uint32_t>>;
    using Key = std::tuple<uint64_t, uint64_t, int, int>; // image, palette, blend, factor
    struct Entry {
        Pixels pixels;
        std::list<Key>::iterator used;
    };
    std::map<Key, Entry> g_pictures;
    std::list<Key> g_used; // most recent first
    size_t g_bytes = 0;

    uint64_t Hash(const void* data, size_t bytes, uint64_t seed)
    {
        const uint8_t* p = static_cast<const uint8_t*>(data);
        uint64_t h = seed ^ bytes;
        const auto add = [&h](uint64_t v) {
            h = (h ^ v) * 0x9E3779B97F4A7C15ull;
            h ^= h >> 29;
        };
        for (; bytes >= 8; bytes -= 8, p += 8) {
            uint64_t v;
            std::memcpy(&v, p, 8);
            add(v);
        }
        uint64_t rest = 0;
        for (size_t i = 0; i < bytes; i++)
            rest |= static_cast<uint64_t>(p[i]) << (8 * i);
        add(rest);
        return h;
    }

    bool ByBrightness(pack::Blend blend) { return blend == pack::Blend::Glow || blend == pack::Blend::Brightest; }

    // What each index puts down, as Picture has it. The brightness blends draw
    // the transparent colour of the FX surface like any other.
    std::array<uint32_t, 256> Colours(const pack::Cell& cell, uint8_t transparent)
    {
        std::array<uint32_t, 256> out {};
        for (size_t i = 0; i < out.size() && i < cell.palette.size(); i++) {
            const uint32_t rgb = cell.palette[i] & kRgb;
            if (i == transparent || (!ByBrightness(cell.blend) && rgb == (cell.key & kRgb)))
                out[i] = 0;
            else if (cell.blend == pack::Blend::ClearShadow && i == 1)
                out[i] = 0x7F000000;
            else
                out[i] = 0xFF000000 | rgb;
        }
        return out;
    }

    // share of 225 of it.
    uint32_t Part(uint32_t a, uint32_t ofA, uint32_t b, uint32_t ofB)
    {
        uint32_t out = 0;
        for (int shift = 0; shift < 32; shift += 8)
            out |= ((a >> shift & 0xFF) * ofA + (b >> shift & 0xFF) * ofB + 112) / 225 << shift;
        return out;
    }

    // The pack's image as colours, at the pack's scale.
    std::vector<uint32_t> FromPack(const pack::Cell& cell)
    {
        const std::array<uint32_t, 256> colour = Colours(cell, cell.packTransparent);
        const size_t n = static_cast<size_t>(cell.frame.width) * static_cast<size_t>(cell.frame.height);
        const uint8_t* const p = cell.pixels->data();
        std::vector<uint32_t> out(n);
        for (size_t i = 0; i < n; i++) {
            if (!cell.mixed) {
                out[i] = colour[p[i]];
                continue;
            }
            const uint32_t cover = p[2 * n + i] >> 4;
            const uint32_t share = p[2 * n + i] & 15;
            if (cover != 0)
                out[i] = Part(colour[p[i]], cover * (15 - share), colour[p[n + i]], cover * share);
        }
        return out;
    }

    // n x n squares averaged. width and height are multiples of n in any file
    // of the pack; what is left over is dropped.
    std::vector<uint32_t> Shrink(const std::vector<uint32_t>& in, int width, int height, int n)
    {
        const int w = width / n;
        const int h = height / n;
        std::vector<uint32_t> out(static_cast<size_t>(w) * static_cast<size_t>(h));
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                std::array<uint32_t, 4> sum {};
                for (int i = 0; i < n * n; i++) {
                    const uint32_t v = in[static_cast<size_t>(y * n + i / n) * static_cast<size_t>(width) + static_cast<size_t>(x * n + i % n)];
                    for (size_t c = 0; c < 4; c++)
                        sum[c] += v >> (8 * c) & 0xFF;
                }
                uint32_t v = 0;
                for (size_t c = 0; c < 4; c++)
                    v |= (sum[c] + static_cast<uint32_t>(n * n) / 2) / static_cast<uint32_t>(n * n) << (8 * c);
                out[static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x)] = v;
            }
        }
        return out;
    }

    // Mitchell and Netravali's cubic (B = C = 1/3).
    float Cubic(float x)
    {
        x = std::fabs(x);
        if (x < 1.0f)
            return (7.0f * x * x * x - 12.0f * x * x + 16.0f / 3.0f) / 6.0f;
        if (x < 2.0f)
            return (-7.0f / 3.0f * x * x * x + 12.0f * x * x - 20.0f * x + 32.0f / 3.0f) / 6.0f;
        return 0.0f;
    }

    // For finer pixel k of a pixel: the first of the four pixels it is made of,
    // less that pixel, and their weights.
    struct Taps {
        int first = 0;
        std::array<float, 4> weight {};
    };
    std::vector<Taps> TapsFor(int factor)
    {
        std::vector<Taps> out(static_cast<size_t>(factor));
        for (int k = 0; k < factor; k++) {
            Taps& t = out[static_cast<size_t>(k)];
            const float at = (static_cast<float>(k) + 0.5f) / static_cast<float>(factor) - 0.5f;
            t.first = static_cast<int>(std::floor(at)) - 1;
            for (int i = 0; i < 4; i++)
                t.weight[static_cast<size_t>(i)] = Cubic(at - static_cast<float>(t.first + i));
        }
        return out;
    }

    // Four numbers a pixel, w x h; put gets each row of the result, outW x
    // factor pixels. The result begins margin pixels outside.
    template <typename Put>
    void Curve(const std::vector<float>& in, int w, int h, int factor, int margin, const Put& put)
    {
        const std::vector<Taps> taps = TapsFor(factor);
        const int pad = margin + 2;
        const size_t across = static_cast<size_t>(w + 2 * pad) * 4;
        std::vector<float> column(across);
        std::vector<float> row(static_cast<size_t>(w + 2 * margin) * static_cast<size_t>(factor) * 4);
        for (int y = -margin; y < h + margin; y++) {
            for (int sy = 0; sy < factor; sy++) {
                std::fill(column.begin(), column.end(), 0.0f);
                const Taps& v = taps[static_cast<size_t>(sy)];
                for (int i = 0; i < 4; i++) {
                    const int from = y + v.first + i;
                    if (from < 0 || from >= h)
                        continue;
                    const float weight = v.weight[static_cast<size_t>(i)];
                    const float* const src = in.data() + static_cast<size_t>(from) * static_cast<size_t>(w) * 4;
                    float* const dst = column.data() + static_cast<size_t>(pad) * 4;
                    for (size_t x = 0; x < static_cast<size_t>(w) * 4; x++)
                        dst[x] += weight * src[x];
                }
                float* o = row.data();
                for (int x = -margin; x < w + margin; x++) {
                    for (const Taps& t : taps) {
                        const float* const src = column.data() + static_cast<size_t>(x + t.first + pad) * 4;
                        for (size_t c = 0; c < 4; c++)
                            o[c] = t.weight[0] * src[c] + t.weight[1] * src[4 + c] + t.weight[2] * src[8 + c] + t.weight[3] * src[12 + c];
                        o += 4;
                    }
                }
                put((y + margin) * factor + sy, row);
            }
        }
    }

    // The game's own frame without soft edges, for what is drawn as it is
    // (a projectile's shadow) in one drawing with a glow.
    std::vector<uint32_t> Hard(const std::vector<uint32_t>& pixels, int w, int h, int factor)
    {
        std::vector<uint32_t> padded(static_cast<size_t>(w + 2) * static_cast<size_t>(h + 2));
        for (int y = 0; y < h; y++)
            std::copy_n(pixels.begin() + static_cast<ptrdiff_t>(y) * w, w, padded.begin() + static_cast<ptrdiff_t>(y + 1) * (w + 2) + 1);
        int across = w + 2;
        int down = h + 2;
        for (; factor > 1; factor /= 2) {
            std::vector<uint32_t> twice;
            sprites::Epx(padded, across, down, &twice);
            padded.swap(twice);
            across *= 2;
            down *= 2;
        }
        return padded;
    }

    std::vector<uint32_t> FromOriginal(const pack::Cell& cell)
    {
        const std::array<uint32_t, 256> colour = Colours(cell, cell.transparent);
        std::vector<uint32_t> out(static_cast<size_t>(cell.frame.width1) * static_cast<size_t>(cell.frame.height1));
        for (size_t i = 0; i < out.size(); i++)
            out[i] = colour[cell.original[i]];
        return out;
    }

    bool Whole(const pack::Cell& c) { return c.original.size() >= static_cast<size_t>(c.frame.width1) * static_cast<size_t>(c.frame.height1); }

    bool InPack(const pack::Cell& c)
    {
        return c.pixels != nullptr && c.pixels->size() >= static_cast<size_t>(c.frame.width) * static_cast<size_t>(c.frame.height) * (c.mixed ? 3u : 1u);
    }

    std::vector<uint32_t> Make(const pack::Cell& cell, int factor)
    {
        if (!InPack(cell)) {
            const std::vector<uint32_t> own = FromOriginal(cell);
            const bool hard = cell.blend == pack::Blend::Plain || cell.blend == pack::Blend::ClearShadow;
            return hard ? Hard(own, cell.frame.width1, cell.frame.height1, factor) : Enlarge(own, cell.frame.width1, cell.frame.height1, factor);
        }
        std::vector<uint32_t> own = FromPack(cell);
        if (cell.scale > factor)
            return Shrink(own, cell.frame.width, cell.frame.height, cell.scale / factor);
        if (cell.scale == factor)
            return own;
        // Enlarge adds one of its pixels all around, which Pictures counts.
        return Enlarge(own, cell.frame.width, cell.frame.height, factor / cell.scale);
    }

    Pixels Kept(const pack::Cell& cell, int factor)
    {
        const uint64_t palette = Hash(cell.palette.data(), cell.palette.size() * sizeof(uint32_t), cell.key);
        const uint64_t image = InPack(cell)
            ? Hash(&cell.image, sizeof(cell.image), 1)
            : Hash(cell.original.data(), cell.original.size(), static_cast<uint64_t>(cell.frame.width1) << 32 | cell.transparent);
        const Key key { image, palette, static_cast<int>(cell.blend), factor };
        const auto known = g_pictures.find(key);
        if (known != g_pictures.end()) {
            g_used.splice(g_used.begin(), g_used, known->second.used);
            return known->second.pixels;
        }
        auto made = std::make_shared<const std::vector<uint32_t>>(Make(cell, factor));
        g_used.push_front(key);
        g_bytes += made->size() * sizeof(uint32_t);
        g_pictures.emplace(key, Entry { made, g_used.begin() });
        while (g_bytes > kPictureBytes && g_used.size() > 1) {
            const auto last = g_pictures.find(g_used.back());
            g_bytes -= last->second.pixels->size() * sizeof(uint32_t);
            g_pictures.erase(last);
            g_used.pop_back();
        }
        return made;
    }

    // corner and size are the picture's in the FX rectangle, in pixels of
    // factor to one of the game's.
    Picture Place(const pack::Cell& cell, const View& view, int factor, int left, int top, int width, int height, Pixels pixels)
    {
        Picture p;
        left -= view.left * factor;
        top -= view.top * factor;
        p.left = view.mirrorX ? view.width * factor - left - width : left;
        p.top = view.mirrorY ? view.height * factor - top - height : top;
        p.width = width;
        p.height = height;
        p.mirrorX = view.mirrorX;
        p.mirrorY = view.mirrorY;
        p.blend = cell.blend;
        p.trans = std::clamp(cell.trans, 0, 256);
        p.skipDark = cell.skipDark;
        p.pixels = std::move(pixels);
        return p;
    }

    // Twice the size, linearly, with one more pixel on every side.
    std::vector<uint32_t> Twice(const std::vector<uint32_t>& pixels, int w, int h)
    {
        const size_t across = static_cast<size_t>(w) + 2;
        std::vector<uint32_t> out(across * 2 * (static_cast<size_t>(h) + 2) * 2);
        std::vector<uint32_t> rows[2] = { std::vector<uint32_t>(across + 1), std::vector<uint32_t>(across + 1) };
        // A quarter of a and three of b, in each of the four bytes.
        const auto mix = [](uint32_t a, uint32_t b) {
            const uint32_t even = ((a & 0xFF00FF) + (b & 0xFF00FF) * 3 + 0x20002) >> 2 & 0xFF00FF;
            const uint32_t odd = ((a >> 8 & 0xFF00FF) + (b >> 8 & 0xFF00FF) * 3 + 0x20002) >> 2 & 0xFF00FF;
            return odd << 8 | even;
        };
        // Row y of out lies between rows y / 2 - 1 and y / 2 (from -1) of pixels.
        const auto load = [&](int y, std::vector<uint32_t>* to) {
            std::fill(to->begin(), to->end(), 0);
            if (y >= 0 && y < h)
                std::copy_n(pixels.begin() + static_cast<ptrdiff_t>(y) * w, w, to->begin() + 1);
        };
        std::vector<uint32_t> line(across + 1);
        load(-1, &rows[0]);
        for (int y = 0; y <= h; y++) {
            load(y, &rows[1]);
            for (int lower = 0; lower < 2; lower++) {
                const uint32_t* const other = rows[lower == 0 ? 1 : 0].data();
                const uint32_t* const own = rows[lower].data();
                for (size_t x = 0; x < line.size(); x++)
                    line[x] = mix(other[x], own[x]);
                uint32_t* const o = out.data() + (static_cast<size_t>(y) * 2 + 1 + static_cast<size_t>(lower)) * across * 2;
                for (size_t x = 0; x + 1 < across; x++) {
                    o[x * 2 + 1] = mix(line[x + 1], line[x]);
                    o[x * 2 + 2] = mix(line[x], line[x + 1]);
                }
            }
            rows[0].swap(rows[1]);
        }
        return out;
    }

    // A cell between two pictures, as limbs are between two poses: both put
    // down plainly, and what comes of it blended as the cell is.
    Picture Between(const pack::Cell& cell, const limb_motion::Moving& moving, const View& view, int factor)
    {
        std::vector<pack::Cell> one { cell };
        std::vector<limb_motion::Moving> way { moving };
        way[0].tile = true;
        for (pack::Cell* const c : { &one[0], &way[0].first }) {
            if (!InPack(*c)) {
                // Made with one of the game's pixels more on every side.
                c->colours = Kept(*c, 2);
                c->scale = 2;
                c->frame.width = (c->frame.width1 + 2) * 2;
                c->frame.height = (c->frame.height1 + 2) * 2;
                c->frame.centerX = (c->frame.centerX1 + 1) * 2;
                c->frame.centerY = (c->frame.centerY1 + 1) * 2;
            }
            if (c->blend == pack::Blend::Translucent || ByBrightness(c->blend))
                c->blend = pack::Blend::Plain;
        }
        // The game's own frames hold no more than this; doubling is cheaper.
        const bool twice = factor == 4 && one[0].scale == 2 && way[0].first.scale == 2;
        const int more = twice ? 1 : 0; // so that the view's edge doubles as the rest
        const pack::Place place { view.left - more, view.top - more, view.width + 2 * more, view.height + 2 * more, view.mirrorX, view.mirrorY };
        const pack::Paints& paints = limb_motion::Paint(one, way, moving.at, twice ? 2 : factor, place);
        int left = paints.width;
        int right = 0;
        int top = static_cast<int>(paints.rows.size());
        int bottom = 0;
        for (int y = 0; y < static_cast<int>(paints.rows.size()); y++) {
            const pack::Paints::Span& s = paints.rows[static_cast<size_t>(y)];
            if (s.from >= s.to)
                continue;
            left = std::min(left, s.from);
            right = std::max(right, s.to);
            top = std::min(top, y);
            bottom = y + 1;
        }
        Picture p;
        p.left = left;
        p.top = top;
        p.width = std::max(0, right - left);
        p.height = std::max(0, bottom - top);
        p.blend = cell.blend;
        p.trans = std::clamp(cell.trans, 0, 256);
        p.skipDark = cell.skipDark;
        auto pixels = std::make_shared<std::vector<uint32_t>>(static_cast<size_t>(p.width) * static_cast<size_t>(p.height));
        for (int y = 0; y < p.height; y++) {
            const pack::Paints::Span& s = paints.rows[static_cast<size_t>(top + y)];
            const pack::Paint* const from = paints.at.data() + static_cast<size_t>(top + y) * static_cast<size_t>(paints.width);
            uint32_t* const to = pixels->data() + static_cast<size_t>(y) * static_cast<size_t>(p.width);
            const int shift = left;
            for (int x = s.from; x < s.to; x++) {
                const pack::Paint v = from[x];
                const auto level = [](uint32_t of256) { return std::min(of256, 255u); };
                to[x - shift] = level(256u - v.keep) << 24 | level((v.r + 128u) >> 8) << 16 | level((v.g + 128u) >> 8) << 8 | level((v.b + 128u) >> 8);
            }
        }
        if (twice && p.width > 0) {
            *pixels = Twice(*pixels, p.width, p.height);
            p.left = p.left * 2 - 2 - 4 * more;
            p.top = p.top * 2 - 2 - 4 * more;
            p.width = p.width * 2 + 4;
            p.height = p.height * 2 + 4;
        }
        p.pixels = std::move(pixels);
        return p;
    }

}

bool Needed(const std::vector<pack::Cell>& cells)
{
    return std::any_of(cells.begin(), cells.end(),
        [](const pack::Cell& c) { return ByBrightness(c.blend) || (c.blend == pack::Blend::Translucent && c.pixels == nullptr); });
}

const uint32_t* Picture::Row(int x, int y, int count, std::vector<uint32_t>* kept) const
{
    const int py = mirrorY ? height - 1 - (y - top) : y - top;
    const uint32_t* const row = pixels->data() + static_cast<size_t>(py) * static_cast<size_t>(width);
    if (!mirrorX)
        return row + (x - left);
    const uint32_t* const end = row + (width - (x - left));
    kept->resize(static_cast<size_t>(count));
    std::reverse_copy(end - count, end, kept->begin());
    return kept->data();
}

std::vector<Picture> Pictures(const std::vector<pack::Cell>& cells, const View& view, int factor, const std::vector<limb_motion::Moving>& moving)
{
    std::vector<Picture> out;
    for (size_t i = 0; i < cells.size(); i++) {
        if (!Whole(cells[i]))
            continue;
        const bool moves = !moving.empty() && moving[i].Moves();
        // Not set off yet, as in each of the game's own frames: the last one.
        const pack::Cell& c = moves && moving[i].at <= 0 ? moving[i].first : cells[i];
        if (moves && moving[i].at > 0) {
            out.push_back(Between(c, moving[i], view, factor));
            continue;
        }
        if (!InPack(c)) {
            out.push_back(Place(c, view, factor, (c.x - c.frame.centerX1 - 1) * factor, (c.y - c.frame.centerY1 - 1) * factor,
                (c.frame.width1 + 2) * factor, (c.frame.height1 + 2) * factor, Kept(c, factor)));
            continue;
        }
        if (c.scale >= factor) {
            const int n = c.scale / factor;
            out.push_back(Place(c, view, factor, c.x * factor - c.frame.centerX / n, c.y * factor - c.frame.centerY / n,
                c.frame.width / n, c.frame.height / n, Kept(c, factor)));
            continue;
        }
        const int up = factor / c.scale;
        out.push_back(Place(c, view, factor, c.x * factor - (c.frame.centerX + 1) * up, c.y * factor - (c.frame.centerY + 1) * up,
            (c.frame.width + 2) * up, (c.frame.height + 2) * up, Kept(c, factor)));
    }
    return out;
}

std::vector<uint32_t> Coarse(const std::vector<pack::Cell>& cells, const View& view, const std::vector<uint32_t>& ground)
{
    std::vector<uint32_t> out = ground;
    std::vector<uint32_t> kept;
    for (const pack::Cell& c : cells) {
        if (!Whole(c))
            continue;
        const Picture p = Place(c, view, 1, c.x - c.frame.centerX1, c.y - c.frame.centerY1, c.frame.width1, c.frame.height1,
            std::make_shared<const std::vector<uint32_t>>(FromOriginal(c)));
        const int from = std::max(p.left, 0);
        const int count = std::min(p.left + p.width, view.width) - from;
        if (count <= 0)
            continue;
        for (int y = std::max(p.top, 0); y < std::min(p.top + p.height, view.height); y++)
            pixel_rows::PutOver(out.data() + static_cast<size_t>(y) * static_cast<size_t>(view.width) + from, p.Row(from, y, count, &kept), static_cast<size_t>(count), p.Rule(), false);
    }
    return out;
}

std::vector<uint32_t> Enlarge(const std::vector<uint32_t>& pixels, int w, int h, int factor)
{
    std::vector<float> in(pixels.size() * 4);
    for (size_t i = 0; i < pixels.size(); i++) {
        for (size_t c = 0; c < 4; c++)
            in[i * 4 + c] = static_cast<float>(pixels[i] >> (8 * c) & 0xFF);
    }
    const size_t across = static_cast<size_t>(w + 2) * static_cast<size_t>(factor);
    std::vector<uint32_t> out(across * static_cast<size_t>(h + 2) * static_cast<size_t>(factor));
    Curve(in, w, h, factor, 1, [&](int y, const std::vector<float>& row) {
        uint32_t* const o = out.data() + static_cast<size_t>(y) * across;
        for (size_t x = 0; x < across; x++) {
            uint32_t v = 0;
            for (size_t c = 0; c < 4; c++)
                v |= static_cast<uint32_t>(std::clamp(row[x * 4 + c] + 0.5f, 0.0f, 255.0f)) << (8 * c);
            o[x] = v;
        }
    });
    return out;
}

void EnlargeChange(const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int w, int h, int factor, const PutChange& put)
{
    // As far as the curve reaches.
    constexpr int kReach = 2;
    // Four numbers a pixel and a margin of kReach: all 0 between two calls.
    static std::vector<float> change;
    static std::vector<uint8_t> changed;
    static std::vector<size_t> found; // in each row
    static std::vector<uint8_t> any; // in a column of the rows around
    static std::vector<uint8_t> reached;
    static std::vector<float> column;
    static std::vector<int16_t> block;
    const size_t width = static_cast<size_t>(w);
    const size_t height = static_cast<size_t>(h);
    const size_t f = static_cast<size_t>(factor);
    const size_t across = (width + 2 * kReach) * 4;
    const auto at = [&](size_t x, size_t y) { return (y + kReach) * across + (x + kReach) * 4; };
    change.resize(std::max(change.size(), across * (height + 2 * kReach)));
    changed.resize(width * height);
    found.resize(height);
    for (size_t y = 0; y < height; y++) {
        const size_t row = y * width;
        found[y] = pixel_rows::Differ(before.data() + row, after.data() + row, width, changed.data() + row);
        for (size_t x = 0; x < width && found[y] != 0; x++) {
            for (size_t c = 0; c < 3 && changed[row + x] != 0; c++)
                change[at(x, y) + c] = static_cast<float>(static_cast<int>(after[row + x] >> (8 * c) & 0xFF) - static_cast<int>(before[row + x] >> (8 * c) & 0xFF));
        }
    }

    const std::vector<Taps> taps = TapsFor(factor);
    any.resize(width + 2 * kReach);
    reached.resize(width);
    column.resize((width + 2 * kReach) * 4);
    block.resize(width * f * f * 4);
    for (size_t y = 0; y < height; y++) {
        const size_t top = y < kReach ? 0 : y - kReach;
        const size_t bottom = std::min(y + kReach + 1, height);
        if (std::all_of(found.begin() + static_cast<ptrdiff_t>(top), found.begin() + static_cast<ptrdiff_t>(bottom), [](size_t n) { return n == 0; }))
            continue;
        std::fill(any.begin(), any.end(), uint8_t { 0 });
        for (size_t row = top; row < bottom; row++) {
            const uint8_t* const of = changed.data() + row * width;
            uint8_t* const to = any.data() + kReach;
            for (size_t x = 0; x < width && found[row] != 0; x++)
                to[x] |= of[x];
        }
        const uint8_t* const beside = any.data();
        for (size_t x = 0; x < width; x++)
            reached[x] = beside[x] | beside[x + 1] | beside[x + 2] | beside[x + 3] | beside[x + 4];
        for (size_t from = 0; from < width; from++) {
            if (reached[from] == 0)
                continue;
            size_t to = from;
            while (to < width && reached[to] != 0)
                to++;
            const size_t count = to - from;
            for (size_t sy = 0; sy < f; sy++) {
                const float* const rows = change.data() + at(from, y) - kReach * 4 + static_cast<ptrdiff_t>(taps[sy].first) * static_cast<ptrdiff_t>(across);
                pixel_rows::CurveDown(column.data(), rows, across, taps[sy].weight.data(), count + 2 * kReach);
                for (size_t sx = 0; sx < f; sx++)
                    pixel_rows::CurveAcross(block.data() + (sy * f + sx) * 4, f * f, column.data() + (kReach + taps[sx].first) * 4, taps[sx].weight.data(), count);
            }
            for (size_t x = from; x < to; x++) {
                const int16_t* const add = block.data() + (x - from) * f * f * 4;
                if (changed[y * width + x] != 0 || std::any_of(add, add + f * f * 4, [](int16_t v) { return v != 0; }))
                    put(y * width + x, add);
            }
            from = to;
        }
    }

    for (size_t y = 0; y < height; y++) {
        if (found[y] != 0)
            std::fill_n(change.begin() + static_cast<ptrdiff_t>(at(0, y)), width * 4, 0.0f);
    }
}

size_t Held() { return g_bytes; }

}
