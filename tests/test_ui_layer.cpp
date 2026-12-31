// The HD pack's interface art: the files (platform/ui_pack.h) and the finer
// frame beside the engine's (platform/ui_layer.h).
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include <zlib.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#include "platform/parallel.h"
#include "platform/ui_layer.h"
#include "platform/ui_pack.h"

using namespace platform;

namespace {

const int kW = 70; // over two blocks
const int kH = 40;

struct Screen {
    std::vector<uint32_t> frame = std::vector<uint32_t>(kW * kH, 0x101010u);
    std::vector<text::Placement> at;
    int outW = kW * 2;
    int outH = kH * 2;

    explicit Screen(float scale = 2.0f)
        : outW(static_cast<int>(kW * scale))
        , outH(static_cast<int>(kH * scale))
    {
        text::Placement p;
        p.frame = { 0, 0, kW, kH };
        p.sx = p.sy = scale;
        p.clip = { 0, 0, outW, outH };
        at.push_back(p);
    }
    uint32_t& operator()(int x, int y) { return frame[static_cast<size_t>(y * kW + x)]; }
    const text::Overlay* Compose(ui_layer::Layer& layer) const { return layer.Compose(frame.data(), kW, kH, kW, at, outW, outH); }
    void Fill(const RECT& r, uint32_t colour)
    {
        for (LONG y = r.top; y < r.bottom; y++)
            std::fill_n(frame.begin() + y * kW + r.left, r.right - r.left, colour);
    }
};

// A piece in one colour, and what the engine drew of it.
void Put(ui_layer::Layer& layer, Screen& s, const RECT& r, uint32_t fine, uint32_t coarse)
{
    s.Fill(r, coarse);
    ui_layer::Draw d;
    d.width = r.right - r.left;
    d.height = r.bottom - r.top;
    const std::vector<uint32_t> pixels(static_cast<size_t>(d.width * d.height * 16), 0xFF000000u | fine);
    d.pixels = pixels.data();
    d.x = r.left;
    d.y = r.top;
    d.clip = { 0, 0, kW, kH };
    layer.Put(d, s.frame.data(), kW, kH, kW);
}

uint32_t Of(const text::Overlay& o, int x, int y) { return o.pixels[static_cast<size_t>(y) * static_cast<size_t>(o.width) + static_cast<size_t>(x)]; }

void U16(std::vector<unsigned char>& to, uint32_t v)
{
    to.push_back(static_cast<unsigned char>(v & 0xFF));
    to.push_back(static_cast<unsigned char>(v >> 8 & 0xFF));
}
void U32(std::vector<unsigned char>& to, uint32_t v)
{
    U16(to, v & 0xFFFF);
    U16(to, v >> 16);
}

}

TEST_CASE("the interface's finer pixels show where the engine's piece still does", "[ui_layer]")
{
    ui_layer::Layer layer;
    Screen s;
    CHECK(s.Compose(layer) == nullptr);
    Put(layer, s, { 30, 4, 40, 12 }, 0x204060u, 0x223344u);

    const text::Overlay* o = s.Compose(layer);
    REQUIRE(o != nullptr);
    CHECK(Of(*o, 60, 8) == 0xFF204060u);
    CHECK(Of(*o, 79, 23) == 0xFF204060u);
    CHECK(Of(*o, 59, 8) == 0u);
    CHECK(Of(*o, 80, 23) == 0u);
    const uint64_t version = o->version;
    REQUIRE(s.Compose(layer) != nullptr);
    CHECK(layer.Compose(s.frame.data(), kW, kH, kW, s.at, s.outW, s.outH)->version == version); // nothing changed

    // Something else over a part of it; text only marks the unused byte.
    s(33, 5) = 0xFFFFFFu;
    s(35, 5) |= 0x5A000000u;
    o = s.Compose(layer);
    CHECK(Of(*o, 66, 10) == 0u);
    CHECK(Of(*o, 70, 10) == 0xFF204060u);
    CHECK(o->version == version + 1);
    CHECK((o->dirty.left <= 66 && o->dirty.right >= 68 && o->dirty.right < 80));

    // Taken away again, as the pointer is.
    s(33, 5) = 0x223344u;
    CHECK(Of(*s.Compose(layer), 66, 10) == 0xFF204060u);

    layer.Forget({ 30, 4, 34, 12 });
    o = s.Compose(layer);
    CHECK(Of(*o, 66, 10) == 0u);
    CHECK(Of(*o, 68, 10) == 0xFF204060u);
    layer.Clear();
    o = s.Compose(layer);
    REQUIRE(o != nullptr); // once more, to take it away
    CHECK(o->empty);
    CHECK(Of(*o, 68, 10) == 0u);
    CHECK(s.Compose(layer) == nullptr);
}

