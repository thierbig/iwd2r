// The eleven music-facing CSoundMixer bodies of issue #338 batch 17:
// SetMusicPath, SetMusicSongs, SetMusicVolume, both StartSong overloads,
// GetSectionPlaying, GetMusicPosition, StopMusic, UpdateMusic, sub_7ACA10
// and GetSongPlaying.
//
// Rows:
//   0x7AC230 CSoundMixer::SetMusicPath
//   0x7AC320 CSoundMixer::SetMusicSongs
//   0x7AC480 CSoundMixer::SetMusicVolume
//   0x7AC4F0 CSoundMixer::StartSong(song, flags)
//   0x7AC510 CSoundMixer::StartSong(song, section, position, flags)
//   0x7AC840 CSoundMixer::GetSectionPlaying
//   0x7AC890 CSoundMixer::GetMusicPosition
//   0x7AC8E0 CSoundMixer::StopMusic
//   0x7AC9B0 CSoundMixer::UpdateMusic
//   0x7ACA10 CSoundMixer::sub_7ACA10
//   0x7ACA20 CSoundMixer::GetSongPlaying
//
// The music primitives (music.h/sound.h) are entry-patched on both sides to
// recording stubs: the original's fixed addresses in the exe, ours resolved
// through noinline probes. The mixer is a zeroed exe-layout block with its
// CString constructed by the side's own CString implementation; g_pChitin is
// a zeroed block with an initialized critical section so Lock/Unlock run for
// real. This file includes engine headers and so must not include <windows.h>.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CSoundMixer.h"
#include "music/music.h"
#include "music/sound.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace smusic {
namespace {

    using OriginalNewFn = void*(__cdecl*)(size_t);
    using OriginalCStringCtorFn = void(__fastcall*)(void* self, void* edx, const char* text);
    using OriginalCStringDtorFn = void(__fastcall*)(void* self, void* edx);

    constexpr uintptr_t kOriginalNew = 0x7FC95B;
    constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
    constexpr uintptr_t kOriginalCStringCtor = 0x7FCC88;
    constexpr uintptr_t kOriginalCStringDtor = 0x7FCC1A;

    // Target rows.
    constexpr uintptr_t kSetMusicPathFn = 0x7AC230;
    constexpr uintptr_t kSetMusicSongsFn = 0x7AC320;
    constexpr uintptr_t kSetMusicVolumeFn = 0x7AC480;
    constexpr uintptr_t kStartSong2Fn = 0x7AC4F0;
    constexpr uintptr_t kStartSong4Fn = 0x7AC510;
    constexpr uintptr_t kGetSectionPlayingFn = 0x7AC840;
    constexpr uintptr_t kGetMusicPositionFn = 0x7AC890;
    constexpr uintptr_t kStopMusicFn = 0x7AC8E0;
    constexpr uintptr_t kUpdateMusicFn = 0x7AC9B0;
    constexpr uintptr_t kSub7ACA10Fn = 0x7ACA10;
    constexpr uintptr_t kGetSongPlayingFn = 0x7ACA20;

    // Original music/sound callees patched by the cases.
    constexpr uintptr_t kOrigSoundUpdate = 0x7D4210;
    constexpr uintptr_t kOrigMusicLoadSongList = 0x7D45E0;
    constexpr uintptr_t kOrigMusicFade = 0x7D5860;
    constexpr uintptr_t kOrigMusicSetSong = 0x7D58B0;
    constexpr uintptr_t kOrigMusicStop = 0x7D5A30;
    constexpr uintptr_t kOrigMusicForceStop = 0x7D5BB0;
    constexpr uintptr_t kOrigMusicSetVolume = 0x7D5C40;
    constexpr uintptr_t kOrigMusicGetSong = 0x7D5C70;
    constexpr uintptr_t kOrigMusicSetPath = 0x7D5C80;
    constexpr uintptr_t kOrigMusicForceSection = 0x7D60E0;
    constexpr uintptr_t kOrigMusicGetSectionPlaying = 0x7D6110;
    constexpr uintptr_t kOrigMusicGetSongPlaying = 0x7D6140;
    constexpr uintptr_t kOrigMusicGetPosition = 0x7D6170;
    constexpr uintptr_t kOrigMusicFadeIn = 0x7D61A0;

    // CSoundMixer exe offsets (packed class: sizeof 0x17a).
    constexpr size_t kMixerSize = 0x200;
    constexpr size_t kMixerFieldC0 = 0xC0;
    constexpr size_t kMixerMusicPath = 0x114;
    constexpr size_t kMixerMusicInitialized = 0x118;
    constexpr size_t kMixerCurrentSong = 0x11C;
    constexpr size_t kMixerNumSongs = 0x120;
    constexpr size_t kMixerLastSong = 0x124;

    constexpr size_t kChitinSize = 0x2000;
    constexpr size_t kChitinExitMusicThread = 0x390;
    constexpr size_t kChitinCritical = 0x394;

