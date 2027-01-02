// The streaming music path (src/music) under the null audio backend.
#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "OpeningMusic.h"
#include "music/audio.h"
#include "music/music.h"
#include "music/sound.h"

#include <algorithm>
#include <climits>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <initializer_list>
#include <string>
#include <system_error>
#include <vector>

#ifndef _WIN32
#include <unistd.h>
#endif

namespace fs = std::filesystem;

namespace {

// A stream that is already past its end: musicSoundRead (0x7D5260) answers
// every read after a song's "end" tag this way, zeroing the buffer and
// reporting one byte more than was asked for.
int PastEndOpen(char*, int) { return 1; }
int PastEndClose(int) { return 0; }
size_t PastEndRead(int, void* buf, size_t size)
{
    std::memset(buf, 0x5A, size);
    return size + 1;
}
size_t PastEndWrite(int, void*, size_t) { return 0; }
int PastEndSeek(int, long, int) { return 0; }
long PastEndTell(int) { return 0; }
long PastEndFilesize(int) { return INT_MAX; }

int CompressedQuery(char*) { return 1; }

class SoundSystem {
public:
    SoundSystem()
    {
        platform::dsound::UseNullBackend(true);
        REQUIRE(soundInit(nullptr, nullptr, 16, 0x2000, 22050) == SOUND_NO_ERROR);
    }
    ~SoundSystem() { soundClose(); }
};

} // namespace

TEST_CASE("a new game's first song waits for the talk it begins with")
{
    using iwd2r::opening_music::Wait;
    int here = 0;
    int there = 0;
    const auto steps = [&](Wait& wait, bool talking, int most) {
        int n = 0;
        while (n < most && wait.Step(&here, talking, false)) {
            n++;
        }
        return n;
    };

    SECTION("until it is over, however long it takes")
    {
        Wait wait;
        CHECK(steps(wait, false, 100) == 100);
        CHECK(steps(wait, true, 5000) == 5000);
        // Two conversations with a moment between them are one.
        CHECK(steps(wait, false, 30) == 30);
        CHECK(steps(wait, true, 200) == 200);
        CHECK(steps(wait, false, 1000) == 44);
    }
    SECTION("20 seconds when nobody talks")
    {
        Wait wait;
        CHECK(steps(wait, false, 5000) == 599);
    }
    SECTION("not in a fight, nor in another area")
    {
        Wait wait;
        CHECK(wait.Step(&here, true, false));
        CHECK(!wait.Step(&here, true, true));
        CHECK(!wait.Step(&there, true, false));
    }
}

TEST_CASE("sound: a streaming read past the end clears the buffer instead of overrunning it", "[sound]")
{
    SoundSystem system;

    // As setupNewSong allocates the song sound.
    Sound* sound = soundAllocate(SOUND_TYPE_STREAMING | SOUND_TYPE_FIRE_AND_FORGET | SOUND_TYPE_0x20, SOUND_16BIT | SOUND_CTRL_VOLUME);
    REQUIRE(sound != nullptr);
    REQUIRE(soundSetBuffers(sound, 8, 0x8000) == SOUND_NO_ERROR);
    soundSetFileIO(sound, PastEndOpen, PastEndClose, PastEndRead, PastEndWrite, PastEndSeek, PastEndTell, PastEndFilesize);

    char name[] = "empty";
    REQUIRE(soundLoad(sound, name) == SOUND_NO_ERROR);
    // soundRewind preloads again: the read that faulted in the chapter screen.
    REQUIRE(soundPlayFromPosition(sound, 0) == SOUND_NO_ERROR);
    for (int frame = 0; frame < 4; frame++) {
        soundUpdate();
    }
    soundDelete(sound);
}

// The bytes played of a music section are counted while it repeats, and the
// count is where the song resumes when the party comes back to the area. After
// 2 GB (hours in one place) the original's count turns negative, and its seek
// then decodes the whole section into a 4096-byte buffer.
TEST_CASE("sound: the played length of a repeating section stays a valid position", "[sound]")
{
    int offset = 0;
    for (int i = 0; i < 70000; i++) {
        const int next = soundAdvanceSectionOffset(offset, 0x8000);
        REQUIRE(next >= offset);
        offset = next;
    }
    // The section size list adds up to a buffer's length to it.
    CHECK(offset <= INT_MAX - 0x1000000);
    CHECK(soundAdvanceSectionOffset(100, 0x8000) == 100 + 0x8000);
}

