// The seven CSoundMixer lifecycle/position bodies of issue #338 batch 16:
//
//   0x7AAD80 CSoundMixer::CSoundMixer
//   0x7AAF50 CSoundMixer::~CSoundMixer
//   0x7AB1E0 CSoundMixer::CleanUp
//   0x7AB7D0 CSoundMixer::ReleaseAll
//   0x7ABA90 CSoundMixer::SetListenPosition
//   0x7ABB40 CSoundMixer::SetPanRange
//   0x7AC030 CSoundMixer::UpdateSoundPositions
//
// This file includes engine headers and so must not include <windows.h>.
#include "music/music.h"
#include "music/sound.h"
#include "oracle/cases/sound_mixer_common.h"
#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace smx {
namespace {

    volatile int g_probeSink = 0;

    __declspec(noinline) BOOL ProbeResetVolume(CSound* self)
    {
        const BOOL rc = self->ResetVolume();
        g_probeSink = rc ? 1 : 0;
        return rc;
    }

    __declspec(noinline) void ProbeUpdateSoundPositions(CSoundMixer* self)
    {
        self->UpdateSoundPositions();
        g_probeSink = 1;
    }

    __declspec(noinline) BOOL ProbeReleaseAll(CSoundMixer* self)
    {
        const BOOL rc = self->ReleaseAll();
        g_probeSink = rc ? 1 : 0;
        return rc;
    }

    __declspec(noinline) void ProbeCleanUp(CSoundMixer* self)
    {
        self->CleanUp();
        g_probeSink = 1;
    }

    __declspec(noinline) void ProbeMusicClose()
    {
        musicClose();
        g_probeSink = 1;
    }

    __declspec(noinline) int ProbeSoundClose()
    {
        const int rc = soundClose();
        g_probeSink = rc;
        return rc;
    }

    struct OurAddresses {
        uintptr_t resetVolume;
        uintptr_t updateSoundPositions;
        uintptr_t releaseAll;
        uintptr_t cleanUp;
        uintptr_t musicClose;
        uintptr_t soundClose;
    };

