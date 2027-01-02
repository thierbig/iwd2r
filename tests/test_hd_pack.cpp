// The HD pack's pictures and movies (platform/png.h, backdrop.h, movie.h).
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>

#include "platform/area_pack.h"
#include "platform/backdrop.h"
#include "platform/map_layer.h"
#include "platform/movie.h"
#include "platform/png.h"
#include "platform/portraits.h"
#include "platform/present.h"
#include "platform/sprite_layer.h"
#include "platform/voices.h"
#include "render/hd_map.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <random>
#include <set>
#include <string>
#include <thread>
#include <utility>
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
        std::filesystem::create_directories(root / "portraits");
        std::filesystem::create_directories(root / "voices");
    }
    ~Pack()
    {
        platform::backdrop::SetFolder("");
        platform::movie::SetFolder("");
        platform::area_pack::SetFolder("");
        platform::portraits::SetFolder("");
        platform::voices::SetFolder("");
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

TEST_CASE("a chapter picture of any size is blended as one pixel at a time would be", "[hd_pack]")
{
    namespace backdrop = platform::backdrop;
    Pack pack;
    std::vector<uint32_t> art(37 * 23);
    for (size_t i = 0; i < art.size(); i++)
        art[i] = static_cast<uint32_t>((i + 1) * 2654435761u) & 0xFFFFFF;
    REQUIRE(platform::WritePng((pack.root / "chapters" / "GUICHP0B.png").string().c_str(), art.data(), 37, 23, 37 * 4));
    REQUIRE(backdrop::SetFolder(pack.root.string()));
    REQUIRE(backdrop::Show("GUICHP0B"));
    const std::vector<uint32_t> frame = backdrop::Coarse(16, 9);
    platform::text::Placement p;
    p.frame = { 0, 0, 16, 9 };
    // The second one is big enough to be shared out over threads.
    for (const int by : { 5, 62 }) {
        const int w = 16 * by;
        const int h = 9 * by;
        p.sx = p.sy = static_cast<float>(by);
        p.clip = { 0, 0, w, h };
        const platform::text::Overlay o = backdrop::Compose(frame.data(), 16, 9, 16, { p }, w, h, nullptr, RECT {});
        const double scale = std::max(w / 37.0, h / 23.0);
        int wrong = 0;
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                const double fx = std::clamp(((x + 0.5) / w - 0.5) * w / scale + 18.0, 0.0, 36.0);
                const double fy = std::clamp(((y + 0.5) / h - 0.5) * h / scale + 11.0, 0.0, 22.0);
                const uint32_t want = backdrop::Sample(art, 37, 23, fx, fy);
                const uint32_t is = o.pixels[static_cast<size_t>(y) * static_cast<size_t>(w) + static_cast<size_t>(x)];
                for (int shift = 0; shift <= 16; shift += 8)
                    wrong += std::abs(static_cast<int>((want >> shift) & 0xFF) - static_cast<int>((is >> shift) & 0xFF)) > 1 ? 1 : 0;
                wrong += is >> 24 != 0xFF ? 1 : 0;
            }
        }
        CHECK(wrong == 0);
    }
}

TEST_CASE("a chapter's film stands until the voice starts, and starts again with it", "[hd_pack]")
{
    namespace backdrop = platform::backdrop;
    using namespace std::chrono_literals;
    Pack pack;
    const std::vector<uint32_t> art(32 * 18, 0x204060u);
    REQUIRE(platform::WritePng((pack.root / "chapters" / "GUICHP0B.png").string().c_str(), art.data(), 32, 18, 32 * 4));
    std::filesystem::copy_file(std::filesystem::path(IWD2R_SOURCE_DIR) / "tests" / "fixtures" / "movie.mpg", pack.root / "chapters" / "guichp0b.mpg");
    REQUIRE(backdrop::SetFolder(pack.root.string()));
    REQUIRE(backdrop::Show("GUICHP0B"));
    const std::vector<uint32_t> frame = backdrop::Coarse(16, 9);
    CHECK(frame[0] == 0x204060u); // the engine's screen keeps the still picture
    platform::text::Placement p;
    p.frame = { 0, 0, 16, 9 };
    p.sx = p.sy = 4.0f;
    p.clip = { 0, 0, 64, 36 };
    auto shown = [&]() -> std::vector<uint32_t> { return backdrop::Compose(frame.data(), 16, 9, 16, { p }, 64, 36, nullptr, RECT {}).pixels; };
    auto due = [](std::chrono::milliseconds within) {
        const auto until = std::chrono::steady_clock::now() + within;
        while (std::chrono::steady_clock::now() < until) {
            if (backdrop::TakeDue())
                return true;
            std::this_thread::sleep_for(2ms);
        }
        return false;
    };
    REQUIRE(due(5s));
    const std::vector<uint32_t> first = shown();
    CHECK(first[0] != 0xFF204060u);
    CHECK_FALSE(due(300ms));
    CHECK_FALSE(backdrop::Paces()); // it stands: the engine's frames are shown

    backdrop::VoiceStarts();
    REQUIRE(due(5s));
    CHECK(backdrop::Paces());
    while (due(500ms)) { }
    CHECK_FALSE(backdrop::Paces()); // over
    const std::vector<uint32_t> last = shown(); // stays when the film is over
    CHECK(last != first);

    backdrop::VoiceStarts();
    REQUIRE(due(5s));
    while (due(500ms)) { }
    CHECK(shown() == last);
    backdrop::VoiceStarts();
    REQUIRE(due(5s));
    backdrop::Hide();
    CHECK_FALSE(backdrop::Paces());
    CHECK_FALSE(backdrop::TakeDue());

    // A file that is no film leaves the picture alone.
    std::ofstream(pack.root / "chapters" / "guichp0b.mpg", std::ios::binary | std::ios::trunc) << "no film";
    REQUIRE(backdrop::Show("GUICHP0B"));
    CHECK(backdrop::Coarse(16, 9) == frame);
    CHECK_FALSE(backdrop::TakeDue());
    CHECK(shown()[0] == 0xFF204060u);
    backdrop::Hide();
}

TEST_CASE("two buffers that show different amounts of the chapter picture are noticed", "[platform]")
{
    namespace backdrop = platform::backdrop;
    Pack pack;
    const std::vector<uint32_t> art(32 * 18, 0x204060u);
    REQUIRE(platform::WritePng((pack.root / "chapters" / "GUICHP0B.png").string().c_str(), art.data(), 32, 18, 32 * 4));
    REQUIRE(backdrop::SetFolder(pack.root.string()));
    REQUIRE(backdrop::Show("GUICHP0B"));
    const std::vector<uint32_t> whole = backdrop::Coarse(16, 9);
    std::vector<uint32_t> text = whole;
    text[20] = 0xFFFFFFu; // a letter
    const std::vector<uint32_t> missed(16 * 9, 0);
    platform::text::Placement p;
    p.frame = { 0, 0, 16, 9 };
    p.sx = p.sy = 4.0f;
    p.clip = { 0, 0, 64, 36 };
    auto show = [&](const std::vector<uint32_t>& frame) { backdrop::Compose(frame.data(), 16, 9, 16, { p }, 64, 36, nullptr, RECT {}); };
    show(whole);
    CHECK_FALSE(backdrop::TakeUneven());
    show(text);
    CHECK_FALSE(backdrop::TakeUneven());
    show(missed);
    CHECK(backdrop::TakeUneven());
    CHECK_FALSE(backdrop::TakeUneven()); // once
    show(missed);
    CHECK_FALSE(backdrop::TakeUneven());
    show(whole);
    CHECK(backdrop::TakeUneven());
    backdrop::Hide();
}

