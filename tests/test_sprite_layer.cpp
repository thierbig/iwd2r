// Smooth creatures: the layer that keeps finer pixels beside the frame
// (platform/sprite_layer).
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/sprite_layer.h"

#include <cstdint>
#include <vector>

namespace sprites = platform::sprites;
namespace text = platform::text;

namespace {

const uint32_t G = 0x00204060; // the ground
const uint32_t C = 0x00F0C080; // the creature
const uint32_t S = 0x00102030; // the ground in shadow

text::Placement Whole(int w, int h, float scale)
{
    text::Placement p;
    p.frame = { 0, 0, w, h };
    p.sx = scale;
    p.sy = scale;
    p.clip = { 0, 0, static_cast<LONG>(static_cast<float>(w) * scale), static_cast<LONG>(static_cast<float>(h) * scale) };
    return p;
}

// A 4x4 frame whose 3x3 middle-left rectangle gets a diagonal edge.
const RECT kRect = { 0, 0, 3, 3 };
const std::vector<uint32_t> kBefore(9, G);
const std::vector<uint32_t> kAfter = {
    G, G, C, //
    G, C, C, //
    C, C, C, //
};

std::vector<uint32_t> FrameWith(const std::vector<uint32_t>& rect3x3)
{
    std::vector<uint32_t> f(16, G);
    for (int y = 0; y < 3; y++)
        for (int x = 0; x < 3; x++)
            f[static_cast<size_t>(y * 4 + x)] = rect3x3[static_cast<size_t>(y * 3 + x)];
    return f;
}

uint32_t At(const text::Overlay& o, int x, int y) { return o.pixels[static_cast<size_t>(y * o.width + x)]; }

}

TEST_CASE("smooth creatures: EPX rounds a diagonal and keeps flat areas", "[sprites]")
{
    std::vector<uint32_t> out;
    sprites::Epx({ 0, 1, 1, 1 }, 2, 2, &out);
    // Pixel (0,0) is empty with the shape right and below: its corner fills.
    REQUIRE(out == std::vector<uint32_t> { 0, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0 });
    sprites::Epx(std::vector<uint32_t>(9, 7), 3, 3, &out);
    REQUIRE(out[14] == 7);
    REQUIRE(out[21] == 7);
}

TEST_CASE("smooth creatures: the edge is finer, the frame decides where it shows", "[sprites]")
{
    sprites::Layer layer(2);
    layer.Add(4, 4, kRect, kBefore, kAfter);
    std::vector<uint32_t> frame = FrameWith(kAfter);
    REQUIRE(layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f) }, 8, 8, nullptr, RECT {}));
    // The ground pixel (1,0) sits in the staircase: its lower right quarter
    // belongs to the creature now, the rest is ground.
    CHECK(At(layer.Result(), 3, 1) == (0xFF000000u | C));
    CHECK(At(layer.Result(), 2, 0) == (0xFF000000u | G));
    // Away from the creature nothing is drawn.
    CHECK(At(layer.Result(), 7, 7) == 0);

    SECTION("a pixel drawn over later is left to the frame")
    {
        frame[1] = 0x00FFFFFF;
        layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f) }, 8, 8, nullptr, RECT {});
        CHECK(At(layer.Result(), 3, 1) == 0);
    }
    SECTION("the next frame forgets the creature")
    {
        layer.BeginFrame();
        CHECK_FALSE(layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f) }, 8, 8, nullptr, RECT {}));
        CHECK(At(layer.Result(), 3, 1) == 0);
        CHECK(layer.Result().empty);
    }
    SECTION("nothing is drawn where a panel covers the world, nor at scale 1")
    {
        text::Placement panel = Whole(4, 4, 2.0f);
        panel.ui = true;
        CHECK_FALSE(layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f), panel }, 8, 8, nullptr, RECT {}));
        CHECK_FALSE(layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 1.0f) }, 4, 4, nullptr, RECT {}));
    }
}

TEST_CASE("smooth creatures: a second creature keeps the first one's edge behind it", "[sprites]")
{
    const uint32_t D = 0x000000FF;
    sprites::Layer layer(2);
    layer.Add(4, 4, kRect, kBefore, kAfter);
    // The second one covers only the pixel right of the first's staircase top.
    std::vector<uint32_t> second = kAfter;
    second[0] = D;
    layer.Add(4, 4, kRect, kAfter, second);
    const std::vector<uint32_t> frame = FrameWith(second);
    layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f) }, 8, 8, nullptr, RECT {});
    CHECK(At(layer.Result(), 3, 1) == (0xFF000000u | C));
}

TEST_CASE("smooth creatures: a see-through shadow darkens the ground under its finer edge", "[sprites]")
{
    const std::vector<uint32_t> after = { G, G, S, G, S, S, S, S, S };
    sprites::Layer layer(2);
    layer.Add(4, 4, kRect, kBefore, after);
    const std::vector<uint32_t> frame = FrameWith(after);
    layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f) }, 8, 8, nullptr, RECT {});
    CHECK(At(layer.Result(), 3, 1) == (0xFF000000u | S));
    CHECK(At(layer.Result(), 2, 0) == (0xFF000000u | G));
}

TEST_CASE("smooth creatures: the text stays on top and the option has a factor per scale", "[sprites]")
{
    text::Overlay glyphs;
    glyphs.width = 8;
    glyphs.height = 8;
    glyphs.pixels.assign(64, 0u);
    glyphs.pixels[1 * 8 + 3] = 0xFFFFFFFFu;
    glyphs.empty = false;
    sprites::Layer layer(2);
    layer.Add(4, 4, kRect, kBefore, kAfter);
    const std::vector<uint32_t> frame = FrameWith(kAfter);
    layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f) }, 8, 8, &glyphs, RECT { 3, 1, 4, 2 });
    CHECK(At(layer.Result(), 3, 1) == 0xFFFFFFFFu);
    CHECK(sprites::FactorFor(1) == 0);
    CHECK(sprites::FactorFor(2) == 2);
    CHECK(sprites::FactorFor(3) == 4);
}
