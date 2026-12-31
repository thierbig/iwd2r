// The player for the original game's movies (platform/bink_*.h) and when it is
// used (platform/movie.h, Program Options/Original Movies). The films here are
// written by the test, bit by bit.
#define NOMINMAX
#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

#include "platform/bink_audio.h"
#include "platform/bink_bits.h"
#include "platform/bink_file.h"
#include "platform/bink_video.h"
#include "platform/movie.h"
#include "platform/win32_api.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <functional>
#include <string>
#include <thread>
#include <vector>

namespace bink = platform::bink;
namespace movie = platform::movie;
using Bytes = std::vector<uint8_t>;

namespace {

class BitWriter {
public:
    void Put(uint32_t value, unsigned count)
    {
        for (unsigned i = 0; i < count; i++) {
            if (m_used % 8 == 0)
                m_bytes.push_back(0);
            if ((value >> i & 1) != 0)
                m_bytes.back() = static_cast<uint8_t>(m_bytes.back() | 1u << m_used % 8);
            m_used++;
        }
    }
    void Align()
    {
        while (m_used % 32 != 0)
            Put(0, 1);
    }
    // 5 bits of exponent, 23 of value, a sign.
    void PutFloat(float value)
    {
        int power = 0;
        const float part = std::frexp(std::fabs(value), &power);
        Put(static_cast<uint32_t>(power), 5);
        Put(static_cast<uint32_t>(std::ldexp(part, 23)), 23);
        Put(value < 0.0f ? 1 : 0, 1);
    }
    const Bytes& Data() const { return m_bytes; }

private:
    Bytes m_bytes;
    size_t m_used = 0;
};

// One plane, every stream in a single batch before its first row and every
// code the plain one (4 bits a value). A stream that is used up before the
// last row would be asked for more there: such a one gets a value to spare.
struct PlaneScript {
    std::vector<int> kinds;
    std::vector<int> doubled;
    std::vector<int> colours;
    std::vector<int> patterns;
    std::vector<int> moveX;
    std::vector<int> moveY;
    std::vector<int> alone; // the transforms' first coefficients
    std::vector<int> added;
    std::vector<int> lengths;
    std::function<void(BitWriter&)> inside = [](BitWriter&) {}; // what the blocks read themselves