    static_assert(sizeof(void*) != 4 || sizeof(CSoundMixer) == 0x17A, "CSoundMixer packed size");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_sMusicPath) == kMixerMusicPath,
        "CSoundMixer m_sMusicPath");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_bMusicInitialized) == kMixerMusicInitialized,
        "CSoundMixer m_bMusicInitialized");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_nCurrentSong) == kMixerCurrentSong,
        "CSoundMixer m_nCurrentSong");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_nNumSongs) == kMixerNumSongs,
        "CSoundMixer m_nNumSongs");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_nLastSong) == kMixerLastSong,
        "CSoundMixer m_nLastSong");

    inline uint32_t Ptr32(const void* at)
    {
        return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(at));
    }

    template <class T>
    inline void Put(uint8_t* at, size_t offset, T value)
    {
        std::memcpy(at + offset, &value, sizeof(T));
    }

    template <class T>
    inline T Get(const uint8_t* at, size_t offset)
    {
        T value;
        std::memcpy(&value, at + offset, sizeof(T));
        return value;
    }

    inline uint8_t* OriginalBlock(size_t size)
    {
        auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
        std::memset(at, 0, size);
        return at;
    }

    inline uint8_t* OursBlock(size_t size)
    {
        return new uint8_t[size]();
    }

    // ---------------------------------------------------------------------------
    // Log and stub configuration.

    std::vector<std::string> g_log;
    const void* g_expectedMixer = nullptr;

    void Log(const std::string& line)
    {
        g_log.push_back(line);
    }

    std::string JoinLog()
    {
        std::string text;
        for (size_t i = 0; i < g_log.size(); ++i) {
            if (i != 0) {
                text += " | ";
            }
            text += g_log[i];
        }
        return text;
    }

    const char* SelfWord(const void* self, const void* expected)
    {
        return self == expected ? "ok" : "bad";
    }

    struct StubConfig {
        int sectionPlaying = 0;
        int musicPosition = 0;
        int songPlaying = 0;
        int musicGetSong = -1;
    };

    StubConfig g_cfg;

    void ResetCfg()
    {
        g_cfg = StubConfig();
        g_log.clear();
        g_expectedMixer = nullptr;
    }

    // ---------------------------------------------------------------------------
    // Recording stubs, all __cdecl free functions as the music library is.

    int __cdecl MusicSetPathStub(const char* path, const char* extension)
    {
        Log(std::string("musicSetPath path=\"") + (path != nullptr ? path : "<null>") + "\" ext=\""
            + (extension != nullptr ? extension : "<null>") + "\"");
        return 0;
    }

    int __cdecl MusicLoadSongListStub(char** list, int num)
    {
        std::string line = "musicLoadSongList n=" + std::to_string(num) + " [";
        for (int i = 0; i < num && i < 128; ++i) {
            if (i != 0) {
                line += ", ";
            }
            line += "\"";
            line += (list != nullptr && list[i] != nullptr) ? list[i] : "<null>";
            line += "\"";
        }
        line += "]";
        Log(line);
        return 0;
    }

    int __cdecl MusicSetVolumeStub(int volume)
    {
        Log("musicSetVolume volume=" + std::to_string(volume));
        return 0;
    }

    void __cdecl MusicFadeStub(int song, int section, int position, int fadeTime)
    {
        Log("musicFade song=" + std::to_string(song) + " section=" + std::to_string(section) + " position="
            + std::to_string(position) + " time=" + std::to_string(fadeTime));
    }

    int __cdecl MusicForceSectionStub(int song, int section, int position)
    {
        Log("musicForceSection song=" + std::to_string(song) + " section=" + std::to_string(section) + " position="
            + std::to_string(position));
        return 0;
    }

    int __cdecl MusicSetSongStub(int song, int section, int position)
    {
        Log("musicSetSong song=" + std::to_string(song) + " section=" + std::to_string(section) + " position="
            + std::to_string(position));
        return 0;
    }

    int __cdecl MusicStopStub()
    {
        Log("musicStop");
        return 0;
    }

    int __cdecl MusicForceStopStub()
    {
        Log("musicForceStop");
        return 0;
    }

    void __cdecl MusicFadeInStub(int t)
    {
        Log("musicFadeIn time=" + std::to_string(t));
    }

    int __cdecl MusicGetSongStub()
    {
        Log("musicGetSong returns=" + std::to_string(g_cfg.musicGetSong));
        return g_cfg.musicGetSong;
    }

    int __cdecl MusicGetSectionPlayingStub()
    {
        Log("musicGetSectionPlaying returns=" + std::to_string(g_cfg.sectionPlaying));
        return g_cfg.sectionPlaying;
    }

    int __cdecl MusicGetPositionStub()
    {
        Log("musicGetPosition returns=" + std::to_string(g_cfg.musicPosition));
        return g_cfg.musicPosition;
    }

    int __cdecl MusicGetSongPlayingStub()
    {
        Log("musicGetSongPlaying returns=" + std::to_string(g_cfg.songPlaying));
        return g_cfg.songPlaying;
    }

    void __cdecl SoundUpdateStub()
    {
        Log("soundUpdate");
    }

    void __fastcall StartSong4Stub(void* self, void* edx, INT nSong, INT nSection, INT nPosition, DWORD dwFlags)
    {
        (void)edx;
        char args[160];
        std::snprintf(args, sizeof(args), "startSong4 self=%s song=%d section=%d position=%d flags=%u",
            SelfWord(self, g_expectedMixer), static_cast<int>(nSong), static_cast<int>(nSection),
            static_cast<int>(nPosition), static_cast<unsigned>(dwFlags));
        Log(args);
    }

    // ---------------------------------------------------------------------------
    // Probes that name our own music functions: ResolveProbeCall reads the E8
    // of each call out of the probe's code.

    volatile int g_probeSink = 0;

    __declspec(noinline) void ProbeMusicSetPath(const char* a, const char* b)
    {
        g_probeSink = musicSetPath(a, b);
    }

    __declspec(noinline) void ProbeMusicLoadSongList(char** a, int b)
    {
        g_probeSink = musicLoadSongList(a, b);
    }

    __declspec(noinline) void ProbeMusicSetVolume(int a)
    {
        g_probeSink = musicSetVolume(a);
    }

    __declspec(noinline) void ProbeMusicFade(int a, int b, int c, int d)
    {
        musicFade(a, b, c, d);
        g_probeSink = 1;
    }

    __declspec(noinline) void ProbeMusicForceSection(int a, int b, int c)
    {
        g_probeSink = musicForceSection(a, b, c);
    }

    __declspec(noinline) void ProbeMusicSetSong(int a, int b, int c)
    {
        g_probeSink = musicSetSong(a, b, c);
    }

    __declspec(noinline) void ProbeMusicStop()
    {
        g_probeSink = musicStop();
    }

    __declspec(noinline) void ProbeMusicForceStop()
    {
        g_probeSink = musicForceStop();
    }

    __declspec(noinline) void ProbeMusicFadeIn(int a)
    {
        musicFadeIn(a);
        g_probeSink = 1;
    }

    __declspec(noinline) void ProbeMusicGetSong()
    {
        g_probeSink = musicGetSong();
    }

    __declspec(noinline) void ProbeMusicGetSectionPlaying()
    {
        g_probeSink = musicGetSectionPlaying();
    }

    __declspec(noinline) void ProbeMusicGetPosition()
    {
        g_probeSink = musicGetPosition();
    }

    __declspec(noinline) void ProbeMusicGetSongPlaying()
    {
        g_probeSink = musicGetSongPlaying();
    }

    __declspec(noinline) void ProbeSoundUpdate()
    {
        soundUpdate();
        g_probeSink = 1;
    }

    __declspec(noinline) void ProbeStartSong4(CSoundMixer* self, INT a, INT b, INT c, DWORD d)
    {
        self->StartSong(a, b, c, d);
        g_probeSink = 1;
    }

    struct OurAddresses {
        uintptr_t musicSetPath;
        uintptr_t musicLoadSongList;
        uintptr_t musicSetVolume;
        uintptr_t musicFade;
        uintptr_t musicForceSection;
        uintptr_t musicSetSong;
        uintptr_t musicStop;
        uintptr_t musicForceStop;
        uintptr_t musicFadeIn;
        uintptr_t musicGetSong;
        uintptr_t musicGetSectionPlaying;
        uintptr_t musicGetPosition;
        uintptr_t musicGetSongPlaying;
        uintptr_t soundUpdate;
        uintptr_t startSong4;
    };

    const OurAddresses& GetOurAddresses()
    {
        static const OurAddresses addresses = [] {
            OurAddresses a {};
            a.musicSetPath = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeMusicSetPath));
            a.musicLoadSongList = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeMusicLoadSongList));
            a.musicSetVolume = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeMusicSetVolume));
            a.musicFade = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeMusicFade));
            a.musicForceSection = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeMusicForceSection));
            a.musicSetSong = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeMusicSetSong));
            a.musicStop = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeMusicStop));
            a.musicForceStop = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeMusicForceStop));
            a.musicFadeIn = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeMusicFadeIn));
            a.musicGetSong = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeMusicGetSong));
            a.musicGetSectionPlaying = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeMusicGetSectionPlaying));
            a.musicGetPosition = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeMusicGetPosition));
            a.musicGetSongPlaying = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeMusicGetSongPlaying));
            a.soundUpdate = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeSoundUpdate));
            a.startSong4 = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeStartSong4));
            if (a.musicSetPath == 0 || a.musicLoadSongList == 0 || a.musicSetVolume == 0 || a.musicFade == 0
                || a.musicForceSection == 0 || a.musicSetSong == 0 || a.musicStop == 0 || a.musicForceStop == 0
                || a.musicFadeIn == 0 || a.musicGetSong == 0 || a.musicGetSectionPlaying == 0
                || a.musicGetPosition == 0 || a.musicGetSongPlaying == 0 || a.soundUpdate == 0
                || a.startSong4 == 0) {
                throw std::runtime_error("sound_mixer_music: could not resolve our hook addresses");
            }
            return a;
        }();
        return addresses;
    }

    // ---------------------------------------------------------------------------
    // Fake chitin with a real critical section for Lock/Unlock.

    struct ChitinFixture {
        uint8_t* originalChitin = nullptr;
        uint8_t* ourChitin = nullptr;
        CChitin* savedChitin = nullptr;
        CBaldurChitin* savedBaldur = nullptr;
        uint32_t savedOriginalChitin = 0;

        ChitinFixture()
        {
            savedChitin = g_pChitin;
            savedBaldur = g_pBaldurChitin;
            savedOriginalChitin = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalChitin), 0);

            originalChitin = OriginalBlock(kChitinSize);
            InitializeOriginalCriticalSection(originalChitin + kChitinCritical);
            Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(originalChitin));

            ourChitin = static_cast<uint8_t*>(::operator new(sizeof(CChitin)));
            std::memset(ourChitin, 0, sizeof(CChitin));
            auto* ours = reinterpret_cast<CChitin*>(ourChitin);
            InitializeCriticalSection(&ours->field_394);
            g_pChitin = ours;
            g_pBaldurChitin = nullptr;
        }

        ~ChitinFixture()
        {
            Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, savedOriginalChitin);
            g_pChitin = savedChitin;
            g_pBaldurChitin = savedBaldur;
        }
    };

    // ---------------------------------------------------------------------------
    // Mixer block helpers.

    void InitMixerStrings(uint8_t* originalMixer, uint8_t* ourMixer, const std::string& initialPath)
    {
        reinterpret_cast<OriginalCStringCtorFn>(kOriginalCStringCtor)(originalMixer + kMixerMusicPath, nullptr,
            initialPath.c_str());
        new (ourMixer + kMixerMusicPath) CString(initialPath.c_str());
    }

    void DestroyMixerStrings(uint8_t* originalMixer, uint8_t* ourMixer)
    {
        reinterpret_cast<OriginalCStringDtorFn>(kOriginalCStringDtor)(originalMixer + kMixerMusicPath, nullptr);
        reinterpret_cast<CString*>(ourMixer + kMixerMusicPath)->~CString();
    }

    std::string ReadCString(const uint8_t* object)
    {
        const uint32_t data = Get<uint32_t>(object, 0);
        if (data == 0) {
            return "<null>";
        }
        const char* text = reinterpret_cast<const char*>(static_cast<uintptr_t>(data));
        int32_t length = -1;
        std::memcpy(&length, text - 8, sizeof(length));
        return std::string("\"") + text + "\" len=" + std::to_string(length);
    }

    struct MixerState {
        int32_t fieldC0 = 0;
        int32_t musicInitialized = 0;
        int32_t currentSong = -1;
        int32_t numSongs = 0;
        int32_t lastSong = -1;
        std::string path = "old";
    };

    void ApplyMixer(uint8_t* mixer, const MixerState& m)
    {
        Put<int32_t>(mixer, kMixerFieldC0, m.fieldC0);
        Put<int32_t>(mixer, kMixerMusicInitialized, m.musicInitialized);
        Put<int32_t>(mixer, kMixerCurrentSong, m.currentSong);
        Put<int32_t>(mixer, kMixerNumSongs, m.numSongs);
        Put<int32_t>(mixer, kMixerLastSong, m.lastSong);
    }

    std::string DescribeMixer(const uint8_t* mixer)
    {
        char line[256];
        std::snprintf(line, sizeof(line), "c0=%d init=%d current=%d songs=%d last=%d path=",
            static_cast<int>(Get<int32_t>(mixer, kMixerFieldC0)),
            static_cast<int>(Get<int32_t>(mixer, kMixerMusicInitialized)),
            static_cast<int>(Get<int32_t>(mixer, kMixerCurrentSong)),
            static_cast<int>(Get<int32_t>(mixer, kMixerNumSongs)),
            static_cast<int>(Get<int32_t>(mixer, kMixerLastSong)));
        return std::string(line) + ReadCString(mixer + kMixerMusicPath);
    }

    // ---------------------------------------------------------------------------
    // 0x7AC230 CSoundMixer::SetMusicPath

    struct SetMusicPathInput {
        int musicInit;
        int numSongs;
        std::string initialPath;
        std::string newPath;
        std::string name;
    };

    void SetMusicPathCase(CaseContext& ctx)
    {
        ChitinFixture cf;

        std::vector<SetMusicPathInput> inputs;
        auto add = [&](const char* name, int init, int songs, const char* initial, const char* newPath) {
            inputs.push_back({ init, songs, initial, newPath, name });
        };
        add("music off", 0, 0, "old", "music");
        add("plain path", 1, 0, "old", "music");
        add("trailing slash", 1, 0, "old", "music/");
        add("trailing backslash", 1, 0, "old", "music\\");
        add("nested slash", 1, 0, "old", "a/b/");
        add("nested backslash", 1, 0, "old", "a\\b\\");
        add("slash only", 1, 0, "old", "/");
        add("backslash only", 1, 0, "old", "\\");
        add("empty over old", 1, 0, "old", "");
        add("empty over empty", 1, 0, "", "");
        add("drive path trailing slash", 1, 0, "old", "C:\\Music\\");
        add("slash inside no trailing", 1, 0, "old", "abc/def");
        add("trailing space not slash", 1, 0, "old", "abc/ ");
        add("same path slash", 1, 0, "music/", "music/");

        for (const SetMusicPathInput& in : inputs) {
            ResetCfg();
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.musicInitialized = in.musicInit;
            ms.numSongs = in.numSongs;
            ms.path = in.initialPath;
            InitMixerStrings(originalMixer, ourMixer, in.initialPath);
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            uint8_t* originalArg = OriginalBlock(4);
            reinterpret_cast<OriginalCStringCtorFn>(kOriginalCStringCtor)(originalArg, nullptr, in.newPath.c_str());
            CString ourArg(in.newPath.c_str());

            ctx.SetInputs(in.name + " init=" + std::to_string(in.musicInit) + " songs="
                + std::to_string(in.numSongs) + " \"" + in.initialPath + "\" -> \"" + in.newPath + "\"");
            g_log.clear();
            ctx.CallOriginal([&] {
                reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(kSetMusicPathFn)(originalMixer, nullptr,
                    originalArg);
            });
            const std::string originalLog = JoinLog();
            const std::string originalState = DescribeMixer(originalMixer);

            g_log.clear();
            reinterpret_cast<CSoundMixer*>(ourMixer)->SetMusicPath(ourArg);
            const std::string ourLog = JoinLog();
            const std::string ourState = DescribeMixer(ourMixer);

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);

            reinterpret_cast<OriginalCStringDtorFn>(kOriginalCStringDtor)(originalArg, nullptr);
            DestroyMixerStrings(originalMixer, ourMixer);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AC320 CSoundMixer::SetMusicSongs

    struct SetMusicSongsInput {
        int musicInit;
        int initialNumSongs;
        std::string path;
        int numSongs;
        std::vector<std::string> files;
        std::string name;
    };

    void SetMusicSongsCase(CaseContext& ctx)
    {
        ChitinFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalSetPath(kOrigMusicSetPath,
            reinterpret_cast<const void*>(&MusicSetPathStub));
        oracle_test::EntryPatch ourSetPath(addresses.musicSetPath, reinterpret_cast<const void*>(&MusicSetPathStub));
        oracle_test::EntryPatch originalLoad(kOrigMusicLoadSongList,
            reinterpret_cast<const void*>(&MusicLoadSongListStub));
        oracle_test::EntryPatch ourLoad(addresses.musicLoadSongList,
            reinterpret_cast<const void*>(&MusicLoadSongListStub));

        std::vector<SetMusicSongsInput> inputs;
        {
            SetMusicSongsInput in;
            in.musicInit = 0;
            in.initialNumSongs = 3;
            in.path = "music";
            in.numSongs = 2;
            in.files = { "a", "b" };
            in.name = "music off";
            inputs.push_back(in);
        }
        {
            SetMusicSongsInput in;
            in.musicInit = 1;
            in.initialNumSongs = 0;
            in.path = "music";
            in.numSongs = 1;
            in.files = { "theme" };
            in.name = "one song";
            inputs.push_back(in);
        }
        {
            SetMusicSongsInput in;
            in.musicInit = 1;
            in.initialNumSongs = 0;
            in.path = "some/path";
            in.numSongs = 2;
            in.files = { "a.acm", "b.acm" };
            in.name = "two songs";
            inputs.push_back(in);
        }
        {
            SetMusicSongsInput in;
            in.musicInit = 1;
            in.initialNumSongs = 0;
            in.path = "trail\\";
            in.numSongs = 2;
            in.files = { "x", "y" };
            in.name = "trailing backslash path";
            inputs.push_back(in);
        }
        {
            SetMusicSongsInput in;
            in.musicInit = 1;
            in.initialNumSongs = 0;
            in.path = "m";
            in.numSongs = 75;
            for (int i = 0; i < 75; ++i) {
                in.files.push_back("s" + std::to_string(i));
            }
            in.name = "75 songs";
            inputs.push_back(in);
        }

        for (const SetMusicSongsInput& in : inputs) {
            ResetCfg();
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.musicInitialized = in.musicInit;
            ms.numSongs = in.initialNumSongs;
            ms.path = in.path;
            InitMixerStrings(originalMixer, ourMixer, in.path);
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            std::vector<char*> filePointers;
            filePointers.reserve(in.files.size());
            for (const std::string& file : in.files) {
                filePointers.push_back(const_cast<char*>(file.c_str()));
            }
            char** files = filePointers.empty() ? nullptr : filePointers.data();

            ctx.SetInputs(in.name + " init=" + std::to_string(in.musicInit) + " initialSongs="
                + std::to_string(in.initialNumSongs) + " n=" + std::to_string(in.numSongs) + " path=\"" + in.path
                + "\"");
            g_log.clear();
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*, INT, char**)>(
                    kSetMusicSongsFn)(originalMixer, nullptr, in.numSongs, files);
            });
            const std::string originalLog = JoinLog();
            const std::string originalState = DescribeMixer(originalMixer);

            g_log.clear();
            const BOOL ourRc = reinterpret_cast<CSoundMixer*>(ourMixer)->SetMusicSongs(in.numSongs, files);
            const std::string ourLog = JoinLog();
            const std::string ourState = DescribeMixer(ourMixer);

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
            DestroyMixerStrings(originalMixer, ourMixer);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AC480 CSoundMixer::SetMusicVolume

    void SetMusicVolumeCase(CaseContext& ctx)
    {
        ChitinFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalSetVolume(kOrigMusicSetVolume,
            reinterpret_cast<const void*>(&MusicSetVolumeStub));
        oracle_test::EntryPatch ourSetVolume(addresses.musicSetVolume,
            reinterpret_cast<const void*>(&MusicSetVolumeStub));

        for (int init : { 0, 1 }) {
            for (int volume : { -100, -1, 0, 1, 50, 99, 100, 101, 200, 1000 }) {
                ResetCfg();
                uint8_t* originalMixer = OriginalBlock(kMixerSize);
                uint8_t* ourMixer = OursBlock(kMixerSize);
                MixerState ms;
                ms.musicInitialized = init;
                InitMixerStrings(originalMixer, ourMixer, "music");
                ApplyMixer(originalMixer, ms);
                ApplyMixer(ourMixer, ms);

                ctx.SetInputs("init=" + std::to_string(init) + " volume=" + std::to_string(volume));
                g_log.clear();
                ctx.CallOriginal([&] {
                    reinterpret_cast<void(__fastcall*)(void*, void*, int)>(kSetMusicVolumeFn)(originalMixer,
                        nullptr, volume);
                });
                const std::string originalLog = JoinLog();
                const std::string originalState = DescribeMixer(originalMixer);

                g_log.clear();
                reinterpret_cast<CSoundMixer*>(ourMixer)->SetMusicVolume(volume);
                const std::string ourLog = JoinLog();
                const std::string ourState = DescribeMixer(ourMixer);

                ctx.CountInputs(1);
                oracle::Compare(ctx, originalLog, ourLog);
                oracle::Compare(ctx, originalState, ourState);
                DestroyMixerStrings(originalMixer, ourMixer);
            }
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AC4F0 CSoundMixer::StartSong(song, flags)

    struct StartSong2Input {
        int song;
        DWORD flags;
    };

    void StartSong2Case(CaseContext& ctx)
    {
        ChitinFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalStart(kStartSong4Fn, reinterpret_cast<const void*>(&StartSong4Stub));
        oracle_test::EntryPatch ourStart(addresses.startSong4, reinterpret_cast<const void*>(&StartSong4Stub));

        std::vector<StartSong2Input> inputs;
        for (int song : { -1, 0, 1, 7 }) {
            for (DWORD flags : { 0u, 1u, 2u, 3u, 5u, 7u, 8u, 0x10005u, 0x80000001u }) {
                inputs.push_back({ song, flags });
            }
        }

        for (const StartSong2Input& in : inputs) {
            ResetCfg();
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            InitMixerStrings(originalMixer, ourMixer, "music");
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            ctx.SetInputs("song=" + std::to_string(in.song) + " flags=" + std::to_string(in.flags));
            g_log.clear();
            g_expectedMixer = originalMixer;
            ctx.CallOriginal([&] {
                reinterpret_cast<void(__fastcall*)(void*, void*, INT, DWORD)>(kStartSong2Fn)(originalMixer, nullptr,
                    in.song, in.flags);
            });
            const std::string originalLog = JoinLog();
            const std::string originalState = DescribeMixer(originalMixer);

            g_log.clear();
            g_expectedMixer = ourMixer;
            reinterpret_cast<CSoundMixer*>(ourMixer)->StartSong(in.song, in.flags);
            const std::string ourLog = JoinLog();
            const std::string ourState = DescribeMixer(ourMixer);

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
            DestroyMixerStrings(originalMixer, ourMixer);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AC510 CSoundMixer::StartSong(song, section, position, flags)

    struct StartSong4Input {
        int fieldC0;
        int musicInit;
        int currentSong;
        int lastSong;
        int song;
        int section;
        int position;
        DWORD flags;
        std::string name;
    };

    void StartSong4Case(CaseContext& ctx)
    {
        ChitinFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalFade(kOrigMusicFade, reinterpret_cast<const void*>(&MusicFadeStub));
        oracle_test::EntryPatch ourFade(addresses.musicFade, reinterpret_cast<const void*>(&MusicFadeStub));
        oracle_test::EntryPatch originalForceSection(kOrigMusicForceSection,
            reinterpret_cast<const void*>(&MusicForceSectionStub));
        oracle_test::EntryPatch ourForceSection(addresses.musicForceSection,
            reinterpret_cast<const void*>(&MusicForceSectionStub));
        oracle_test::EntryPatch originalSetSong(kOrigMusicSetSong,
            reinterpret_cast<const void*>(&MusicSetSongStub));
        oracle_test::EntryPatch ourSetSong(addresses.musicSetSong,
            reinterpret_cast<const void*>(&MusicSetSongStub));
        oracle_test::EntryPatch originalStop(kOrigMusicStop, reinterpret_cast<const void*>(&MusicStopStub));
        oracle_test::EntryPatch ourStop(addresses.musicStop, reinterpret_cast<const void*>(&MusicStopStub));
        oracle_test::EntryPatch originalForceStop(kOrigMusicForceStop,
            reinterpret_cast<const void*>(&MusicForceStopStub));
        oracle_test::EntryPatch ourForceStop(addresses.musicForceStop,
            reinterpret_cast<const void*>(&MusicForceStopStub));
        oracle_test::EntryPatch originalFadeIn(kOrigMusicFadeIn,
            reinterpret_cast<const void*>(&MusicFadeInStub));
        oracle_test::EntryPatch ourFadeIn(addresses.musicFadeIn,
            reinterpret_cast<const void*>(&MusicFadeInStub));

        std::vector<StartSong4Input> inputs;
        auto add = [&](const char* name, int c0, int init, int current, int last, int song, int section,
                       int position, DWORD flags) {
            inputs.push_back({ c0, init, current, last, song, section, position, flags, name });
        };

        add("gate field_C0 off", 0, 1, -1, -1, 1, 0, 5, 1);
        add("gate field_C0 bit0 only", 1, 1, -1, -1, 1, 0, 5, 1);
        add("gate music off", 2, 0, -1, -1, 1, 0, 5, 1);
        add("gate field_C0 negative", -2, 1, 1, 1, 1, 0, 5, 3);

        // Song -1 / 0: fade/stop family; all leave both song fields -1.
        for (DWORD flags : { 0u, 1u, 2u, 3u, 4u, 5u, 6u, 7u, 8u, 9u, 0x10000u, 0x10064u, 0x80000000u }) {
            char buf[64];
            std::snprintf(buf, sizeof(buf), "song -1 current 3 flags %u", static_cast<unsigned>(flags));
            add(buf, 2, 1, 3, 7, -1, 0, 5, flags);
        }
        add("song 0 current -1 flags 0", 2, 1, -1, -1, 0, 0, -1, 0);
        add("song 0 current 2 flags 1", 2, 1, 2, 9, 0, 2, 4, 1);
        add("song 0 current 2 flags 2", 2, 1, 2, 9, 0, 2, 4, 2);
        add("song 0 current 2 flags 3", 2, 1, 2, 9, 0, 2, 4, 3);
        add("song 0 current 2 flags 8", 2, 1, 2, 9, 0, 2, 4, 8);
        add("song 0 current 2 flags default fade", 2, 1, 2, 9, 0, 2, 4, 0x10010);
        add("song -1 section -1 flags 1", 2, 1, 4, 4, -1, -1, 9, 1);
        add("song -1 section -1 flags 3", 2, 1, 4, 4, -1, -1, 9, 3);
        add("song 0 current -1 flags 1", 2, 1, -1, 5, 0, 1, 2, 1);
        add("song 0 current -1 flags 2", 2, 1, -1, 5, 0, 1, 2, 2);
        add("song 0 section -3 flags 0", 2, 1, 2, 2, 0, -3, -1, 0);

        // Normal song: every flag arm, current different/same, section/position arms.
        for (DWORD flags : { 0u, 1u, 2u, 3u, 4u, 5u, 6u, 7u, 8u, 9u, 0x10000u, 0x10064u, 0x80000000u }) {
            char buf[64];
            std::snprintf(buf, sizeof(buf), "song 1 current 3 flags %u", static_cast<unsigned>(flags));
            add(buf, 2, 1, 3, 7, 1, 2, 5, flags);
        }
        add("song 1 current -1 flags 0", 2, 1, -1, -1, 1, 0, 0, 0);
        add("song 1 current 1 flags 0 position 5", 2, 1, 1, 1, 1, 2, 5, 0);
        add("song 1 current 1 flags 0 position -1", 2, 1, 1, 1, 1, 2, -1, 0);
        add("song 1 section -1 position 5 flags 1", 2, 1, 3, 3, 1, -1, 5, 1);
        add("song 1 section -4 position 0 flags 2", 2, 1, 3, 3, 1, -4, 0, 2);
        add("song 1 section 0 position -1 flags 3", 2, 1, 3, 3, 1, 0, -1, 3);
        add("song 1 section 0 position 0 flags 1", 2, 1, -1, -1, 1, 0, 0, 1);
        add("song 1 section 0 position 0 flags 3", 2, 1, -1, -1, 1, 0, 0, 3);
        add("song 1 section 0 position 0 flags 4", 2, 1, -1, -1, 1, 0, 0, 4);
        add("song 1 section 0 position 0 flags 5", 2, 1, -1, -1, 1, 0, 0, 5);
        add("song 1 section 0 position 0 flags 6", 2, 1, -1, -1, 1, 0, 0, 6);
        add("song 1 section 0 position 0 flags 7", 2, 1, -1, -1, 1, 0, 0, 7);
        add("song 1 section 0 position 0 flags 2", 2, 1, -1, -1, 1, 0, 0, 2);
        add("song 1 section 0 position 0 flags 8", 2, 1, -1, -1, 1, 0, 0, 8);
        add("song 1 section 0 position 0 flags 0x10000", 2, 1, -1, -1, 1, 0, 0, 0x10000);
        add("song 1 section -1 position 0 flags 0x10000", 2, 1, -1, -1, 1, -1, 0, 0x10000);
        add("song 2 current 2 flags 2 position 3", 2, 1, 2, 2, 2, 1, 3, 2);
        add("song 0x7fffffff flags 1", 2, 1, -1, -1, 0x7FFFFFFF, 0, 0, 1);
        add("flags 0xffff negative section", 3, 1, 5, 5, 4, -1, 3, 0x1FFFFu);

        for (const StartSong4Input& in : inputs) {
            ResetCfg();
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.fieldC0 = in.fieldC0;
            ms.musicInitialized = in.musicInit;
            ms.currentSong = in.currentSong;
            ms.numSongs = 2;
            ms.lastSong = in.lastSong;
            InitMixerStrings(originalMixer, ourMixer, "music");
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            ctx.SetInputs(in.name + " c0=" + std::to_string(in.fieldC0) + " init="
                + std::to_string(in.musicInit) + " current=" + std::to_string(in.currentSong) + " song="
                + std::to_string(in.song) + " section=" + std::to_string(in.section) + " position="
                + std::to_string(in.position) + " flags=" + std::to_string(in.flags));
            g_log.clear();
            ctx.CallOriginal([&] {
                reinterpret_cast<void(__fastcall*)(void*, void*, INT, INT, INT, DWORD)>(
                    kStartSong4Fn)(originalMixer, nullptr, in.song, in.section, in.position, in.flags);
            });
            const std::string originalLog = JoinLog();
            const std::string originalState = DescribeMixer(originalMixer);

            g_log.clear();
            reinterpret_cast<CSoundMixer*>(ourMixer)->StartSong(in.song, in.section, in.position, in.flags);
            const std::string ourLog = JoinLog();
            const std::string ourState = DescribeMixer(ourMixer);

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
            DestroyMixerStrings(originalMixer, ourMixer);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AC840 GetSectionPlaying, 0x7AC890 GetMusicPosition,
    // 0x7ACA10 sub_7ACA10, 0x7ACA20 GetSongPlaying.

    void GetSectionPlayingCase(CaseContext& ctx)
    {
        ChitinFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalGet(kOrigMusicGetSectionPlaying,
            reinterpret_cast<const void*>(&MusicGetSectionPlayingStub));
        oracle_test::EntryPatch ourGet(addresses.musicGetSectionPlaying,
            reinterpret_cast<const void*>(&MusicGetSectionPlayingStub));

        for (int value : { -1, 0, 1, 42, -77, 0x7FFFFFFF, static_cast<int>(0x80000000u) }) {
            ResetCfg();
            g_cfg.sectionPlaying = value;
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.musicInitialized = 1;
            InitMixerStrings(originalMixer, ourMixer, "music");
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            ctx.SetInputs("musicGetSectionPlaying returns=" + std::to_string(value));
            g_log.clear();
            int originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<int(__fastcall*)(void*, void*)>(kGetSectionPlayingFn)(originalMixer,
                    nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            const int ourRc = reinterpret_cast<CSoundMixer*>(ourMixer)->GetSectionPlaying();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalRc, ourRc);
            oracle::Compare(ctx, originalLog, ourLog);
            DestroyMixerStrings(originalMixer, ourMixer);
        }
    }

    void GetMusicPositionCase(CaseContext& ctx)
    {
        ChitinFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalGet(kOrigMusicGetPosition,
            reinterpret_cast<const void*>(&MusicGetPositionStub));
        oracle_test::EntryPatch ourGet(addresses.musicGetPosition,
            reinterpret_cast<const void*>(&MusicGetPositionStub));

        for (int value : { -1, 0, 1, 42, -77, 0x7FFFFFFF, static_cast<int>(0x80000000u) }) {
            ResetCfg();
            g_cfg.musicPosition = value;
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.musicInitialized = 1;
            InitMixerStrings(originalMixer, ourMixer, "music");
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            ctx.SetInputs("musicGetPosition returns=" + std::to_string(value));
            g_log.clear();
            int originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<int(__fastcall*)(void*, void*)>(kGetMusicPositionFn)(originalMixer,
                    nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            const int ourRc = reinterpret_cast<CSoundMixer*>(ourMixer)->GetMusicPosition();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalRc, ourRc);
            oracle::Compare(ctx, originalLog, ourLog);
            DestroyMixerStrings(originalMixer, ourMixer);
        }
    }

    void Sub7ACA10Case(CaseContext& ctx)
    {
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalGet(kOrigMusicGetSong, reinterpret_cast<const void*>(&MusicGetSongStub));
        oracle_test::EntryPatch ourGet(addresses.musicGetSong, reinterpret_cast<const void*>(&MusicGetSongStub));

        for (int value : { -1, -100, 0, 1, 42, 0x7FFFFFFF, static_cast<int>(0x80000000u) }) {
            ResetCfg();
            g_cfg.musicGetSong = value;
            uint8_t* originalMixer = OursBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);

            ctx.SetInputs("musicGetSong returns=" + std::to_string(value));
            g_log.clear();
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*)>(kSub7ACA10Fn)(originalMixer, nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            const BOOL ourRc = reinterpret_cast<CSoundMixer*>(ourMixer)->sub_7ACA10();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
        }
    }

    void GetSongPlayingCase(CaseContext& ctx)
    {
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalGet(kOrigMusicGetSongPlaying,
            reinterpret_cast<const void*>(&MusicGetSongPlayingStub));
        oracle_test::EntryPatch ourGet(addresses.musicGetSongPlaying,
            reinterpret_cast<const void*>(&MusicGetSongPlayingStub));

        for (int value : { -1, 0, 1, 7, 12345, 0x7FFFFFFF, static_cast<int>(0x80000000u) }) {
            ResetCfg();
            g_cfg.songPlaying = value;
            uint8_t* originalMixer = OursBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);

            ctx.SetInputs("musicGetSongPlaying returns=" + std::to_string(value));
            g_log.clear();
            int originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<int(__fastcall*)(void*, void*)>(kGetSongPlayingFn)(originalMixer,
                    nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            const int ourRc = reinterpret_cast<CSoundMixer*>(ourMixer)->GetSongPlaying();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalRc, ourRc);
            oracle::Compare(ctx, originalLog, ourLog);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AC8E0 CSoundMixer::StopMusic and 0x7AC9B0 UpdateMusic.

    struct StopMusicInput {
        int musicInit;
        int currentSong;
        int lastSong;
        int force;
    };

    void StopMusicCase(CaseContext& ctx)
    {
        ChitinFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalStop(kOrigMusicStop, reinterpret_cast<const void*>(&MusicStopStub));
        oracle_test::EntryPatch ourStop(addresses.musicStop, reinterpret_cast<const void*>(&MusicStopStub));
        oracle_test::EntryPatch originalForceStop(kOrigMusicForceStop,
            reinterpret_cast<const void*>(&MusicForceStopStub));
        oracle_test::EntryPatch ourForceStop(addresses.musicForceStop,
            reinterpret_cast<const void*>(&MusicForceStopStub));

        std::vector<StopMusicInput> inputs;
        for (int init : { 0, 1 }) {
            for (int current : { -1, 0, 1, 5 }) {
                for (int force : { 0, 1, 2 }) {
                    inputs.push_back({ init, current, 9, force });
                }
            }
        }
        for (const StopMusicInput& in : inputs) {
            ResetCfg();
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.musicInitialized = in.musicInit;
            ms.currentSong = in.currentSong;
            ms.lastSong = in.lastSong;
            InitMixerStrings(originalMixer, ourMixer, "music");
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            ctx.SetInputs("init=" + std::to_string(in.musicInit) + " current=" + std::to_string(in.currentSong)
                + " force=" + std::to_string(in.force));
            g_log.clear();
            ctx.CallOriginal([&] {
                reinterpret_cast<void(__fastcall*)(void*, void*, BOOL)>(kStopMusicFn)(originalMixer, nullptr,
                    in.force);
            });
            const std::string originalLog = JoinLog();
            const std::string originalState = DescribeMixer(originalMixer);

            g_log.clear();
            reinterpret_cast<CSoundMixer*>(ourMixer)->StopMusic(in.force);
            const std::string ourLog = JoinLog();
            const std::string ourState = DescribeMixer(ourMixer);

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
            DestroyMixerStrings(originalMixer, ourMixer);
        }
    }

    struct UpdateMusicInput {
        int fieldC0;
        int musicInit;
    };

    void UpdateMusicCase(CaseContext& ctx)
    {
        ChitinFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalSoundUpdate(kOrigSoundUpdate,
            reinterpret_cast<const void*>(&SoundUpdateStub));
        oracle_test::EntryPatch ourSoundUpdate(addresses.soundUpdate,
            reinterpret_cast<const void*>(&SoundUpdateStub));

        std::vector<UpdateMusicInput> inputs;
        for (int c0 : { 0, 1, 2, 3, -2, static_cast<int>(0x80000002u), static_cast<int>(0xFFFFFFFEu) }) {
            for (int init : { 0, 1 }) {
                inputs.push_back({ c0, init });
            }
        }
        for (const UpdateMusicInput& in : inputs) {
            ResetCfg();
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.fieldC0 = in.fieldC0;
            ms.musicInitialized = in.musicInit;
            InitMixerStrings(originalMixer, ourMixer, "music");
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            ctx.SetInputs("c0=" + std::to_string(in.fieldC0) + " init=" + std::to_string(in.musicInit));
            g_log.clear();
            ctx.CallOriginal([&] {
                reinterpret_cast<void(__fastcall*)(void*, void*)>(kUpdateMusicFn)(originalMixer, nullptr);
            });
            const std::string originalLog = JoinLog();
            const std::string originalState = DescribeMixer(originalMixer);

            g_log.clear();
            reinterpret_cast<CSoundMixer*>(ourMixer)->UpdateMusic();
            const std::string ourLog = JoinLog();
            const std::string ourState = DescribeMixer(ourMixer);

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
            DestroyMixerStrings(originalMixer, ourMixer);
        }
    }

} // namespace
ORACLE_CASE("sound_mixer_music/set_music_path", SetMusicPathCase);
ORACLE_CASE("sound_mixer_music/set_music_songs", SetMusicSongsCase);
ORACLE_CASE("sound_mixer_music/set_music_volume", SetMusicVolumeCase);
ORACLE_CASE("sound_mixer_music/start_song_2arg", StartSong2Case);
ORACLE_CASE("sound_mixer_music/start_song", StartSong4Case);
ORACLE_CASE("sound_mixer_music/get_section_playing", GetSectionPlayingCase);
ORACLE_CASE("sound_mixer_music/get_music_position", GetMusicPositionCase);
ORACLE_CASE("sound_mixer_music/stop_music", StopMusicCase);
ORACLE_CASE("sound_mixer_music/update_music", UpdateMusicCase);
ORACLE_CASE("sound_mixer_music/sub_7aca10", Sub7ACA10Case);
ORACLE_CASE("sound_mixer_music/get_song_playing", GetSongPlayingCase);
} // namespace smusic
