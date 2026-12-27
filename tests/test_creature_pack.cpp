// The HD pack's creatures: the pack file, and painting a creature from it
// (platform/creature_pack, platform/sprite_layer).
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "creature_pack_files.h"
#include "platform/creature_pack.h"
#include "platform/sprite_layer.h"

#include <cstdint>
#include <cstdlib>
#include <memory>
#include <string>
#include <thread>
#include <vector>

namespace pack = platform::creature_pack;
namespace sprites = platform::sprites;

namespace {

const uint32_t G = 0x00204060; // the ground
const uint32_t C = 0x00F0C080; // the creature
const uint32_t K = 0x0000FF00; // the FX surface's transparent colour

// A pack file with one w1 x h1 frame whose 4x image is given.
std::vector<uint8_t> OneFrame(int w1, int h1, int w, int h, int cx, int cy, const std::vector<uint8_t>& image)
{
    return creature_pack_files::File(0, { { w1, h1, 0, 0, w, h, cx, cy, image } });
}

// A 2x1 creature at (1, 1): colour 2, shadow 1.
pack::Cell Creature()
{
    pack::Cell c;
    c.x = 1;
    c.y = 1;
    c.frame.width1 = 2;
    c.frame.height1 = 1;
    c.frame.width = 8;
    c.frame.height = 4;
    c.original = { 2, 1 };
    c.pixels = std::make_shared<const std::vector<uint8_t>>(std::vector<uint8_t> {
        0, 2, 2, 2, 1, 1, 1, 1, //
        2, 2, 2, 2, 1, 1, 1, 1, //
        2, 2, 2, 2, 1, 1, 1, 1, //
        2, 2, 2, 2, 1, 1, 1, 1, //
    });
    c.palette.assign(256, C);
    c.palette[1] = 0;
    c.key = K;
    c.blend = pack::Blend::ClearShadow;
    return c;
}

}

TEST_CASE("creature pack: a file gives back its frames, a damaged one nothing", "[creature_pack]")
{
    const std::vector<uint8_t> image = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 };
    const std::vector<uint8_t> bytes = OneFrame(1, 1, 4, 4, -4, 8, image);
    pack::File file;
    REQUIRE(file.Parse(bytes));
    REQUIRE(file.Find(1) == nullptr);
    const pack::Frame* f = file.Find(0);
    REQUIRE(f != nullptr);
    REQUIRE(f->centerX == -4);
    REQUIRE(f->centerY == 8);
    REQUIRE(file.Pixels(*f) == image);

    // Cut anywhere, the file is refused or the frame is.
    for (size_t n = 0; n < bytes.size(); n++) {
        pack::File cut;
        REQUIRE_FALSE(cut.Parse(std::vector<uint8_t>(bytes.begin(), bytes.begin() + static_cast<ptrdiff_t>(n))));
    }
    std::vector<uint8_t> bad = bytes;
    bad[42] = static_cast<uint8_t>(bad[42] ^ 0xFF);
    REQUIRE(file.Parse(bad));
    REQUIRE(file.Pixels(*file.Find(0)).empty());
}

TEST_CASE("creature pack: names cannot leave the folder", "[creature_pack]")
{
    const creature_pack_files::Folder folder;
    REQUIRE_FALSE(pack::SetFolder("/nonexistent"));
    REQUIRE_FALSE(pack::HasFolder());
    REQUIRE_FALSE(pack::SetFolder(folder.Name())); // no pack file in it
    REQUIRE_FALSE(pack::HasFolder());
    folder.Write("BLANK.I2C", OneFrame(1, 1, 4, 4, 0, 0, std::vector<uint8_t>(16)));
    REQUIRE(pack::SetFolder(folder.Name()));
    REQUIRE(pack::HasFolder());
    REQUIRE(pack::Open("CHMB1G1") == nullptr);
    REQUIRE(pack::Open("../../etc/passwd") == nullptr);
    REQUIRE(pack::Open("C:/BLANK") == nullptr);
    REQUIRE(pack::Open("") == nullptr);
    pack::BeginFrame();
    REQUIRE(pack::Open("blank") != nullptr);
    REQUIRE(pack::SetFolder(folder.Name() + "/"));
    REQUIRE(pack::Open("Blank") != nullptr);
    REQUIRE(pack::SetFolder(""));
    REQUIRE_FALSE(pack::HasFolder());
    REQUIRE(pack::Open("BLANK") == nullptr);
}

