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

}

bool Needed(const std::vector<pack::Cell>& cells)
{
    return std::any_of(cells.begin(), cells.end(),
        [](const pack::Cell& c) { return ByBrightness(c.blend) || (c.blend == pack::Blend::Translucent && c.pixels == nullptr); });
}

uint32_t Picture::Over(uint32_t ground, uint32_t pixel) const
{
    const uint32_t r = pixel >> 16 & 0xFF;
    const uint32_t g = pixel >> 8 & 0xFF;
    const uint32_t b = pixel & 0xFF;
    const uint32_t gr = ground >> 16 & 0xFF;
    const uint32_t gg = ground >> 8 & 0xFF;
    const uint32_t gb = ground & 0xFF;
    switch (blend) {
    case pack::Blend::Glow: {
        // CVidCell::sub_7D1190: dark colours are not drawn, bright ones are
        // drawn as they are, the rest by their brightness and only over ground
        // that is no brighter.
        const uint32_t sum = r + g + b;
        if (sum <= 0x81)
            return ground & kRgb;
        if (sum >= 0x28C)
            return pixel & kRgb;
        const uint32_t alpha = sum * 0x2A >> 7;
        if (alpha < (gr >> 3) + (gg >> 3) + (gb >> 3))
            return ground & kRgb;
        const uint32_t rest = alpha ^ 0xFF;
        return (r * alpha + gr * rest) >> 8 << 16 | (g * alpha + gg * rest) >> 8 << 8 | (b * alpha + gb * rest) >> 8;
    }
    case pack::Blend::Brightest: // CVidCell::Blt8To32Brightest
        if (skipDark && (pixel & 0xF0F0F0) == 0)
            return ground & kRgb;
        return std::max(r, gr) << 16 | std::max(g, gg) << 8 | std::max(b, gb);
    default: {
        const uint32_t cover = pixel >> 24;
        if (cover == 0)
            return ground & kRgb;
        const uint32_t mine = blend == pack::Blend::Translucent ? static_cast<uint32_t>(256 - trans) : 256u;
        const uint32_t keep = 256 - ((cover + (cover >> 7)) * mine >> 8);
        const auto one = [&](uint32_t c, uint32_t under) { return std::min<uint32_t>(255u, (c * mine + under * keep) >> 8); };
        return one(r, gr) << 16 | one(g, gg) << 8 | one(b, gb);
    }
    }
}

std::vector<Picture> Pictures(const std::vector<pack::Cell>& cells, const View& view, int factor)
{
    std::vector<Picture> out;
    for (const pack::Cell& c : cells) {
        if (!Whole(c))
            continue;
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
    for (const pack::Cell& c : cells) {
        if (!Whole(c))
            continue;
        const Picture p = Place(c, view, 1, c.x - c.frame.centerX1, c.y - c.frame.centerY1, c.frame.width1, c.frame.height1,
            std::make_shared<const std::vector<uint32_t>>(FromOriginal(c)));
        for (int y = std::max(p.top, 0); y < std::min(p.top + p.height, view.height); y++) {
            uint32_t* const row = out.data() + static_cast<size_t>(y) * static_cast<size_t>(view.width);
            for (int x = std::max(p.left, 0); x < std::min(p.left + p.width, view.width); x++) {
                const uint32_t pixel = p.At(x, y);
                if (pixel != 0)
                    row[x] = p.Over(row[x], pixel);
            }
        }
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

std::vector<int16_t> EnlargeChange(const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int w, int h, int factor)
{
    const size_t n = static_cast<size_t>(w) * static_cast<size_t>(h);
    std::vector<float> in(n * 4);
    for (size_t i = 0; i < n; i++) {
        for (size_t c = 0; c < 3; c++)
            in[i * 4 + c] = static_cast<float>(static_cast<int>(after[i] >> (8 * c) & 0xFF) - static_cast<int>(before[i] >> (8 * c) & 0xFF));
    }
    const size_t across = static_cast<size_t>(w) * static_cast<size_t>(factor);
    std::vector<int16_t> out(across * static_cast<size_t>(h) * static_cast<size_t>(factor) * 3);
    Curve(in, w, h, factor, 0, [&](int y, const std::vector<float>& row) {
        int16_t* const o = out.data() + static_cast<size_t>(y) * across * 3;
        for (size_t x = 0; x < across; x++) {
            for (size_t c = 0; c < 3; c++)
                o[x * 3 + c] = static_cast<int16_t>(std::lround(row[x * 4 + 2 - c]));
        }
    });
    return out;
}

size_t Held() { return g_bytes; }

}
