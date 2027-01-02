// Our own start screen (platform/main_menu.h).
#define NOMINMAX
#include "platform/fs.h"
#include "platform/game_archive.h"
#include "platform/main_menu.h"
#include "platform/main_menu_option.h"

#include <catch2/catch_test_macros.hpp>

#include <chrono>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include <zlib.h>

namespace menu = platform::main_menu;

namespace {

using Bytes = std::vector<unsigned char>;

void Put(Bytes& to, size_t at, uint32_t value, int bytes)
{
    if (to.size() < at + static_cast<size_t>(bytes))
        to.resize(at + static_cast<size_t>(bytes));
    for (int i = 0; i < bytes; i++)
        to[at + static_cast<size_t>(i)] = static_cast<unsigned char>(value >> (8 * i));
}

void Put(Bytes& to, size_t at, const std::string& text)
{
    if (to.size() < at + text.size())
        to.resize(at + text.size());
    std::copy(text.begin(), text.end(), to.begin() + static_cast<std::ptrdiff_t>(at));
}

void Write(const std::filesystem::path& path, const Bytes& bytes)
{
    std::ofstream(path, std::ios::binary).write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
}

}

TEST_CASE("which start screen shows", "[menu]")
{
    CHECK(menu::ParseChoice("Auto") == menu::Choice::Auto);
    CHECK(menu::ParseChoice("new") == menu::Choice::New);
    CHECK(menu::ParseChoice("ORIGINAL") == menu::Choice::Original);
    CHECK_FALSE(menu::ParseChoice("1"));
    CHECK(menu::Shows(menu::Choice::Auto, true));
    CHECK_FALSE(menu::Shows(menu::Choice::Auto, false));
    CHECK(menu::Shows(menu::Choice::New, false));
    CHECK_FALSE(menu::Shows(menu::Choice::Original, true));
}

TEST_CASE("a file of the game past Override", "[menu]")
{
    const auto root = std::filesystem::temp_directory_path() / ("iwd2r-archive-" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    std::filesystem::create_directories(root / "CD2" / "Data");
    Bytes key;
    Put(key, 0, "KEY V1  ");
    Put(key, 8, 1, 4);
    Put(key, 12, 2, 4);
    Put(key, 16, 24, 4);
    Put(key, 20, 60, 4);
    Put(key, 24 + 4, 36, 4);
    Put(key, 24 + 8, 13, 2);
    Put(key, 36, std::string("data\\Gui.bif\0", 13));
    for (uint32_t i = 0; i < 2; i++) {
        Put(key, 60 + 14 * i, i == 0 ? "OTHER" : "START");
        Put(key, 60 + 14 * i + 8, platform::game_archive::kMosaic, 2);
        Put(key, 60 + 14 * i + 10, i, 4);
    }
    Write(root / "Chitin.key", key);
    Bytes bif;
    Put(bif, 0, "BIFFV1  ");
    Put(bif, 8, 2, 4);
    Put(bif, 16, 20, 4);
    for (uint32_t i = 0; i < 2; i++) {
        Put(bif, 20 + 16 * i, i, 4);
        Put(bif, 20 + 16 * i + 4, 52 + 4 * i, 4);
        Put(bif, 20 + 16 * i + 8, 4, 4);
        Put(bif, 20 + 16 * i + 12, platform::game_archive::kMosaic, 2);
    }
    Put(bif, 52, "nope");
    // Packed, as the game's own.
    Bytes packed;
    Put(packed, 0, "MOSCV1  ");
    Put(packed, 8, 4, 4);
    uLongf size = 64;
    packed.resize(12 + size);
    REQUIRE(compress(packed.data() + 12, &size, reinterpret_cast<const Bytef*>("this"), 4) == Z_OK);
    Put(bif, 56, std::string(packed.begin(), packed.begin() + 12 + static_cast<std::ptrdiff_t>(size)));
    Put(bif, 20 + 16 + 8, static_cast<uint32_t>(12 + size), 4);
    Write(root / "CD2" / "Data" / "GUI.BIF", bif);

    const std::string before = platform::fs::DataRoot();
    const auto back = std::filesystem::current_path();
    std::filesystem::current_path(root);
    platform::fs::SetDataRoot(root.string());
    const Bytes found = platform::game_archive::Read("START", platform::game_archive::kMosaic);
    const Bytes missing = platform::game_archive::Read("STARTN", platform::game_archive::kMosaic);
    std::filesystem::current_path(back);
    platform::fs::SetDataRoot(before);
    CHECK(std::string(found.begin(), found.end()) == "this");
    CHECK(missing.empty());
    std::error_code failed;
    std::filesystem::remove_all(root, failed);
}

TEST_CASE("the start screen: the output's picture where the frame shows it", "[menu]")
{
    menu::SetFolder(IWD2R_SOURCE_DIR "/art/menu");
    REQUIRE(menu::Open());
    REQUIRE(menu::Shown());
    // A 16:9 window of 1920x1080 on a frame that shows 1067x600 of it.
    menu::Place place;
    place.width = 1068;
    place.height = 600;
    place.left = 134;
    place.viewWidth = 1066.7;
    place.viewHeight = 600;
    menu::Light light;
    for (size_t i = 0; i < light.size(); i++)
        light[i] = static_cast<uint8_t>(i);
    std::vector<uint32_t> frame = menu::Coarse(place, light);
    REQUIRE(frame.size() == 1068u * 600u);

    platform::text::Placement p;
    p.frame = { 0, 0, 1068, 600 };
    p.x = -1.2f;
    p.sx = p.sy = 1.8f;
    const auto compose = [&]() -> const platform::text::Overlay& { return menu::Compose(frame.data(), 1068, 600, 1068, { p }, 1920, 1080, nullptr, RECT {}); };
    const auto at = [&](int x, int y) { return compose().pixels[static_cast<size_t>(y) * 1920 + static_cast<size_t>(x)]; };
    CHECK(at(300, 300) >> 24 == 255);
    // The stone panel is the frame's.
    CHECK(at(1450, 600) == 0);
    CHECK(at(1268, 600) != 0);
    CHECK(at(1632, 600) != 0);
    CHECK(at(1450, 326) != 0);
    CHECK(at(1450, 1007) != 0);

    // Nothing new, nothing made.
    const uint64_t version = compose().version;
    CHECK(compose().version == version);
    // What is drawn over the picture shows, and what is under a window is half
    // as bright.
    const uint32_t bright = at(300, 300);
    const size_t pixel = 166u * 1068u + static_cast<size_t>(301.7 / 1.8);
    frame[pixel] ^= 0x010101;
    CHECK(at(300, 300) == 0);
    CHECK(compose().version == version + 1);
    CHECK(compose().dirty.bottom - compose().dirty.top < 4);
    frame[pixel] = (frame[pixel] ^ 0x010101) >> 1 & 0x7F7F7F;
    CHECK(at(300, 300) == (0xFF000000u | (bright >> 1 & 0x7F7F7F)));

    menu::Hide();
    CHECK_FALSE(menu::Shown());
    menu::SetFolder(IWD2R_SOURCE_DIR "/tests");
    CHECK_FALSE(menu::Open());
    menu::SetFolder("");
}