TEST_CASE("creature pack: damaged files on disk are left to the game's frames", "[creature_pack]")
{
    const std::vector<uint8_t> image = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 };
    const std::vector<uint8_t> good = OneFrame(1, 1, 4, 4, 0, 0, image);
    const creature_pack_files::Folder folder;
    folder.Write("GOOD.I2C", good);
    folder.Write("EMPTY.I2C", {});
    folder.Write("SHORT.I2C", { good.begin(), good.end() - 1 });
    folder.Write("HEADER.I2C", { good.begin(), good.begin() + 8 });
    folder.Write("OTHER.I2C", std::vector<uint8_t>(200, 0x42));
    std::vector<uint8_t> garbled = good;
    garbled[42] = static_cast<uint8_t>(garbled[42] ^ 0xFF);
    folder.Write("GARBLED.I2C", garbled);
    // 8192 x 8192 from a few bytes: refused before 64 MB are asked for.
    std::vector<uint8_t> huge = good;
    huge[12 + 9] = 0x20;
    huge[12 + 11] = 0x20;
    huge[12 + 8] = huge[12 + 10] = 0;
    folder.Write("HUGE.I2C", huge);

    REQUIRE(pack::SetFolder(folder.Name()));
    for (const char* const name : { "EMPTY", "SHORT", "HEADER", "OTHER", "HUGE", "ABSENT" }) {
        INFO(name);
        pack::BeginFrame();
        REQUIRE(pack::Open(name) == nullptr);
        REQUIRE(pack::Open(name) == nullptr);
    }
    REQUIRE(pack::Held() == 0);

    pack::BeginFrame();
    const auto file = pack::Open("GARBLED");
    REQUIRE(file != nullptr);
    REQUIRE(pack::Decoded(*file, *file->Find(0)) == nullptr);
    REQUIRE(pack::Decoded(*file, *file->Find(0)) == nullptr);

    pack::BeginFrame();
    const auto fine = pack::Open("GOOD");
    REQUIRE(fine != nullptr);
    const pack::Image first = pack::Decoded(*fine, *fine->Find(0));
    REQUIRE(first != nullptr);
    REQUIRE(*first == image);
    REQUIRE(pack::Decoded(*fine, *fine->Find(0)) == first); // not decompressed again
    pack::Frame other = *fine->Find(0);
    other.width = 8;
    REQUIRE(pack::Decoded(*fine, other) == nullptr);
}

TEST_CASE("creature pack: memory stays within its limit", "[creature_pack]")
{
    // Each image is 16 MB of nothing: nine of them are over the 128 MB kept.
    const std::vector<uint8_t> bytes = OneFrame(1024, 1024, 4096, 4096, 0, 0, std::vector<uint8_t>(size_t { 4096 } * 4096));
    const creature_pack_files::Folder folder;
    for (int i = 0; i < 10; i++)
        folder.Write("BIG" + std::to_string(i) + ".I2C", bytes);
    REQUIRE(pack::SetFolder(folder.Name()));
    for (int i = 0; i < 10; i++) {
        pack::BeginFrame();
        const auto file = pack::Open("BIG" + std::to_string(i));
        REQUIRE(file != nullptr);
        REQUIRE(pack::Decoded(*file, *file->Find(0)) != nullptr);
        REQUIRE(pack::Held() <= (size_t { 129 } << 20));
    }
}

