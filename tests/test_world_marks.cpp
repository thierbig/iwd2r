// The marks over the world (platform/world_marks.h): where they land, and what
// a health bar tells (platform/health_bars.h). Its colours in a pause
// (platform/grey_pause.h).
#include <catch2/catch_test_macros.hpp>

#include "platform/grey_pause.h"
#include "platform/health_bars.h"
#include "platform/world_marks.h"

#include <cmath>

namespace health = platform::health_bars;
namespace marks = platform::world_marks;

namespace {

platform::text::Overlay Sheet(int w, int h)
{
    platform::text::Overlay sheet;
    sheet.width = w;
    sheet.height = h;
    sheet.pixels.assign(static_cast<size_t>(w) * static_cast<size_t>(h), 0u);
    return sheet;
}

}

TEST_CASE("Health Bars: others show no more than the game's words", "[marks]")
{
    // SetCharacterToolTip's steps.
    CHECK(health::PiecesFilled(40, 40) == 5);
    CHECK(health::PiecesFilled(39, 40) == 4);
    CHECK(health::PiecesFilled(30, 40) == 3);
    CHECK(health::PiecesFilled(20, 40) == 2);
    CHECK(health::PiecesFilled(10, 40) == 1);
    CHECK(health::PiecesFilled(1, 400) == 1);
    CHECK(health::Filled(10, 40) == 0.25);
    CHECK(health::Filled(50, 40) == 1);
    CHECK(health::Filled(-3, 40) == 0);
}

TEST_CASE("Health Bars: a swing does not lift the bar", "[marks]")
{
    health::Height height;
    CHECK(height.Next(50, true) == 50);
    for (int i = 0; i < 30; i++)
        CHECK(height.Next(90, false) == 50);
    for (int i = 0; i < 60; i++)
        height.Next(46, true);
    CHECK(std::abs(height.Next(46, true) - 46) < 0.1);
}

TEST_CASE("World marks: a bar at its place, cut at the panels", "[marks]")
{
    marks::Scene scene;
    scene.bars.push_back({ 50, 40, 20, 0.5, 0, 0x00FF00 });
    // Two output pixels a pixel, the world's (10, 10) in the corner.
    const marks::Place place { -20, -20, 2, 2, 2 };
    auto sheet = Sheet(200, 100);
    RECT drawn = {};
    marks::Draw(scene, place, { { 0, 0, 200, 100 } }, &sheet, &drawn);
    // 40 wide and 5 high, its middle at 80, its lower edge at 60, one around.
    CHECK(drawn.left == 59);
    CHECK(drawn.right == 101);
    CHECK(drawn.top == 54);
    CHECK(drawn.bottom == 61);
    const auto at = [&](int x, int y) { return sheet.pixels[static_cast<size_t>(y * 200 + x)]; };
    CHECK(at(70, 57) == 0xFF00FF00); // the left half is filled
    CHECK((at(90, 57) & 0x00FFFFFF) != 0x00FF00);
    CHECK(at(90, 57) >> 24 < 255);

    auto cut = Sheet(200, 100);
    drawn = {};
    marks::Draw(scene, place, { { 0, 0, 200, 57 } }, &cut, &drawn);
    CHECK(drawn.bottom == 57);
    CHECK(cut.pixels[57 * 200 + 70] == 0);
}

TEST_CASE("World marks: a line keeps its thickness at every zoom, its fill stays inside", "[marks]")
{
    marks::Scene scene;
    scene.strokes.push_back({ { { 10, 10 }, { 40, 10 }, { 40, 30 }, { 10, 30 } }, true, 1, 0xFFFFFF, 255, 51 });
    for (const double zoom : { 1.0, 3.0 }) {
        auto sheet = Sheet(200, 100);
        RECT drawn = {};
        marks::Draw(scene, { 0, 0, zoom, zoom, 2 }, { { 0, 0, 200, 100 } }, &sheet, &drawn);
        const auto alpha = [&](double x, double y) { return sheet.pixels[static_cast<size_t>(y) * 200 + static_cast<size_t>(x)] >> 24; };
        const double left = 10 * zoom;
        CHECK(alpha(left - 2, 20 * zoom) == 0);
        CHECK(alpha(left - 1, 20 * zoom) == 255);
        CHECK(alpha(left, 20 * zoom) == 255);
        CHECK(alpha(left + 1, 20 * zoom) == 51);
        CHECK(alpha(41 * zoom + 2, 20 * zoom) == 0);
    }
}

TEST_CASE("Creature Outline: the line is around the shape, not in it, and behind who stands in front", "[marks]")
{
    marks::Scene scene;
    marks::Halo halo;
    halo.rect = { 4, 4, 8, 8 };
    halo.cover.assign(16, 255);
    halo.order = 1;
    halo.thickness = 1;
    halo.colour = 0xFF0020;
    scene.halos.push_back(halo);
    scene.covers.width = 12;
    scene.covers.height = 12;
    scene.covers.order.assign(144, 0);
    for (int y = 0; y < 12; y++)
        scene.covers.order[static_cast<size_t>(y) * 12 + 9] = 2; // somebody in front, to the right
    for (int y = 5; y < 8; y++)
        scene.covers.order[static_cast<size_t>(y) * 12 + 8] = 2;

    platform::text::Overlay sheet = Sheet(48, 48);
    RECT drawn = {};
    marks::Draw(scene, { 0, 0, 4, 4, 2 }, { { 0, 0, 48, 48 } }, &sheet, &drawn);
    const auto at = [&](int x, int y) { return sheet.pixels[static_cast<size_t>(y) * 48 + static_cast<size_t>(x)]; };
    CHECK(at(24, 24) == 0); // in the middle
    CHECK(at(24, 15) == 0xFFFF0020); // right above
    CHECK(at(24, 11) == 0); // two pixels thick
    CHECK(at(15, 24) == 0xFFFF0020);
    CHECK(at(34, 26) == 0); // where the other one stands
    CHECK(drawn.top >= 12);
    CHECK(drawn.bottom <= 36);
}

TEST_CASE("Grey Pause: comes and goes softly, and takes only the colour", "[marks]")
{
    namespace grey = platform::grey_pause;
    grey::Fade fade;
    CHECK(fade.Next(false, 1000) == 0);
    CHECK(std::abs(fade.Next(true, 1100) - 0.5) < 1e-9);
    CHECK(fade.Next(true, 1500) == 1);
    CHECK(std::abs(fade.Next(false, 1550) - 0.75) < 1e-9);

    const uint32_t from[] = { 0xFF000000, 0xFFFFFFFF, 0xFF808080, 0xFFFF0000, 0xFF00FF00 };
    uint32_t to[5] = {};
    grey::Fill(from, 5, 0, to);
    for (int i = 0; i < 5; i++)
        CHECK(to[i] == from[i]);
    grey::Fill(from, 5, 1, to);
    CHECK(to[0] == from[0]);
    CHECK(to[1] == from[1]);
    CHECK(to[2] == from[2]);
    CHECK(to[3] == 0xFF4D4D4D);
    CHECK(to[4] == 0xFF959595);
}
