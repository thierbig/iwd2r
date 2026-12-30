// The effects of the world view over the finer pixels (platform/glow and
// sprite_layer's AddGlow and AddChange).
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/creature_pack.h"
#include "platform/glow.h"
#include "platform/sprite_layer.h"

#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <memory>
#include <vector>

namespace glow = platform::glow;
namespace pack = platform::creature_pack;
namespace sprites = platform::sprites;

namespace {

// A w x h drawing at (1, 1) of the FX rectangle, not in the pack. Index 0 is
// transparent; the others are grey, brighter by the index.
pack::Cell Drawing(int w, int h, const std::vector<uint8_t>& original, pack::Blend blend)
{
    pack::Cell c;
    c.x = 1;
    c.y = 1;
    c.frame.width1 = w;
    c.frame.height1 = h;
    c.original = original;
    for (uint32_t i = 0; i < 256; i++)
        c.palette.push_back(i * 0x010101);
    c.key = 0x0000FF00;
    c.blend = blend;
    return c;
}

int Red(uint32_t rgb) { return static_cast<int>(rgb >> 16 & 0xFF); }

// The layer's pixels at factor 2 of a frame of w x h.
std::vector<uint32_t> Finer(sprites::Layer& layer, const std::vector<uint32_t>& frame, int w, int h)
{
    std::vector<uint32_t> out(frame.size() * 4);
    layer.Picture(frame.data(), w, h, w, { 0, 0, w, h }, 2, out.data(), w * 2);
    for (uint32_t& p : out)
        p &= 0xFFFFFF;
    return out;
}

}

TEST_CASE("glow: each blend is the engine's", "[glow]")
{
    glow::Picture p;
    p.blend = pack::Blend::Glow;
    const uint32_t ground = 0x00204060;
    CHECK(p.Over(ground, 0xFF2B2B2B) == ground); // 129 in all: dark
    CHECK(p.Over(ground, 0xFFDADADA) == 0x00DADADA); // 654: as it is
    CHECK(p.Over(ground, 0xFF808080) == 0x004F5F6F); // 384 * 42 / 128 = 126 of 256
    CHECK(p.Over(0x00F0F0F0, 0xFF2C2C2C) == 0x00F0F0F0); // 43 is less than 3 * 30
    p.blend = pack::Blend::Brightest;
    CHECK(p.Over(ground, 0xFF308010) == 0x00308060);
    CHECK(p.Over(0, 0xFF0F0F0F) == 0x000F0F0F);
    p.skipDark = true;
    CHECK(p.Over(0, 0xFF0F0F0F) == 0u);
    CHECK(p.Over(0, 0xFF100F0F) == 0x00100F0F);
    p.blend = pack::Blend::Translucent;
    p.trans = 192;
    CHECK(p.Over(0x00808080, 0xFF404040) == 0x00707070);
    CHECK(p.Over(0x00808080, 0) == 0x00808080);
}

TEST_CASE("glow: which drawings it takes", "[glow]")
{
    const auto needed = [](pack::Blend blend) { return glow::Needed({ Drawing(1, 1, { 200 }, blend) }); };
    CHECK(needed(pack::Blend::Glow));
    CHECK(needed(pack::Blend::Brightest));
    CHECK(needed(pack::Blend::Translucent));
    CHECK_FALSE(needed(pack::Blend::Plain));
    CHECK_FALSE(needed(pack::Blend::ClearShadow));
    // Creatures from the pack stay with creature_pack.
    pack::Cell c = Drawing(1, 1, { 200 }, pack::Blend::Translucent);
    c.pixels = std::make_shared<const std::vector<uint8_t>>(std::vector<uint8_t> { 1 });
    CHECK_FALSE(glow::Needed({ c }));
}

