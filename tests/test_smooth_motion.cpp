// The arithmetic of Program Options/Smooth Motion (platform/smooth_motion.h).
#define NOMINMAX
#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <cmath>
#include <vector>

#include "platform/smooth_motion.h"
#include "render/smooth_motion.h"

using Catch::Approx;
using namespace platform::smooth_motion;

namespace {

using Kind = Tracks::Kind;
const int kArea = 0;
const int kElsewhere = 0;

}

TEST_CASE("smooth motion: a walking creature moves in every frame and reaches each place of the logic", "[smooth_motion]")
{
    Tracks tracks;
    // The logic moves it 10 pixels every other tick; four frames a tick.
    double last = 0;
    std::vector<double> reached;
    for (int tick = 1; tick <= 40; tick++) {
        const double logic = 10 * (tick / 2);
        for (int i = 0; i < 4; i++) {
            const double tau = tick + i / 4.0;
            const Place at = tracks.At(7, &kArea, Kind::Creature, tick, tau, { logic, 0, 0 });
            if (tick > 2 || i > 0)
                CHECK(at.x >= last);
            if (tick > 2)
                CHECK(at.x - last == Approx(1.25));
            CHECK(at.x <= logic);
            if (std::fmod(at.x, 10) == 0)
                reached.push_back(at.x);
            last = at.x;
        }
    }
    // The last place is still ahead: it is reached when the creature stands.
    CHECK(last == Approx(193.75));
    CHECK(tracks.At(7, &kArea, Kind::Creature, 42, 42, { 200, 0, 0 }).x == 200);
    for (int place = 0; place <= 190; place += 10)
        CHECK(std::find(reached.begin(), reached.end(), place) != reached.end());
}

TEST_CASE("smooth motion: a pause ends the way at the logic's place", "[smooth_motion]")
{
    Tracks tracks;
    tracks.At(1, &kArea, Kind::Creature, 10, 10, { 100, 50, 0 });
    CHECK(tracks.At(1, &kArea, Kind::Creature, 11, 11, { 110, 58, 0 }) == Place { 100, 50, 0 });
    CHECK(tracks.At(1, &kArea, Kind::Creature, 12, 12, { 110, 58, 0 }) == Place { 105, 54, 0 });
    CHECK(tracks.End(1) == 13);
    // Paused from here on: the ticks go on, the logic stands.
    for (int tick = 13; tick < 100; tick++)
        CHECK(tracks.At(1, &kArea, Kind::Creature, tick, tick + 0.5, { 110, 58, 0 }) == Place { 110, 58, 0 });
    // And walks on without a leap.
    CHECK(tracks.At(1, &kArea, Kind::Creature, 100, 100.5, { 120, 58, 0 }) == Place { 112.5, 58, 0 });
}

TEST_CASE("smooth motion: no way leads to a first sight, another area, a leap or a return", "[smooth_motion]")
{
    Tracks tracks;
    CHECK(tracks.At(1, &kArea, Kind::Creature, 5, 5.5, { 100, 100, 0 }).x == 100);
    SECTION("another area")
    {
        CHECK(tracks.At(1, &kElsewhere, Kind::Creature, 6, 6.5, { 110, 100, 0 }).x == 110);
    }
    SECTION("a leap")
    {
        CHECK(tracks.At(1, &kArea, Kind::Creature, 6, 6.5, { 100 + Tracks::kCreatureLeap + 1, 100, 0 }).x == 100 + Tracks::kCreatureLeap + 1);
        CHECK(tracks.End(1) == 0);
    }
    SECTION("not drawn for long")
    {
        CHECK(tracks.At(1, &kArea, Kind::Creature, 5 + Tracks::kAbsent + 1, 14.5, { 110, 100, 0 }).x == 110);
    }
    SECTION("another thing with a new id")
    {
        CHECK(tracks.At(2, &kArea, Kind::Creature, 6, 6.5, { 110, 100, 0 }).x == 110);
    }
    SECTION("the ordinary step glides")
    {
        CHECK(tracks.At(1, &kArea, Kind::Creature, 6, 6.5, { 110, 100, 0 }).x == Approx(102.5));
    }
}

TEST_CASE("smooth motion: a projectile glides from tick to tick, the camera too", "[smooth_motion]")
{
    for (const Kind kind : { Kind::Other, Kind::View }) {
        Tracks tracks;
        tracks.At(1, &kArea, kind, 1, 1, { 0, 0, 30 });
        for (int tick = 2; tick < 20; tick++) {
            CHECK(tracks.At(1, &kArea, kind, tick, tick, { 40.0 * (tick - 1), 0, 30.0 + tick }).x == Approx(40.0 * (tick - 2)));
            CHECK(tracks.At(1, &kArea, kind, tick, tick + 0.75, { 40.0 * (tick - 1), 0, 30.0 + tick }).x == Approx(40.0 * (tick - 2) + 30));
        }
    }
}