TEST_CASE("a piece with holes is laid over what is behind it", "[ui_layer]")
{
    ui_layer::Layer layer;
    Screen s;
    Put(layer, s, { 0, 0, 8, 8 }, 0x000080u, 0x000070u);

    // One column of finer pixels is there, one half, two are holes.
    const RECT r = { 4, 0, 12, 1 };
    std::vector<uint32_t> pixels;
    for (int i = 0; i < 8 * 4 * 4; i++) {
        const uint32_t column[4] = { 0xFFFF0000u, 0x80FF0000u, 0u, 0u };
        pixels.push_back(column[i % 4]);
    }
    layer.Before(r, s.frame.data(), kW, kH, kW);
    s.Fill(r, 0x770000u);
    ui_layer::Draw d;
    d.pixels = pixels.data();
    d.width = 8;
    d.height = 1;
    d.opaque = false;
    d.x = 4;
    d.clip = { 0, 0, 10, kH };
    layer.Put(d, s.frame.data(), kW, kH, kW);

    const text::Overlay* const o = s.Compose(layer);
    REQUIRE(o != nullptr);
    CHECK(Of(*o, 8, 0) == 0xFFC00020u); // red, and half red over the finer blue
    CHECK(Of(*o, 9, 0) == 0xFF000080u); // the finer blue
    CHECK(Of(*o, 16, 0) == 0xFFC40404u); // over the frame's own grey
    CHECK(Of(*o, 17, 0) == 0xFF101010u);
    CHECK(Of(*o, 20, 0) == 0u); // outside the clip
}

TEST_CASE("a light changes the finer pixels as the engine's", "[ui_layer]")
{
    ui_layer::Layer layer;
    Screen s;
    s.Fill({ 0, 0, 1, 1 }, 0x010203u);
    ui_layer::Light light;
    light.plain = false;
    light.grey = true;
    for (size_t i = 0; i < 256; i++) {
        light.r[i] = static_cast<uint8_t>(i / 2);
        light.g[i] = static_cast<uint8_t>(i);
        light.b[i] = 7;
    }
    const std::vector<uint32_t> pixels(16, 0xFF204060u);
    ui_layer::Draw d;
    d.pixels = pixels.data();
    d.width = d.height = 1;
    d.clip = { 0, 0, kW, kH };
    d.light = &light;
    layer.Put(d, s.frame.data(), kW, kH, kW);
    CHECK(Of(*s.Compose(layer), 0, 0) == 0xFF183007u); // (32 + 64 + 96) / 4 = 48
}

TEST_CASE("a cell's shadow is as strong as the engine draws it", "[ui_layer]")
{
    // The thing, its shadow, an empty pixel and another away from the shadow.
    const std::vector<uint8_t> at { 2, 1, 0, 0 };
    std::vector<uint32_t> pixels(4 * 16, 0xFF000000u);
    const auto set = [&](int x, uint32_t c) {
        for (size_t y = 0; y < 4; y++)
            std::fill_n(pixels.begin() + static_cast<ptrdiff_t>(y * 16 + static_cast<size_t>(x) * 4), 4, c);
    };
    set(2, 0u);
    set(3, 0u);
    pixels[4] = 0xFFC08040u; // the thing reaches over into the shadow's pixel
    pixels[8] = 0xFF000000u; // and the shadow into the empty one

    const auto half = platform::ui_layer::WithShadow(pixels.data(), 4, 1, at, 0xFF000000u, 128);
    CHECK(half[0] == 0xFF000000u); // black, but the thing's
    CHECK(half[4] == 0xFFC08040u);
    CHECK(half[5] == 0x80000000u);
    CHECK(half[8] == 0x80000000u);
    CHECK(half[9] == 0u);
    CHECK(half[12] == 0u);

    const auto none = platform::ui_layer::WithShadow(pixels.data(), 4, 1, at, 0xFF000000u, 0);
    CHECK(none[0] == 0xFF000000u);
    CHECK(none[4] == 0xFFC08040u);
    CHECK(none[5] == 0u);
    CHECK(none[8] == 0u);
}