TEST_CASE("glow: the curve keeps flat colour, has soft edges and is symmetric", "[glow]")
{
    const std::vector<uint32_t> flat(25, 0xFF406080);
    for (const int factor : { 2, 4 }) {
        const std::vector<uint32_t> out = glow::Enlarge(flat, 5, 5, factor);
        const size_t across = static_cast<size_t>(7 * factor);
        REQUIRE(out.size() == across * across);
        CHECK(out[across * across / 2 + across / 2] == 0xFF406080);
        CHECK(out[0] == 0u);
        const std::vector<uint32_t> mirrored(out.rbegin(), out.rend());
        CHECK(out == mirrored);
        int steps = 0;
        for (size_t x = 1; x < across / 2; x++) {
            const size_t i = across * across / 2 + x;
            CHECK((out[i] >> 24) + 12 >= out[i - 1] >> 24);
            steps += out[i] >> 24 != 0 && out[i] >> 24 != 0xFF ? 1 : 0;
        }
        CHECK(steps >= factor);
    }
}

TEST_CASE("glow: an effect lies over the finer ground and the frame stays the engine's", "[glow]")
{
    // A creature's finer pixels in the middle column, a glow over all three.
    const int w = 5;
    const int h = 5;
    const std::vector<uint32_t> ground(25, 0x00202020);
    std::vector<uint32_t> before = ground;
    before[12] = 0x00404040;
    sprites::Layer layer(2);
    std::vector<pack::Paint> fine(100);
    fine[4 * 10 + 4] = { 0, 0x80 << 8, 0x80 << 8, 0x80 << 8 };
    std::vector<uint8_t> all(25, 1);
    layer.AddPainted(w, h, { 0, 0, w, h }, ground, before, all, fine);

    const std::vector<pack::Cell> cells = { Drawing(3, 3, std::vector<uint8_t>(9, 100), pack::Blend::Glow) };
    const glow::View view = { 0, 0, w, h, false, false };
    const std::vector<uint32_t> after = glow::Coarse(cells, view, before);
    CHECK(after[0] == before[0]);
    CHECK(Red(after[6]) == (100 * 98 + 32 * 157) / 256);
    layer.AddGlow(w, h, { 0, 0, w, h }, before, after, all, glow::Pictures(cells, view, 2));
    const std::vector<uint32_t> out = Finer(layer, after, w, h);
    CHECK(std::abs(Red(out[4 * 10 + 4]) - (100 * 98 + 128 * 157) / 256) <= 3); // the bright quarter
    CHECK(std::abs(Red(out[4 * 10 + 5]) - (100 * 98 + 32 * 157) / 256) <= 3);
    CHECK(Red(out[0]) == 32);
    // A wall hides it where Visible says so.
    layer.BeginFrame();
    all.assign(25, 0);
    layer.AddGlow(w, h, { 0, 0, w, h }, before, before, all, glow::Pictures(cells, view, 2));
    CHECK(Finer(layer, before, w, h)[2 * 10 + 2] == 0x00202020);
}

TEST_CASE("glow: mirrored drawings, from the pack and without it, end where the engine's do", "[glow]")
{
    const std::vector<uint8_t> original = { 220, 220, 0, 0 };
    pack::Cell own = Drawing(4, 1, original, pack::Blend::Brightest);
    pack::Cell packed = own;
    packed.frame.width = 8;
    packed.frame.height = 2;
    packed.scale = 2;
    packed.image = 77;
    packed.pixels = std::make_shared<const std::vector<uint8_t>>(std::vector<uint8_t> { 220, 220, 220, 220, 0, 0, 0, 0, 220, 220, 220, 220, 0, 0, 0, 0 });
    const std::vector<uint32_t> ground(18, 0);
    for (const pack::Cell& c : { own, packed }) {
        for (const bool mirror : { false, true }) {
            const glow::View view = { 0, 0, 6, 3, mirror, false };
            const std::vector<uint32_t> coarse = glow::Coarse({ c }, view, ground);
            CHECK(coarse[6 + (mirror ? 4 : 1)] == 0x00DCDCDC);
            CHECK(coarse[6 + (mirror ? 1 : 4)] == 0u);
            for (const int factor : { 1, 2, 4 }) {
                const std::vector<glow::Picture> pictures = glow::Pictures({ c }, view, factor);
                REQUIRE(pictures.size() == 1);
                const glow::Picture& p = pictures[0];
                const auto at = [&](int x, int y) {
                    const int fx = x * factor + factor / 2;
                    const int fy = y * factor + factor / 2;
                    return fx < p.left || fy < p.top || fx >= p.left + p.width || fy >= p.top + p.height ? 0 : Red(p.At(fx, fy));
                };
                CHECK(at(mirror ? 4 : 1, 1) > 120);
                CHECK(at(mirror ? 1 : 4, 1) < 20);
            }
        }
    }
}