TEST_CASE("music: seeking to a negative position starts the section over", "[music][data]")
{
    const char* data = std::getenv("IWD2_DATA");
    if (data == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    const fs::path acm = fs::path(data) / "Music" / "B3" / "B3b4.acm";
    std::error_code ec;
    if (!fs::exists(acm, ec)) {
        SKIP("[iwd2r-skip] no Music/B3/B3b4.acm");
    }

    SoundSystem system;
    audioInit(CompressedQuery);
    std::string name = acm.string();
    const int fd = audioOpen(name.data(), 0x200);
    REQUIRE(fd > 0);
    unsigned char first[512];
    REQUIRE(audioRead(fd, first, sizeof(first)) == sizeof(first));
    CHECK(audioSeek(fd, -0x7FFF8000L, SEEK_SET) == 0);
    unsigned char again[512];
    REQUIRE(audioRead(fd, again, sizeof(again)) == sizeof(again));
    CHECK(std::memcmp(first, again, sizeof(first)) == 0);
    audioCloseFile(fd);
    audioClose();
}

// musicSoundRead (0x7D5260) reads stream 0 when a section or tag file is
// missing, and a file that is not an ACM has no decoder to read or close.
TEST_CASE("music: a missing or damaged file is silent", "[music]")
{
    const fs::path file = fs::temp_directory_path() / "iwd2r-damaged.acm";
    {
        std::ofstream out(file, std::ios::binary);
        out << "this is not an ACM file";
    }

    SoundSystem system;
    audioInit(CompressedQuery);
    unsigned char buf[64];
    CHECK(audioRead(0, buf, sizeof(buf)) == 0);

    std::string name = file.string();
    const int fd = audioOpen(name.data(), 0x8000);
    REQUIRE(fd > 0);
    CHECK(audioRead(fd, buf, sizeof(buf)) == 0);
    CHECK(audioSeek(fd, 0, SEEK_SET) == 0);
    CHECK(audioCloseFile(fd) == 0);
    audioClose();

    std::error_code ec;
    fs::remove(file, ec);
}

// The docks of Targos as the original has them: silence first, then the song.
TEST_CASE("music: the pauses between an area's songs can be shorter", "[music]")
{
    const fs::path dir = fs::temp_directory_path() / "iwd2r-pauses";
    std::error_code ec;
    fs::remove_all(dir, ec);
    fs::create_directories(dir);
    auto write = [&](const char* name, std::initializer_list<const char*> sections) {
        std::ofstream mus(dir / name);
        mus << "SONG\n"
            << sections.size() << "\n";
        for (const char* section : sections)
            mus << section << "\n";
        return (dir / name).string();
    };
    std::string targos = write("a.mus", { "MX0000A", "MX0000A", "MX0000A", "A", "B", "MX0000A", "MX0000A", "MX0000A", "MX0000A" });
    std::string silence = write("b.mus", { "MX0000A", "MX0000A", "MX0000A", "MX0000A" });
    std::string ends = write("c.mus", { "A", "MX0000A", "MX0000A", "MX0000A   @TAG end" });
    std::string fight = write("d.mus", { "A", "B", "C" });
    char* songs[] = { targos.data(), silence.data(), ends.data(), fight.data() };
    auto played = [](int song, int steps) {
        std::string names;
        for (int section = 0; section >= 0 && steps > 0; section = musicGetNextSection(song, section), --steps)
            names += std::string(musicGetSectionName(song, section)) == "MX0000A" ? "-" : musicGetSectionName(song, section);
        return names;
    };

    SoundSystem system;
    REQUIRE(musicInit(CompressedQuery) == 0);
    REQUIRE(musicLoadSongList(songs, 4) == 0);
    CHECK(played(0, 12) == "---AB-------");
    musicSetLongestPause(2);
    REQUIRE(musicLoadSongList(songs, 4) == 0);
    CHECK(played(0, 9) == "AB--AB--A");
    CHECK(musicGetNextSection(0, 8) == 0); // a place the game remembers from before
    CHECK(played(1, 6) == "------");
    CHECK(played(2, 9) == "A---");
    CHECK(played(3, 7) == "ABCABCA");
    CHECK(musicGetSectionName(0, 9) == nullptr);
    CHECK(musicGetNextSection(0, -1) == -1);
    musicSetLongestPause(-1);
    musicClose();
    fs::remove_all(dir, ec);
}

TEST_CASE("music: no song of the game keeps silent for long with shorter pauses", "[music][data]")
{
    const char* data = std::getenv("IWD2_DATA");
    std::error_code ec;
    if (data == nullptr || !fs::is_directory(fs::path(data) / "Music", ec)) {
        SKIP("[iwd2r-skip] IWD2_DATA unset, or no Music there");
    }
    std::vector<std::string> files;
    for (const fs::directory_entry& entry : fs::directory_iterator(fs::path(data) / "Music")) {
        if (_stricmp(entry.path().extension().string().c_str(), ".mus") == 0)
            files.push_back(entry.path().string());
    }
    std::vector<char*> songs;
    for (std::string& file : files)
        songs.push_back(file.data());

    SoundSystem system;
    REQUIRE(musicInit(CompressedQuery) == 0);
    musicSetLongestPause(2);
    REQUIRE(musicLoadSongList(songs.data(), static_cast<int>(songs.size())) == 0);
    for (int song = 0; song < static_cast<int>(songs.size()); ++song) {
        INFO(files[song]);
        int pause = 0;
        int longest = 0;
        for (int section = 0, step = 0; section >= 0 && step < 200; section = musicGetNextSection(song, section), ++step) {
            REQUIRE(musicGetSectionName(song, section) != nullptr);
            pause = std::string(musicGetSectionName(song, section)) == "MX0000A" ? pause + 1 : 0;
            CHECK((step > 0 || pause == 0));
            longest = std::max(longest, pause);
        }
        CHECK(longest <= 2);
    }
    musicSetLongestPause(-1);
    musicClose();
}

#ifndef _WIN32
// The chapter screen's song start (CScreenChapter::TimerAsynchronousUpdate ->
// CSoundMixer::StartSong(n, 0x4 | 0x1) -> musicFade -> soundFadePause ->
// soundPlay -> soundRewind) after the previous song reached its "end" tag. A
// song shorter than the 8 x 0x8000 preload reaches the tag on the first read.
TEST_CASE("music: starting a song after the last one reached its end tag plays silence", "[music][data]")
{
    const char* data = std::getenv("IWD2_DATA");
    if (data == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    const fs::path acm = fs::path(data) / "Music" / "B3" / "B3b4.acm";
    std::error_code ec;
    if (!fs::exists(acm, ec)) {
        SKIP("[iwd2r-skip] no Music/B3/B3b4.acm");
    }

    // A one-section song over a short section of the install's music, ending
    // with "@TAG end" as Theme.mus does.
    const fs::path dir = fs::temp_directory_path() / ("iwd2r-music-" + std::to_string(::getpid()));
    fs::remove_all(dir, ec);
    fs::create_directories(dir / "B3");
    fs::copy_file(acm, dir / "B3" / "B3b4.acm");
    {
        std::ofstream mus(dir / "B3.mus");
        mus << "B3\n1\nb4   @TAG end\n";
    }

    {
        SoundSystem system;
        REQUIRE(musicInit(CompressedQuery) == 0);
        musicSetPath(dir.string().c_str(), "acm");
        std::string song = (dir / "B3.mus").string();
        char* songs[] = { song.data() };
        REQUIRE(musicLoadSongList(songs, 1) == 0);
        musicSetVolume(VOLUME_MAX);

        // internalMusicPlay: soundLoad's preload reads the whole section and
        // passes the end tag, then soundPlayFromPosition preloads again.
        REQUIRE(musicForceSection(0, 0, 0) == 0);
        CHECK(musicGetSection() == -2);
        // StartSong's flag 5: a 200 ms fade into the next song.
        musicFade(0, 0, -1, 200);
        for (int frame = 0; frame < 4; frame++) {
            soundUpdate();
        }
        musicForceStop();
        musicClose();
    }
    fs::remove_all(dir, ec);
}
#endif