TEST_CASE("smooth motion: a step that comes late or early never sends the drawing back", "[smooth_motion]")
{
    Tracks tracks;
    double last = 0;
    double logic = 0;
    int seed = 1;
    for (int tick = 1; tick < 2000; tick++) {
        seed = (seed * 1103515245 + 12345) & 0x7fffffff;
        if (seed >> 16 & 1)
            logic += seed >> 20 & 15;
        for (int i = 0; i < 3; i++) {
            const double at = tracks.At(1, &kArea, Kind::Creature, tick, tick + i * 0.31, { logic, 0, 0 }).x;
            CHECK(at >= last);
            CHECK(at <= logic);
            last = at;
        }
    }
}

TEST_CASE("smooth motion: things that are gone are forgotten", "[smooth_motion]")
{
    Tracks tracks;
    for (int tick = 1; tick < 5000; tick++)
        tracks.At(tick, &kArea, Kind::Other, tick, tick, { 0, 0, 0 });
    CHECK(tracks.Size() < 400);
}

TEST_CASE("smooth motion: the ticks' clock averages their noise and starts anew after a gap", "[smooth_motion]")
{
    TickClock clock;
    double last = 0;
    for (int i = 0; i < 100; i++) {
        const double noise = i % 2 == 0 ? 4 : 0;
        clock.Begin(1000 + i * 33 + noise, 33);
        CHECK(clock.Tick() == i + 1);
        if (i > 40)
            CHECK(std::abs(clock.Start() - (1002 + i * 33)) < 2);
        for (double now = clock.Start(); now < 1000 + (i + 1) * 33; now += 5) {
            CHECK(clock.Tau(now) >= last);
            last = clock.Tau(now);
        }
        // A late tick is waited for, not run past.
        CHECK(clock.Tau(clock.Start() + 500) == i + 2);
    }
    clock.Begin(9000, 33);
    CHECK(clock.Start() == 9000);
}

namespace {

// One second of a message loop: how many extra frames of `cost` ms are drawn
// when a tick's logic takes 3 ms, and the latest a frame ended after the next
// tick was due.
struct Second {
    int extra = 0;
    double late = 0;
};

Second Run(Pacer& pacer, TickClock& clock, double& now, double refresh, double cost)
{
    Second result;
    for (int tick = 0; tick < 30; tick++) {
        const double begin = std::max(now, clock.Tick() == 0 ? now : clock.Start() + 33);
        clock.Begin(begin, 33);
        now = begin + 3;
        pacer.Own(now, clock, refresh);
        pacer.OwnDone(cost + 1);
        now += cost + 1;
        for (; now < clock.Start() + 33; now += 0.1) {
            if (pacer.Due(now, clock)) {
                pacer.Extra(now, now + cost);
                now += cost;
                result.extra++;
                result.late = std::max(result.late, now - clock.Start() - 33);
            }
        }
    }
    return result;
}

}

TEST_CASE("smooth motion: as many frames as the screen shows, or as fit", "[smooth_motion]")
{
    const auto extra = [](double hz, double cost, double* late) {
        Pacer pacer;
        TickClock clock;
        double now = 1000;
        Run(pacer, clock, now, 1000 / hz, cost);
        const Second second = Run(pacer, clock, now, 1000 / hz, cost);
        *late = second.late;
        return second.extra;
    };
    double late = 0;
    CHECK(extra(60, 5, &late) == 30);
    CHECK(late <= 0);
    CHECK(extra(144, 2, &late) == 120);
    CHECK(late <= 0);
    CHECK(extra(60, 11, &late) == 30);
    CHECK(late <= 0);
    // Too slow for all of them, and for any.
    const int some = extra(144, 8, &late);
    CHECK(some >= 30);
    CHECK(some < 120);
    CHECK(late <= 0);
    CHECK(extra(144, 20, &late) == 0);
    CHECK(extra(60, 50, &late) == 0);
}

TEST_CASE("smooth motion: a slow moment costs some frames, not all to come", "[smooth_motion]")
{
    Pacer pacer;
    TickClock clock;
    double now = 1000;
    Run(pacer, clock, now, 1000 / 60.0, 5);
    pacer.Extra(now, now + 200);
    CHECK(Run(pacer, clock, now, 1000 / 60.0, 5).extra < 30);
    CHECK(Run(pacer, clock, now, 1000 / 60.0, 5).extra == 30);
}

TEST_CASE("smooth motion: the option", "[smooth_motion]")
{
    bool on = true;
    CHECK((render::smooth_motion::ParseOption("off", &on) && !on));
    CHECK((render::smooth_motion::ParseOption("ON", &on) && on));
    CHECK((render::smooth_motion::ParseOption("0", &on) && !on));
    CHECK((render::smooth_motion::ParseOption("1", &on) && on));
    CHECK((!render::smooth_motion::ParseOption("yes", &on) && !on));
}
