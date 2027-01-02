// Follow Camera (platform/follow_camera.h): when the view goes along, and when
// it is the player's.
#include <catch2/catch_test_macros.hpp>

#include "platform/follow_camera.h"

#include <algorithm>
#include <cmath>

namespace follow = platform::follow_camera;
using follow::Glide;
using follow::Point;

namespace {

// A view that goes where Glide sends it, in whole pixels and on the map.
struct View {
    Glide glide;
    Point at;
    double most = 4000;

    bool Tick(bool walking, Point to)
    {
        Point next;
        const bool moved = glide.Step(walking, at, to, &next);
        if (moved)
            at = { std::clamp(std::round(next.x), 0.0, most), std::clamp(std::round(next.y), 0.0, most) };
        return moved;
    }
    void Ticks(int n, bool walking, Point to)
    {
        for (int i = 0; i < n; i++)
            Tick(walking, to);
    }
};

}

TEST_CASE("Follow Camera: the option", "[follow]")
{
    bool on = false;
    CHECK((follow::ParseOption("On", &on) && on));
    CHECK((follow::ParseOption("0", &on) && !on));
    CHECK_FALSE(follow::ParseOption("maybe", &on));
    CHECK_FALSE(on);
}

TEST_CASE("Follow Camera: the view glides to the walkers and stops with them", "[follow]")
{
    View view;
    CHECK_FALSE(view.Tick(false, { 500, 300 }));
    double before = 0;
    for (int i = 0; i < 60; i++) {
        CHECK(view.Tick(true, { 500.0 + 4 * i, 300 }));
        CHECK(view.at.x >= before); // never back
        CHECK(view.at.x - before < 100);
        before = view.at.x;
    }
    view.Ticks(60, false, { 736, 300 });
    CHECK(std::abs(view.at.x - 736) <= 1);
    CHECK(std::abs(view.at.y - 300) <= 1);
    CHECK_FALSE(view.Tick(false, { 900, 300 }));
}

TEST_CASE("Follow Camera: the view is the player's until the next walk", "[follow]")
{
    View view;
    view.Ticks(60, true, { 500, 300 });
    view.glide.ByHand();
    view.at = { 900, 900 };
    CHECK_FALSE(view.Tick(true, { 500, 300 }));
    // A step that stops for a moment is the same walk.
    view.Ticks(3, false, { 500, 300 });
    CHECK_FALSE(view.Tick(true, { 500, 300 }));
    view.Ticks(20, false, { 500, 300 });
    CHECK(view.at.x == 900);
    CHECK(view.Tick(true, { 500, 300 }));

    // Moved while they stand: their next walk brings it back.
    view.Ticks(60, false, { 500, 300 });
    view.glide.ByHand();
    CHECK(view.Tick(true, { 500, 300 }));
}

TEST_CASE("Follow Camera: a click on the map takes the view, the map's edge and the wheel don't", "[follow]")
{
    View view;
    view.Ticks(60, true, { 500, 300 });
    view.at.x += 120;
    CHECK(view.Tick(true, { 500, 300 }));
    view.Ticks(60, true, { 500, 300 });
    view.at = { 2500, 300 };
    CHECK_FALSE(view.Tick(true, { 500, 300 }));

    View edge;
    for (int i = 0; i < 100; i++)
        CHECK(edge.Tick(true, { -900, -700 }));
    CHECK(edge.at.x == 0);
    CHECK(edge.Tick(true, { 300, 200 }));
    CHECK(edge.at.x > 0);
}
