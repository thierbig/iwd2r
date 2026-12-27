// Smooth creatures: the layer that keeps finer pixels beside the frame
// (platform/sprite_layer).
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/smooth_line.h"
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

TEST_CASE("world lines: a straight line covers what the engine's does, a slope is smooth", "[sprites]")
{
    namespace line = platform::smooth_line;
    line::Path path;
    line::AddLines({ { 1.5, 1.5 }, { 3.5, 1.5 } }, false, &path);
    const RECT rect = { 0, 0, 5, 3 };
    const std::vector<uint8_t> level = line::Cover(path, 1, rect, 2);
    REQUIRE(level.size() == 5 * 3 * 4);
    for (int x = 3; x < 7; x++) {
        CHECK(level[1 * 10 + static_cast<size_t>(x)] == 0);
        CHECK(level[2 * 10 + static_cast<size_t>(x)] == 255);
        CHECK(level[3 * 10 + static_cast<size_t>(x)] == 255);
        CHECK(level[4 * 10 + static_cast<size_t>(x)] == 0);
    }
    CHECK(level[2 * 10 + 0] == 0);

    // A circle is as thick all the way round: its area is its length.
    path.clear();
    line::AddLines(line::Arc({ 20.5, 20.5 }, 16, 16, 0, 6.283185307), false, &path);
    const RECT whole = line::Bounds(path, 1);
    CHECK(whole.left <= 4);
    CHECK(whole.right >= 37);
    double area = 0;
    for (const uint8_t share : line::Cover(path, 1, whole, 2))
        area += share / 255.0 / 4;
    CHECK(area > 6.283 * 16 * 0.97);
    CHECK(area < 6.283 * 16 * 1.03);
}

TEST_CASE("world lines: the smooth line stands on the ground, also where only the engine's was", "[sprites]")
{
    const uint32_t L = 0x0000FF00;
    const std::vector<uint32_t> after = { L, G, G, L, G, G, G, L, G };
    std::vector<uint8_t> cover(36);
    cover[0] = 255; // half of pixel (0, 0)
    cover[1] = 255;
    cover[2] = 128; // pixel (1, 0), which the engine's line missed
    sprites::Layer layer(2);
    layer.AddLine(4, 4, kRect, kBefore, after, cover, L);
    std::vector<uint32_t> frame = FrameWith(after);
    REQUIRE(layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f) }, 8, 8, nullptr, RECT {}));
    CHECK(At(layer.Result(), 0, 0) == (0xFF000000u | L));
    CHECK(At(layer.Result(), 0, 1) == (0xFF000000u | G));
    CHECK((At(layer.Result(), 2, 0) >> 8 & 0xFF) == (0x40 + 0xFF + 1) / 2);
    CHECK(At(layer.Result(), 0, 2) == (0xFF000000u | G)); // only the engine's
    CHECK(At(layer.Result(), 4, 0) == 0); // nobody's

    // A creature that comes over it later is not drawn through.
    frame[0] = C;
    layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f) }, 8, 8, nullptr, RECT {});
    CHECK(At(layer.Result(), 0, 0) == 0);

    std::vector<uint32_t> averaged = after;
    sprites::Layer::AverageLine(2, kBefore, &averaged, cover, L, 3);
    CHECK(averaged[3] == G);
    CHECK((averaged[0] >> 8 & 0xFF) == (0x40 + 0xFF + 1) / 2);
}

TEST_CASE("world lines: the tint of a door lies over the finer ground", "[sprites]")
{
    // An earlier drawing left finer pixels in the middle.
    std::vector<uint32_t> ground = kBefore;
    ground[4] = 0x00808080;
    std::vector<uint8_t> cover(36);
    cover[2 * 6 + 2] = 255;
    sprites::Layer layer(2);
    layer.AddLine(4, 4, kRect, kBefore, ground, cover, 0x00808080);
    // Its share is its brightness, 90 of 255; black and white are left alone.
    const uint32_t blue = 0x002840A8;
    ground[8] = 0;
    const auto tinted = [&](uint32_t rgb) {
        const auto part = [&](int shift) { return (((blue >> shift & 0xFF) * 90 + (rgb >> shift & 0xFF) * 165) >> 8) << shift; };
        return rgb == 0 ? 0 : part(16) | part(8) | part(0);
    };
    std::vector<uint32_t> after;
    for (const uint32_t rgb : ground)
        after.push_back(tinted(rgb));
    layer.AddTint(4, 4, kRect, ground, after, blue);
    const std::vector<uint32_t> frame = FrameWith(after);
    layer.Compose(frame.data(), 4, 4, 4, { Whole(4, 4, 2.0f) }, 8, 8, nullptr, RECT {});
    CHECK(At(layer.Result(), 2, 2) == (0xFF000000u | tinted(0x00808080)));
    CHECK(At(layer.Result(), 3, 3) == (0xFF000000u | tinted(G)));
    // Nothing finer was there: the frame shows it.
    CHECK(At(layer.Result(), 0, 0) == 0);
}
