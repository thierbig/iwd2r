// Ogg Vorbis sounds (platform/vorbis) and CResWave, which plays them under the
// name of a WAV file. The fixtures are ours: a quarter second of 440 Hz, once in
// one channel at 22050 Hz, once in three (the tone, nothing, and the tone at half
// its strength) at 44100 Hz, where it takes half the time.
// The standard headers first: the engine's define min and max.
#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <string>
#include <vector>

#include "CResWave.h"
#include "engine_world.h"
#include "platform/vorbis.h"

namespace {

std::vector<unsigned char> Fixture(const char* name)
{
    std::vector<unsigned char> bytes;
    if (std::FILE* file = std::fopen((std::string(IWD2R_SOURCE_DIR "/tests/fixtures/") + name).c_str(), "rb")) {
        unsigned char block[4096];
        for (size_t got = 0; (got = std::fread(block, 1, sizeof(block), file)) > 0;)
            bytes.insert(bytes.end(), block, block + got);
        std::fclose(file);
    }
    return bytes;
}

int Loudest(const std::vector<int16_t>& samples)
{
    int most = 0;
    for (const int16_t sample : samples)
        if (std::abs(static_cast<int>(sample)) > most)
            most = std::abs(static_cast<int>(sample));
    return most;
}

}

TEST_CASE("vorbis: a sound is decoded whole, and a damaged one ends in silence", "[sound][vorbis]")
{
    const std::vector<unsigned char> ogg = Fixture("mono.ogg");
    REQUIRE(ogg.size() > 1000);
    platform::vorbis::Info info;
    REQUIRE(platform::vorbis::Look(ogg.data(), ogg.size(), &info));
    CHECK(info.channels == 1);
    CHECK(info.rate == 22050);
    REQUIRE(info.bytes == 2 * (22050 / 4));

    std::vector<int16_t> samples(info.bytes / 2 + 2, 77);
    platform::vorbis::Decode(ogg.data(), ogg.size(), info, samples.data());
    CHECK(samples[samples.size() - 2] == 77); // nothing behind the end
    samples.resize(samples.size() - 2);
    CHECK(Loudest(samples) > 14000);
    CHECK(Loudest(samples) < 19000);
    int ups = 0;
    for (size_t i = 1; i < samples.size(); ++i)
        ups += samples[i - 1] < 0 && samples[i] >= 0 ? 1 : 0;
    CHECK(std::abs(ups - 110) <= 2); // 440 Hz for a quarter second

    // Cut off anywhere: no crash, and never more than asked for.
    for (size_t size = 0; size < ogg.size(); size += 97) {
        platform::vorbis::Info cut;
        if (platform::vorbis::Look(ogg.data(), size, &cut))
            CHECK(cut.bytes <= info.bytes);
        std::fill(samples.begin(), samples.end(), static_cast<int16_t>(77));
        platform::vorbis::Decode(ogg.data(), size, info, samples.data());
        if (size < ogg.size() / 2)
            CHECK(samples.back() == 0);
    }
    // And damaged anywhere.
    for (size_t at = 0; at < ogg.size(); at += 31) {
        std::vector<unsigned char> bad = ogg;
        bad[at] ^= 0x55;
        platform::vorbis::Info other;
        if (platform::vorbis::Look(bad.data(), bad.size(), &other)) {
            REQUIRE(other.bytes <= platform::vorbis::kLargest);
            std::vector<unsigned char> to(other.bytes);
            platform::vorbis::Decode(bad.data(), bad.size(), other, to.data());
        }
    }
    CHECK_FALSE(platform::vorbis::Look("OggS", 4, &info));
    CHECK_FALSE(platform::vorbis::Look("RIFF....WAVE", 12, &info));
}

// Numbers that made the decoder write behind its buffer or free what it never
// allocated (platform/vorbis_comments.h).
TEST_CASE("vorbis: comments that do not fit their packet are refused", "[sound][vorbis]")
{
    const std::vector<unsigned char> ogg = Fixture("mono.ogg");
    const std::string head = "\x03vorbis";
    const auto found = std::search(ogg.begin(), ogg.end(), head.begin(), head.end());
    REQUIRE(found != ogg.end());
    const size_t at = static_cast<size_t>(found - ogg.begin()) + head.size();

    // Replaces the numbers from the encoder's name on; the page keeps its size.
    const auto opens = [&](const std::vector<uint32_t>& numbers) {
        std::vector<unsigned char> bad = ogg;
        // The encoder's name with its length, and the count of comments.
        std::fill_n(bad.begin() + static_cast<std::ptrdiff_t>(at), 60, static_cast<unsigned char>(0));
        for (size_t i = 0; i < numbers.size(); ++i)
            for (size_t byte = 0; byte < 4; ++byte)
                bad[at + 4 * i + byte] = static_cast<unsigned char>(numbers[i] >> (8 * byte));
        platform::vorbis::Info info;
        return platform::vorbis::Look(bad.data(), bad.size(), &info);
    };
    CHECK_FALSE(opens({ 0, 0x20000001u })); // 8 bytes for every pointer: 8 in all
    CHECK_FALSE(opens({ 0, 0x40000001u }));
    CHECK_FALSE(opens({ 0, 4, 0xFFFFFFF0u }));
    CHECK_FALSE(opens({ 0, 2, 0, 0x7FFFFFFFu }));
    CHECK_FALSE(opens({ 0xFFFFFFFFu, 0 }));
    // 82 bytes of comments and a flag: one comment up to the flag, and one that
    // ends behind the packet.
    CHECK(opens({ 0, 1, 70 }));
    CHECK_FALSE(opens({ 0, 1, 72 }));
}

TEST_CASE("sound: a WAV resource may hold Ogg Vorbis", "[sound][vorbis]")
{
    // A resource's destructor tells the engine's cache.
    if (engine_world::DataDir() == nullptr)
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    std::string error;
    const bool started = engine_world::StartEngine(error);
    INFO(error);
    REQUIRE(started);
    for (const char* name : { "mono.ogg", "three.ogg" }) {
        INFO(name);
        std::vector<unsigned char> ogg = Fixture(name);
        REQUIRE(ogg.size() > 1000);
        CResWave wave;
        wave.m_nResSizeActual = static_cast<DWORD>(ogg.size());
        REQUIRE(wave.Parse(ogg.data()) == TRUE);
        const WAVEFORMATEX* const format = wave.GetWaveFormatPtr();
        REQUIRE(format != nullptr);
        const bool mono = name[0] == 'm';
        CHECK(format->wFormatTag == WAVE_FORMAT_PCM);
        CHECK(format->nChannels == (mono ? 1 : 2));
        CHECK(format->nSamplesPerSec == (mono ? 22050u : 44100u));
        CHECK(format->wBitsPerSample == 16);
        CHECK(format->nAvgBytesPerSec == format->nSamplesPerSec * format->nBlockAlign);
        REQUIRE(wave.GetWaveSize() == 22050 / 4 * (mono ? 2u : 4u));
        std::vector<int16_t> samples(wave.GetWaveSize() / 2);
        CHECK(wave.CopyWaveData(reinterpret_cast<BYTE*>(samples.data())) == static_cast<int>(wave.GetWaveSize()));
        CHECK(Loudest(samples) > 6000);
        delete wave.m_pWaveFormatEx;
        wave.m_pWaveFormatEx = nullptr;

        // Nothing is left of it when the next one is broken.
        wave.m_nResSizeActual = 40;
        CHECK(wave.Parse(ogg.data()) == FALSE);
        CHECK(wave.GetWaveFormatPtr() == nullptr);
        CHECK(wave.m_bCompressed == FALSE);
    }
}