TEST_CASE("creature pack: colour, half-bright shadow and averaged edges", "[creature_pack]")
{
    const std::vector<pack::Cell> cells = { Creature() };
    const std::vector<pack::Paint> coarse = pack::Coarse(cells, 0, 0, 4, 3);
    REQUIRE(coarse[0].Nothing());
    REQUIRE(coarse[5].Over(G) == C);
    REQUIRE(coarse[6].Over(G) == 0x00102030);

    const std::vector<pack::Paint> full = pack::Fine(cells, 4, 1, 1, 2, 1);
    REQUIRE(full.size() == 32);
    REQUIRE(full[0].Nothing());
    REQUIRE(full[1].Over(G) == C);
    REQUIRE(full[4].Over(G) == 0x00102030);

    // At 2x the corner is one part ground and three parts creature.
    const std::vector<pack::Paint> half = pack::Fine(cells, 2, 1, 1, 2, 1);
    REQUIRE(half.size() == 8);
    REQUIRE(half[0].Over(G) == 0x00BCA078);
    REQUIRE(half[1].Over(G) == C);
}

TEST_CASE("creature pack: a see-through creature, and the transparent colour erases", "[creature_pack]")
{
    pack::Cell c = Creature();
    c.blend = pack::Blend::Translucent;
    c.trans = 128;
    REQUIRE(pack::Coarse({ c }, 0, 0, 4, 3)[5].Over(0) == 0x00786040);
    pack::Cell erase = Creature();
    erase.palette.assign(256, K);
    erase.blend = pack::Blend::Plain;
    REQUIRE(pack::Coarse({ Creature(), erase }, 0, 0, 4, 3)[5].Nothing());
}

TEST_CASE("creature pack: walls hide it, other colours are left alone", "[creature_pack]")
{
    std::vector<pack::Paint> coarse(5);
    for (size_t i = 1; i < 5; i++)
        coarse[i] = { 0, 0xF000, 0xC000, 0x8000 };
    const std::vector<uint32_t> before(5, G);
    // Drawn, drawn, behind a wall, drawn; the first pixel is not its own.
    REQUIRE(pack::Visible(coarse, before, { G, C, C, G, C }, 5, 1) == std::vector<uint8_t> { 1, 1, 1, 0, 1 });
    // One pixel of four has something else in it, then two.
    REQUIRE(pack::Visible(coarse, before, { G, C, 0x00FF0000, C, C }, 5, 1) == std::vector<uint8_t> { 1, 1, 2, 1, 1 });
    REQUIRE(pack::Visible(coarse, before, { G, C, 0x00FF0000, 0x00FF0000, C }, 5, 1).empty());
    // Every other pixel: a wall that the party shows through.
    const std::vector<pack::Paint> square(16, pack::Paint { 0, 0xF000, 0xC000, 0x8000 });
    const std::vector<uint8_t> seen = pack::Visible(square, std::vector<uint32_t>(16, G), { C, G, C, G, G, C, G, C, C, G, C, G, G, C, G, C }, 4, 4);
    REQUIRE(seen.size() == 16);
    CHECK(seen[5] == 3);
    CHECK(seen[6] == 3);
    // A blank creature (MGENSC): nothing to show and nothing wrong, unless
    // something else was drawn with it.
    const std::vector<pack::Paint> blank(5);
    REQUIRE(pack::Visible(blank, before, before, 5, 1) == std::vector<uint8_t>(5, 0));
    REQUIRE(pack::Visible(blank, before, { G, G, C, G, G }, 5, 1).empty());
}

