#define NOMINMAX
// Smooth limbs (platform/limb_motion): when a pose is on its way, and that a
// cell painted between two poses starts as the one and ends as the other.
#include "platform/limb_motion.h"

#include <catch2/catch_test_macros.hpp>

#include <cmath>
#include <cstdlib>
#include <cstring>
#include <zlib.h>

namespace pack = platform::creature_pack;
namespace limbs = platform::limb_motion;

namespace {

// An image at 2x with a block of colour from (x, y), its centre at (16, 16).
pack::Cell BlockAt(int x, int y)
{
    pack::Cell c;
    c.x = 20;
    c.y = 20;
    c.scale = 2;
    c.mixed = true;
    c.frame = { 16, 16, 8, 8, 32, 32, 16, 16, 0, 1 };
    std::vector<uint8_t> planes(32 * 32 * 3, 0);
    for (int v = y; v < y + 8; v++) {
        for (int u = x; u < x + 8; u++) {
            planes[static_cast<size_t>(v * 32 + u)] = static_cast<uint8_t>(2 + (u + v) % 3);
            planes[static_cast<size_t>(2048 + v * 32 + u)] = 0xF0;
        }
    }
    c.pixels = std::make_shared<const std::vector<uint8_t>>(planes);
    c.palette.assign(256, 0x00FF00);
    c.palette[2] = 0x804020;
    c.palette[3] = 0x905030;
    c.palette[4] = 0xFFFFFF;
    c.key = 0x00FF00;
    return c;
}

const pack::Place kPlace { 0, 0, 40, 40, false, false };

int Apart(const pack::Paints& a, const std::vector<pack::Paint>& b)
{
    int worst = 0;
    for (size_t i = 0; i < b.size(); i++) {
        for (const auto& [x, y] : { std::pair { a.at[i].keep, b[i].keep }, std::pair { a.at[i].r, b[i].r }, std::pair { a.at[i].g, b[i].g }, std::pair { a.at[i].b, b[i].b } })
            worst = std::max(worst, std::abs(static_cast<int>(x) - static_cast<int>(y)));
    }
    return worst;
}

// Everything moves by (8, 0) pixels of the pack.
limbs::Step Right()
{
    limbs::Step s;
    s.left = -16;
    s.top = -16;
    s.columns = 4;
    s.rows = 4;
    for (int i = 0; i < 16; i++)
        s.grid.insert(s.grid.end(), { -8, 0, 8, 0, 8 });
    return s;
}

}

TEST_CASE("limb motion: a pose is reached when the next one may come", "[limb_motion]")
{
    limbs::Poses poses;
    CHECK(limbs::Progress(poses.At(1, "A", 5, 100), 100.5) == 1); // nowhere to come from
    poses.At(1, "A", 5, 101);
    const auto moved = poses.At(1, "A", 6, 102);
    CHECK(moved.last == 5);
    CHECK(limbs::Progress(moved, 102) == 0);
    CHECK(limbs::Progress(moved, 103) == 0.5);
    CHECK(limbs::Progress(poses.At(1, "A", 6, 104), 104) == 1);
    // Drawn again in the same tick nothing starts anew.
    CHECK(limbs::Progress(poses.At(1, "A", 6, 104), 103) == 0.5);
    // Hasted: a new pose each tick.
    poses.At(1, "A", 7, 106);
    CHECK(limbs::Progress(poses.At(1, "A", 8, 107), 107.5) == 0.5);
    // Standing, a new pose every fourth tick: on the way all the time, also
    // after a rest.
    poses.At(3, "A", 1, 100);
    CHECK(poses.At(3, "A", 2, 104).span == 4);
    CHECK(limbs::Progress(poses.At(3, "A", 3, 108), 110) == 0.5);
    poses.At(3, "A", 3, 114);
    CHECK(poses.At(3, "A", 4, 120).span == 4);
    // Then it walks: its last interval counts.
    CHECK(poses.At(3, "A", 5, 122).span == 2);
    // Another creature, and one that was away.
    CHECK(poses.At(2, "A", 9, 107).last == -1);
    CHECK(poses.At(1, "A", 9, 130).last == -1);
}