    void Write(BitWriter& to, unsigned width) const
    {
        const unsigned across = (width + 7) / 8;
        const auto count = [&](const std::vector<int>& values, unsigned most) {
            unsigned bits = 0;
            for (unsigned rest = most + 511; rest != 0; rest >>= 1)
                bits++;
            to.Put(static_cast<uint32_t>(values.size()), bits);
            return !values.empty();
        };
        const auto move = [&](int value) {
            to.Put(static_cast<uint32_t>(std::abs(value)), 4);
            if (value != 0)
                to.Put(value < 0 ? 1 : 0, 1);
        };
        const auto nibbles = [&](const std::vector<int>& values, unsigned most) {
            if (!count(values, most))
                return;
            to.Put(0, 1);
            for (const int value : values)
                to.Put(static_cast<uint32_t>(value), 4);
        };
        const auto moves = [&](const std::vector<int>& values) {
            if (!count(values, across))
                return;
            to.Put(0, 1);
            for (const int value : values)
                move(value);
        };
        // The first in full, the others as differences of 12 bits.
        const auto firsts = [&](const std::vector<int>& values, bool sign) {
            if (!count(values, across))
                return;
            to.Put(static_cast<uint32_t>(std::abs(values[0])), sign ? 10 : 11);
            if (sign && values[0] != 0)
                to.Put(values[0] < 0 ? 1 : 0, 1);
            for (size_t i = 1; i < values.size(); i++) {
                if ((i - 1) % 8 == 0)
                    to.Put(12, 4);
                const int by = values[i] - values[i - 1];
                to.Put(static_cast<uint32_t>(std::abs(by)), 12);
                if (by != 0)
                    to.Put(by < 0 ? 1 : 0, 1);
            }
        };
        to.Put(0, 23 * 4 - 64);
        to.Put(0, 32);
        to.Put(0, 32);
        nibbles(kinds, across);
        nibbles(doubled, (width + 7) / 16);
        if (count(colours, across * 64)) {
            to.Put(0, 1);
            for (const int value : colours) {
                to.Put(static_cast<uint32_t>(value) >> 4, 4);
                to.Put(static_cast<uint32_t>(value) & 15, 4);
            }
        }
        if (count(patterns, across * 8)) {
            for (const int value : patterns)
                to.Put(static_cast<uint32_t>(value), 8);
        }
        moves(moveX);
        moves(moveY);
        firsts(alone, false);
        firsts(added, true);
        nibbles(lengths, across * 48);
        inside(to);
        to.Align();
    }
};

PlaneScript Filled(int colour, size_t blocks)
{
    PlaneScript plane;
    plane.kinds.assign(blocks, 6);
    plane.colours.assign(blocks, colour);
    return plane;
}

// Brightness, then the red and the blue difference at half the size.
Bytes Picture(const PlaneScript& luma, unsigned width, int red = 128, int blue = 128)
{
    BitWriter to;
    to.Put(0, 32);
    luma.Write(to, width);
    const size_t blocks = (width + 15) / 16;
    Filled(red, blocks * blocks).Write(to, width / 2);
    Filled(blue, blocks * blocks).Write(to, width / 2);
    return to.Data();
}

struct FilmFrame {
    Bytes sound;
    Bytes picture;
};

void Put32(Bytes& to, size_t value)
{
    for (unsigned i = 0; i < 4; i++)
        to.push_back(static_cast<uint8_t>(value >> (8 * i)));
}

Bytes Film(unsigned width, unsigned height, const std::vector<FilmFrame>& frames, unsigned rate = 25)
{
    Bytes file = { 'B', 'I', 'K', 'i' };
    for (const size_t value : { size_t { 0 }, frames.size(), size_t { 0 }, frames.size(), size_t { width }, size_t { height }, size_t { rate }, size_t { 1 }, size_t { 0 }, size_t { 1 } })
        Put32(file, value);
    Put32(file, 0);
    Put32(file, 22050 | 0x7000u << 16); // the cosine transform, two channels
    Put32(file, 0);
    size_t at = file.size() + (frames.size() + 1) * 4;
    for (const FilmFrame& frame : frames) {
        Put32(file, at | 1);
        at += 4 + frame.sound.size() + frame.picture.size();
    }
    Put32(file, at);
    for (const FilmFrame& frame : frames) {
        Put32(file, frame.sound.size());
        file.insert(file.end(), frame.sound.begin(), frame.sound.end());
        file.insert(file.end(), frame.picture.begin(), frame.picture.end());
    }
    return file;
}

// Twenty pictures of 16x16, each a little brighter.
Bytes Ramp()
{
    std::vector<FilmFrame> frames;
    for (int i = 0; i < 20; i++)
        frames.push_back({ {}, Picture(Filled(40 + i * 8, 4), 16) });
    return Film(16, 16, frames);
}

// A folder of its own, removed with everything in it.
struct Folder {
    std::filesystem::path root = std::filesystem::temp_directory_path() / ("iwd2r_bink_" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    Folder() { std::filesystem::create_directories(root / "movies"); }
    ~Folder()
    {
        movie::SetFolder("");
        movie::SetOriginals(0);
        std::error_code ignored;
        std::filesystem::remove_all(root, ignored);
    }
    std::string Write(const char* name, const Bytes& bytes) const
    {
        const std::filesystem::path path = root / name;
        std::ofstream(path, std::ios::binary).write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
        return path.string();
    }
};

int At(const bink::Plane& plane, size_t x, size_t y) { return plane.pixels[y * plane.stride + x]; }

// Everything a file has, as far as it goes.
int PlayAll(const std::string& path)
{
    bink::File file;
    if (!file.Open(path))
        return -1;
    bink::VideoDecoder video(file.Head().width, file.Head().height, file.Head().grey, file.Head().alpha);
    bink::AudioDecoder audio(std::max(file.Head().soundRate, 8000), std::max(file.Head().soundChannels, 1));
    Bytes packet;
    std::vector<float> samples;
    int shown = 0;
    for (int i = 0; i < file.Frames(); i++) {
        if (file.ReadSound(i, &packet) && !packet.empty())
            audio.Decode(packet.data(), packet.size(), &samples);
        if (!file.ReadPicture(i, &packet) || !video.Decode(packet.data(), packet.size()))
            break;
        shown++;
    }
    return shown;
}

using OpenEntry = void*(WINAPI*)(const char*, UINT);
using CallEntry = int(WINAPI*)(void*);
using CloseEntry = void(WINAPI*)(void*);

// Opens a movie as the engine does: whether it shows a picture, or is over.
bool Plays(const std::string& path)
{
    const auto open = reinterpret_cast<OpenEntry>(movie::Entry("_BinkOpen@8"));
    const auto wait = reinterpret_cast<CallEntry>(movie::Entry("_BinkWait@4"));
    const auto close = reinterpret_cast<CloseEntry>(movie::Entry("_BinkClose@4"));
    REQUIRE((open && wait && close));
    void* const bink = open(path.c_str(), 0);
    REQUIRE(bink != nullptr);
    for (int i = 0; i < 500 && wait(bink) != 0; i++)
        std::this_thread::sleep_for(std::chrono::milliseconds(2));
    const bool shown = movie::Current() != nullptr;
    close(bink);
    return shown;
}

}

TEST_CASE("bits come lowest first and never from outside the packet", "[bink]")
{
    const Bytes bytes = { 0xA5, 0x0F, 0xFF, 0x01, 0x80, 0x03 };
    bink::BitReader bits(bytes.data(), bytes.size());
    CHECK(bits.Get(4) == 0x5);
    CHECK(bits.Get(0) == 0);
    CHECK(bits.Peek(8) == 0xFA);
    CHECK(bits.Get(8) == 0xFA);
    CHECK(bits.Get(1) == 0);
    CHECK_FALSE(bits.Failed());
    bits.Align();
    CHECK(bits.Left() == 16);
    CHECK(bits.Peek(32) == 0x0380); // zeros behind the end
    CHECK_FALSE(bits.Failed());
    CHECK(bits.Get(17) == 0);
    CHECK(bits.Failed());
    CHECK(bits.Left() == 0);
    CHECK(bits.Get(32) == 0);
    bits.Align();
    CHECK(bits.Left() == 0);

    bink::BitReader whole(bytes.data(), 4);
    CHECK(whole.Get(32) == 0x01FF0FA5);
    CHECK_FALSE(whole.Failed());
    bink::BitReader none(nullptr, 0);
    CHECK(none.Peek(7) == 0);
    CHECK_FALSE(none.Failed());
    CHECK_FALSE(none.Bit());
    CHECK(none.Failed());
}

TEST_CASE("each kind of block draws what it says", "[bink]")
{
    bink::VideoDecoder video(32, 32, false, false);
    CHECK(At(video.Current()[0], 0, 0) == 16);
    // Row 0: a doubled pattern, raw pixels, runs. Row 1: the doubled one goes
    // on, a transform that is flat, a fill. The rest: fills.
    PlaneScript luma;
    luma.kinds = { 1, 9, 3, 1, 5, 6 };
    luma.kinds.insert(luma.kinds.end(), 8, 6);
    luma.doubled = { 8, 0 };
    luma.colours = { 20, 200 };
    for (int i = 0; i < 64; i++)
        luma.colours.push_back(100 + i);
    for (const int colour : { 50, 60, 61, 62, 63, 70, 71, 77 })
        luma.colours.push_back(colour);
    luma.colours.insert(luma.colours.end(), 11, 90);
    luma.patterns = { 0xF0, 0x0F, 0, 0, 0, 0, 0, 0xFF, 0 };
    luma.alone = { 800, 0 }; // 800 * 32 / 256 = 100
    luma.lengths = { 15, 3, 15, 15, 10, 0 };
    luma.inside = [](BitWriter& to) {
        // Down and up the columns: 16 of 50, 60 to 63, 16 of 70, 16 of 71, 11
        // of 77 and the last one by itself, which is the first 90.
        to.Put(0, 4);
        for (const uint32_t same : { 1, 0, 1, 1, 1 })
            to.Put(same, 1);
        to.Put(0, 4); // no other coefficients
        to.Put(0, 4); // step 1
    };
    Bytes packet = Picture(luma, 32, 90, 240);
    REQUIRE(video.Decode(packet.data(), packet.size()));
    const bink::Plane first = video.Current()[0];
    CHECK(At(first, 0, 0) == 20);
    CHECK(At(first, 7, 1) == 20);
    CHECK(At(first, 8, 0) == 200);
    CHECK(At(first, 7, 2) == 200);
    CHECK(At(first, 8, 3) == 20);
    CHECK(At(first, 15, 15) == 200);
    CHECK(At(first, 16, 0) == 100);
    CHECK(At(first, 23, 7) == 163);
    CHECK(At(first, 24, 0) == 50);
    CHECK(At(first, 25, 0) == 50);
    CHECK(At(first, 26, 0) == 60);
    CHECK(At(first, 26, 3) == 63);
    CHECK(At(first, 26, 4) == 70);
    CHECK(At(first, 31, 0) == 90);
    CHECK(At(first, 16, 8) == 100);
    CHECK(At(first, 23, 15) == 100);
    CHECK(At(first, 24, 8) == 90);
    CHECK(At(first, 0, 31) == 90);
    // The red difference is stored first.
    CHECK(At(video.Current()[1], 0, 0) == 240);
    CHECK(At(video.Current()[2], 15, 15) == 90);

    // On top of it: moved, moved with one pixel changed, moved with a
    // transform, and left alone. 200 + 100 wraps around.
    PlaneScript next;
    next.kinds.assign(16, 0);
    next.kinds[0] = 2;
    next.kinds[2] = 4;
    next.kinds[3] = 7;
    next.moveX = { 15, 1, -9, 0 };
    next.moveY = { 0, 2, 0, 0 };
    next.added = { 800, 0 };
    next.inside = [](BitWriter& to) {
        to.Put(0, 7); // one bit set in all
        to.Put(3, 3); // of 8
        to.Put(0, 3); // not in 4 to 63
        to.Put(1, 1);
        to.Put(0, 2); // the first, and it is not negative
        to.Put(0, 8); // the transform again
    };
    packet = Picture(next, 32);
    REQUIRE(video.Decode(packet.data(), packet.size()));
    const bink::Plane& second = video.Current()[0];
    CHECK(At(second, 0, 0) == At(first, 15, 0));
    CHECK(At(second, 7, 7) == At(first, 22, 7));
    CHECK(At(second, 16, 0) == At(first, 17, 2) + 8);
    CHECK(At(second, 17, 0) == At(first, 18, 2));
    CHECK(At(second, 24, 0) == (At(first, 15, 0) + 100) % 256);
    CHECK(At(second, 31, 7) == (At(first, 22, 7) + 100) % 256);
    CHECK(At(second, 8, 0) == At(first, 8, 0));

    std::vector<uint32_t> rgb(32 * 32);
    bink::ToRgb(video.Current(), rgb.data());
    const int grey = static_cast<int>(std::lround((At(second, 0, 31) - 16) * 255.0 / 219.0));
    CHECK(rgb[31 * 32] == static_cast<uint32_t>(grey * 0x010101));
}

TEST_CASE("a transform's coefficients are cosine waves with the step's weight", "[bink]")
{
    // The second coefficient, 60 times: one wave across.
    PlaneScript luma = Filled(0, 3);
    luma.kinds.insert(luma.kinds.begin(), 5);
    luma.alone = { 640, 0 };
    luma.inside = [](BitWriter& to) {
        to.Put(6, 4); // of 6 bits
        to.Put(0, 3); // none of 4 to 63
        to.Put(1, 1);
        to.Put(60 - 32, 5);
        to.Put(1, 1); // negative
        to.Put(0, 2);
        to.Put(0, 5 * 5); // nothing else at the lower bits: five nodes and coefficients still open
        to.Put(3, 4); // step 2
    };
    const Bytes packet = Picture(luma, 16);
    bink::VideoDecoder video(16, 16, false, false);
    REQUIRE(video.Decode(packet.data(), packet.size()));
    for (size_t x = 0; x < 8; x++) {
        const double wave = -60 * std::sqrt(2.0) * std::cos(3.14159265358979 * (2.0 * static_cast<double>(x) + 1.0) / 16.0);
        const double expected = (640 + wave) * 2.0 / 8.0;
        CHECK(std::abs(At(video.Current()[0], x, 0) - expected) <= 1.0);
        CHECK(At(video.Current()[0], x, 7) == At(video.Current()[0], x, 0));
    }
}

TEST_CASE("a damaged picture is refused and the last whole one stays", "[bink]")
{
    bink::VideoDecoder video(16, 16, false, false);
    const Bytes good = Picture(Filled(77, 4), 16);
    REQUIRE(video.Decode(good.data(), good.size()));
    const auto refused = [&](const PlaneScript& luma) {
        const Bytes packet = Picture(luma, 16);
        const bool ok = video.Decode(packet.data(), packet.size());
        CHECK(At(video.Current()[0], 9, 9) == 77);
        return !ok;
    };
    PlaneScript luma = Filled(1, 4);
    luma.colours.pop_back(); // one block has no colour
    CHECK(refused(luma));
    luma = Filled(1, 4);
    luma.kinds.pop_back();
    CHECK(refused(luma));
    luma = Filled(1, 4);
    luma.kinds[2] = 10; // no such kind
    CHECK(refused(luma));
    luma = Filled(1, 4);
    luma.kinds[0] = 1;
    luma.doubled = { 2, 2 }; // one that can't be doubled
    CHECK(refused(luma));
    for (const int by : { -1, 9 }) {
        luma = Filled(1, 4);
        luma.kinds[0] = 2;
        luma.moveX = { by }; // from outside the picture
        luma.moveY = { 0 };
        CHECK(refused(luma));
    }
    luma = Filled(1, 4);
    luma.kinds[0] = 3;
    luma.lengths.assign(5, 15); // 80 pixels in a block of 64
    luma.inside = [](BitWriter& to) { to.Put(0x1F0, 9); };
    CHECK(refused(luma));

    // Cut off anywhere. A packet that ends after a whole plane is fine: the
    // colour stays as it was.
    int whole = 0;
    for (size_t bytes = 0; bytes < good.size(); bytes++) {
        const Bytes cut(good.begin(), good.begin() + static_cast<std::ptrdiff_t>(bytes));
        whole += video.Decode(cut.data(), cut.size()) ? 1 : 0;
        CHECK(At(video.Current()[0], 9, 9) == 77);
    }
    CHECK(whole <= 12); // the padding of three planes
}

TEST_CASE("a block of twice the size has to fit in the picture", "[bink]")
{
    // The last column of the last two rows: half of it would be outside.
    PlaneScript plane = Filled(90, 4);
    plane.kinds = { 6, 1, 6, 1, 0 };
    plane.doubled = { 6, 0 };
    plane.colours = { 90, 91, 92, 93 };
    bink::VideoDecoder video(16, 16, true, false);
    BitWriter to;
    to.Put(0, 32);
    plane.Write(to, 16);
    CHECK_FALSE(video.Decode(to.Data().data(), to.Data().size()));
}

TEST_CASE("the sound is cosine waves, blocks faded into each other", "[bink]")
{
    const size_t length = 1024;
    const size_t shared = length / 16;
    const auto packet = [](float left, float right) {
        BitWriter to;
        to.Put(0, 32);
        to.Put(0, 2);
        for (const float value : { left, right }) {
            to.PutFloat(value); // the level
            to.PutFloat(value / 2); // and half a wave
            to.Put(0, 16);
            to.Put(0, 23 * 8 - 16); // the bands' steps
            to.Put(1, 1);
            to.Put(15, 4); // 64 times 8 coefficients
            to.Put(0, 4); // are 0
            to.Put(1, 1);
            to.Put(15, 4);
            to.Put(0, 4);
        }
        to.Align();
        return to.Data();
    };
    const float scale = 2.0f / (32.0f * 32768.0f);
    bink::AudioDecoder audio(22050, 2);
    std::vector<float> samples;
    Bytes bytes = packet(20000.0f, -10000.0f);
    REQUIRE(audio.Decode(bytes.data(), bytes.size(), &samples));
    REQUIRE(samples.size() == (length - shared) * 2);
    const auto wave = [&](size_t i, double level) {
        return level * (1.0 + 0.5 * std::cos(3.14159265358979 * (2.0 * static_cast<double>(i) + 1.0) / (2.0 * length))) * static_cast<double>(scale);
    };
    for (const size_t i : { size_t { 0 }, size_t { 1 }, size_t { 500 }, length - shared - 1 }) {
        CHECK(samples[i * 2] == Catch::Approx(wave(i, 20000.0)).margin(1e-5));
        CHECK(samples[i * 2 + 1] == Catch::Approx(wave(i, -10000.0)).margin(1e-5));
    }
    // The next block starts with the end of the last one.
    bytes = packet(0.0f, 0.0f);
    REQUIRE(audio.Decode(bytes.data(), bytes.size(), &samples));
    const size_t next = (length - shared) * 2;
    CHECK(samples[next] == Catch::Approx(wave(length - shared, 20000.0)).margin(1e-5));
    CHECK(samples[next + shared] == Catch::Approx(wave(length - shared / 2, 20000.0) / 2).margin(1e-5));
    CHECK(samples[next + shared * 2] == Catch::Approx(0.0).margin(1e-6));

    // Cut off: nothing of the block, and no read behind the end.
    for (size_t cut = 5; cut + 4 < bytes.size(); cut++) {
        const Bytes part(bytes.begin(), bytes.begin() + static_cast<std::ptrdiff_t>(cut));
        std::vector<float> out;
        bink::AudioDecoder other(22050, 2);
        other.Decode(part.data(), part.size(), &out);
        CHECK(out.empty());
    }
}

TEST_CASE("a damaged or cut-off film ends early and nothing else", "[bink]")
{
    Folder folder;
    const Bytes good = Ramp();
    CHECK(PlayAll(folder.Write("good.mve", good)) == 20);
    CHECK(PlayAll((folder.root / "none.mve").string()) == -1);
    CHECK(PlayAll(folder.root.string()) == -1);
    int last = -1;
    for (size_t bytes = 0; bytes < good.size(); bytes += 7) {
        const int shown = PlayAll(folder.Write("cut.mve", Bytes(good.begin(), good.begin() + static_cast<std::ptrdiff_t>(bytes))));
        CHECK(shown >= last);
        CHECK(shown < 20);
        last = std::max(shown, last);
    }
    CHECK(last >= 18);
    // Every byte of the header and the index, and some of the rest.
    for (size_t at = 0; at < good.size(); at += at < 160 ? 1 : 13) {
        for (const uint8_t with : { uint8_t { 0 }, uint8_t { 0x7F }, uint8_t { 0xFF } }) {
            Bytes bad = good;
            bad[at] = with;
            CHECK(PlayAll(folder.Write("bad.mve", bad)) <= 20);
        }
    }
}

TEST_CASE("without a pack the game's own movies play as the option says", "[bink]")
{
    Folder folder;
    CHECK_FALSE(movie::Available());
    CHECK(LoadLibraryA("binkw32") == NULL);
    const std::string intro = folder.Write("Intro.mve", Ramp());
    const std::string logo = folder.Write("BISlogo.mve", Ramp());
    const std::string broken = folder.Write("END.mve", Bytes(200, 'x'));

    movie::SetOriginals(1);
    CHECK(movie::Available());
    CHECK(LoadLibraryA("binkw32") != NULL);
    CHECK(GetProcAddress(NULL, "_BinkOpen@8") != NULL);
    CHECK(Plays(intro));
    CHECK_FALSE(Plays(logo));
    CHECK_FALSE(Plays(broken));
    CHECK_FALSE(Plays((folder.root / "MIDDLE.mve").string()));
    movie::SetOriginals(2);
    CHECK(Plays(logo));

    // A pack's movies are all there is, those it lacks included.
    std::ofstream(folder.root / "movies" / "MIDDLE.mpg", std::ios::binary) << "not a movie";
    REQUIRE(movie::SetFolder(folder.root.string()));
    CHECK_FALSE(Plays(intro));
    movie::SetFolder("");
    CHECK(Plays(intro));
    movie::SetOriginals(0);
    CHECK_FALSE(movie::Available());
}

TEST_CASE("an original movie runs on its own clock, waits on hold and ends", "[bink]")
{
    Folder folder;
    const std::string intro = folder.Write("INTRO.mve", Ramp()); // 0.8 seconds
    movie::SetOriginals(1);
    const auto open = reinterpret_cast<OpenEntry>(movie::Entry("_BinkOpen@8"));
    const auto wait = reinterpret_cast<CallEntry>(movie::Entry("_BinkWait@4"));
    const auto next = reinterpret_cast<CloseEntry>(movie::Entry("_BinkNextFrame@4"));
    const auto close = reinterpret_cast<CloseEntry>(movie::Entry("_BinkClose@4"));
    const auto until = [](int picture) {
        for (int i = 0; i < 500 && movie::SubtitleFrame(0) < picture; i++) {
            movie::Current();
            std::this_thread::sleep_for(std::chrono::milliseconds(5));
        }
        return movie::SubtitleFrame(0);
    };
    void* bink = open(intro.c_str(), 0);
    REQUIRE(until(5) >= 5);
    movie::Hold();
    const int held = movie::SubtitleFrame(0);
    const auto picture = movie::Current();
    REQUIRE(picture != nullptr);
    CHECK(picture->width == 16);
    CHECK(picture->height == 16);
    // Picture 1 has brightness 40, each later one 8 more.
    CHECK((picture->pixels[0] & 0xFF) == static_cast<uint32_t>(std::lround((24 + 8 * (held - 1)) * 255.0 / 219.0)));
    close(bink);
    std::this_thread::sleep_for(std::chrono::milliseconds(200));
    CHECK(movie::Current() == picture);
    movie::FocusBack();
    bink = open(intro.c_str(), 0);
    CHECK(movie::SubtitleFrame(0) == held);
    CHECK(until(20) == 20);
    // The engine waits for the number of the picture to be the last.
    const unsigned int* const numbers = static_cast<const unsigned int*>(bink);
    for (int i = 0; i < 500 && numbers[2] != numbers[3]; i++) {
        if (wait(bink) == 0)
            next(bink);
        std::this_thread::sleep_for(std::chrono::milliseconds(2));
    }
    CHECK(numbers[2] == numbers[3]);
    close(bink);
}

TEST_CASE("the game's own movies decode", "[bink][data]")
{
    const char* const data = std::getenv("IWD2_DATA");
    if (data == nullptr || *data == '\0')
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    int films = 0;
    std::error_code failed;
    const auto follow = std::filesystem::directory_options::follow_directory_symlink | std::filesystem::directory_options::skip_permission_denied;
    for (std::filesystem::recursive_directory_iterator at(data, follow, failed), end; !failed && at != end; at.increment(failed)) {
        std::string kind = at->path().extension().string();
        std::transform(kind.begin(), kind.end(), kind.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
        bink::File file;
        if (kind != ".mve" || !file.Open(at->path()))
            continue;
        INFO(at->path().string());
        films++;
        bink::VideoDecoder video(file.Head().width, file.Head().height, file.Head().grey, file.Head().alpha);
        REQUIRE(file.Head().soundRate > 0);
        bink::AudioDecoder audio(file.Head().soundRate, file.Head().soundChannels);
        Bytes packet;
        std::vector<float> samples;
        float loudest = 0.0f;
        int darkest = 255;
        int brightest = 0;
        for (int i = 0; i < std::min(file.Frames(), 300); i++) {
            REQUIRE(file.ReadSound(i, &packet));
            REQUIRE((packet.empty() || audio.Decode(packet.data(), packet.size(), &samples)));
            REQUIRE(file.ReadPicture(i, &packet));
            REQUIRE(video.Decode(packet.data(), packet.size()));
            const Bytes& luma = video.Current()[0].pixels;
            darkest = std::min<int>(darkest, *std::min_element(luma.begin(), luma.end()));
            brightest = std::max<int>(brightest, *std::max_element(luma.begin(), luma.end()));
        }
        for (const float sample : samples)
            loudest = std::max(loudest, std::fabs(sample));
        CHECK(brightest - darkest > 100);
        CHECK(loudest > 0.01f);
        CHECK(loudest < 2.0f);
    }
    if (films == 0)
        SKIP("[iwd2r-skip] no Bink movie in IWD2_DATA");
}
