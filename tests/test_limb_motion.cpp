#define NOMINMAX
// Smooth limbs (platform/limb_motion): when a pose is on its way, and that a
// cell painted between two poses starts as the one and ends as the other.
#include "creature_pack_files.h"
#include "platform/glow.h"
#include "platform/limb_motion.h"

#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>

#include <array>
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

TEST_CASE("limb motion: an effect starts as its last picture, ends as its own, and keeps its blend", "[limb_motion]")
{
    namespace glow = platform::glow;
    const limbs::Step step = Right();
    // From the pack, and with the game's own picture.
    for (const bool packed : { true, false }) {
        pack::Cell first = BlockAt(4, 12);
        pack::Cell second = BlockAt(12, 12);
        int left = 2;
        for (pack::Cell* const c : { &first, &second }) {
            c->blend = pack::Blend::Brightest;
            c->skipDark = true;
            c->original.assign(256, 0);
            for (int i = 0; i < 16; i++)
                c->original[static_cast<size_t>((6 + i / 4) * 16 + left + i % 4)] = 4;
            left += 4;
            if (!packed)
                c->pixels = nullptr;
        }
        first.image = 1;
        second.image = 2;
        for (const bool mirror : { false, true }) {
            const glow::View view { 0, 0, 40, 40, mirror, false };
            const auto at = [](const glow::Picture& p, int x, int y) {
                x -= p.left;
                y -= p.top;
                return x >= 0 && y >= 0 && x < p.width && y < p.height ? p.At(x + p.left, y + p.top) : 0;
            };
            const auto worst = [&](const glow::Picture& a, const glow::Picture& b) {
                int most = 0;
                for (int y = 0; y < 80; y++) {
                    for (int x = 0; x < 80; x++) {
                        for (int shift = 0; shift < 32; shift += 8)
                            most = std::max(most, std::abs(static_cast<int>(at(a, x, y) >> shift & 0xFF) - static_cast<int>(at(b, x, y) >> shift & 0xFF)));
                    }
                }
                return most;
            };
            std::vector<limbs::Moving> moving(2);
            moving[0].first = first;
            moving[0].step = &step;
            moving[0].at = 0;
            const glow::Picture from = glow::Pictures({ first }, view, 2)[0];
            const glow::Picture to = glow::Pictures({ second }, view, 2)[0];
            // Two cells of one drawing: one sets off, the other stands.
            const std::vector<glow::Picture> start = glow::Pictures({ second, second }, view, 2, moving);
            REQUIRE(start.size() == 2);
            CHECK(start[0].blend == pack::Blend::Brightest);
            CHECK(start[0].skipDark);
            CHECK(worst(start[0], from) <= 1);
            CHECK(worst(start[1], to) == 0);
            moving[0].at = 1;
            CHECK(worst(glow::Pictures({ second, second }, view, 2, moving)[0], to) <= 1);
            CHECK(worst(from, to) > 50);
            // The same in the same place at the finest size.
            moving[0].at = 0.5;
            const auto middle = [&](int factor) {
                const glow::Picture p = glow::Pictures({ second, second }, view, factor, moving)[0];
                double sum[3] = {};
                for (int y = 0; y < 40 * factor; y++) {
                    for (int x = 0; x < 40 * factor; x++) {
                        const double v = at(p, x, y) >> 8 & 0xFF;
                        sum[0] += v / factor / factor;
                        sum[1] += v * (x + 0.5) / factor / factor / factor;
                        sum[2] += v * (y + 0.5) / factor / factor / factor;
                    }
                }
                return std::array<double, 3> { sum[0], sum[1] / sum[0], sum[2] / sum[0] };
            };
            const std::array<double, 3> two = middle(2);
            const std::array<double, 3> four = middle(4);
            CHECK(std::abs(two[0] - four[0]) < two[0] * 0.02);
            CHECK(std::abs(two[1] - four[1]) < 0.02);
            CHECK(std::abs(two[2] - four[2]) < 0.02);
        }
    }
}