TEST_CASE("over the zoomed world the pointer keeps its soft edges", "[ui_layer][zoom]")
{
    // The frame shows the small copy of the world, in one colour; the zoomed
    // world is drawn under what DrawOver makes.
    const uint32_t world = 0x302010u;
    ui_layer::Layer layer;
    Screen s;
    s.Fill({ 0, 0, kW, kH }, world);
    const RECT view = { 0, 0, kW, 32 }; // a panel below
    const std::vector<uint32_t> copy(static_cast<size_t>(kW) * 32, world);
    const auto over = [&] {
        text::Overlay o;
        o.width = s.outW;
        o.height = s.outH;
        o.pixels.assign(static_cast<size_t>(o.width) * static_cast<size_t>(o.height), 0x12345678u);
        RECT drawn = {};
        layer.DrawOver(s.frame.data(), kW, kH, kW, copy, view, view, s.at[0], { { 0, 0, 10, 10 } }, o, &drawn);
        return o;
    };
    const auto piece = [&](int x, int y, uint32_t fine, uint32_t drawnAs) {
        const std::vector<uint32_t> pixels(16, fine);
        const RECT r = { x, y, x + 1, y + 1 };
        layer.Before(r, s.frame.data(), kW, kH, kW);
        s(x, y) = drawnAs;
        ui_layer::Draw d;
        d.pixels = pixels.data();
        d.width = d.height = 1;
        d.opaque = false;
        d.x = x;
        d.y = y;
        d.clip = { 0, 0, kW, kH };
        d.pointer = true;
        layer.Put(d, s.frame.data(), kW, kH, kW);
    };

    piece(20, 5, 0x80FF0000u, world); // an edge the engine drew nothing of
    piece(22, 5, 0x80FF0000u, 0xFF0000u); // one it drew
    piece(24, 5, 0xFF00FF00u, 0x00FF00u); // all there
    piece(24, 5, 0x800000FFu, 0x0000FFu); // and a number on the item
    piece(26, 33, 0xFF00FF00u, 0x00FF00u); // on the panel
    piece(2, 2, 0xFF00FF00u, 0x00FF00u); // hidden
    const text::Overlay o = over();
    CHECK(Of(o, 40, 10) == 0x80800000u); // nothing of the copy's colour
    CHECK(Of(o, 45, 11) == 0x80800000u);
    CHECK(Of(o, 48, 10) == 0xFF007F80u);
    CHECK(Of(o, 42, 10) == 0x12345678u); // the squares and texts drawn before stay
    CHECK(Of(o, 52, 66) == 0x12345678u);
    CHECK(Of(o, 4, 4) == 0x12345678u);

    // The pointer is gone: the world alone.
    s.Fill({ 0, 0, kW, 32 }, world);
    layer.ClearPointer();
    CHECK(Of(over(), 40, 10) == 0x12345678u);
}

TEST_CASE("a panel that is off is half as dark, its finer pixels with it", "[ui_layer]")
{
    ui_layer::Layer layer;
    Screen s;
    Put(layer, s, { 30, 4, 40, 12 }, 0x204161u, 0x223345u);
    s(33, 5) = 0xFFFFFFu; // the engine's own, over the piece
    s(35, 5) |= 0x5A000000u; // text
    REQUIRE(s.Compose(layer) != nullptr);

    // As render::ui_art::Shade does it: the layer first, then the frame.
    const auto shade = [&](const RECT& r) {
        layer.Shade(r, s.frame.data(), kW);
        for (LONG y = r.top; y < r.bottom; y++)
            for (LONG x = r.left; x < r.right; x++)
                s(x, y) = ui_layer::Half(s(x, y));
    };
    shade({ 32, 0, 66, 40 });
    CHECK(s(35, 5) == 0x5A111922u); // the tag stays
    const text::Overlay* o = s.Compose(layer);
    REQUIRE(o != nullptr);
    CHECK(Of(*o, 62, 10) == 0xFF204161u);
    CHECK(Of(*o, 64, 10) == 0xFF102030u);
    CHECK(Of(*o, 70, 10) == 0xFF102030u);
    CHECK(Of(*o, 79, 23) == 0xFF102030u);
    CHECK(Of(*o, 66, 10) == 0u);

    // The panel is on again.
    Put(layer, s, { 30, 4, 40, 12 }, 0x204161u, 0x223345u);
    CHECK(Of(*s.Compose(layer), 66, 10) == 0xFF204161u);
}