TEST_CASE("a chapter picture drawn before its screen's regions came is drawn again", "[platform]")
{
    namespace backdrop = platform::backdrop;
    namespace present = platform::present;
    Pack pack;
    std::vector<uint32_t> art(32 * 18);
    for (size_t i = 0; i < art.size(); i++)
        art[i] = static_cast<uint32_t>(i) * 0x0107u;
    REQUIRE(platform::WritePng((pack.root / "chapters" / "GUICHP0B.png").string().c_str(), art.data(), 32, 18, 32 * 4));
    REQUIRE(backdrop::SetFolder(pack.root.string()));
    present::SetRegions({}); // the world screen's, still
    REQUIRE(backdrop::Show("GUICHP0B"));
    const std::vector<uint32_t> early = backdrop::Coarse(16, 9);
    CHECK_FALSE(backdrop::TakeUneven());
    CHECK(backdrop::Coarse(16, 9) == early);
    CHECK_FALSE(backdrop::TakeUneven());
    present::SetRegions({ platform::compose::Region { { 2, 1, 14, 8 }, { 0, 0, 16, 9 }, 1.2f, true } });
    CHECK_FALSE(backdrop::Coarse(16, 9) == early);
    CHECK(backdrop::TakeUneven());
    // Another part of the frame over the same part of the window.
    present::SetRegions({ platform::compose::Region { { 4, 2, 12, 7 }, { 0, 0, 16, 9 }, 2.0f, true } });
    const std::vector<uint32_t> late = backdrop::Coarse(16, 9);
    CHECK(backdrop::TakeUneven());
    CHECK(backdrop::Coarse(16, 9) == late);
    CHECK_FALSE(backdrop::TakeUneven());
    present::SetRegions({});
    backdrop::Hide();
}

namespace {

// A 24-bit BMP header for w x h and its pixels, all of one colour.
std::string Bmp(int w, int h, uint32_t rgb)
{
    std::string file(54, '\0');
    const auto put = [&](size_t at, uint32_t v, int bytes) {
        for (int i = 0; i < bytes; i++)
            file[at + static_cast<size_t>(i)] = static_cast<char>(v >> (8 * i));
    };
    file[0] = 'B';
    file[1] = 'M';
    put(10, 54, 4);
    put(14, 40, 4);
    put(18, static_cast<uint32_t>(w), 4);
    put(22, static_cast<uint32_t>(h), 4);
    put(26, 1, 2);
    put(28, 24, 2);
    for (int i = 0; i < w * h; i++)
        for (int shift = 0; shift <= 16; shift += 8)
            file += static_cast<char>(rgb >> shift);
    return file;
}

void Save(const std::filesystem::path& path, const std::string& bytes) { std::ofstream(path, std::ios::binary) << bytes; }

bool g_still = true;
bool Still() { return g_still; }

}

TEST_CASE("a portrait file that is not a 24-bit BMP of its size is refused", "[hd_pack]")
{
    namespace portraits = platform::portraits;
    Pack pack;
    const std::filesystem::path path = pack.root / "portraits" / "A_L.BMP";
    const std::string good = Bmp(portraits::kLarge.width, portraits::kLarge.height, 0x102030u);
    std::vector<uint32_t> pixels;
    std::string bottom = good; // the file's first row is the picture's last
    bottom[54] = 0x7F;
    Save(path, bottom);
    REQUIRE(portraits::ReadBmp(path.string(), portraits::kLarge, &pixels));
    REQUIRE(pixels.size() == static_cast<size_t>(portraits::kLarge.width) * portraits::kLarge.height);
    CHECK(pixels[0] == 0x102030u);
    CHECK(pixels[pixels.size() - portraits::kLarge.width] == 0x10207Fu);

    const auto refused = [&](const std::string& bytes) {
        Save(path, bytes);
        return !portraits::ReadBmp(path.string(), portraits::kLarge, &pixels) && pixels.empty();
    };
    CHECK(refused(""));
    CHECK(refused("BM"));
    CHECK(refused(good.substr(0, 54)));
    CHECK(refused(good.substr(0, good.size() - 1)));
    CHECK(refused(Bmp(210, 330, 0u)));
    Save(path, Bmp(portraits::kSmall.width, portraits::kSmall.height, 0x102030u));
    REQUIRE(portraits::ReadBmp(path.string(), portraits::kSmall, &pixels));
    CHECK(pixels.size() == 168u * 168u);
    for (const auto& [at, value] : std::vector<std::pair<size_t, char>> { { 0, 'X' }, { 10, 0 }, { 13, 0x7F }, { 14, 12 }, { 18, 0 }, { 21, 0x40 }, { 25, 0x40 }, { 28, 32 }, { 30, 1 } }) {
        std::string bad = good;
        bad[at] = value;
        INFO("byte " << at);
        CHECK(refused(bad));
    }
    CHECK_FALSE(portraits::ReadBmp((pack.root / "none.bmp").string(), portraits::kLarge, &pixels));
}

TEST_CASE("a portrait stays where the panel over it has a hole", "[hd_pack][portraits]")
{
    namespace portraits = platform::portraits;
    Pack pack;
    Save(pack.root / "portraits" / "HMF_S.BMP", Bmp(portraits::kSmall.width, portraits::kSmall.height, 0x204060u));
    REQUIRE(portraits::SetFolder(pack.root.string()));
    const int w = 100;
    const int h = 60;
    const RECT image = { 10, 10, 52, 52 };
    std::vector<uint32_t> frame(static_cast<size_t>(w) * h, 0xFF111111u);
    const auto fill = [&](const RECT& r, uint32_t colour) {
        for (LONG y = r.top; y < r.bottom; y++)
            std::fill_n(frame.begin() + y * w + r.left, r.right - r.left, colour);
    };
    platform::text::Placement p;
    p.frame = { 0, 0, w, h };
    p.clip = { 0, 0, 2 * w, 2 * h };
    p.sx = p.sy = 2.0f;
    const RECT noText = {};
    const auto shown = [&](int x, int y) {
        const platform::text::Overlay* const o = portraits::Compose(frame.data(), w, h, w, { p }, 2 * w, 2 * h, nullptr, noText);
        return o != nullptr && o->pixels[static_cast<size_t>(2 * y) * 2 * w + static_cast<size_t>(2 * x)] != 0;
    };
    portraits::Put("HMF_S", image, image, frame.data(), w, h, w, portraits::Light {}, nullptr);
    REQUIRE(shown(30, 30));

    // All of the frame was drawn again, but not here.
    portraits::Covered({ 0, 0, w, h }, frame.data(), w, h, w);
    CHECK(shown(30, 30));
    // A corner of it was, and then no longer.
    fill({ 10, 10, 20, 20 }, 0xFF222222u);
    portraits::Covered({ 0, 0, w, h }, frame.data(), w, h, w);
    CHECK_FALSE(shown(15, 15));
    fill({ 10, 10, 20, 20 }, 0xFF111111u);
    CHECK(shown(15, 15));
    CHECK(shown(30, 30));
    // Something else lies there, with a spot of the portrait's colour.
    fill(image, 0xFF333333u);
    fill({ 30, 30, 34, 34 }, 0xFF111111u);
    portraits::Covered({ 0, 0, w, h }, frame.data(), w, h, w);
    CHECK_FALSE(shown(31, 31));
    portraits::SetFolder("");
}

