// The HD pack's pictures and movies (platform/png.h, backdrop.h, movie.h).
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/area_pack.h"
#include "platform/backdrop.h"
#include "platform/map_layer.h"
#include "platform/movie.h"
#include "platform/png.h"
#include "platform/sprite_layer.h"

#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <string>
#include <thread>
#include <vector>

namespace {

// A pack folder of its own, removed with everything in it.
struct Pack {
    std::filesystem::path root = std::filesystem::temp_directory_path() / ("iwd2r_hd_pack_" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    Pack()
    {
        std::filesystem::create_directories(root / "chapters");
        std::filesystem::create_directories(root / "movies");
        std::filesystem::create_directories(root / "areas");
    }
    ~Pack()
    {
        platform::backdrop::SetFolder("");
        platform::movie::SetFolder("");
        platform::area_pack::SetFolder("");
        std::error_code ignored;
        std::filesystem::remove_all(root, ignored);
    }
};

}

TEST_CASE("png reader returns what the writer wrote and refuses damaged files", "[png][hd_pack]")
{
    Pack pack;
    const std::string path = (pack.root / "a.png").string();
    std::vector<uint32_t> pixels(17 * 9);
    for (size_t i = 0; i < pixels.size(); i++)
        pixels[i] = static_cast<uint32_t>(i * 2654435761u) & 0xFFFFFF;
    REQUIRE(platform::WritePng(path.c_str(), pixels.data(), 17, 9, 17 * 4));
    std::vector<uint32_t> read;
    int w = 0;
    int h = 0;
    REQUIRE(platform::ReadPng(path.c_str(), &read, &w, &h));
    CHECK(w == 17);
    CHECK(h == 9);
    CHECK(read == pixels);

    std::filesystem::resize_file(path, std::filesystem::file_size(path) / 2);
    CHECK_FALSE(platform::ReadPng(path.c_str(), &read, &w, &h));
    std::ofstream(path, std::ios::binary) << "not a picture";
    CHECK_FALSE(platform::ReadPng(path.c_str(), &read, &w, &h));
    CHECK_FALSE(platform::ReadPng((pack.root / "none.png").string().c_str(), &read, &w, &h));
}

TEST_CASE("a chapter picture shows where the frame still holds it", "[hd_pack]")
{
    namespace backdrop = platform::backdrop;
    Pack pack;
    CHECK_FALSE(backdrop::SetFolder(pack.root.string()));
    const std::vector<uint32_t> art(32 * 18, 0x204060u);
    REQUIRE(platform::WritePng((pack.root / "chapters" / "guichp0b.png").string().c_str(), art.data(), 32, 18, 32 * 4));
    REQUIRE(backdrop::SetFolder(pack.root.string()));
    CHECK_FALSE(backdrop::Show("GUICHP1B"));
    REQUIRE(backdrop::Show("GUICHP0B"));

    std::vector<uint32_t> frame = backdrop::Coarse(16, 9);
    REQUIRE(frame.size() == 16 * 9);
    CHECK(frame[0] == 0x204060u);
    frame[5 * 16 + 5] = 0xFFFFFFu; // a control's pixel, black included
    frame[5 * 16 + 6] = 0x000000u;
    platform::text::Placement p;
    p.frame = { 0, 0, 16, 9 };
    p.sx = 2.0f;
    p.sy = 2.0f;
    p.clip = { 0, 0, 32, 18 };
    const std::vector<platform::text::Placement> placements { p };
    const RECT noText = {};
    const platform::text::Overlay& o = backdrop::Compose(frame.data(), 16, 9, 16, placements, 32, 18, nullptr, noText);
    REQUIRE(o.pixels.size() == 32 * 18);
    CHECK(o.pixels[0] == 0xFF204060u);
    CHECK(o.pixels[10 * 32 + 10] == 0u);
    CHECK(o.pixels[11 * 32 + 13] == 0u);
    CHECK(o.pixels[10 * 32 + 14] == 0xFF204060u);
    backdrop::Hide();
    CHECK_FALSE(backdrop::Shown());
}

TEST_CASE("the movie library is there only with a pack that has movies", "[hd_pack]")
{
    namespace movie = platform::movie;
    Pack pack;
    CHECK_FALSE(movie::SetFolder(pack.root.string()));
    CHECK_FALSE(movie::Available());
    std::ofstream(pack.root / "movies" / "INTRO.mpg", std::ios::binary) << "not a movie";
    REQUIRE(movie::SetFolder(pack.root.string()));
    CHECK(movie::Available());
    CHECK(movie::Entry("_BinkNoSuchThing@4") == nullptr);

    // A movie the pack lacks, or cannot be played, is over at once and shows
    // nothing; the engine goes on to the next.
    using Open = void*(WINAPI*)(const char*, UINT);
    using Call = int(WINAPI*)(void*);
    const auto open = reinterpret_cast<Open>(movie::Entry("_BinkOpen@8"));
    const auto wait = reinterpret_cast<Call>(movie::Entry("_BinkWait@4"));
    const auto close = reinterpret_cast<void(WINAPI*)(void*)>(movie::Entry("_BinkClose@4"));
    REQUIRE((open && wait && close));
    for (const char* name : { "C:\\game\\data\\BISLOGO.mve", "C:\\game\\data\\INTRO.mve" }) {
        void* const bink = open(name, 0);
        REQUIRE(bink != nullptr);
        CHECK(wait(bink) == 0);
        CHECK(movie::Current() == nullptr);
        close(bink);
    }
}

TEST_CASE("a movie closed on hold goes on where it was, any other starts over", "[hd_pack]")
{
    namespace movie = platform::movie;
    Pack pack;
    // Two seconds of a test picture, 25 a second.
    const auto from = std::filesystem::path(IWD2R_SOURCE_DIR) / "tests" / "fixtures" / "movie.mpg";
    std::filesystem::copy_file(from, pack.root / "movies" / "INTRO.mpg");
    std::filesystem::copy_file(from, pack.root / "movies" / "END.mpg");
    REQUIRE(movie::SetFolder(pack.root.string()));
    using Open = void*(WINAPI*)(const char*, UINT);
    const auto open = reinterpret_cast<Open>(movie::Entry("_BinkOpen@8"));
    const auto close = reinterpret_cast<void(WINAPI*)(void*)>(movie::Entry("_BinkClose@4"));
    const auto until = [](int picture) {
        for (int i = 0; i < 500 && movie::SubtitleFrame(0) < picture; i++) {
            movie::Current();
            std::this_thread::sleep_for(std::chrono::milliseconds(10));
        }
        return movie::SubtitleFrame(0);
    };

    void* bink = open("INTRO.mve", 0);
    const int left = until(10);
    REQUIRE(left >= 10);
    movie::Hold();
    const int held = movie::SubtitleFrame(0);
    close(bink);
    CHECK(movie::Current() == nullptr);
    std::this_thread::sleep_for(std::chrono::milliseconds(400)); // ten pictures
    bink = open("INTRO.mve", 0);
    CHECK(movie::SubtitleFrame(0) == held);
    CHECK(movie::Current() != nullptr);
    CHECK(movie::SubtitleFrame(0) <= held + 5);
    CHECK(until(held + 5) >= held + 5);

    // On hold, but another movie is next.
    movie::Hold();
    close(bink);
    bink = open("END.mve", 0);
    CHECK(movie::SubtitleFrame(0) == 0);
    REQUIRE(until(5) >= 5);
    // Closed without a hold.
    close(bink);
    bink = open("END.mve", 0);
    CHECK(movie::SubtitleFrame(0) == 0);
    close(bink);
}

namespace {

// AR1.HDT with three tiles: a picture, none, and one that is no PNG.
void WriteAreas(const Pack& pack, const std::vector<uint32_t>& tile)
{
    const std::string png = (pack.root / "tile.png").string();
    REQUIRE(platform::WritePng(png.c_str(), tile.data(), 256, 256, 256 * 4));
    std::ifstream in(png, std::ios::binary);
    const std::string picture((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
    const std::string bad = "not a picture";
    std::string file = "HDT1";
    const auto put = [&file](uint32_t v, int bytes) {
        for (int i = 0; i < bytes; i++)
            file += static_cast<char>(v >> (8 * i) & 0xFF);
    };
    put(3, 2);
    put(4, 2);
    put(0, 4);
    const uint32_t at = 12 + 3 * 8;
    put(at, 4);
    put(static_cast<uint32_t>(picture.size()), 4);
    put(0, 4);
    put(0, 4);
    put(at + static_cast<uint32_t>(picture.size()), 4);
    put(static_cast<uint32_t>(bad.size()), 4);
    std::ofstream(pack.root / "areas" / "AR1.HDT", std::ios::binary) << file << picture << bad;
}

platform::map_layer::Light Half()
{
    platform::map_layer::Light light;
    for (size_t i = 0; i < 256; i++)
        light.r[i] = light.g[i] = light.b[i] = static_cast<uint8_t>(i / 2);
    return light;
}

}

TEST_CASE("the pack's area tiles are read behind the game's back", "[hd_pack]")
{
    namespace area = platform::area_pack;
    Pack pack;
    CHECK_FALSE(area::SetFolder(pack.root.string()));
    CHECK_FALSE(area::Available());

    std::vector<uint32_t> tile(256 * 256, 0x204060);
    tile[0] = 0x608060; // the first 2x2 pixels average to 0x305060
    WriteAreas(pack, tile);
    REQUIRE(area::SetFolder(pack.root.string()));
    CHECK(area::Find("AR1", 0, 2) == nullptr); // asked for
    CHECK(area::Find("AR1", 0, 4) == nullptr);
    CHECK(area::Find("AR1", 1, 2) == nullptr);
    CHECK(area::Find("AR1", 2, 2) == nullptr);
    CHECK(area::Find("AR1", 3, 2) == nullptr);
    CHECK(area::Find("AR2", 0, 2) == nullptr);
    CHECK(area::Find("../AR1", 0, 2) == nullptr);
    area::Finish();

    const auto half = area::Find("AR1", 0, 2);
    REQUIRE(half != nullptr);
    REQUIRE(half->pixels.size() == 128 * 128);
    CHECK(half->pixels[0] == 0x305060);
    CHECK(half->pixels[1] == 0x204060);
    const auto whole = area::Find("AR1", 0, 4);
    REQUIRE(whole != nullptr);
    CHECK(whole->pixels == tile);
    // None, damaged, past the end, no such file: the game's own.
    CHECK(area::Find("AR1", 1, 2) == nullptr);
    CHECK(area::Find("AR1", 2, 2) == nullptr);
    CHECK(area::Find("AR1", 3, 2) == nullptr);
    CHECK(area::Find("AR2", 0, 2) == nullptr);
    CHECK(area::Held() == (128 * 128 + 256 * 256) * sizeof(uint32_t));

    std::ofstream(pack.root / "areas" / "AR3.HDT", std::ios::binary) << "HDT1";
    CHECK(area::Find("AR3", 0, 2) == nullptr);
    area::Finish();
    CHECK(area::Find("AR3", 0, 2) == nullptr);
}

TEST_CASE("the HD map shows where the frame still holds the ground", "[hd_pack]")
{
    namespace map = platform::map_layer;
    using platform::text::Placement;
    constexpr int w = 80;
    constexpr int h = 70;
    auto tile = std::make_shared<platform::area_pack::Tile>();
    tile->factor = 2;
    tile->pixels.resize(128 * 128);
    for (size_t i = 0; i < tile->pixels.size(); i++)
        tile->pixels[i] = static_cast<uint32_t>(i * 2);
    // The engine's tile is one colour; it stands at (10, 4), under a light
    // that halves it. Fog took pixel (12, 4) before the layer saw the frame.
    const std::vector<uint32_t> drawn(64 * 64, 0x303030);
    std::vector<uint32_t> frame(static_cast<size_t>(w) * h, 0x010101);
    for (size_t y = 4; y < 68; y++) {
        for (size_t x = 10; x < 74; x++)
            frame[y * w + x] = 0x303030;
    }
    frame[4 * w + 12] = 0;
    map::Layer layer;
    layer.SetFactor(2);
    layer.BeginFrame(w, h, Half());
    layer.Add(10, 4, { 0, 0, 70, h }, drawn.data(), tile, frame.data(), w);
    // Something is drawn over pixel (11, 4) later.
    frame[4 * w + 11] = 0xFF0000;

    platform::sprites::Layer sprites(2);
    sprites.SetMap(&layer);
    std::vector<Placement> placements(1);
    placements[0].frame = { 0, 0, w, h };
    placements[0].sx = placements[0].sy = 2.0f;
    placements[0].clip = { 0, 0, w * 2, h * 2 };
    REQUIRE(sprites.Compose(frame.data(), w, h, w, placements, w * 2, h * 2, nullptr, {}));
    const auto at = [&sprites](int x, int y) { return sprites.Result().pixels[static_cast<size_t>(y) * w * 2 + static_cast<size_t>(x)]; };
    CHECK(at(20, 8) == (0xFF000000u | 0));
    CHECK(at(21, 8) == (0xFF000000u | 1));
    CHECK(at(20, 9) == (0xFF000000u | Half().On(128 * 2)));
    CHECK(at(19, 8) == 0); // left of the tile
    CHECK(at(22, 8) == 0); // drawn over
    CHECK(at(24, 8) == 0); // fog
    CHECK(at(26, 8) != 0);
    CHECK(at(139, 8) != 0);
    CHECK(at(140, 8) == 0); // outside the view

    // A creature over it stands on the finer ground.
    std::vector<uint32_t> fine(4);
    CHECK(layer.Under(20, 10, 0x303030, fine.data()));
    CHECK(fine[0] == Half().On((6 * 2 * 128 + 10 * 2) * 2));
    CHECK_FALSE(layer.Under(20, 10, 0x181818, fine.data()));
    CHECK_FALSE(layer.Under(12, 4, 0, fine.data()));

    // A panel shown larger than in the frame hides what is behind it.
    Placement panel = placements[0];
    panel.ui = true;
    panel.frame = { 0, 60, 20, h };
    panel.clip = { 0, 80, w * 2, h * 2 };
    placements.push_back(panel);
    REQUIRE(sprites.Compose(frame.data(), w, h, w, placements, w * 2, h * 2, nullptr, {}));
    CHECK(at(40, 79) != 0);
    CHECK(at(40, 80) == 0);

    layer.Clear();
    CHECK_FALSE(sprites.Compose(frame.data(), w, h, w, placements, w * 2, h * 2, nullptr, {}));
    CHECK(at(40, 20) == 0);
}