TEST_CASE("changes one at a time give the picture made at once", "[ui_layer]")
{
    for (const float scale : { 1.8f, 2.0f, 2.4f, 3.0f }) {
        ui_layer::Layer steps;
        ui_layer::Layer once;
        Screen a(scale);
        Screen b(scale);
        uint32_t seed = 5;
        const auto next = [&seed](uint32_t below) {
            seed = seed * 1664525u + 1013904223u;
            return static_cast<LONG>((seed >> 8) % below);
        };
        const text::Overlay* o = nullptr;
        for (int i = 0; i < 40; i++) {
            const LONG x = next(kW - 20);
            const LONG y = next(kH - 10);
            const RECT r = { x, y, x + 1 + next(19), y + 1 + next(9) };
            const uint32_t fine = static_cast<uint32_t>(next(0x1000000));
            if (i % 5 == 4) {
                a.Fill(r, fine);
                b.Fill(r, fine);
            } else {
                Put(steps, a, r, fine, fine ^ 0x010101u);
                Put(once, b, r, fine, fine ^ 0x010101u);
            }
            o = a.Compose(steps);
        }
        const text::Overlay* const whole = b.Compose(once);
        REQUIRE((o != nullptr && whole != nullptr));
        CHECK(o->pixels == whole->pixels);
    }
}

TEST_CASE("the world's place does not draw over panels shown larger", "[ui_layer]")
{
    // The world at 2 on the whole window, the frame's lowest rows over it at 3.
    ui_layer::Layer layer;
    Screen s;
    text::Placement panel;
    panel.frame = { 0, 28, 40, 40 };
    panel.x = 10;
    panel.y = 44;
    panel.sx = panel.sy = 3.0f;
    panel.clip = { 10, 44, 130, 80 };
    panel.ui = true;
    s.at.push_back(panel);
    Put(layer, s, { 0, 28, 20, 40 }, 0x204060u, 0x223344u);
    REQUIRE(s.Compose(layer) != nullptr);
    // A button changes. At 2 it would be at 40..56, 60..68.
    Put(layer, s, { 20, 30, 28, 34 }, 0x806040u, 0x443322u);
    const text::Overlay* const o = s.Compose(layer);
    REQUIRE(o != nullptr);
    CHECK(Of(*o, 45, 64) == 0xFF204060u); // the panel's, at 3
    CHECK(Of(*o, 80, 55) == 0xFF806040u); // the button, at 3
    CHECK(Of(*o, 110, 64) == 0u);
    // Beside the panel the world's own.
    CHECK(Of(*o, 4, 60) == 0xFF204060u);
}

TEST_CASE("a large change is drawn by several threads as by one", "[ui_layer]")
{
    const int w = 640;
    const int h = 400;
    std::vector<uint32_t> fine(static_cast<size_t>(w) * h * 16);
    for (size_t i = 0; i < fine.size(); i++)
        fine[i] = 0xFF000000u | static_cast<uint32_t>(i * 2654435761u >> 8);
    const std::vector<uint32_t> frame(static_cast<size_t>(w) * h, 0x336699u);
    text::Placement at;
    at.frame = { 0, 0, w, h };
    at.x = 3.0f;
    at.sx = at.sy = 2.4f;
    at.clip = { 0, 0, 1540, 960 };
    // All at once, and forty lines at a time.
    std::vector<uint32_t> seen[2];
    for (int way = 0; way < 2; way++) {
        ui_layer::Layer layer;
        const text::Overlay* o = nullptr;
        for (int top = 0; top < h; top += way == 0 ? h : 20) {
            ui_layer::Draw draw;
            draw.pixels = fine.data();
            draw.width = w;
            draw.height = h;
            draw.opaque = true;
            draw.clip = { 0, top, w, way == 0 ? h : top + 20 };
            layer.Put(draw, frame.data(), w, h, w);
            o = layer.Compose(frame.data(), w, h, w, { at }, 1540, 960);
            REQUIRE(o != nullptr);
        }
        seen[way] = o->pixels;
    }
    CHECK(seen[0] == seen[1]);
}