TEST_CASE("limb motion: the ends of a step are the two poses", "[limb_motion]")
{
    const pack::Cell first = BlockAt(4, 12);
    const pack::Cell second = BlockAt(12, 12);
    const limbs::Step step = Right();
    for (const int factor : { 1, 2 }) {
        for (const bool mirror : { false, true }) {
            pack::Place place = kPlace;
            place.mirrorX = mirror;
            std::vector<limbs::Moving> moving(1);
            moving[0].first = first;
            moving[0].step = &step;
            pack::Paints from;
            {
                std::vector<pack::Cell> one { first };
                from = pack::KeepPainted(one, place).FineOnes(factor);
            }
            from.at.resize(static_cast<size_t>(from.width) * from.rows.size());
            pack::Paints to;
            {
                std::vector<pack::Cell> one { second };
                to = pack::KeepPainted(one, place).FineOnes(factor);
            }
            to.at.resize(static_cast<size_t>(to.width) * to.rows.size());
            CHECK(Apart(limbs::Paint({ second }, moving, 0, factor, place), from.at) <= 1);
            CHECK(Apart(limbs::Paint({ second }, moving, 1, factor, place), to.at) <= 1);
            // The other way round it is the same way back.
            moving[0].first = second;
            moving[0].reversed = true;
            CHECK(Apart(limbs::Paint({ first }, moving, 0, factor, place), to.at) <= 1);
            // A cell that stands.
            CHECK(Apart(limbs::Paint({ second }, std::vector<limbs::Moving>(1), 0.5, factor, place), to.at) <= 1);
        }
    }
}

TEST_CASE("limb motion: without a step the pose changes half way", "[limb_motion]")
{
    const pack::Cell first = BlockAt(4, 12);
    const pack::Cell second = BlockAt(12, 12);
    std::vector<limbs::Moving> moving(1);
    moving[0].first = first;
    for (const double t : { 0.0, 0.4, 0.6, 1.0 }) {
        std::vector<pack::Cell> one { t < 0.5 ? first : second };
        pack::Paints there = pack::KeepPainted(one, kPlace).FineOnes(1);
        there.at.resize(static_cast<size_t>(there.width) * there.rows.size());
        CHECK(Apart(limbs::Paint({ second }, moving, t, 1, kPlace), there.at) <= 1);
    }
}

TEST_CASE("limb motion: in the middle it is half way, whole", "[limb_motion]")
{
    const limbs::Step step = Right();
    std::vector<limbs::Moving> moving(1);
    moving[0].first = BlockAt(4, 12);
    moving[0].step = &step;
    const pack::Paints out = limbs::Paint({ BlockAt(12, 12) }, moving, 0.5, 2, kPlace);
    const pack::Cell middle = BlockAt(8, 12);
    const std::vector<pack::Paint> want = pack::Fine({ middle }, 2, 0, 0, 40, 40);
    for (size_t i = 0; i < want.size(); i++)
        REQUIRE(out.at[i].keep == want[i].keep);
}

TEST_CASE("limb motion: a stiff piece turns and keeps its length", "[limb_motion]")
{
    limbs::Step step;
    step.stiff = true;
    const float poses[2][4] = { { 0, 0, 0, 10 }, { 0, 0, 1.5707964f, 10 } };
    std::memcpy(step.pose, poses, sizeof poses);
    std::vector<limbs::Moving> moving(1);
    moving[0].first = BlockAt(12, 12);
    moving[0].step = &step;
    const pack::Cell second = BlockAt(12, 12);
    for (const double t : { 0.0, 0.25, 0.5, 1.0 }) {
        const pack::Paints out = limbs::Paint({ second }, moving, t, 2, kPlace);
        double cover = 0;
        for (size_t i = 0; i < 80u * 80u; i++)
            cover += 256 - out.at[i].keep;
        CHECK(std::abs(cover / 256 - 64) < 8);
    }
}