// The pack's upscale_effects.py keeps a glow as two of its palette's colours,
// mixed, and as black over them: what the coverage leaves out.
TEST_CASE("glow: a mixed picture from the pack fades to black by its coverage", "[glow]")
{
    pack::Cell c = Drawing(4, 1, { 200, 200, 200, 200 }, pack::Blend::Glow);
    c.frame.width = 8;
    c.frame.height = 2;
    c.scale = 2;
    c.mixed = true;
    c.image = 78;
    std::vector<uint8_t> planes;
    planes.insert(planes.end(), 16, 200);
    planes.insert(planes.end(), 16, 80);
    // Mix and coverage: all of the first, the second, a third of it, and less and less of the first.
    for (int row = 0; row < 2; row++)
        planes.insert(planes.end(), { 0xF0, 0xFF, 0xF5, 0xC0, 0x90, 0x60, 0x10, 0x00 });
    c.pixels = std::make_shared<const std::vector<uint8_t>>(planes);
    const glow::View view = { 0, 0, 6, 3, false, false };
    const std::vector<glow::Picture> pictures = glow::Pictures({ c }, view, 2);
    REQUIRE(pictures.size() == 1);
    REQUIRE(pictures[0].pixels->size() == 16);
    const int want[8] = { 200, 80, 160, 160, 120, 80, 13, 0 };
    const uint32_t ground = 0x00101010;
    for (int x = 0; x < 8; x++) {
        const uint32_t pixel = (*pictures[0].pixels)[static_cast<size_t>(x)];
        CHECK(Red(pixel) == want[x]);
        // The engine leaves the ground alone under a dark one.
        if (3 * want[x] <= 0x81)
            CHECK(pictures[0].Over(ground, pixel) == ground);
    }
}

TEST_CASE("glow: what a drawing without cells changed is spread softly", "[glow]")
{
    const int w = 5;
    const int h = 5;
    const std::vector<uint32_t> before(25, 0x00404040);
    std::vector<uint32_t> after = before;
    after[12] = 0x00C00000;
    sprites::Layer layer(2);
    layer.AddChange(w, h, { 0, 0, w, h }, before, after);
    const std::vector<uint32_t> out = Finer(layer, after, w, h);
    const uint32_t middle = out[4 * 10 + 4];
    CHECK(Red(middle) > 0x80);
    CHECK((middle & 0xFF) < 0x20);
    CHECK(Red(out[4 * 10 + 3]) > 0x40); // beside it
    CHECK(Red(out[4 * 10 + 3]) < Red(middle));
    CHECK(out[0] == 0x00404040);
}

TEST_CASE("glow: the pictures of the last frames stay within the limit", "[glow]")
{
    const glow::View view = { 0, 0, 300, 300, false, false };
    for (int i = 1; i < 40; i++) {
        const pack::Cell c = Drawing(300, 300, std::vector<uint8_t>(90000, static_cast<uint8_t>(i)), pack::Blend::Glow);
        const auto first = glow::Pictures({ c }, view, 4);
        CHECK(first[0].pixels == glow::Pictures({ c }, view, 4)[0].pixels);
    }
    CHECK(glow::Held() <= size_t { 64 } << 20);
}