    const OurAddresses& GetOurAddresses()
    {
        static const OurAddresses addresses = [] {
            OurAddresses a {};
            a.resetVolume = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeResetVolume));
            a.updateSoundPositions = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeUpdateSoundPositions));
            a.releaseAll = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeReleaseAll));
            a.cleanUp = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCleanUp));
            a.musicClose = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeMusicClose));
            a.soundClose = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeSoundClose));
            if (a.resetVolume == 0 || a.updateSoundPositions == 0 || a.releaseAll == 0 || a.cleanUp == 0
                || a.musicClose == 0 || a.soundClose == 0) {
                throw std::runtime_error("sound_mixer_lifecycle: could not resolve our hook addresses");
            }
            return a;
        }();
        return addresses;
    }

    BOOL __fastcall ResetVolumeStub(CSound* self, void*)
    {
        Log("resetvolume " + LabelOf(self));
        return TRUE;
    }

    void __fastcall UpdateSoundPositionsStub(CSoundMixer* self, void*)
    {
        Log("updatepositions " + LabelOf(self));
    }

    BOOL __fastcall ReleaseAllStub(CSoundMixer* self, void*)
    {
        Log("releaseall " + LabelOf(self));
        return TRUE;
    }

    void __fastcall CleanUpStub(CSoundMixer* self, void*)
    {
        Log("cleanup " + LabelOf(self));
    }

    void __cdecl MusicCloseStub()
    {
        Log("musicclose");
    }

    int __cdecl SoundCloseStub()
    {
        Log("soundclose");
        return 0;
    }

    std::string DescribeVoiceList(const uint8_t* listBase)
    {
        const int32_t count = Get<int32_t>(listBase, 0xC);
        uint32_t node = Get<uint32_t>(listBase, 4);
        std::string text = "voices=" + std::to_string(count) + " [";
        size_t guard = 0;
        bool first = true;
        while (node != 0 && guard < 128) {
            const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(node));
            const uint32_t data = Get<uint32_t>(at, 8);
            if (!first) {
                text += "; ";
            }
            first = false;
            if (data == 0) {
                text += "null";
            } else {
                const uint8_t* v = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(data));
                text += LabelOf(v) + "{" + DescribeVoice(v) + "}";
            }
            node = Get<uint32_t>(at, 0);
            ++guard;
        }
        text += "]";
        return text;
    }

    std::string DescribePointers(const uint8_t* mixer)
    {
        auto pname = [&](size_t off, const char* name) {
            const uint32_t ptr = Get<uint32_t>(mixer, off);
            return std::string(name) + "="
                + (ptr == 0 ? std::string("null")
                            : LabelOf(reinterpret_cast<const void*>(static_cast<uintptr_t>(ptr))));
        };
        return pname(kMixerDirectSound, "direct") + " " + pname(kMixerPrimary, "primary") + " "
            + pname(kMixerSoundBuffer, "propsbuf") + " " + pname(kMixerKsPropertySet, "ksprops") + " "
            + pname(kMixerListener, "listener");
    }

    std::string DescribeListHeader(const uint8_t* listBase)
    {
        char line[128];
        std::snprintf(line, sizeof(line), "head=%s tail=%s count=%d blockSize=%d",
            Get<uint32_t>(listBase, 4) == 0 ? "null" : "set", Get<uint32_t>(listBase, 8) == 0 ? "null" : "set",
            Get<int32_t>(listBase, 0xC), Get<int32_t>(listBase, 0x18));
        return line;
    }

    std::string DescribeMusicSlots(const uint8_t* mixer)
    {
        const int32_t size = Get<int32_t>(mixer, kMixerMusicSlotsSize);
        const uint32_t data = Get<uint32_t>(mixer, kMixerMusicSlotsData);
        char line[128];
        std::snprintf(line, sizeof(line), "data=%s size=%d max=%d grow=%d",
            data == 0 ? "null" : "set", size, Get<int32_t>(mixer, kMixerMusicSlotsMax),
            Get<int32_t>(mixer, kMixerMusicSlotsGrow));
        std::string text = line;
        if (data != 0 && size > 0 && size <= 32) {
            text += " values=";
            for (int32_t i = 0; i < size; ++i) {
                char one[16];
                std::snprintf(one, sizeof(one), "%s%08X", i == 0 ? "" : ",",
                    Get<uint32_t>(reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(data)),
                        static_cast<size_t>(i) * 4));
                text += one;
            }
        }
        return text;
    }

    std::string DescribeMixerCtorState(const uint8_t* mixer, uint64_t sqrtHash)
    {
        char hash[32];
        std::snprintf(hash, sizeof(hash), "sqrt=%016llX", static_cast<unsigned long long>(sqrtHash));
        return DescribeMixerScalars(mixer) + " " + DescribePointers(mixer) + " path=" + DescribeMusicPath(mixer)
            + " slots=" + DescribeMusicSlots(mixer) + " channels=" + DescribeChannels(mixer) + " looping="
            + DescribeListHeader(mixer + kMixerLooping) + " voicesList=" + DescribeListHeader(mixer + kMixerVoices)
            + " waiting=" + DescribeListHeader(mixer + kMixerWaiting) + " " + hash;
    }

    // ---------------------------------------------------------------------------
    // 0x7AAD80 CSoundMixer::CSoundMixer

    void CtorCase(CaseContext& ctx)
    {
        CaseFixture cf;
        for (int variant = 0; variant < 2; ++variant) {
            ctx.SetInputs(variant == 0 ? "zeroed storage" : "storage with field_C0 0xA0 and field_00C pattern");
            auto runSide = [&](bool original, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                Label(mixer, "MIX");
                if (variant == 1) {
                    Put<int32_t>(mixer, kMixerFieldC0, 0xA0);
                    std::memset(mixer + 0x0C, 0x5A, 0x30);
                }
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*)>(kCtor)(mixer, nullptr);
                    });
                    state = DescribeMixerCtorState(mixer, SqrtTableHash(reinterpret_cast<const uint8_t*>(kOrigSqrtTable)));
                } else {
                    new (mixer) CSoundMixer();
                    state = DescribeMixerCtorState(mixer, SqrtTableHash(&CSoundMixer::m_tSqrtTable[0]));
                }
            };
            std::string originalState;
            runSide(true, originalState);
            std::string ourState;
            runSide(false, ourState);
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AAF50 CSoundMixer::~CSoundMixer

    void DtorCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origCleanUp(kCleanUp, reinterpret_cast<const void*>(&CleanUpStub));
        oracle_test::EntryPatch ourCleanUp(addresses.cleanUp, reinterpret_cast<const void*>(&CleanUpStub));

        ctx.SetInputs("ctor-built mixer, CleanUp stubbed, destructor runs");
        auto runSide = [&](bool original, std::string& state, std::string& log) {
            ClearLog();
            ClearLabels();
            uint8_t* mixer = NewBlock(original, kMixerSize);
            Label(mixer, "MIX");
            if (original) {
                ctx.CallOriginal([&] {
                    reinterpret_cast<void(__fastcall*)(void*, void*)>(kCtor)(mixer, nullptr);
                });
            } else {
                new (mixer) CSoundMixer();
            }
            ClearLog();
            if (original) {
                ctx.CallOriginal([&] {
                    reinterpret_cast<void(__fastcall*)(void*, void*)>(kDtor)(mixer, nullptr);
                });
            } else {
                reinterpret_cast<CSoundMixer*>(mixer)->~CSoundMixer();
            }
            log = JoinLog();
            state = DescribeMixerScalars(mixer) + " " + DescribePointers(mixer) + " slots="
                + DescribeMusicSlots(mixer) + " channels=" + DescribeChannels(mixer) + " looping="
                + DescribeListHeader(mixer + kMixerLooping) + " voicesList=" + DescribeListHeader(mixer + kMixerVoices)
                + " waiting=" + DescribeListHeader(mixer + kMixerWaiting);
        };
        std::string originalState;
        std::string originalLog;
        runSide(true, originalState, originalLog);
        std::string ourState;
        std::string ourLog;
        runSide(false, ourState, ourLog);
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalState, ourState);
    }

    // ---------------------------------------------------------------------------
    // 0x7AB1E0 CSoundMixer::CleanUp

    struct CleanUpInput {
        int channelCount;
        int maxChannels;
        int nullIndex;
        int mixerInitialized;
        int musicInitialized;
        std::string name;
    };

    void CleanUpCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origRelease(kReleaseAll, reinterpret_cast<const void*>(&ReleaseAllStub));
        oracle_test::EntryPatch ourRelease(addresses.releaseAll, reinterpret_cast<const void*>(&ReleaseAllStub));
        oracle_test::EntryPatch origMusicClose(kOrigMusicClose, reinterpret_cast<const void*>(&MusicCloseStub));
        oracle_test::EntryPatch ourMusicClose(addresses.musicClose, reinterpret_cast<const void*>(&MusicCloseStub));
        oracle_test::EntryPatch origSoundClose(kOrigSoundClose, reinterpret_cast<const void*>(&SoundCloseStub));
        oracle_test::EntryPatch ourSoundClose(addresses.soundClose, reinterpret_cast<const void*>(&SoundCloseStub));

        std::vector<CleanUpInput> inputs;
        auto add = [&](int channelCount, int maxChannels, int nullIndex, int mixerInit, int musicInit,
                       const char* name) {
            CleanUpInput in;
            in.channelCount = channelCount;
            in.maxChannels = maxChannels;
            in.nullIndex = nullIndex;
            in.mixerInitialized = mixerInit;
            in.musicInitialized = musicInit;
            in.name = name;
            inputs.push_back(in);
        };
        add(0, -1, -1, 1, 0, "empty channels music off");
        add(0, 1, -1, 1, 1, "empty channels music on");
        add(1, 0, -1, 1, 0, "one channel music off");
        add(1, 0, -1, 1, 1, "one channel music on");
        add(2, 1, -1, 0, 0, "two channels mixer off");
        add(2, 1, 1, 1, 1, "two channels null tail music on");
        add(3, 2, 1, 1, 0, "three channels null middle");
        add(2, -1, -1, 1, 0, "channels present max -1");
        add(3, 0, -1, 1, 0, "channels present max below size");

        for (const CleanUpInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Label(mixer, "MIX");
                Put<int32_t>(mixer, kMixerInitialized, in.mixerInitialized);
                Put<int32_t>(mixer, kMixerField40, 0x1234);
                Put<int32_t>(mixer, 0x0, 0x5678);
                Put<int32_t>(mixer, kMixerMusicInitialized, in.musicInitialized);
                Put<int32_t>(mixer, kMixerNumSongs, 7);
                Put<int32_t>(mixer, kMixerCurrentSong, 2);
                Put<int32_t>(mixer, kMixerLastSong, 1);
                Put<int32_t>(mixer, kMixerMaxChannels, in.maxChannels);
                std::vector<uint8_t*> channels;
                for (int i = 0; i < in.channelCount; ++i) {
                    if (i == in.nullIndex) {
                        channels.push_back(nullptr);
                    } else {
                        channels.push_back(MakeChannel(original, "CH" + std::to_string(i), i % 4, 50 + i, 100, {}));
                    }
                }
                SetMixerChannels(original, mixer, channels);
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*)>(kCleanUp)(mixer, nullptr);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->CleanUp();
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " " + DescribePointers(mixer) + " " + DescribeChannels(mixer)
                    + " " + DescribeListHeader(mixer + kMixerVoices) + " "
                    + DescribeListHeader(mixer + kMixerWaiting);
            };
            std::string originalLog;
            std::string originalState;
            runSide(true, originalLog, originalState);
            std::string ourLog;
            std::string ourState;
            runSide(false, ourLog, ourState);
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AB7D0 CSoundMixer::ReleaseAll

    struct ReleaseVoiceSpec {
        bool nullNode;
        std::string label;
    };

    struct ReleaseSoundSpec {
        std::string label;
        bool hasBuffer;
    };

    struct ReleaseAllInput {
        int inReleaseAll;
        int inPositionUpdate;
        bool hasListener;
        bool hasPropsBuffer;
        bool hasKsProps;
        bool hasDevice;
        bool hasPrimary;
        std::vector<ReleaseVoiceSpec> voices;
        std::vector<ReleaseSoundSpec> waiting;
        std::string name;
    };

    void ReleaseAllCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<ReleaseAllInput> inputs;
        auto add = [&](const char* name, int guardRel, int guardPos, bool listener, bool propsBuf, bool ksProps,
                       bool device, bool primary, std::vector<ReleaseVoiceSpec> voices,
                       std::vector<ReleaseSoundSpec> waiting) {
            ReleaseAllInput in;
            in.name = name;
            in.inReleaseAll = guardRel;
            in.inPositionUpdate = guardPos;
            in.hasListener = listener;
            in.hasPropsBuffer = propsBuf;
            in.hasKsProps = ksProps;
            in.hasDevice = device;
            in.hasPrimary = primary;
            in.voices = std::move(voices);
            in.waiting = std::move(waiting);
            inputs.push_back(in);
        };
        add("guard in release all", 1, 0, true, true, true, true, true, { { false, "V0" } }, { { "W0", true } });
        add("guard in position update", 0, 1, true, true, true, true, true, { { false, "V0" } }, { { "W0", true } });
        add("both guards clear empty", 0, 0, false, false, false, false, false, {}, {});
        add("all objects present", 0, 0, true, true, true, true, true, { { false, "V0" }, { true, "VN" }, { false, "V1" } }, { { "W0", true }, { "W1", false } });
        add("listener only", 0, 0, true, false, false, false, false, {}, {});
        add("props only", 0, 0, false, true, true, false, false, {}, {});
        add("device primary", 0, 0, false, false, false, true, true, {}, {});
        add("device without primary", 0, 0, false, false, false, true, false, {}, {});
        add("primary without device", 0, 0, false, false, false, false, true, {}, {});
        add("voices null only", 0, 0, false, false, false, false, false, { { true, "VN" } }, {});
        add("waiting buffers", 0, 0, false, false, false, false, false, {}, { { "W0", true }, { "W1", true } });

        for (const ReleaseAllInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, int& result, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Label(mixer, "MIX");
                Put<int32_t>(mixer, kMixerInReleaseAll, in.inReleaseAll);
                Put<int32_t>(mixer, kMixerInPositionUpdate, in.inPositionUpdate);
                Put<int32_t>(mixer, kMixerEAXProperties, 0x55);
                Put<int32_t>(mixer, kMixerSoundPropertiesEAX, 0x33);
                void* listener = in.hasListener ? MakeListener(original, "LST") : nullptr;
                void* propsBuffer = in.hasPropsBuffer ? MakeBuffer(original, "PBUF", 0) : nullptr;
                void* ksProps = in.hasKsProps ? MakeKsProps(original, "KSP") : nullptr;
                void* device = in.hasDevice ? MakeDevice(original, "DEV") : nullptr;
                void* primary = in.hasPrimary ? MakeBuffer(original, "PRIM", 0) : nullptr;
                Put<uint32_t>(mixer, kMixerListener, listener != nullptr ? Ptr32(listener) : 0);
                Put<uint32_t>(mixer, kMixerSoundBuffer, propsBuffer != nullptr ? Ptr32(propsBuffer) : 0);
                Put<uint32_t>(mixer, kMixerKsPropertySet, ksProps != nullptr ? Ptr32(ksProps) : 0);
                Put<uint32_t>(mixer, kMixerDirectSound, device != nullptr ? Ptr32(device) : 0);
                Put<uint32_t>(mixer, kMixerPrimary, primary != nullptr ? Ptr32(primary) : 0);

                std::vector<void*> voices;
                for (const ReleaseVoiceSpec& vs : in.voices) {
                    if (vs.nullNode) {
                        voices.push_back(nullptr);
                    } else {
                        voices.push_back(MakeVoice(original, vs.label, nullptr, nullptr, 0, 0));
                    }
                }
                BuildList(original, mixer + kMixerVoices, voices);

                std::vector<uint8_t*> waitingSounds;
                std::vector<void*> waiting;
                for (const ReleaseSoundSpec& ws : in.waiting) {
                    void* buffer = ws.hasBuffer ? MakeBuffer(original, ws.label + "_buf", 0) : nullptr;
                    uint8_t* sound = static_cast<uint8_t*>(
                        MakeSound(original, ws.label, 0, 0, 0, 0, 0, 0, 0, 0, buffer));
                    waitingSounds.push_back(sound);
                    waiting.push_back(sound);
                }
                BuildList(original, mixer + kMixerWaiting, waiting);

                if (original) {
                    ctx.CallOriginal([&] {
                        result = reinterpret_cast<int(__fastcall*)(void*, void*)>(kReleaseAll)(mixer, nullptr);
                    });
                } else {
                    result = reinterpret_cast<CSoundMixer*>(mixer)->ReleaseAll();
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " " + DescribePointers(mixer) + " "
                    + DescribeListHeader(mixer + kMixerVoices) + " "
                    + DescribeListHeader(mixer + kMixerWaiting) + " " + DescribeList(mixer + kMixerVoices) + " "
                    + DescribeList(mixer + kMixerWaiting) + " sounds=";
                for (uint8_t* s : waitingSounds) {
                    state += DescribeSoundRaw(s) + ";";
                }
            };
            int originalResult = 0;
            std::string originalLog;
            std::string originalState;
            runSide(true, originalResult, originalLog, originalState);
            int ourResult = 0;
            std::string ourLog;
            std::string ourState;
            runSide(false, ourResult, ourLog, ourState);
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalResult, ourResult);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7ABA90 CSoundMixer::SetListenPosition

    struct ListenInput {
        bool hasListener;
        int x;
        int y;
        int z;
        std::string name;
    };

    void SetListenPositionCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origUpdate(
            kUpdateSoundPositions, reinterpret_cast<const void*>(&UpdateSoundPositionsStub));
        oracle_test::EntryPatch ourUpdate(addresses.updateSoundPositions,
            reinterpret_cast<const void*>(&UpdateSoundPositionsStub));

        std::vector<ListenInput> inputs;
        inputs.push_back({ false, 10, 20, 30, "no listener 10,20,30" });
        inputs.push_back({ true, 0, 0, 0, "listener zero" });
        inputs.push_back({ true, 10, -20, 30, "listener mixed signs" });
        inputs.push_back({ true, -1000000, 999999, -1, "listener extremes" });
        inputs.push_back({ false, -1, -1, -1, "no listener negatives" });

        for (const ListenInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Label(mixer, "MIX");
                Put<int32_t>(mixer, kMixerX, 111);
                Put<int32_t>(mixer, kMixerY, 222);
                Put<int32_t>(mixer, kMixerZ, 333);
                void* listener = in.hasListener ? MakeListener(original, "LST") : nullptr;
                Put<uint32_t>(mixer, kMixerListener, listener != nullptr ? Ptr32(listener) : 0);
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*, int, int, int)>(kSetListenPosition)(
                            mixer, nullptr, in.x, in.y, in.z);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->SetListenPosition(in.x, in.y, in.z);
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " " + DescribePointers(mixer);
            };
            std::string originalLog;
            std::string originalState;
            runSide(true, originalLog, originalState);
            std::string ourLog;
            std::string ourState;
            runSide(false, ourLog, ourState);
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7ABB40 CSoundMixer::SetPanRange

    struct PanInput {
        int initial;
        int value;
        std::string name;
    };

    void SetPanRangeCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<PanInput> inputs;
        for (int value : { -2, -1, 0, 1, 100, 123456 }) {
            PanInput in;
            in.initial = 100;
            in.value = value;
            char name[64];
            std::snprintf(name, sizeof(name), "pan %d", value);
            in.name = name;
            inputs.push_back(in);
        }
        inputs.push_back({ -5, 42, "initial -5 new 42" });

        for (const PanInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Put<int32_t>(mixer, kMixerPanRange, in.initial);
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*, int)>(kSetPanRange)(
                            mixer, nullptr, in.value);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->SetPanRange(in.value);
                }
                state = DescribeMixerScalars(mixer) + " " + DescribePointers(mixer);
            };
            std::string originalState;
            runSide(true, originalState);
            std::string ourState;
            runSide(false, ourState);
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AC030 CSoundMixer::UpdateSoundPositions

    struct PosSoundSpec {
        std::string label;
        int looping = 0;
        bool hasBuffer = false;
        uint32_t status = 0;
    };

    struct PosVoiceSpec {
        bool nullNode = false;
        int soundIndex = -1;
        bool hasGhostBuffer = false;
        uint32_t ghostStatus = 0;
        std::string label;
    };

    struct UpdatePositionsInput {
        int fieldC0 = 1;
        int inPositionUpdate = 0;
        std::vector<PosSoundSpec> sounds;
        std::vector<PosVoiceSpec> voices;
        std::vector<int> looping;
        bool nullLoopingNode = false;
        std::string name;
    };

    void UpdateSoundPositionsCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origReset(kOrigResetVolume, reinterpret_cast<const void*>(&ResetVolumeStub));
        oracle_test::EntryPatch ourReset(addresses.resetVolume, reinterpret_cast<const void*>(&ResetVolumeStub));

        std::vector<UpdatePositionsInput> inputs;
        auto add = [&](UpdatePositionsInput in) { inputs.push_back(std::move(in)); };
        {
            UpdatePositionsInput in;
            in.name = "bit0 off";
            in.fieldC0 = 0;
            in.sounds = { { "S0", 0, false, 0 } };
            in.looping = { 0 };
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "in position guard";
            in.inPositionUpdate = 1;
            in.sounds = { { "S0", 0, false, 0 } };
            in.looping = { 0 };
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "empty lists";
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "looping reset";
            in.sounds = { { "S0", 1, false, 0 }, { "S1", 1, false, 0 }, { "S2", 1, false, 0 } };
            in.looping = { 0, 1, 2 };
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "looping null node skipped";
            in.sounds = { { "S0", 1, false, 0 }, { "S1", 1, false, 0 } };
            in.looping = { 0, 1 };
            in.nullLoopingNode = true;
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "voices nonlooping playing";
            in.sounds = { { "S0", 0, true, 1 } };
            in.voices = { { false, 0, false, 0, "V0" } };
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "voices nonlooping not playing";
            in.sounds = { { "S0", 0, true, 2 } };
            in.voices = { { false, 0, false, 0, "V0" } };
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "voices looping skipped";
            in.sounds = { { "S0", 1, true, 1 } };
            in.voices = { { false, 0, false, 0, "V0" } };
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "voices sound no buffer";
            in.sounds = { { "S0", 0, false, 0 } };
            in.voices = { { false, 0, false, 0, "V0" } };
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "voices ghost playing and stopped";
            in.voices = { { false, -1, true, 1, "VG0" }, { false, -1, true, 0, "VG1" } };
            add(std::move(in));
        }
        {
            UpdatePositionsInput in;
            in.name = "voices null node and mixed";
            in.sounds = { { "S0", 0, true, 1 }, { "S1", 1, true, 1 }, { "S2", 0, true, 3 } };
            in.voices = { { true, -1, false, 0, "VN" }, { false, 0, false, 0, "V0" }, { false, 1, false, 0, "V1" },
                { false, 2, false, 0, "V2" }, { false, -1, true, 1, "VG" } };
            in.looping = { 0, 1 };
            add(std::move(in));
        }

        for (const UpdatePositionsInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Put<int32_t>(mixer, kMixerFieldC0, in.fieldC0);
                Put<int32_t>(mixer, kMixerInPositionUpdate, in.inPositionUpdate);
                std::vector<uint8_t*> sounds;
                for (const PosSoundSpec& ss : in.sounds) {
                    void* buf = ss.hasBuffer ? MakeBuffer(original, ss.label + "_buf", ss.status) : nullptr;
                    sounds.push_back(static_cast<uint8_t*>(MakeSound(original, ss.label, 0, 0, ss.looping, 0, 0, 0,
                        0, 0, buf)));
                }
                std::vector<void*> voiceItems;
                for (const PosVoiceSpec& vs : in.voices) {
                    if (vs.nullNode) {
                        voiceItems.push_back(nullptr);
                        continue;
                    }
                    void* sound = vs.soundIndex >= 0 ? sounds[static_cast<size_t>(vs.soundIndex)] : nullptr;
                    void* buf = vs.hasGhostBuffer ? MakeBuffer(original, vs.label + "_vbuf", vs.ghostStatus)
                                                  : nullptr;
                    voiceItems.push_back(MakeVoice(original, vs.label, sound, buf, 0, 0));
                }
                BuildList(original, mixer + kMixerVoices, voiceItems);
                std::vector<void*> loopingItems;
                for (int idx : in.looping) {
                    loopingItems.push_back(sounds[static_cast<size_t>(idx)]);
                }
                if (in.nullLoopingNode) {
                    loopingItems.push_back(nullptr);
                }
                BuildList(original, mixer + kMixerLooping, loopingItems);

                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*)>(kUpdateSoundPositions)(mixer, nullptr);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->UpdateSoundPositions();
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " voices=" + DescribeList(mixer + kMixerVoices)
                    + " looping=" + DescribeList(mixer + kMixerLooping) + " "
                    + DescribeVoiceList(mixer + kMixerVoices) + " sounds=";
                for (uint8_t* s : sounds) {
                    state += DescribeSoundRaw(s) + ";";
                }
            };
            std::string originalLog;
            std::string originalState;
            runSide(true, originalLog, originalState);
            std::string ourLog;
            std::string ourState;
            runSide(false, ourLog, ourState);
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

} // namespace
} // namespace smx

ORACLE_CASE("sound_mixer_lifecycle/ctor", smx::CtorCase);
ORACLE_CASE("sound_mixer_lifecycle/dtor", smx::DtorCase);
ORACLE_CASE("sound_mixer_lifecycle/clean_up", smx::CleanUpCase);
ORACLE_CASE("sound_mixer_lifecycle/release_all", smx::ReleaseAllCase);
ORACLE_CASE("sound_mixer_lifecycle/set_listen_position", smx::SetListenPositionCase);
ORACLE_CASE("sound_mixer_lifecycle/set_pan_range", smx::SetPanRangeCase);
ORACLE_CASE("sound_mixer_lifecycle/update_sound_positions", smx::UpdateSoundPositionsCase);