TEST_CASE("limb motion: a damaged file has no steps", "[limb_motion]")
{
    std::vector<uint8_t> raw { 1, 0, 0, 0, 3, 0, 4, 0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 2, 3, 4, 5 };
    const auto file = [](const std::vector<uint8_t>& body) {
        std::vector<uint8_t> out { 'I', '2', 'M', '1', static_cast<uint8_t>(body.size()), 0, 0, 0 };
        uLongf size = compressBound(static_cast<uLong>(body.size()));
        out.resize(8 + size);
        compress(out.data() + 8, &size, body.data(), static_cast<uLong>(body.size()));
        out.resize(8 + size);
        return out;
    };
    limbs::File f;
    bool reversed = false;
    REQUIRE(f.Parse(file(raw)));
    REQUIRE(f.Find(3, 4, &reversed) != nullptr);
    CHECK(!reversed);
    REQUIRE(f.Find(4, 3, &reversed) != nullptr);
    CHECK(reversed);
    CHECK(f.Find(3, 5, &reversed) == nullptr);
    std::vector<uint8_t> blade = raw; // a stiff one, of no length
    blade[14] = 1;
    blade.insert(blade.begin() + 16, 32, 0);
    CHECK(!f.Parse(file(blade)));
    for (const size_t length : { 16 + 12, 16 + 28 })
        blade[length + 3] = 0x40; // 2.0f
    CHECK(f.Parse(file(blade)));
    for (const float wrong : { NAN, INFINITY, -INFINITY, 1e9f }) { // places and angles that are none
        for (const size_t at : { 0, 2, 3, 4, 6, 7 }) {
            std::vector<uint8_t> bad = blade;
            std::memcpy(bad.data() + 16 + at * 4, &wrong, 4);
            CHECK(!f.Parse(file(bad)));
        }
    }
    const float tiny = 1e-30f;
    std::memcpy(blade.data() + 16 + 12, &tiny, 4);
    CHECK(!f.Parse(file(blade)));
    raw.pop_back();
    CHECK(!f.Parse(file(raw)));
    CHECK(f.Size() == 0);
    CHECK(!f.Parse({}));
}

TEST_CASE("limb motion: a part without a way stands, then is where the other pose has it", "[limb_motion]")
{
    limbs::Step step = Right();
    for (size_t i = 4; i < step.grid.size(); i += 5)
        step.grid[i] = 16;
    const pack::Cell first = BlockAt(4, 12);
    const pack::Cell second = BlockAt(12, 12);
    std::vector<limbs::Moving> moving(1);
    moving[0].first = first;
    moving[0].step = &step;
    const auto want = [](const pack::Cell& c) { return pack::Fine({ c }, 2, 0, 0, 40, 40); };
    CHECK(Apart(limbs::Paint({ second }, moving, 0.25, 2, kPlace), want(first)) <= 1);
    CHECK(Apart(limbs::Paint({ second }, moving, 0.75, 2, kPlace), want(second)) <= 1);
}

TEST_CASE("limb motion: a large creature, painted on several cores, is the same", "[limb_motion]")
{
    const limbs::Step step = Right();
    std::vector<limbs::Moving> moving(1);
    moving[0].first = BlockAt(4, 12);
    moving[0].step = &step;
    const pack::Cell second = BlockAt(12, 12);
    const pack::Paints small = limbs::Paint({ second }, moving, 0.3, 2, kPlace);
    const pack::Paints large = limbs::Paint({ second }, moving, 0.3, 2, { -100, -100, 300, 300, false, false });
    for (size_t y = 0; y < 80; y++) {
        for (size_t x = 0; x < 80; x++) {
            const pack::Paint& a = small.at[y * 80 + x];
            const pack::Paint& b = large.at[(y + 200) * 600 + x + 200];
            REQUIRE((a.keep == b.keep && a.r == b.r && a.g == b.g && a.b == b.b));
        }
    }
}

TEST_CASE("limb motion: the option, and nothing without maps", "[limb_motion]")
{
    bool on = false;
    CHECK(limbs::ParseOption("On", &on));
    CHECK(on);
    CHECK(limbs::ParseOption("0", &on));
    CHECK_FALSE(on);
    CHECK_FALSE(limbs::ParseOption("maybe", &on));
    CHECK(limbs::SetFolder(""));
    CHECK_FALSE(limbs::SetFolder("no such folder"));
    limbs::SetOn(true);
    CHECK_FALSE(limbs::On());
}