TEST_CASE("limb motion: tiles of an effect stay together", "[limb_motion]")
{
    // A pillar of light in two pictures, one on the other. What the estimate
    // found differs: the upper one stands, the lower one moves.
    namespace glow = platform::glow;
    // Once the game's own frame, once the pack's with its margin of a pixel.
    const bool packed = GENERATE(false, true);
    std::vector<pack::Cell> cells;
    for (const int y : { 10, 26 }) {
        pack::Cell c = BlockAt(0, 0);
        c.y = y;
        c.blend = pack::Blend::Brightest;
        c.original.assign(256, 4);
        if (packed) {
            c.frame = { 16, 16, 8, 8, 36, 36, 18, 18, 0, 1 };
            std::vector<uint8_t> planes(36 * 36 * 3, 0);
            for (size_t v = 2; v < 34; v++) {
                std::fill_n(planes.begin() + static_cast<ptrdiff_t>(v * 36 + 2), 32, uint8_t { 4 });
                std::fill_n(planes.begin() + static_cast<ptrdiff_t>(2592 + v * 36 + 2), 32, uint8_t { 0xF0 });
            }
            c.pixels = std::make_shared<const std::vector<uint8_t>>(planes);
        } else {
            c.pixels = nullptr;
        }
        cells.push_back(c);
    }
    limbs::Step stands;
    stands.left = stands.top = -24; // larger than the picture, as the maps are
    stands.columns = stands.rows = 6;
    limbs::Step moves = stands;
    for (int i = 0; i < 36; i++) {
        stands.grid.insert(stands.grid.end(), { 0, 0, 0, 0, 8 });
        moves.grid.insert(moves.grid.end(), { 0, 8, 0, -8, 8 });
    }
    std::vector<limbs::Moving> moving(2);
    for (size_t i = 0; i < 2; i++) {
        moving[i].first = cells[i];
        moving[i].step = i == 0 ? &stands : &moves;
        moving[i].at = 0.5;
    }
    for (const int factor : { 2, 4 }) {
        const std::vector<glow::Picture> p = glow::Pictures(cells, { 0, 0, 40, 40, false, false }, factor, moving);
        REQUIRE(p.size() == 2);
        int least = 255;
        for (int y = 6 * factor; y < 30 * factor; y++) {
            int most = 0;
            for (const glow::Picture& one : p) {
                if (y >= one.top && y < one.top + one.height)
                    most += static_cast<int>(one.At(20 * factor, y) >> 8 & 0xFF);
            }
            least = std::min(least, most);
        }
        CHECK(least > 240);
        // Nor does one reach over the border, where its faint last row would
        // darken a bright neighbour. Soft sides differ a little when enlarged.
        const std::vector<glow::Picture> still = glow::Pictures(cells, { 0, 0, 40, 40, false, false }, factor, {});
        const auto cover = [factor](const glow::Picture& one, int y) {
            return y >= one.top && y < one.top + one.height ? static_cast<int>(one.At(20 * factor, y) >> 24) : 0;
        };
        for (int y = 14 * factor; y < 18 * factor; y++)
            CHECK(cover(p[1], y) <= cover(still[1], y) + 16);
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
        std::vector<uint8_t> out { 'I', '2', 'M', '1', static_cast<uint8_t>(body.size()), 0, 0, 0, 4, 3, 2, 1 };
        uLongf size = compressBound(static_cast<uLong>(body.size()));
        out.resize(12 + size);
        compress(out.data() + 12, &size, body.data(), static_cast<uLong>(body.size()));
        out.resize(12 + size);
        return out;
    };
    limbs::File f;
    bool reversed = false;
    REQUIRE(f.Parse(file(raw)));
    CHECK(f.Art() == 0x01020304);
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

TEST_CASE("limb motion: maps are only for the art they were made from", "[limb_motion]")
{
    namespace files = creature_pack_files;
    const auto print = [](uint8_t colour, int centre) {
        std::vector<uint8_t> image(48);
        for (size_t i = 0; i < image.size(); i++)
            image[i] = static_cast<uint8_t>(i < 16 ? colour * (i + 1) : 0);
        pack::File f;
        REQUIRE(f.Parse(files::File(0, { { 2, 2, 1, 1, 4, 4, centre, 2, image } }, '2', 2)));
        return f.Print();
    };
    // The same file has one print, other places another.
    CHECK(print(3, 2) == print(3, 2));
    CHECK(print(3, 2) != print(3, 3));
    // One that is read from the disk has the print of one in memory.
    files::Folder folder;
    const std::vector<uint8_t> art = files::File(0, { { 2, 2, 1, 1, 4, 4, 2, 2, std::vector<uint8_t>(48, 7) } }, '2', 2);
    folder.Write("A.I2C", art);
    pack::File parsed, loaded;
    REQUIRE(parsed.Parse(art));
    REQUIRE(loaded.Load(folder.Name() + "/A.I2C"));
    CHECK(parsed.Print() == loaded.Print());
    CHECK(parsed.Print() == limbs::OwnPrint(art.data(), 12 + 28));

    const std::vector<uint8_t> none(4, 0);
    std::vector<uint8_t> map { 'I', '2', 'M', '1', 4, 0, 0, 0, 4, 3, 2, 1 };
    uLongf size = compressBound(4);
    map.resize(12 + size);
    compress(map.data() + 12, &size, none.data(), 4);
    map.resize(12 + size);
    limbs::File maps;
    REQUIRE(maps.Parse(map));
    CHECK(limbs::Fits(maps, "A", 0x01020304));
    CHECK(!limbs::Fits(maps, "A", 0x01020305));
    CHECK(!limbs::Fits(maps, "A", 0));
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
