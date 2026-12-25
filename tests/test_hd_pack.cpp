// The HD pack's pictures and movies (platform/png.h, backdrop.h, movie.h).
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "platform/backdrop.h"
#include "platform/movie.h"
#include "platform/png.h"

#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

namespace {

// A pack folder of its own, removed with everything in it.
struct Pack {
    std::filesystem::path root = std::filesystem::temp_directory_path() / ("iwd2r_hd_pack_" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    Pack()
    {
        std::filesystem::create_directories(root / "chapters");
        std::filesystem::create_directories(root / "movies");
    }
    ~Pack()
    {
        platform::backdrop::SetFolder("");
        platform::movie::SetFolder("");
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