TEST_CASE("creature pack: the layer shows it only while the frame is unchanged", "[creature_pack]")
{
    const std::vector<pack::Cell> cells = { Creature() };
    const RECT rect = { 1, 1, 3, 2 };
    const std::vector<uint32_t> before(2, G);
    const std::vector<uint32_t> after = { C, 0x00102030 };
    sprites::Layer layer(4);
    layer.BeginFrame();
    layer.AddPainted(4, 3, rect, before, after, { 1, 1 }, pack::Fine(cells, 4, 1, 1, 2, 1));

    std::vector<uint32_t> frame(12, G);
    frame[5] = C;
    frame[6] = 0x00102030;
    platform::text::Placement p;
    p.frame = { 0, 0, 4, 3 };
    p.sx = 4.0f;
    p.sy = 4.0f;
    p.clip = { 0, 0, 16, 12 };
    REQUIRE(layer.Compose(frame.data(), 4, 3, 4, { p }, 16, 12, nullptr, RECT {}));
    REQUIRE(layer.Result().pixels[4 * 16 + 4] == (0xFF000000u | G));
    REQUIRE(layer.Result().pixels[4 * 16 + 5] == (0xFF000000u | C));
    frame[5] = 0;
    REQUIRE(layer.Compose(frame.data(), 4, 3, 4, { p }, 16, 12, nullptr, RECT {}));
    REQUIRE(layer.Result().pixels[4 * 16 + 5] == 0);
}

TEST_CASE("creature pack: Ctrl+Shift+C forgets the creatures, and does nothing at World Scale 1", "[creature_pack]")
{
    sprites::Layer& layer = sprites::WorldLayer();
    const int factor = layer.Factor();
    layer.SetFactor(4);
    sprites::SetEnabled(true);
    layer.AddPainted(4, 3, { 1, 1, 3, 2 }, { G, G }, { C, 0x00102030 }, { 1, 1 }, pack::Fine({ Creature() }, 4, 1, 1, 2, 1));
    std::vector<uint32_t> frame(12, G);
    frame[5] = C;
    frame[6] = 0x00102030;
    platform::text::Placement p;
    p.frame = { 0, 0, 4, 3 };
    p.sx = 4.0f;
    p.sy = 4.0f;
    p.clip = { 0, 0, 16, 12 };
    REQUIRE(layer.Compose(frame.data(), 4, 3, 4, { p }, 16, 12, nullptr, RECT {}));
    REQUIRE_FALSE(sprites::Toggle());
    REQUIRE(sprites::Toggle());
    REQUIRE_FALSE(layer.Compose(frame.data(), 4, 3, 4, { p }, 16, 12, nullptr, RECT {}));
    REQUIRE(layer.Result().empty);

    // A save's picture, drawn on the AI thread, leaves the layer alone.
    REQUIRE(sprites::Drawing());
    bool other = true;
    std::thread([&other] { other = sprites::Drawing(); }).join();
    REQUIRE_FALSE(other);

    layer.SetFactor(0);
    sprites::SetEnabled(false);
    REQUIRE_FALSE(sprites::Toggle());
    REQUIRE_FALSE(sprites::Enabled());
    layer.SetFactor(factor);
}

namespace {

// One mixed pixel: first and second index, the second's share and the
// coverage, both of 15.
struct Mixed {
    uint8_t first;
    uint8_t second;
    uint8_t share;
    uint8_t cover;
};

std::vector<uint8_t> Planes(const std::vector<Mixed>& pixels)
{
    std::vector<uint8_t> out(pixels.size() * 3);
    for (size_t i = 0; i < pixels.size(); i++) {
        out[i] = pixels[i].first;
        out[pixels.size() + i] = pixels[i].second;
        out[2 * pixels.size() + i] = static_cast<uint8_t>(pixels[i].share | pixels[i].cover << 4);
    }
    return out;
}

// A creature of one game pixel at (0, 0), drawn 2x2 from the given pixels.
pack::Cell MixedCell(const std::vector<Mixed>& pixels, const std::vector<uint32_t>& palette)
{
    pack::Cell c;
    c.frame.width1 = 1;
    c.frame.height1 = 1;
    c.frame.width = 2;
    c.frame.height = 2;
    c.original = { 4 };
    c.pixels = std::make_shared<const std::vector<uint8_t>>(Planes(pixels));
    c.scale = 2;
    c.mixed = true;
    c.palette = palette;
    c.key = K;
    return c;
}

int Red(uint32_t rgb) { return static_cast<int>(rgb >> 16 & 0xFF); }

}

