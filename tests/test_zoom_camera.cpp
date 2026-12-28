#define NOMINMAX
// The camera zoom's arithmetic (src/render/zoom_camera.h) and its options.
#include "render/world_zoom.h"
#include "render/zoom_camera.h"

#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

using Catch::Approx;

namespace camera = render::zoom_camera;

namespace {

// 1280 across a map of 3840, the middle of the screen in the view's middle.
const camera::Axis kWide = { 1280, 640, 3840, true };

}

TEST_CASE("zoom camera: the plain position does not depend on the zoom", "[zoom]")
{
    for (const double z : { 0.5, 0.63, 0.8, 1.0, 1.25, 1.5 }) {
        const double seen = camera::Seen(kWide, 1000, z);
        CHECK(camera::Plain(kWide, seen, z) == Approx(1000));
        // The middle of the screen shows the same point of the world.
        CHECK(seen + 640 / z == Approx(1640));
    }
    CHECK(camera::Seen(kWide, 1000, 1) == 1000);
}

TEST_CASE("zoom camera: a turn at the middle keeps the plain position, elsewhere the point", "[zoom]")
{
    CHECK(camera::About(kWide, 1000, 1, 0.5, 640) == 1000);
    CHECK(camera::About(kWide, 1000, 0.7, 1.4, 640) == 1000);
    for (const double point : { 0.5, 200.5, 1279.5 }) {
        const double from = 0.8;
        const double to = 1.25;
        const double before = camera::Seen(kWide, 1000, from) + point / from;
        const double plain = camera::About(kWide, 1000, from, to, point);
        CHECK(camera::Seen(kWide, plain, to) + point / to == Approx(before));
        // There and back again.
        CHECK(camera::About(kWide, plain, to, from, point) == Approx(1000));
    }
}

TEST_CASE("zoom camera: the view stays on the map, a small one goes in its middle", "[zoom]")
{
    CHECK(camera::KeepSeen(kWide, -50, 0.5) == 0);
    CHECK(camera::KeepSeen(kWide, 5000, 0.5) == 3840 - 2560);
    CHECK(camera::KeepSeen(kWide, 700.25, 0.5) == 700.25);
    const camera::Axis small = { 1280, 640, 1600, true };
    CHECK(camera::KeepSeen(small, 300, 0.5) == -480);
    // At zoom 1 as CInfinity::SetViewPosition: across it is centred, down not.
    CHECK(camera::KeepPlain({ 1280, 640, 1000, true }, 300) == -140);
    CHECK(camera::KeepPlain({ 720, 360, 600, false }, 300) == 0);
    CHECK(camera::KeepPlain(kWide, -3) == 0);
    CHECK(camera::KeepPlain(kWide, 12.9) == 12);
    CHECK(camera::KeepPlain(kWide, 9000) == 2560);
}

TEST_CASE("zoom camera: the notches pass 1 both ways and end at the limits", "[zoom]")
{
    double z = 1;
    int down = 0;
    while (z > 0.5 && down < 50) {
        const double next = camera::Notch(z, false, 0.5, 1.5);
        REQUIRE(next < z);
        z = next;
        down++;
    }
    CHECK(z == 0.5);
    CHECK(down <= 7);
    bool one = false;
    for (int i = 0; i < 20; i++) {
        z = camera::Notch(z, true, 0.5, 1.5);
        one = one || z == 1.0;
    }
    CHECK(one);
    CHECK(z == 1.5);
    // From a limit between two stops no notch skips 1.
    CHECK(camera::Notch(0.97, true, 0.5, 1.5) == 1.0);
    CHECK(camera::Notch(1.05, false, 0.5, 1.5) == 1.0);
    // Nothing to do where the range is only one zoom.
    CHECK(camera::Notch(1, false, 1, 1) == 1.0);
    CHECK(camera::Notch(1, true, 1, 1) == 1.0);
}

TEST_CASE("zoom camera: the ease starts and ends at its zooms", "[zoom]")
{
    CHECK(camera::Ease(1, 0.5, 0) == 1);
    CHECK(camera::Ease(1, 0.5, camera::kEaseMs) == 0.5);
    double last = 1;
    for (int ms = 10; ms < 150; ms += 10) {
        const double z = camera::Ease(1, 0.5, ms);
        CHECK(z < last);
        CHECK(z > 0.5);
        last = z;
    }
}

TEST_CASE("zoom camera: zooming out ends where the map fills the view", "[zoom]")
{
    CHECK(camera::FullView(kWide, { 720, 360, 1440, false }) == 0.5);
    CHECK(camera::FullView({ 1280, 640, 1600, true }, { 720, 360, 1440, false }) == 0.8);
    CHECK(camera::FullView({ 1280, 640, 5120, true }, { 720, 360, 2880, false }) == 0.25);
    CHECK(camera::FullView({ 1280, 640, 1000, true }, { 720, 360, 1440, false }) == 1);
}

TEST_CASE("zoom option: the texts and their limits", "[zoom]")
{
    using render::world_zoom::ParseOption;
    auto o = ParseOption("on", "0.5", "1.5");
    CHECK(o.on);
    CHECK(o.least == 0.5);
    CHECK(o.most == 1.5);
    CHECK(o.error.empty());
    o = ParseOption("Off", "0.75", "2");
    CHECK_FALSE(o.on);
    CHECK(o.least == 0.75);
    CHECK(o.most == 2);
    CHECK(o.error.empty());
    o = ParseOption("maybe", "0.2", "x");
    CHECK(o.on);
    CHECK(o.least == 0.5);
    CHECK(o.most == 1.5);
    CHECK(o.error.find("Zoom=maybe") != std::string::npos);
    CHECK(o.error.find("Zoom Min=0.2") != std::string::npos);
    CHECK(o.error.find("Zoom Max=x") != std::string::npos);
    CHECK(ParseOption("0", "1", "1").on == false);
    CHECK_FALSE(ParseOption("on", "", "1.5").error.empty());

    CHECK(ParseOption("on", "0.5", "2").start == 1);
    CHECK(ParseOption("on", "0.5", "2", "1.5").start == 1.5);
    o = ParseOption("on", "0.5", "2", "3");
    CHECK(o.start == 1);
    CHECK_FALSE(o.error.empty());

    // The HD pack at World Scale 1 on a large screen, and nowhere else.
    using render::world_zoom::FineAtOne;
    CHECK(FineAtOne(1, 1920, true));
    CHECK_FALSE(FineAtOne(1, 1920, false));
    CHECK_FALSE(FineAtOne(2, 1920, true));
    CHECK_FALSE(FineAtOne(1, 800, true));
}