TEST_CASE("the pack's voice for a line goes by who says it and its text", "[hd_pack][voices]")
{
    namespace voices = platform::voices;
    Pack pack;
    CHECK(voices::Hash("a", 1) == 0xAF63DC4C8601EC8Cu); // FNV-1a's own example
    CHECK_FALSE(voices::SetFolder(pack.root.string())); // no list

    const std::string yes = "Yes?";
    char hash[17];
    std::snprintf(hash, sizeof(hash), "%016llx", static_cast<unsigned long long>(voices::Hash(yes.data(), yes.size())));
    std::ofstream(pack.root / "voices" / "voices.txt") << "# who, what, sound\n10screed " << hash << " TS00012C\n10JON " << hash << " TS00012D\n10JON " << hash << " TOOLONGNAME\n10CAT\n";
    REQUIRE(voices::SetFolder(pack.root.string()));
    CHECK(voices::SoundOf("10SCREED", yes) == "TS00012C");
    CHECK(voices::SoundOf("10jon", yes) == "TS00012D");
    CHECK(voices::SoundOf("10CAT", yes).empty()); // others say it too, and stay silent
    CHECK(voices::SoundOf("10SCREED", "Yes.").empty());
    CHECK(voices::SoundOf("10SCREED", "").empty());
    CHECK(std::filesystem::path(voices::SoundFolder()) == pack.root / "voices" / "");

    // A dialog.tlk of two lines; the second has no text.
    std::string tlk = "TLK V1  ";
    const auto number = [&](uint32_t value) {
        for (int i = 0; i < 4; i++)
            tlk += static_cast<char>(value >> (8 * i));
    };
    tlk += std::string(2, '\0');
    number(2);
    number(18 + 2 * 26);
    for (const int flags : { 1, 0 }) {
        tlk += static_cast<char>(flags);
        tlk += std::string(17, '\0');
        number(0);
        number(4);
    }
    const std::string file = (pack.root / "dialog.tlk").string();
    std::ofstream(file, std::ios::binary) << tlk << yes;
    CHECK(voices::TextIn(file, 0) == yes);
    CHECK(voices::TextIn(file, 1).empty());
    CHECK(voices::TextIn(file, 2).empty());
    CHECK(voices::TextIn(file, 0xFFFFFFFFu).empty());
    std::ofstream(file, std::ios::binary) << tlk << "Ye"; // cut short
    CHECK(voices::TextIn(file, 0).empty());
    CHECK(voices::TextIn((pack.root / "none.tlk").string(), 0).empty());

    CHECK_FALSE(voices::SetFolder(""));
    CHECK_FALSE(voices::Available());
    CHECK(voices::SoundOf("10SCREED", yes).empty());
}

TEST_CASE("the pack's picture of a creature that speaks", "[hd_pack][portraits]")
{
    namespace portraits = platform::portraits;
    Pack pack;
    const std::filesystem::path path = pack.root / "portraits" / "10Hedron_t.bmp";
    Save(path, Bmp(4, 3, 0x102030u));
    const auto at = [&](const char* name) { return (pack.root / "portraits" / name).string(); };
    for (const char* name : { "WOMAN_T.BMP", "MAN_T.BMP", "MAN2_T.BMP" })
        Save(at(name), Bmp(4, 3, 0u));
    Save(at("speakers.txt"), "# who\r\n10HEDRON 16500 10HEDRON 6110\r\nWOMAN 99 - 6210\r\nMAN 99 TOWN 6110\nMAN2 99 town 6110\nGONE 5 - 6110\nbroken\n10HEDRON x\n");
    REQUIRE(portraits::SetFolder(pack.root.string()));
    CHECK(portraits::SpeakerFile({ 16500, "10hedron", 0x6110, "Hedron" }) == path.string());
    CHECK(portraits::SpeakerFile({ 16500, "OTHER", 0x6110, "" }) == path.string()); // a script gave it another one
    CHECK(portraits::SpeakerFile({ 16500, "10HEDRON", 0x1234, "" }) == path.string());
    CHECK(portraits::SpeakerFile({ 16500, "", 0x1234, "" }).empty());
    CHECK(portraits::SpeakerFile({ 16501, "10HEDRON", 0x6110, "" }).empty());
    CHECK(portraits::SpeakerFile({ 5, "", 0x6110, "" }).empty()); // no picture
    CHECK(portraits::SpeakerFile({ 99, "None", 0x6210, "" }) == at("WOMAN_T.BMP"));
    CHECK(portraits::SpeakerFile({ 99, "NONE", 0x1234, "" }).empty());
    // One of a crowd keeps its face, and not all have the same.
    std::set<std::string> faces;
    for (const char* who : { "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight" }) {
        faces.insert(portraits::SpeakerFile({ 99, "TOWN", 0x6110, who }));
        CHECK(portraits::SpeakerFile({ 99, "TOWN", 0x6110, who }) == portraits::SpeakerFile({ 99, "TOWN", 0x6110, who }));
    }
    CHECK(faces == std::set<std::string> { at("MAN_T.BMP"), at("MAN2_T.BMP") });
    portraits::SetFolder("");
    CHECK(portraits::SpeakerFile({ 16500, "10HEDRON", 0x6110, "" }).empty());

    portraits::Size size = {};
    std::vector<uint32_t> pixels;
    REQUIRE(portraits::ReadAnyBmp(path.string(), 4, &size, &pixels));
    CHECK(size.width == 4);
    CHECK(size.height == 3);
    CHECK(pixels == std::vector<uint32_t>(12, 0x102030u));
    CHECK_FALSE(portraits::ReadAnyBmp(path.string(), 3, &size, &pixels));
    CHECK(pixels.empty());

    // Each row of a width of 3 is filled up to 12 bytes.
    std::string odd = Bmp(3, 2, 0x102030u);
    odd.insert(54 + 9, 3, '\x7F');
    CHECK_FALSE((Save(path, odd), portraits::ReadAnyBmp(path.string(), 4, &size, &pixels)));
    odd.append(3, '\x7F');
    Save(path, odd);
    REQUIRE(portraits::ReadAnyBmp(path.string(), 4, &size, &pixels));
    CHECK(size.width == 3);
    CHECK(pixels == std::vector<uint32_t>(6, 0x102030u));
}