TEST_CASE("creature pack: mixed files, whole and damaged, in memory and on disk", "[creature_pack]")
{
    const std::vector<uint8_t> image = Planes({ { 4, 5, 3, 15 }, { 6, 6, 0, 8 }, { 0, 0, 0, 0 }, { 1, 9, 7, 15 } });
    const std::vector<uint8_t> bytes = creature_pack_files::File(0, { { 1, 1, 0, 0, 2, 2, 1, 1, image }, { 0, 0, 0, 0, 0, 0, 0, 0, {} } }, '2', 2);
    pack::File file;
    REQUIRE(file.Parse(bytes));
    REQUIRE(file.Mixed());
    REQUIRE(file.Scale() == 2);
    REQUIRE(file.Pixels(*file.Find(0)) == image);
    REQUIRE(file.Pixels(*file.Find(1)).empty());

    const creature_pack_files::Folder folder;
    folder.Write("MIXED.I2C", bytes);
    folder.Write("OLD.I2C", OneFrame(1, 1, 4, 4, 0, 0, std::vector<uint8_t>(16, 7)));
    // Only the new kind comes at 2x, and none at 3x.
    folder.Write("OLD2.I2C", creature_pack_files::File(0, { { 1, 1, 0, 0, 2, 2, 0, 0, std::vector<uint8_t>(4, 7) } }, '1', 2));
    folder.Write("NEW3.I2C", creature_pack_files::File(0, { { 1, 1, 0, 0, 2, 2, 0, 0, image } }, '2', 3));
    // One plane where three are due.
    folder.Write("THIN.I2C", creature_pack_files::File(0, { { 1, 1, 0, 0, 2, 2, 0, 0, std::vector<uint8_t>(4, 7) } }, '2', 2));
    REQUIRE(pack::SetFolder(folder.Name()));
    pack::BeginFrame();
    const auto mixed = pack::Open("MIXED");
    REQUIRE(mixed != nullptr);
    REQUIRE(*pack::Decoded(*mixed, *mixed->Find(0)) == image);
    const auto old = pack::Open("OLD");
    REQUIRE(old != nullptr);
    REQUIRE_FALSE(old->Mixed());
    REQUIRE(pack::Decoded(*old, *old->Find(0))->size() == 16);
    REQUIRE(pack::Open("OLD2") == nullptr);
    REQUIRE(pack::Open("NEW3") == nullptr);
    pack::BeginFrame();
    const auto thin = pack::Open("THIN");
    REQUIRE(thin != nullptr);
    REQUIRE(pack::Decoded(*thin, *thin->Find(0)) == nullptr);
    for (size_t n = 0; n < bytes.size(); n++) {
        pack::File cut;
        REQUIRE_FALSE(cut.Parse(std::vector<uint8_t>(bytes.begin(), bytes.begin() + static_cast<ptrdiff_t>(n))));
    }
}

TEST_CASE("creature pack: a mixed pixel takes the live palette and covers part of the ground", "[creature_pack]")
{
    std::vector<uint32_t> palette(256, 0);
    palette[4] = 0x00F00000;
    palette[5] = 0x00780000;
    palette[16] = 0x000000F0;
    const std::vector<Mixed> pixels = { { 4, 5, 5, 15 }, { 4, 16, 9, 15 }, { 4, 4, 0, 6 }, { 0, 0, 0, 0 } };
    std::vector<pack::Paint> fine = pack::Fine({ MixedCell(pixels, palette) }, 2, 0, 0, 1, 1);
    REQUIRE(fine[0].Over(G) == 0x00C80000); // a third of the way from step to step
    REQUIRE(fine[1].Over(G) == 0x00600090); // the border of two ranges
    REQUIRE(fine[2].Over(G) == 0x00732639); // 40% over the ground
    REQUIRE(fine[3].Nothing());

    // The player picks another colour, or the creature turns to stone: the
    // same file gives the same shading of it.
    palette[4] = 0x00808080;
    palette[5] = 0x00202020;
    fine = pack::Fine({ MixedCell(pixels, palette) }, 2, 0, 0, 1, 1);
    REQUIRE(fine[0].Over(G) == 0x00606060);

    // Where the palette has the surface's transparent colour nothing is drawn.
    palette[4] = K;
    fine = pack::Fine({ MixedCell(pixels, palette) }, 2, 0, 0, 1, 1);
    REQUIRE(fine[2].Nothing());
}