TEST_CASE("work on several threads is done once each, also inside other work", "[parallel]")
{
    std::vector<std::atomic<int>> done(300);
    parallel::For(30, [&](int i) { parallel::For(10, [&](int k) { done[static_cast<size_t>(i * 10 + k)]++; }); });
    CHECK(std::all_of(done.begin(), done.end(), [](const std::atomic<int>& n) { return n == 1; }));
}

TEST_CASE("an interface pack gives the pieces it has", "[ui_pack]")
{
    const std::filesystem::path folder = std::filesystem::temp_directory_path() / ("iwd2r_ui_pack_" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    std::filesystem::create_directories(folder / "ui");

    // Two pieces of 1x1 with one picture, one without, one that is damaged.
    std::vector<unsigned char> raw = { 4 };
    for (int row = 0; row < 4; row++) {
        for (int i = 0; i < 16; i++)
            raw.push_back(static_cast<unsigned char>(row == 0 ? 10 + i : 1)); // each row one more than the last
    }
    std::vector<unsigned char> packed(compressBound(static_cast<uLong>(raw.size())));
    uLongf size = static_cast<uLongf>(packed.size());
    REQUIRE(compress(packed.data(), &size, raw.data(), static_cast<uLong>(raw.size())) == Z_OK);
    std::vector<unsigned char> file = { 'H', 'D', 'U', '1' };
    U16(file, 4);
    U16(file, 4);
    U32(file, 0);
    for (const uint32_t bytes : { static_cast<uint32_t>(size), 0u, static_cast<uint32_t>(size), 5u }) {
        U16(file, 1);
        U16(file, 1);
        U32(file, 77);
        U32(file, 12 + 4 * 16 + (bytes == 5 ? 1 : 0));
        U32(file, bytes);
    }
    file.insert(file.end(), packed.begin(), packed.begin() + static_cast<ptrdiff_t>(size));
    std::ofstream(folder / "ui" / "button.hdb", std::ios::binary).write(reinterpret_cast<const char*>(file.data()), static_cast<std::streamsize>(file.size()));

    CHECK_FALSE(ui_pack::SetFolder((folder / "none").string()));
    CHECK_FALSE(ui_pack::Available());
    REQUIRE(ui_pack::SetFolder(folder.string()));
    CHECK(ui_pack::Has(ui_pack::Kind::Cell, "BUTTON"));
    CHECK_FALSE(ui_pack::Has(ui_pack::Kind::Mosaic, "BUTTON"));
    ui_pack::Piece piece;
    CHECK(ui_pack::Find(ui_pack::Kind::Cell, "Button", 0, &piece));
    CHECK(piece.check == 77);
    CHECK_FALSE(ui_pack::Find(ui_pack::Kind::Cell, "BUTTON", 1, &piece));
    CHECK_FALSE(ui_pack::Find(ui_pack::Kind::Cell, "BUTTON", 4, &piece));

    const auto picture = ui_pack::Load(ui_pack::Kind::Cell, "BUTTON", 0);
    REQUIRE(picture != nullptr);
    CHECK_FALSE(picture->opaque);
    CHECK(picture->pixels.size() == 16);
    CHECK(picture->pixels[0] == 0x0D0C0B0Au);
    CHECK(picture->pixels[4] == 0x0E0D0C0Bu);
    CHECK(ui_pack::Load(ui_pack::Kind::Cell, "BUTTON", 2) == picture);
    CHECK(ui_pack::Reads() == 1);
    CHECK(ui_pack::Load(ui_pack::Kind::Cell, "BUTTON", 3) == nullptr);

    // Read ahead, each once, the damaged one too.
    REQUIRE(ui_pack::SetFolder(folder.string()));
    ui_pack::Prepare(ui_pack::Kind::Cell, "BUTTON", { 0, 1, 2, 3, 4 });
    CHECK(ui_pack::Reads() == 2);
    const auto ahead = ui_pack::Load(ui_pack::Kind::Cell, "BUTTON", 2);
    REQUIRE(ahead != nullptr);
    CHECK(ahead->pixels == picture->pixels);
    CHECK(ui_pack::Load(ui_pack::Kind::Cell, "BUTTON", 3) == nullptr);
    CHECK(ui_pack::Reads() == 2);

    // As pack_ui.py's check of the same two pixels.
    CHECK(ui_pack::Check({ 0u, 0xFF030201u }) == 0xD835D02Cu);
    ui_pack::SetFolder("");
    CHECK_FALSE(ui_pack::Available());
    std::error_code ignored;
    std::filesystem::remove_all(folder, ignored);
}