TEST_CASE("a pack's portrait shows where the frame still holds the game's", "[hd_pack]")
{
    namespace portraits = platform::portraits;
    Pack pack;
    CHECK_FALSE(portraits::SetFolder(pack.root.string()));
    CHECK_FALSE(portraits::Available());
    Save(pack.root / "portraits" / "small.bmp", Bmp(42, 42, 0u));
    CHECK_FALSE(portraits::SetFolder(pack.root.string()));
    Save(pack.root / "portraits" / "hmf_l.bmp", Bmp(portraits::kLarge.width, portraits::kLarge.height, 0x204060u));
    Save(pack.root / "portraits" / "BAD_L.BMP", "BM");
    REQUIRE(portraits::SetFolder(pack.root.string()));
    CHECK(portraits::Has("HMF_L"));
    CHECK_FALSE(portraits::Has("HMF_S"));

    // The game's portrait at (10, 20) of a 300x400 frame, shown at 1.5.
    const int w = 300;
    const int h = 400;
    const RECT image = { 10, 20, 220, 350 };
    std::vector<uint32_t> frame(static_cast<size_t>(w) * h, 0u);
    const auto at = [&](int x, int y) -> uint32_t& { return frame[static_cast<size_t>(y) * w + static_cast<size_t>(x)]; };
    for (int y = image.top; y < image.bottom; y++)
        for (int x = image.left; x < image.right; x++)
            at(x, y) = 0xFF111111u;
    portraits::Light light;
    for (size_t i = 0; i < light.r.size(); i++)
        light.r[i] = light.g[i] = light.b[i] = static_cast<uint8_t>(i);
    light.g[0x40] = 0x41;
    platform::text::Placement p;
    p.frame = { 0, 0, w, h };
    p.sx = p.sy = 1.5f;
    p.clip = { 0, 0, 450, 600 };
    std::vector<platform::text::Placement> placements { p };
    const RECT noText = {};
    const auto compose = [&](int fw = 300) { return portraits::Compose(frame.data(), fw, h, w, placements, 450, 600, nullptr, noText); };
    const auto put = [&](const char* name, const RECT& drawn) { portraits::Put(name, image, drawn, frame.data(), w, h, w, light, &Still); };
    const auto shown = [](const platform::text::Overlay& o) { return static_cast<long>(o.pixels.size()) - std::count(o.pixels.begin(), o.pixels.end(), 0u); };
    g_still = true;

    CHECK(compose() == nullptr); // nothing drawn yet
    put("BAD_L", image);
    CHECK(compose() == nullptr);
    put("Hmf_L", image);
    placements[0].sx = placements[0].sy = 1.0f;
    CHECK(compose() == nullptr);
    placements[0].sx = placements[0].sy = 1.5f;
    const platform::text::Overlay* o = compose();
    REQUIRE(o != nullptr);
    CHECK(shown(*o) == 315L * 495);
    CHECK(o->pixels[30 * 450 + 15] == 0xFF204160u);
    CHECK(o->pixels[30 * 450 + 14] == 0u);
    CHECK(o->pixels[524 * 450 + 329] == 0xFF204160u);

    at(100, 100) = 0u; // the pointer over one pixel, gone again after
    CHECK(shown(*compose()) < 315L * 495);
    at(100, 100) = 0x00111111u;
    CHECK(shown(*compose()) == 315L * 495);

    // A popup over the lower half in the very same colours; the panel is
    // then drawn again in a part of it.
    portraits::Forget({ 0, 185, w, h });
    CHECK(shown(*compose()) == 315L * 247);
    put("HMF_L", { 10, 185, 220, 251 });
    CHECK(shown(*compose()) == 315L * 346);

    // The panel is off: half as dark below, as the frame.
    portraits::Shade({ 0, 185, w, h }, frame.data(), w);
    for (int y = 185; y < image.bottom; y++)
        for (int x = image.left; x < image.right; x++)
            at(x, y) = 0x080808u;
    o = compose();
    REQUIRE(o != nullptr);
    CHECK(shown(*o) == 315L * 346);
    portraits::Shade({ 0, 185, w, h }, frame.data(), w); // dark already
    o = compose();
    REQUIRE(o != nullptr);
    CHECK(o->pixels[30 * 450 + 15] == 0xFF204160u);
    CHECK(o->pixels[300 * 450 + 15] == 0xFF102030u);

    CHECK(compose(200) == nullptr); // another resolution
    CHECK(compose() == nullptr);
    put("HMF_L", image);
    REQUIRE(compose() != nullptr);
    g_still = false; // the screen was left
    CHECK(compose() == nullptr);
    g_still = true;
    CHECK(compose() == nullptr);
}

TEST_CASE("a small portrait shows hurt from the bottom, and grey when dead", "[hd_pack]")
{
    namespace portraits = platform::portraits;
    Pack pack;
    Save(pack.root / "portraits" / "HMF_S.BMP", Bmp(portraits::kSmall.width, portraits::kSmall.height, 0x4080C0u));
    REQUIRE(portraits::SetFolder(pack.root.string()));
    CHECK(portraits::Has("hmf_s"));
    CHECK_FALSE(portraits::Has("HMF_L"));

    // The game's 42x42 at (4, 6), shown at 2.
    const int w = 60;
    const int h = 60;
    const RECT image = { 4, 6, 46, 48 };
    std::vector<uint32_t> frame(static_cast<size_t>(w) * h, 0x00111111u);
    portraits::Light white;
    for (size_t i = 0; i < white.r.size(); i++)
        white.r[i] = white.g[i] = white.b[i] = static_cast<uint8_t>(i);
    portraits::Light red = white;
    red.g.fill(0x10);
    red.b.fill(0x20);
    portraits::Light dead = white;
    dead.grey = true;
    platform::text::Placement p;
    p.frame = { 0, 0, w, h };
    p.sx = p.sy = 2.0f;
    p.clip = { 0, 0, 120, 120 };
    const std::vector<platform::text::Placement> placements { p };
    const auto draw = [&](const RECT& drawn, const portraits::Light& light) { portraits::Put("HMF_S", image, drawn, frame.data(), w, h, w, light, &Still); };
    const auto pixel = [&](int x, int y) {
        const platform::text::Overlay* const o = portraits::Compose(frame.data(), w, h, w, placements, 120, 120, nullptr, {});
        REQUIRE(o != nullptr);
        return o->pixels[static_cast<size_t>(y) * 120 + static_cast<size_t>(x)];
    };
    g_still = true;

    // As CGameSprite::RenderPortrait: red all over, then the healthy part.
    draw(image, red);
    draw({ 4, 6, 46, 27 }, white);
    CHECK(pixel(8, 12) == 0xFF4080C0u);
    CHECK(pixel(91, 53) == 0xFF4080C0u);
    CHECK(pixel(8, 54) == 0xFF401020u);
    CHECK(pixel(91, 95) == 0xFF401020u);
    CHECK(pixel(8, 96) == 0u);
    draw(image, dead);
    CHECK(pixel(50, 80) == 0xFF606060u); // (0x40 + 0x80 + 0xC0) / 4
}