TEST_CASE("creature pack: mixing before the palette effects or after gives the same colour", "[creature_pack]")
{
    // Tint, light and stone change each palette entry; a pixel between two
    // steps must end where the effect would have put its own colour.
    for (const int tint : { 256, 180, 60 }) {
        for (int share = 0; share <= 15; share++) {
            std::vector<uint32_t> palette(256, 0);
            const int a = 200;
            const int b = 90;
            palette[10] = static_cast<uint32_t>(a * tint / 256) << 16;
            palette[11] = static_cast<uint32_t>(b * tint / 256) << 16;
            const uint8_t s = static_cast<uint8_t>(share);
            const std::vector<pack::Paint> fine = pack::Fine({ MixedCell({ { 10, 11, s, 15 }, { 10, 11, s, 15 }, { 10, 11, s, 15 }, { 10, 11, s, 15 } }, palette) }, 2, 0, 0, 1, 1);
            const int exact = (a * (15 - share) + b * share) * tint / (15 * 256);
            REQUIRE(std::abs(Red(fine[0].Over(0)) - exact) <= 1);
        }
    }
}

TEST_CASE("creature pack: mixed shadows, see-through creatures, and a weapon from an old file", "[creature_pack]")
{
    std::vector<uint32_t> palette(256, C);
    palette[1] = 0;
    pack::Cell body = MixedCell({ { 1, 1, 0, 15 }, { 1, 1, 0, 5 }, { 1, 4, 15, 15 }, { 4, 4, 0, 15 } }, palette);
    body.blend = pack::Blend::ClearShadow;
    std::vector<pack::Paint> fine = pack::Fine({ body }, 2, 0, 0, 1, 1);
    REQUIRE(fine[0].Over(G) == 0x00102030);
    REQUIRE(Red(fine[1].Over(G)) == 0x20 - 0x20 / 6 - 1); // a third of the shadow
    REQUIRE(fine[2].Over(G) == C);

    // Invisible to others, seen by the party.
    body.blend = pack::Blend::Translucent;
    body.trans = 128;
    fine = pack::Fine({ body }, 2, 0, 0, 1, 1);
    REQUIRE(fine[3].Over(0) == 0x00786040);

    // A 4x image of the old kind over it, at each scale the screen may have.
    pack::Cell weapon;
    weapon.frame.width1 = weapon.frame.height1 = 1;
    weapon.frame.width = weapon.frame.height = 4;
    weapon.original = { 3 };
    weapon.pixels = std::make_shared<const std::vector<uint8_t>>(std::vector<uint8_t> { 3, 3, 0, 0, 3, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 });
    weapon.palette.assign(256, 0x00FFFFFF);
    weapon.key = K;
    body.blend = pack::Blend::Plain;
    REQUIRE(pack::Fine({ body, weapon }, 2, 0, 0, 1, 1)[0].Over(0) == 0x00FFFFFF);
    REQUIRE(pack::Fine({ body, weapon }, 2, 0, 0, 1, 1)[3].Over(0) == C);
    const std::vector<pack::Paint> four = pack::Fine({ body, weapon }, 4, 0, 0, 1, 1);
    REQUIRE(four.size() == 16);
    REQUIRE(four[0].Over(0) == 0x00FFFFFF);
    REQUIRE(four[15].Over(0) == C);
    REQUIRE(pack::Fine({ body, weapon }, 1, 0, 0, 1, 1).size() == 1);
    const RECT reach = pack::Reach({ body, weapon });
    REQUIRE(reach.right == 1);
    REQUIRE(reach.bottom == 1);
}
