// The effects over the finer pixels (sprites::Layer's AddGlow and AddChange)
// against the first versions of both, written out here: not one pixel may
// differ, whatever the drawing, its size, its place, its clip and its flips.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/area_pack.h"
#include "platform/creature_pack.h"
#include "platform/glow.h"
#include "platform/map_layer.h"
#include "platform/pixel_rows.h"
#include "platform/sprite_layer.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <memory>
#include <random>
#include <vector>

namespace glow = platform::glow;
namespace map = platform::map_layer;
namespace pack = platform::creature_pack;
namespace rows = platform::pixel_rows;
using platform::sprites::Layer;

namespace {

const uint32_t kRgb = 0x00FFFFFF;

struct Dice {
    std::mt19937 engine;
    explicit Dice(uint32_t seed)
        : engine(seed)
    {
    }
    uint32_t operator()(uint32_t below) { return static_cast<uint32_t>(engine() % below); }
    int Between(int from, int to) { return from + static_cast<int>((*this)(static_cast<uint32_t>(to - from + 1))); }
    uint32_t Colour() { return static_cast<uint32_t>(engine()); }
    bool Often(uint32_t percent) { return (*this)(100) < percent; }
};

// --- the first versions

uint32_t MixPlain(uint32_t ground, uint32_t colour, uint32_t share)
{
    const uint32_t s = share + (share >> 7);
    const uint32_t rb = ((ground & 0x00FF00FF) * (256 - s) + (colour & 0x00FF00FF) * s) >> 8;
    const uint32_t g = ((ground & 0x0000FF00) * (256 - s) + (colour & 0x0000FF00) * s) >> 8;
    return (rb & 0x00FF00FF) | (g & 0x0000FF00);
}

uint32_t OverPlain(const glow::Picture& p, uint32_t ground, uint32_t pixel)
{
    const uint32_t r = pixel >> 16 & 0xFF;
    const uint32_t g = pixel >> 8 & 0xFF;
    const uint32_t b = pixel & 0xFF;
    const uint32_t gr = ground >> 16 & 0xFF;
    const uint32_t gg = ground >> 8 & 0xFF;
    const uint32_t gb = ground & 0xFF;
    switch (p.blend) {
    case pack::Blend::Glow: {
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
    case pack::Blend::Brightest:
        if (p.skipDark && (pixel & 0xF0F0F0) == 0)
            return ground & kRgb;
        return std::max(r, gr) << 16 | std::max(g, gg) << 8 | std::max(b, gb);
    default: {
        const uint32_t cover = pixel >> 24;
        if (cover == 0)
            return ground & kRgb;
        const uint32_t mine = p.blend == pack::Blend::Translucent ? static_cast<uint32_t>(256 - p.trans) : 256u;
        const uint32_t keep = 256 - ((cover + (cover >> 7)) * mine >> 8);
        const auto one = [&](uint32_t c, uint32_t under) { return std::min<uint32_t>(255u, (c * mine + under * keep) >> 8); };
        return one(r, gr) << 16 | one(g, gg) << 8 | one(b, gb);
    }
    }
}

float CubicPlain(float x)
{
    x = std::fabs(x);
    if (x < 1.0f)
        return (7.0f * x * x * x - 12.0f * x * x + 16.0f / 3.0f) / 6.0f;
    if (x < 2.0f)
        return (-7.0f / 3.0f * x * x * x + 12.0f * x * x - 20.0f * x + 32.0f / 3.0f) / 6.0f;
    return 0.0f;
}

// Red, green and blue of each finer pixel.
std::vector<int16_t> ChangePlain(const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, int w, int h, int factor)
{
    const size_t n = static_cast<size_t>(w) * static_cast<size_t>(h);
    std::vector<float> in(n * 4);
    for (size_t i = 0; i < n; i++) {
        for (size_t c = 0; c < 3; c++)
            in[i * 4 + c] = static_cast<float>(static_cast<int>(after[i] >> (8 * c) & 0xFF) - static_cast<int>(before[i] >> (8 * c) & 0xFF));
    }
    struct Taps {
        int first = 0;
        std::array<float, 4> weight {};
    };
    std::vector<Taps> taps(static_cast<size_t>(factor));
    for (int k = 0; k < factor; k++) {
        Taps& t = taps[static_cast<size_t>(k)];
        const float at = (static_cast<float>(k) + 0.5f) / static_cast<float>(factor) - 0.5f;
        t.first = static_cast<int>(std::floor(at)) - 1;
        for (int i = 0; i < 4; i++)
            t.weight[static_cast<size_t>(i)] = CubicPlain(at - static_cast<float>(t.first + i));
    }
    const size_t across = static_cast<size_t>(w) * static_cast<size_t>(factor);
    std::vector<int16_t> out(across * static_cast<size_t>(h) * static_cast<size_t>(factor) * 3);
    std::vector<float> column(static_cast<size_t>(w + 4) * 4);
    for (int y = 0; y < h; y++) {
        for (int sy = 0; sy < factor; sy++) {
            std::fill(column.begin(), column.end(), 0.0f);
            const Taps& v = taps[static_cast<size_t>(sy)];
            for (int i = 0; i < 4; i++) {
                const int from = y + v.first + i;
                if (from < 0 || from >= h)
                    continue;
                for (size_t x = 0; x < static_cast<size_t>(w) * 4; x++)
                    column[8 + x] += v.weight[static_cast<size_t>(i)] * in[static_cast<size_t>(from) * static_cast<size_t>(w) * 4 + x];
            }
            for (int x = 0; x < w * factor; x++) {
                const Taps& t = taps[static_cast<size_t>(x % factor)];
                const float* const src = column.data() + static_cast<size_t>(x / factor + t.first + 2) * 4;
                for (size_t c = 0; c < 3; c++) {
                    const float sum = t.weight[0] * src[c] + t.weight[1] * src[4 + c] + t.weight[2] * src[8 + c] + t.weight[3] * src[12 + c];
                    out[(static_cast<size_t>(y * factor + sy) * across + static_cast<size_t>(x)) * 3 + 2 - c] = static_cast<int16_t>(std::lround(sum));
                }
            }
        }
    }
    return out;
}

// sprites::Layer with the first AddGlow and AddChange.
struct FirstLayer {
    const map::Layer* under = nullptr;
    int f;
    int w;
    int h;
    std::vector<bool> stamped;
    std::vector<uint32_t> expected;
    std::vector<uint32_t> fine;

    FirstLayer(int factor, int frameW, int frameH)
        : f(factor)
        , w(frameW)
        , h(frameH)
        , stamped(static_cast<size_t>(w * h))
        , expected(static_cast<size_t>(w * h))
        , fine(static_cast<size_t>(w * h * f * f))
    {
    }

    bool Behind(size_t p, uint32_t was)
    {
        if (stamped[p] && expected[p] == was)
            return true;
        return under != nullptr && under->Under(static_cast<int>(p) % w, static_cast<int>(p) / w, was, fine.data() + p * static_cast<size_t>(f * f));
    }
    void Stamp(size_t p, uint32_t colour)
    {
        stamped[p] = true;
        expected[p] = colour;
    }

    void AddGlow(const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after, const std::vector<uint8_t>& visible, const std::vector<glow::Picture>& pictures)
    {
        const int rw = rect.right - rect.left;
        const int rh = rect.bottom - rect.top;
        const size_t cell = static_cast<size_t>(f * f);
        std::vector<uint8_t> state(before.size(), 0); // 1 flat, 2 fine, 3 drawn
        const auto at = [&](int x, int y) { return static_cast<size_t>((rect.top + y) * w + rect.left + x); };
        for (const glow::Picture& p : pictures) {
            for (int fy = 0; fy < rh; fy++) {
                for (int fx = 0; fx < rw; fx++) {
                    const size_t i = static_cast<size_t>(fy * rw + fx);
                    if (visible[i] != 1 && visible[i] != 3)
                        continue;
                    uint32_t* const o = fine.data() + at(fx, fy) * cell;
                    for (int s = 0; s < f * f; s++) {
                        const int sx = fx * f + s % f;
                        const int sy = fy * f + s / f;
                        if (sx < p.left || sx >= p.left + p.width || sy < p.top || sy >= p.top + p.height)
                            continue;
                        const uint32_t pixel = p.At(sx, sy);
                        if (pixel == 0)
                            continue;
                        if (state[i] == 0) {
                            const uint32_t was = before[i] & kRgb;
                            state[i] = Behind(at(fx, fy), was) ? 2 : 1;
                            if (state[i] == 1)
                                std::fill_n(o, cell, was);
                        }
                        const uint32_t whole = OverPlain(p, o[s], pixel);
                        if (whole != (o[s] & kRgb)) {
                            o[s] = visible[i] == 3 ? MixPlain(o[s], whole, 128) : whole;
                            state[i] = 3;
                        }
                    }
                }
            }
        }
        for (int y = 0; y < rh; y++) {
            for (int x = 0; x < rw; x++) {
                const size_t i = static_cast<size_t>(y * rw + x);
                const uint32_t was = before[i] & kRgb;
                const bool changed = was != (after[i] & kRgb) && (visible[i] == 1 || visible[i] == 3);
                if (changed && state[i] == 0 && !Behind(at(x, y), was))
                    std::fill_n(fine.data() + at(x, y) * cell, cell, was);
                if (state[i] == 3 || changed)
                    Stamp(at(x, y), after[i] & kRgb);
            }
        }
    }

    void AddChange(const RECT& rect, const std::vector<uint32_t>& before, const std::vector<uint32_t>& after)
    {
        const size_t rw = static_cast<size_t>(rect.right - rect.left);
        const size_t n = static_cast<size_t>(f);
        const size_t across = rw * n;
        const std::vector<int16_t> change = ChangePlain(before, after, static_cast<int>(rw), rect.bottom - rect.top, f);
        for (size_t i = 0; i < before.size(); i++) {
            const size_t x = i % rw;
            const size_t y = i / rw;
            const int16_t* const from = change.data() + (y * n * across + x * n) * 3;
            const uint32_t was = before[i] & kRgb;
            bool nothing = was == (after[i] & kRgb);
            for (size_t sy = 0; sy < n && nothing; sy++)
                nothing = std::all_of(from + sy * across * 3, from + sy * across * 3 + n * 3, [](int16_t v) { return v == 0; });
            if (nothing)
                continue;
            const size_t p = (static_cast<size_t>(rect.top) + y) * static_cast<size_t>(w) + static_cast<size_t>(rect.left) + x;
            const bool behind = Behind(p, was);
            uint32_t* const o = fine.data() + p * n * n;
            for (size_t s = 0; s < n * n; s++) {
                const int16_t* const add = from + (s / n * across + s % n) * 3;
                const uint32_t ground = behind ? o[s] : was;
                uint32_t v = 0;
                for (int c = 0; c < 3; c++)
                    v = v << 8 | static_cast<uint32_t>(std::clamp(static_cast<int>(ground >> (16 - 8 * c) & 0xFF) + add[c], 0, 255));
                o[s] = v;
            }
            Stamp(p, after[i] & kRgb);
        }
    }

    // As sprites::Layer::Picture, a finer pixel each.
    std::vector<uint32_t> Picture(const std::vector<uint32_t>& frame) const
    {
        const int across = w * f;
        std::vector<uint32_t> out(static_cast<size_t>(across * h * f));
        static const map::Layer none;
        (under != nullptr ? *under : none).Picture(frame.data(), w, h, w, { 0, 0, w, h }, f, out.data(), across);
        for (int p = 0; p < w * h; p++) {
            if (!stamped[static_cast<size_t>(p)] || (frame[static_cast<size_t>(p)] & kRgb) != expected[static_cast<size_t>(p)])
                continue;
            for (int s = 0; s < f * f; s++)
                out[static_cast<size_t>((p / w * f + s / f) * across + p % w * f + s % f)] = 0xFF000000u | fine[static_cast<size_t>(p * f * f + s)];
        }
        return out;
    }
};

// --- what is drawn

glow::Picture AnyPicture(Dice& dice, int across, int down)
{
    glow::Picture p;
    p.width = dice.Between(1, across + 12);
    p.height = dice.Between(1, down + 12);
    p.left = dice.Between(-p.width - 2, across + 2);
    p.top = dice.Between(-p.height - 2, down + 2);
    p.mirrorX = dice.Often(50);
    p.mirrorY = dice.Often(50);
    p.blend = static_cast<pack::Blend>(dice(5));
    p.trans = dice.Often(20) ? static_cast<int>(dice(2)) * 256 : dice.Between(0, 256);
    p.skipDark = dice.Often(50);
    std::vector<uint32_t> pixels(static_cast<size_t>(p.width * p.height));
    const uint32_t empty = dice(101);
    const uint32_t level = 1 + dice(255);
    for (uint32_t& pixel : pixels) {
        if (dice.Often(empty))
            continue;
        const uint32_t cover = dice.Often(50) ? 255u : dice(256);
        pixel = cover << 24 | dice(level + 1) << 16 | dice(level + 1) << 8 | dice(level + 1);
    }
    p.pixels = std::make_shared<const std::vector<uint32_t>>(std::move(pixels));
    return p;
}

}

TEST_CASE("The rows of the effects are those of the plain loops", "[blend][pixel_rows]")
{
    Dice dice(1);
    for (int round = 0; round < 20000; round++) {
        const size_t count = dice(40);
        const uint32_t level = 1 + dice(255);
        const auto shade = [&] { return dice(256) << 24 | dice(level + 1) << 16 | dice(level + 1) << 8 | dice(level + 1); };
        std::vector<uint32_t> ground(count);
        std::vector<uint32_t> pixels(count);
        for (size_t i = 0; i < count; i++) {
            ground[i] = shade();
            pixels[i] = dice.Often(20) ? 0u : dice.Often(10) ? ground[i]
                                                             : shade();
        }
        const rows::Rule rule { static_cast<pack::Blend>(round % 5), dice.Often(30) ? static_cast<int>(dice(2)) * 256 : dice.Between(0, 256), dice.Often(50) };
        const bool half = dice.Often(50);
        std::vector<uint32_t> fast = ground;
        std::vector<uint32_t> plain = ground;
        const bool changed = rows::PutOver(fast.data(), pixels.data(), count, rule, half);
        REQUIRE(changed == rows::plain::PutOver(plain.data(), pixels.data(), count, rule, half));
        REQUIRE(fast == plain);

        for (const int n : { 1, 2, 4 }) {
            const size_t size = static_cast<size_t>(n * n);
            const size_t cells = count / size;
            const size_t across = cells * static_cast<size_t>(n);
            std::vector<uint32_t> blocks(cells * size);
            std::vector<uint32_t> blocksPlain(cells * size);
            rows::Blocks(blocks.data(), pixels.data(), across, n, cells);
            rows::plain::Blocks(blocksPlain.data(), pixels.data(), across, n, cells);
            REQUIRE(blocks == blocksPlain);
            std::vector<uint8_t> showing(cells, 7);
            std::vector<uint8_t> showingPlain(cells, 7);
            rows::Showing(blocks.data(), cells, size, rule, showing.data());
            rows::plain::Showing(blocks.data(), cells, size, rule, showingPlain.data());
            REQUIRE(showing == showingPlain);
        }

        std::vector<uint8_t> differs(count, 7);
        std::vector<uint8_t> differsPlain(count, 7);
        REQUIRE(rows::Differ(ground.data(), pixels.data(), count, differs.data()) == rows::plain::Differ(ground.data(), pixels.data(), count, differsPlain.data()));
        REQUIRE(differs == differsPlain);

        std::vector<int16_t> add(count * 4);
        for (size_t i = 0; i < add.size(); i++)
            add[i] = static_cast<int16_t>(i % 4 == 3 ? 0 : dice.Between(-400, 400));
        rows::Add(fast.data(), add.data(), count);
        rows::plain::Add(plain.data(), add.data(), count);
        REQUIRE(fast == plain);
    }
}

TEST_CASE("Every brightness of a glow over every shade is the plain way's", "[blend][pixel_rows]")
{
    for (uint32_t bright = 0; bright < 766; bright++) {
        std::vector<uint32_t> ground(256);
        for (uint32_t i = 0; i < 256; i++)
            ground[i] = i * 0x010101;
        const uint32_t r = std::min(bright, 255u);
        const uint32_t g = std::min(bright - r, 255u);
        const std::vector<uint32_t> pixels(256, 0xFF000000u | r << 16 | g << 8 | (bright - r - g));
        std::vector<uint32_t> plain = ground;
        rows::PutOver(ground.data(), pixels.data(), 256, { pack::Blend::Glow, 0, false }, false);
        rows::plain::PutOver(plain.data(), pixels.data(), 256, { pack::Blend::Glow, 0, false }, false);
        REQUIRE(ground == plain);
    }
}

TEST_CASE("The rows of the curve round as the plain loops, halves too", "[blend][pixel_rows]")
{
    Dice dice(2);
    for (int round = 0; round < 5000; round++) {
        const size_t count = 1 + dice(20);
        std::array<float, 4> weights {};
        const bool exact = dice.Often(50);
        for (float& w : weights)
            w = static_cast<float>(dice.Between(-100, 300)) / 256.0f;
        if (exact)
            weights = { 0.0f, 1.0f, 0.0f, 0.0f };
        const size_t stride = (count + 3) * 4;
        std::vector<float> from(stride * 4);
        for (float& v : from) {
            v = static_cast<float>(dice.Between(-255, 255));
            if (exact)
                v = dice.Often(50) ? v + 0.5f : std::nextafter(v + 0.5f, dice.Often(50) ? -1000.0f : 1000.0f);
        }
        std::vector<float> down(stride);
        std::vector<float> downPlain(stride);
        rows::CurveDown(down.data(), from.data(), stride, weights.data(), count + 3);
        rows::plain::CurveDown(downPlain.data(), from.data(), stride, weights.data(), count + 3);
        REQUIRE(down == downPlain);
        std::vector<int16_t> across(count * 3 * 4, 9);
        std::vector<int16_t> acrossPlain(count * 3 * 4, 9);
        rows::CurveAcross(across.data(), 3, down.data(), weights.data(), count);
        rows::plain::CurveAcross(acrossPlain.data(), 3, down.data(), weights.data(), count);
        REQUIRE(across == acrossPlain);
    }
}

TEST_CASE("The curve rounds a negative half as in the original loop", "[blend][sprites]")
{
    // The 3x3 neighbourhood of seed 347, drawing 9, reduced to one channel.
    // Fusing the first product into the second moves -79.5 just above the tie.
    const std::vector<uint32_t> before { 0, 66, 2, 0, 104, 0, 0, 31, 13 };
    const std::vector<uint32_t> after { 23, 0, 0, 149, 0, 0, 26, 0, 0 };
    const auto reference = ChangePlain(before, after, 3, 3, 1);
    int centre = 0;
    glow::EnlargeChange(before, after, 3, 3, 1, [&](size_t i, const int16_t* add) {
        if (i == 4)
            centre = add[0];
    });
    REQUIRE(centre == -80);
    REQUIRE(centre == reference[4 * 3 + 2]); // ChangePlain stores RGB, add starts with blue.
}

TEST_CASE("Effects over the finer pixels are those of the first versions", "[blend][sprites]")
{
    size_t compared = 0;
    for (uint32_t seed = 1; seed <= 400; seed++) {
        Dice dice(seed);
        const int factor = 1 << dice(3);
        const int w = dice.Between(1, 90);
        const int h = dice.Between(1, 70);
        std::vector<uint32_t> frame(static_cast<size_t>(w * h));
        const uint32_t level = 1 + dice(255);
        for (uint32_t& pixel : frame)
            pixel = dice(256) << 24 | dice(level + 1) << 16 | dice(level + 1) << 8 | dice(level + 1);

        // Half of them stand on an HD map.
        map::Layer ground;
        Layer layer(factor);
        FirstLayer first(factor, w, h);
        if (dice.Often(50)) {
            map::Light light;
            for (int i = 0; i < 256; i++)
                light.r[static_cast<size_t>(i)] = light.g[static_cast<size_t>(i)] = light.b[static_cast<size_t>(i)] = static_cast<uint8_t>(i);
            auto tile = std::make_shared<platform::area_pack::Tile>();
            tile->pixels.resize(static_cast<size_t>(64 * 64 * factor * factor));
            for (uint32_t& pixel : tile->pixels)
                pixel = dice.Colour() & kRgb;
            std::vector<uint32_t> drawn(64 * 64);
            for (uint32_t& pixel : drawn)
                pixel = dice.Colour() & kRgb;
            for (int y = 0; y < std::min(h, 64); y++) {
                for (int x = 0; x < std::min(w, 64); x++)
                    frame[static_cast<size_t>(y * w + x)] = drawn[static_cast<size_t>(y * 64 + x)];
            }
            ground.SetFactor(factor);
            ground.BeginFrame(w, h, light);
            ground.Add(0, 0, { 0, 0, w, h }, drawn.data(), tile, frame.data(), w);
            layer.SetMap(&ground);
            first.under = &ground;
        }
        layer.BeginFrame();

        const int drawings = dice.Between(1, 12);
        std::vector<std::vector<uint32_t>> frames { frame };
        for (int d = 0; d < drawings; d++) {
            frames.push_back(frame);
            // Something else is drawn that brings back older colours.
            if (dice.Often(40)) {
                const std::vector<uint32_t>& old = frames[dice(static_cast<uint32_t>(frames.size()))];
                const uint32_t part = dice.Often(50) ? 100u : dice(101);
                for (size_t i = 0; i < frame.size(); i++)
                    frame[i] = dice.Often(part) ? old[i] : frame[i];
            }
            RECT rect {};
            rect.left = dice.Between(0, w - 1);
            rect.top = dice.Between(0, h - 1);
            rect.right = dice.Between(static_cast<int>(rect.left) + 1, w);
            rect.bottom = dice.Between(static_cast<int>(rect.top) + 1, h);
            const int rw = rect.right - rect.left;
            const int rh = rect.bottom - rect.top;
            const size_t count = static_cast<size_t>(rw * rh);
            std::vector<uint32_t> before(count);
            for (size_t i = 0; i < count; i++)
                before[i] = frame[static_cast<size_t>(rect.top + static_cast<int>(i) / rw) * static_cast<size_t>(w) + static_cast<size_t>(rect.left + static_cast<int>(i) % rw)];
            std::vector<uint32_t> after = before;
            // Now and then nothing, a few, or all.
            const uint32_t often = dice.Often(20) ? 0u : dice.Often(50) ? 2u
                                                                        : dice(101);
            for (uint32_t& pixel : after) {
                if (dice.Often(often))
                    pixel = dice.Colour();
            }
            if (dice.Often(50)) {
                layer.AddChange(w, h, rect, before, after);
                first.AddChange(rect, before, after);
            } else {
                std::vector<uint8_t> visible(count);
                const uint32_t most = dice.Often(30) ? 100u : dice(101);
                for (uint8_t& v : visible)
                    v = static_cast<uint8_t>(dice.Often(most) ? 1u : dice(4));
                std::vector<glow::Picture> pictures;
                for (uint32_t n = dice(6); n > 0; n--)
                    pictures.push_back(AnyPicture(dice, rw * factor, rh * factor));
                layer.AddGlow(w, h, rect, before, after, visible, pictures);
                first.AddGlow(rect, before, after, visible, pictures);
            }
            for (size_t i = 0; i < count; i++)
                frame[static_cast<size_t>(rect.top + static_cast<int>(i) / rw) * static_cast<size_t>(w) + static_cast<size_t>(rect.left + static_cast<int>(i) % rw)] = after[i];

            std::vector<uint32_t> out(static_cast<size_t>(w * h * factor * factor));
            layer.Picture(frame.data(), w, h, w, { 0, 0, w, h }, factor, out.data(), w * factor);
            INFO("seed " << seed << " drawing " << d << " factor " << factor);
            REQUIRE(out == first.Picture(frame));
            compared += out.size();
        }
    }
    CHECK(compared > 10000000);
}

TEST_CASE("The dark of a glow over a pixel whose finer ones are of another colour", "[blend][sprites]")
{
    // A drawing leaves red with its finer pixels, something else makes the
    // pixel blue, the black of a glow comes over it, and red comes back.
    const std::vector<uint32_t> grey { 0x00404040 };
    const std::vector<uint32_t> red { 0x00C00000 };
    const std::vector<uint32_t> blue { 0x000000C0 };
    glow::Picture p;
    p.width = p.height = 2;
    p.blend = pack::Blend::Glow;
    p.pixels = std::make_shared<const std::vector<uint32_t>>(4, 0xFF000000u);
    Layer layer(2);
    FirstLayer first(2, 1, 1);
    layer.BeginFrame();
    layer.AddChange(1, 1, { 0, 0, 1, 1 }, grey, red);
    first.AddChange({ 0, 0, 1, 1 }, grey, red);
    layer.AddGlow(1, 1, { 0, 0, 1, 1 }, blue, blue, { 1 }, { p });
    first.AddGlow({ 0, 0, 1, 1 }, blue, blue, { 1 }, { p });
    std::vector<uint32_t> out(4);
    layer.Picture(red.data(), 1, 1, 1, { 0, 0, 1, 1 }, 2, out.data(), 2);
    CHECK(out == first.Picture(red));
}