TEST_CASE("speaker portrait: a picture of any size at the size it is shown", "[hd_pack][portraits]")
{
    namespace portraits = platform::portraits;
    // 4x2: a red and a blue half.
    const auto picture = std::make_shared<const std::vector<uint32_t>>(std::vector<uint32_t> {
        0xFF0000u, 0xFF0000u, 0x0000FFu, 0x0000FFu, 0xFF0000u, 0xFF0000u, 0x0000FFu, 0x0000FFu });
    const portraits::Size from = { 4, 2 };
    CHECK(portraits::Scaled(*picture, from, { 2, 1 }, 0, 0, 1, 1) == 0xFFFF0000u);
    CHECK(portraits::Scaled(*picture, from, { 2, 1 }, 1, 0, 1, 1) == 0xFF0000FFu);
    CHECK(portraits::Scaled(*picture, from, { 1, 1 }, 0, 0, 1, 1) == 0xFF800080u);
    CHECK(portraits::Scaled(*picture, from, { 8, 4 }, 0, 0, 1, 1) == 0xFFFF0000u);
    CHECK(portraits::Scaled(*picture, from, { 8, 4 }, 7, 3, 1, 1) == 0xFF0000FFu);
    // Outside by a rounding, and taller than wide: a pixel of the picture still.
    CHECK(portraits::Scaled(*picture, from, { 2, 1 }, 2, 1, 1, 1) == 0xFF0000FFu);
    CHECK(portraits::Scaled(*picture, from, { 1, 200 }, 0, 199.5, 1, 1) == 0xFF800080u);

    const int w = 20;
    const int h = 10;
    std::vector<uint32_t> frame(static_cast<size_t>(w) * h, 0xFF333333u);
    const RECT image = { 2, 2, 6, 4 };
    platform::text::Placement p;
    p.frame = { 0, 0, w, h };
    p.sx = p.sy = 2.0f;
    p.clip = { 0, 0, 40, 20 };
    const std::vector<platform::text::Placement> placements { p };
    const auto compose = [&] { return portraits::Compose(frame.data(), w, h, w, placements, 40, 20, nullptr, RECT {}); };
    portraits::SetFolder(""); // no pack is needed
    g_still = true;
    CHECK_FALSE(portraits::Any());
    portraits::PutPicture(picture, { 4, 3 }, image, image, frame.data(), w, h, w, &Still); // not that large
    portraits::PutPicture(nullptr, from, image, image, frame.data(), w, h, w, &Still);
    CHECK_FALSE(portraits::Any());
    portraits::PutPicture(picture, from, image, image, frame.data(), w, h, w, &Still);
    CHECK(portraits::Any());
    const platform::text::Overlay* o = compose();
    REQUIRE(o != nullptr);
    CHECK(o->pixels[4 * 40 + 4] == 0xFFFF0000u);
    CHECK(o->pixels[7 * 40 + 11] == 0xFF0000FFu);
    CHECK(o->pixels[4 * 40 + 12] == 0u);
    g_still = false;
    CHECK(compose() == nullptr);
    CHECK_FALSE(portraits::Any());
    portraits::SetFolder("");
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
    const auto picture = movie::Current();
    REQUIRE(picture != nullptr);
    close(bink);
    // It stays on screen while the focus is away and until the engine opens
    // the movie again.
    CHECK(movie::Current() == picture);
    std::this_thread::sleep_for(std::chrono::milliseconds(400)); // ten pictures
    CHECK(movie::Current() == picture);
    movie::FocusBack();
    CHECK(movie::Current() == picture);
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
    CHECK(movie::Current() == nullptr);
    bink = open("END.mve", 0);
    CHECK(movie::SubtitleFrame(0) == 0);
    REQUIRE(until(5) >= 5);
    // On hold, and the engine never opens it again.
    movie::Hold();
    close(bink);
    movie::FocusBack();
    CHECK(movie::Current() != nullptr);
    std::this_thread::sleep_for(std::chrono::milliseconds(2100));
    CHECK(movie::Current() == nullptr);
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

TEST_CASE("a frame's first pass does not call off the tiles that are being read", "[hd_pack]")
{
    // The world is drawn in two passes a frame, and only the second looks for
    // the pack's tiles.
    namespace area = platform::area_pack;
    Pack pack;
    WriteAreas(pack, std::vector<uint32_t>(256 * 256, 0x204060));
    const std::filesystem::path first = pack.root / "areas" / "AR1.HDT";
    constexpr size_t kMaps = 40;
    for (size_t i = 0; i < kMaps; i++)
        std::filesystem::copy_file(first, pack.root / "areas" / ("BR" + std::to_string(i) + ".HDT"));
    REQUIRE(area::SetFolder(pack.root.string()));
    platform::map_layer::SetEnabled(true);
    for (size_t i = 0; i < kMaps; i++)
        CHECK(area::Find("BR" + std::to_string(i), 0, 2) == nullptr);

    const auto frame = [] {
        render::hd_map::SkipPass();
        render::hd_map::BeginFrame();
        render::hd_map::BeginFrame();
    };
    frame();
    std::this_thread::sleep_for(std::chrono::seconds(2));
    frame();
    platform::map_layer::SetEnabled(false);
    CHECK(area::Held() == kMaps * 128 * 128 * sizeof(uint32_t));
}

#ifndef _WIN32
TEST_CASE("an area file that cannot be opened for a moment is tried again", "[hd_pack]")
{
    namespace area = platform::area_pack;
    namespace fs = std::filesystem;
    Pack pack;
    WriteAreas(pack, std::vector<uint32_t>(256 * 256, 0x204060));
    const fs::path file = pack.root / "areas" / "AR1.HDT";
    fs::permissions(file, fs::perms::none);
    if (std::ifstream(file, std::ios::binary))
        SKIP("this user opens any file");
    REQUIRE(area::SetFolder(pack.root.string()));
    CHECK(area::Find("AR1", 0, 2) == nullptr);
    area::Finish();
    CHECK(area::Find("AR1", 0, 2) == nullptr);
    fs::permissions(file, fs::perms::owner_read | fs::perms::owner_write);
    std::shared_ptr<const area::Tile> tile;
    for (int i = 0; tile == nullptr && i < 100; i++) {
        area::Finish();
        tile = area::Find("AR1", 0, 2);
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
    }
    CHECK(tile != nullptr);
}
#endif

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
    const auto at = [&](int x, int y) { return sprites.Result().pixels[static_cast<size_t>(y) * w * 2 + static_cast<size_t>(x)]; };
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

TEST_CASE("the HD map and the creatures stay finer where the fog made them darker", "[hd_pack]")
{
    namespace map = platform::map_layer;
    using platform::text::Placement;
    constexpr int w = 64;
    constexpr int h = 64;
    CHECK(map::Darker(0xFF804020, 0) == 0xFF804020);
    CHECK(map::Darker(0xAAFFFFFF, 255) == 0xAA000000);
    CHECK(map::Blacker(0xFF804020, 0) == 0xFF804020);
    CHECK(map::Blacker(0xAAFFFFFF, 255) == 0xAA030103);

    auto tile = std::make_shared<platform::area_pack::Tile>();
    tile->factor = 2;
    for (uint32_t i = 0; i < 128 * 128; i++)
        tile->pixels.push_back(i * 37 & 0xFFFFFF);
    const std::vector<uint32_t> drawn(64 * 64, 0x606060);
    std::vector<uint32_t> frame = drawn;
    map::Layer layer;
    layer.SetFactor(2);
    layer.BeginFrame(w, h, Half());
    layer.Add(0, 0, { 0, 0, w, h }, drawn.data(), tile, frame.data(), w);

    // Black over the left half, then a creature's edge, then fog over all but
    // the first row.
    const std::vector<uint8_t> black(32 * 64, 100);
    layer.Darken({ 0, 0, 32, 64 }, black.data(), 32, false);
    for (size_t i = 0; i < frame.size(); i++) {
        if (i % 64 < 32)
            frame[i] = map::Blacker(frame[i], 100);
    }
    platform::sprites::Layer sprites(2);
    sprites.SetMap(&layer);
    const std::vector<uint32_t> before = frame;
    frame[10 * w + 10] = 0xF0C080;
    frame[11 * w + 11] = 0xF0C080;
    sprites.Add(w, h, { 0, 0, w, h }, before, frame);
    std::vector<uint32_t> clear(static_cast<size_t>(w) * h * 4);
    sprites.Picture(frame.data(), w, h, w, { 0, 0, w, h }, 2, clear.data(), w * 2);
    const std::vector<uint8_t> fog(64 * 63, 102);
    layer.Darken({ 0, 1, w, h }, fog.data(), w, true);
    sprites.Darken({ 0, 1, w, h }, fog.data(), w);
    for (size_t i = w; i < frame.size(); i++)
        frame[i] = map::Darker(frame[i], 102);
    frame[20 * w + 40] = 0x00FF00; // drawn over it later

    std::vector<uint32_t> picture(static_cast<size_t>(w) * h * 4);
    sprites.Picture(frame.data(), w, h, w, { 0, 0, w, h }, 2, picture.data(), w * 2);
    std::vector<Placement> placements(1);
    placements[0].frame = { 0, 0, w, h };
    placements[0].sx = placements[0].sy = 2.0f;
    placements[0].clip = { 0, 0, w * 2, h * 2 };
    REQUIRE(sprites.Compose(frame.data(), w, h, w, placements, w * 2, h * 2, nullptr, {}));
    size_t wrong = 0;
    size_t differ = 0;
    for (size_t i = 0; i < picture.size(); i++) {
        const size_t x = i % (w * 2) / 2;
        const size_t y = i / (w * 2) / 2;
        const bool over = y == 20 && x == 40;
        const uint32_t want = over ? 0x00FF00 : y == 0 ? clear[i]
                                                       : map::Darker(clear[i], 102);
        wrong += (picture[i] & 0xFFFFFF) != (want & 0xFFFFFF);
        const uint32_t shown = sprites.Result().pixels[i];
        differ += shown != 0 && (shown & 0xFFFFFF) != (picture[i] & 0xFFFFFF);
        differ += shown == 0 && !over && (picture[i] & 0xFFFFFF) != (frame[y * w + x] & 0xFFFFFF);
    }
    CHECK(wrong == 0);
    CHECK(differ == 0);
}

TEST_CASE("the dots of the engine's fog show as a smooth shade over the HD map", "[hd_pack]")
{
    namespace map = platform::map_layer;
    using platform::text::Placement;
    // All corners dark, and none.
    const std::vector<uint8_t>& night = map::FogSquare(2, 0, 0xFFFF);
    CHECK(std::all_of(night.begin(), night.end(), [](uint8_t v) { return v == 128; }));
    const std::vector<uint8_t>& day = map::FogSquare(2, 0, 0);
    CHECK(std::all_of(day.begin(), day.end(), [](uint8_t v) { return v == 0; }));
    // Black in the north: it thins out downwards, and two squares beside each
    // other fit.
    const std::vector<uint8_t>& edge = map::FogSquare(2, 0x00FF, 0);
    CHECK(edge[0] == 255);
    CHECK(edge[63 * 64] == 0);
    for (size_t y = 1; y < 64; y++) {
        CHECK(edge[y * 64] <= edge[(y - 1) * 64]);
        CHECK(edge[(y - 1) * 64] - edge[y * 64] < 24);
        CHECK(std::abs(edge[y * 64] - edge[y * 64 + 63]) <= 1);
    }

    constexpr int w = 64;
    constexpr int h = 64;
    auto tile = std::make_shared<platform::area_pack::Tile>();
    tile->factor = 2;
    for (uint32_t i = 0; i < 128 * 128; i++)
        tile->pixels.push_back(i * 37 & 0xFFFFFF);
    const std::vector<uint32_t> drawn(64 * 64, 0x606060);
    // The north west square was never seen, the north east one is out of sight,
    // the others are clear, with something of the engine's at (5, 40).
    std::vector<uint32_t> frame = drawn;
    map::Fog fog;
    fog.black[0] = true;
    fog.dots[1] = true;
    fog.unseen[1] = 0xFFFF;
    for (size_t i = 0; i < frame.size(); i++) {
        if (i / 64 < 32 && (i % 64 < 32 || (i / 64 + i) % 2 == 0))
            frame[i] = 0;
    }
    frame[40 * w + 5] = 0x123456;
    map::Light light = Half();
    map::Layer layer;
    layer.SetFactor(2);
    layer.BeginFrame(w, h, light);
    layer.Add(0, 0, { 0, 0, w, h }, drawn.data(), tile, frame.data(), w, &fog);
    const std::vector<uint32_t> tiles = frame;
    frame[10 * w + 50] = 0x00FF00; // drawn over it later
    // So is black, on a dot and beside one: a spell's icon.
    REQUIRE(((frame[12 * w + 50] & 0xFEFEFE) == 0 && frame[12 * w + 51] == 0x606060));
    frame[12 * w + 50] = frame[12 * w + 51] = 0;

    std::vector<uint32_t> picture(static_cast<size_t>(w) * h * 4);
    layer.Picture(frame.data(), w, h, w, { 0, 0, w, h }, 2, picture.data(), w * 2);
    platform::text::Overlay overlay;
    overlay.width = w * 2;
    overlay.height = h * 2;
    overlay.pixels.assign(picture.size(), 0u);
    std::vector<Placement> placements(1);
    placements[0].frame = { 0, 0, w, h };
    placements[0].sx = placements[0].sy = 2.0f;
    placements[0].clip = { 0, 0, w * 2, h * 2 };
    layer.Draw(frame.data(), w, h, w, placements, &overlay);
    size_t wrong = 0;
    for (size_t i = 0; i < picture.size(); i++) {
        const size_t x = i % (w * 2) / 2;
        const size_t y = i / (w * 2) / 2;
        const uint32_t clear = light.On(tile->pixels[i]);
        const bool own = (y < 32 && x < 32) || frame[y * w + x] == 0 || frame[y * w + x] == 0x00FF00 || frame[y * w + x] == 0x123456;
        const uint32_t want = own ? frame[y * w + x] : y < 32 ? map::Darker(clear, 128)
                                                              : clear;
        wrong += (picture[i] & 0xFFFFFF) != want;
        wrong += own ? overlay.pixels[i] != 0 : (overlay.pixels[i] & 0xFFFFFF) != want;
    }
    CHECK(wrong == 0);
    // What stands there has the shaded ground behind it, on a dot too.
    std::array<uint32_t, 4> fine {};
    CHECK(layer.Under(41, 3, tiles[3 * w + 41], fine.data()));
    CHECK(fine[0] == map::Darker(light.On(tile->pixels[6 * 128 + 82]), 128));
    CHECK_FALSE(layer.Under(41, 3, 0, fine.data()));
    CHECK_FALSE(layer.Under(3, 3, 0, fine.data()));

    // The widest views: the same in the frame itself.
    std::vector<uint32_t> direct = tiles;
    map::Layer flat;
    flat.SetFactor(2);
    flat.BeginFrame(0, 0, light);
    flat.Lay(0, 0, { 0, 0, w, h }, drawn.data(), tile, direct.data(), w, &fog);
    CHECK(direct[0] == 0);
    CHECK(direct[40 * w + 5] == 0x123456);
    CHECK(direct[3 * w + 41] != 0);
    CHECK(std::abs(static_cast<int>(direct[3 * w + 41] >> 8 & 0xFF) - static_cast<int>((picture[6 * 128 + 82] >> 8 & 0xFF) + (picture[6 * 128 + 83] >> 8 & 0xFF) + (picture[7 * 128 + 82] >> 8 & 0xFF) + (picture[7 * 128 + 83] >> 8 & 0xFF)) / 4) <= 2);
}

TEST_CASE("the zoomed world's picture holds the finer pixels, or their averages", "[hd_pack][zoom]")
{
    namespace map = platform::map_layer;
    using platform::text::Placement;
    constexpr int w = 150;
    constexpr int h = 100;
    const int factor = GENERATE(2, 4);
    const size_t f = static_cast<size_t>(factor);
    std::minstd_rand random(7);
    const auto colour = [&random] { return static_cast<uint32_t>(random()) & 0xFFFFFF; };
    const auto half = [](uint32_t rgb) { return Half().On(rgb); };

    // Two tiles beside each other, and one over a part of both, under a light
    // that halves them; fog took some pixels before the layer saw the frame.
    std::vector<uint32_t> frame(static_cast<size_t>(w) * h);
    std::generate(frame.begin(), frame.end(), colour);
    map::Layer layer;
    layer.SetFactor(factor);
    platform::sprites::Layer sprites(factor);
    sprites.SetMap(&layer);
    sprites.BeginFrame();
    std::vector<std::shared_ptr<platform::area_pack::Tile>> tiles;
    std::vector<std::vector<uint32_t>> drawn;
    const std::vector<std::pair<int, int>> places = { { 5, 10 }, { 69, 10 }, { 40, 30 } };
    for (size_t i = 0; i < places.size(); i++) {
        tiles.push_back(std::make_shared<platform::area_pack::Tile>());
        tiles[i]->factor = factor;
        tiles[i]->pixels.resize(64 * 64 * f * f);
        std::generate(tiles[i]->pixels.begin(), tiles[i]->pixels.end(), colour);
        drawn.emplace_back(64 * 64);
        std::generate(drawn[i].begin(), drawn[i].end(), colour);
        for (size_t p = 0; p < drawn[i].size(); p++)
            frame[(static_cast<size_t>(places[i].second) + p / 64) * w + static_cast<size_t>(places[i].first) + p % 64] = p % 11 == 0 ? 0x010203 : drawn[i][p];
    }
    layer.BeginFrame(w, h, Half());
    for (size_t i = 0; i < places.size(); i++) {
        CHECK_FALSE(layer.Knows(*tiles[i]));
        layer.Add(places[i].first, places[i].second, { 0, 0, w, h }, drawn[i].data(), tiles[i], frame.data(), w);
        CHECK(layer.Knows(*tiles[i]));
    }
    // A creature on it, and something over the creature and the map.
    const RECT rect = { 30, 20, 60, 50 };
    std::vector<uint32_t> before;
    std::vector<uint32_t> after;
    for (LONG y = rect.top; y < rect.bottom; y++) {
        for (LONG x = rect.left; x < rect.right; x++) {
            uint32_t& pixel = frame[static_cast<size_t>(y * w + x)];
            before.push_back(pixel);
            if ((x + y) % 7 < 3)
                pixel = 0xC08040;
            after.push_back(pixel);
        }
    }
    sprites.Add(w, h, rect, before, after);
    for (size_t i = 0; i < 40; i++)
        frame[25 * w + 25 + i] = 0xFF00FF;

    // At the layers' own detail: every pixel as large, and Draw over it.
    const RECT part = { 3, 2, 140, 97 };
    const size_t columns = static_cast<size_t>(part.right - part.left);
    const size_t rows = static_cast<size_t>(part.bottom - part.top);
    platform::text::Overlay whole;
    whole.width = static_cast<int>(columns * f);
    whole.height = static_cast<int>(rows * f);
    for (size_t y = 0; y < rows * f; y++) {
        for (size_t x = 0; x < columns * f; x++)
            whole.pixels.push_back(frame[(y / f + 2) * w + x / f + 3]);
    }
    Placement p;
    p.frame = part;
    p.sx = p.sy = static_cast<float>(factor);
    p.clip = { 0, 0, whole.width, whole.height };
    sprites.Draw(frame.data(), w, h, w, { p }, &whole);
    std::vector<uint32_t> picture(whole.pixels.size());
    sprites.Picture(frame.data(), w, h, w, part, factor, picture.data(), whole.width);
    size_t others = 0;
    for (size_t i = 0; i < picture.size(); i++)
        others += (picture[i] ^ whole.pixels[i]) << 8 != 0;
    CHECK(others == 0);

    // Below it: their averages, but for the rounding of the light.
    for (int detail = 1; detail < factor; detail *= 2) {
        const size_t d = static_cast<size_t>(detail);
        const size_t n = f / d;
        std::vector<uint32_t> small(columns * rows * d * d);
        sprites.Picture(frame.data(), w, h, w, part, detail, small.data(), static_cast<int>(columns * d));
        int most = 0;
        for (size_t i = 0; i < small.size(); i++) {
            for (int shift = 0; shift < 24; shift += 8) {
                size_t sum = 0;
                for (size_t s = 0; s < n * n; s++)
                    sum += whole.pixels[(i / (columns * d) * n + s / n) * columns * f + i % (columns * d) * n + s % n] >> shift & 0xFF;
                most = std::max(most, std::abs(static_cast<int>((sum + n * n / 2) / (n * n)) - static_cast<int>(small[i] >> shift & 0xFF)));
            }
        }
        CHECK(most <= 1);
    }

    // The next frame knows the engine's colours; another light does not.
    layer.BeginFrame(w, h, Half());
    layer.Add(5, 10, { 0, 0, w, h }, nullptr, tiles[0], frame.data(), w);
    std::vector<uint32_t> fine(f * f);
    CHECK(layer.Under(5 + 2, 10 + 40, drawn[0][40 * 64 + 2], fine.data()));
    CHECK(fine[0] == half(tiles[0]->pixels[(40 * 64 * f + 2) * f]));
    map::Light other = Half();
    other.r[7]++;
    layer.BeginFrame(w, h, other);
    CHECK_FALSE(layer.Knows(*tiles[0]));
    layer.Add(5, 10, { 0, 0, w, h }, nullptr, tiles[0], frame.data(), w);
    CHECK(layer.Empty());
}

TEST_CASE("a large picture drawn on several threads is the one a single thread draws", "[hd_pack][zoom]")
{
    namespace map = platform::map_layer;
    constexpr int w = 440;
    constexpr int h = 300;
    const int factor = 4;
    const size_t f = static_cast<size_t>(factor);
    std::minstd_rand random(5);
    const auto colour = [&random] { return static_cast<uint32_t>(random()) & 0xFFFFFF; };
    const auto at = [](LONG x, LONG y) { return static_cast<size_t>(y) * w + static_cast<size_t>(x); };
    std::vector<uint32_t> frame(static_cast<size_t>(w) * h);
    std::generate(frame.begin(), frame.end(), colour);

    // Most of the frame is the map's, with holes in it.
    map::Layer layer;
    layer.SetFactor(factor);
    layer.BeginFrame(w, h, Half());
    for (int y = 10; y + 64 <= h; y += 64) {
        for (int x = 20; x + 64 <= w; x += 64) {
            auto tile = std::make_shared<platform::area_pack::Tile>();
            tile->factor = factor;
            tile->pixels.resize(64 * 64 * f * f);
            std::generate(tile->pixels.begin(), tile->pixels.end(), colour);
            std::vector<uint32_t> drawn(64 * 64);
            std::generate(drawn.begin(), drawn.end(), colour);
            for (int p = 0; p < 64 * 64; p++)
                frame[at(x + p % 64, y + p / 64)] = p % 11 == 0 ? 0x010203 : drawn[static_cast<size_t>(p)];
            layer.Add(x, y, { 0, 0, w, h }, drawn.data(), tile, frame.data(), w);
        }
    }
    // Two creatures, one partly over the other, and a line over all.
    platform::sprites::Layer sprites(factor);
    sprites.SetMap(&layer);
    sprites.BeginFrame();
    for (const RECT& rect : { RECT { 60, 40, 220, 200 }, RECT { 150, 120, 380, 290 } }) {
        std::vector<uint32_t> before;
        std::vector<uint32_t> after;
        for (LONG y = rect.top; y < rect.bottom; y++) {
            for (LONG x = rect.left; x < rect.right; x++) {
                before.push_back(frame[at(x, y)]);
                if ((x * 3 + y) % 7 < 3)
                    frame[at(x, y)] = 0xC08040u + static_cast<uint32_t>(rect.left);
                after.push_back(frame[at(x, y)]);
            }
        }
        sprites.Add(w, h, rect, before, after);
    }
    for (LONG x = 0; x < w; x++)
        frame[at(x, 150)] = 0xFF00FF;

    const RECT part = { 3, 2, 437, 299 };
    for (const int detail : { 4, 2 }) {
        INFO("detail " << detail);
        const int across = (part.right - part.left) * detail;
        std::vector<uint32_t> whole(static_cast<size_t>(across) * static_cast<size_t>(part.bottom - part.top) * static_cast<size_t>(detail));
        std::vector<uint32_t> rows = whole;
        sprites.Picture(frame.data(), w, h, w, part, detail, whole.data(), across);
        // Too few rows at a time for more than one thread.
        for (LONG y = part.top; y < part.bottom; y += 7)
            sprites.Picture(frame.data(), w, h, w, { part.left, y, part.right, std::min(y + 7, part.bottom) }, detail, rows.data() + static_cast<size_t>(y - part.top) * static_cast<size_t>(detail) * static_cast<size_t>(across), across);
        CHECK(whole == rows);
    }
}

TEST_CASE("the widest zooms put the same averages into the world itself", "[hd_pack][zoom]")
{
    namespace map = platform::map_layer;
    namespace pack = platform::creature_pack;
    using Sprites = platform::sprites::Layer;
    constexpr int w = 90;
    constexpr int h = 80;
    std::minstd_rand random(11);
    const auto colour = [&random] { return static_cast<uint32_t>(random()) & 0xFFFFFF; };
    auto tile = std::make_shared<platform::area_pack::Tile>();
    tile->factor = 2;
    tile->pixels.resize(128 * 128);
    std::generate(tile->pixels.begin(), tile->pixels.end(), colour);
    std::vector<uint32_t> drawn(64 * 64);
    std::generate(drawn.begin(), drawn.end(), colour);
    std::vector<uint32_t> frame(static_cast<size_t>(w) * h, 0x010101);
    for (size_t p = 0; p < drawn.size(); p++)
        frame[(p / 64 + 9) * w + p % 64 + 7] = p % 13 == 0 ? 0 : drawn[p];
    const RECT clip = { 10, 0, 60, h };

    map::Layer layer;
    layer.SetFactor(2);
    layer.BeginFrame(w, h, Half());
    layer.Add(7, 9, clip, drawn.data(), tile, frame.data(), w);
    std::vector<uint32_t> averages(frame.size());
    layer.Picture(frame.data(), w, h, w, { 0, 0, w, h }, 1, averages.data(), w);
    layer.BeginFrame(0, 0, Half());
    REQUIRE(layer.Knows(*tile));
    std::vector<uint32_t> world = frame;
    layer.Lay(7, 9, clip, nullptr, tile, world.data(), w);
    CHECK(layer.Empty());
    CHECK(std::equal(world.begin(), world.end(), averages.begin(), [](uint32_t a, uint32_t b) { return (a ^ b) << 8 == 0; }));
    CHECK(world != frame);

    // A creature smoothed on it, and one from the pack.
    const int side = 12;
    std::vector<uint32_t> before;
    std::vector<uint32_t> after;
    std::vector<pack::Paint> fine;
    std::vector<uint8_t> visible;
    for (int i = 0; i < side * side; i++) {
        before.push_back(world[static_cast<size_t>((30 + i / side) * w + 20 + i % side)]);
        after.push_back(i % 5 < 3 ? 0x40C080 : before.back());
        pack::Paint paint;
        if (i % 3 != 0) {
            paint.keep = 128;
            paint.r = 100 * 256;
        }
        fine.push_back(paint);
        visible.push_back(i % 4 != 0);
    }
    Sprites smoothed(2);
    smoothed.BeginFrame();
    smoothed.Add(side, side, { 0, 0, side, side }, before, after);
    std::vector<uint32_t> expected(before.size());
    smoothed.Picture(after.data(), side, side, side, { 0, 0, side, side }, 1, expected.data(), side);
    std::vector<uint32_t> result = after;
    Sprites::Average(2, side, side, before, &result);
    CHECK(result == expected);
    CHECK(result != after);

    result = after;
    Sprites::AveragePainted(side, side, before, &result, visible, fine);
    for (size_t i = 0; i < result.size(); i++)
        CHECK(result[i] == (visible[i] == 1 ? fine[i].Over(before[i] & 0xFFFFFF) : after[i]));
}
