// Spell Area (platform/spell_area.h): how projectiles fly and spread.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/spell_area.h"

#include <algorithm>
#include <cmath>

namespace area = platform::spell_area;

namespace {

double Away(POINT a, POINT b) { return std::hypot(a.x - b.x, (a.y - b.y) * 4 / 3.0); }

}

TEST_CASE("a flying spell bursts less than a step before its target")
{
    const POINT from { 400, 300 };
    for (const POINT target : { POINT { 900, 300 }, POINT { 400, 800 }, POINT { 131, 77 }, POINT { 410, 305 } }) {
        const POINT at = area::Landing(from, target, 20);
        CHECK(Away(at, target) <= 21.5);
        CHECK(Away(from, at) <= Away(from, target) + 1);
    }
    // No way to go.
    CHECK(area::Landing(from, from, 20).x == from.x);
    CHECK(area::Landing(from, { 900, 300 }, 0).x == from.x);
}

TEST_CASE("a cone opens towards its target")
{
    const auto corners = area::Cone({ 1000, 1000 }, { 1100, 1000 }, 25, 200, 300);
    CHECK((corners[0].x == 1000 && corners[0].y == 1025));
    CHECK((corners[1].x == 1000 && corners[1].y == 975));
    CHECK((corners[2].x == 1325 && corners[2].y == 875));
    CHECK((corners[3].x == 1325 && corners[3].y == 1125));
    CHECK(area::Cone({ 5, 6 }, { 5, 6 }, 25, 200, 300)[2].x == 5);
}

TEST_CASE("a bolt strikes every other tick until something stops it")
{
    const auto open = [](POINT, bool) { return true; };
    const std::vector<POINT> places = area::Bolt({ 100, 300 }, { 500, 300 }, 20, open);
    REQUIRE(places.size() == 6);
    CHECK(places[0].x == 100);
    CHECK(places[1].x == 180);
    CHECK(places[5].x == 500);
    // A wall at 250: asked only on the way into another square.
    const std::vector<POINT> stopped = area::Bolt({ 100, 300 }, { 500, 300 }, 20, [](POINT p, bool entered) { return !entered || p.x < 250; });
    CHECK(stopped.size() == 2);
}

TEST_CASE("the edge around a bolt's places has all of them inside and no more")
{
    const std::vector<POINT> places { { 100, 300 }, { 180, 300 }, { 260, 300 } };
    const auto edge = area::Chain(places, 50);
    for (const auto& p : edge) {
        double nearest = 1e9;
        for (const POINT& place : places)
            nearest = std::min(nearest, std::hypot(p.x - place.x, (p.y - place.y) * 4 / 3));
        CHECK(std::abs(nearest - 50) < 0.1);
    }
    const auto [left, right] = std::minmax_element(edge.begin(), edge.end(), [](const auto& a, const auto& b) { return a.x < b.x; });
    CHECK(std::abs(left->x - 50) < 0.1);
    CHECK(std::abs(right->x - 310) < 0.1);
}

TEST_CASE("friends are warned of what hurts them only")
{
    CHECK(area::MarkOf(true, true) == area::Mark::Warning);
    CHECK(area::MarkOf(true, false) == area::Mark::Inside);
    CHECK(area::MarkOf(false, true) == area::Mark::Inside);
}

TEST_CASE("what helps")
{
    CHECK(area::Helps({ { 17, 25 }, { 11, 0 }, { 79, 0 } })); // Mist of Eldath
    CHECK(area::Helps({ { 142, 0 }, { 44, 2 }, { 10, 2 }, { 0, -1 } })); // Emotion: Rage
    CHECK_FALSE(area::Helps({ { 12, 0 } })); // Fireball
    CHECK_FALSE(area::Helps({ { 54, -2 }, { 142, 0 } })); // Unholy Blight without its damage
    CHECK_FALSE(area::Helps({ { 58, 0 }, { 233, 0 } })); // Dispel Magic
    CHECK_FALSE(area::Helps({}));
}
