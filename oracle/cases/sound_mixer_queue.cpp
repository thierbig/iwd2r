// The nine CSoundMixer queue/list bodies of issue #338 batch 15:
//
//   0x7AB060 CSoundMixer::AddSound
//   0x7AB130 CSoundMixer::TransferBuffer
//   0x7AB2A0 CSoundMixer::GetChannelVolume
//   0x7AB6B0 CSoundMixer::InitializeChannels
//   0x7AB930 CSoundMixer::RemoveWaiting
//   0x7AB990 CSoundMixer::SetChannelVolume
//   0x7ABBA0 CSoundMixer::UpdateSoundList()
//   0x7ABE30 CSoundMixer::UpdateSoundList(INT)
//   0x7AC150 CSoundMixer::UpdateQueue
//
// This file includes engine headers and so must not include <windows.h>.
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

    __declspec(noinline) BOOL ProbePlayBool(CSound* self, BOOL replay)
    {
        const BOOL rc = self->Play(replay);
        g_probeSink = rc ? 1 : 0;
        return rc;
    }

    __declspec(noinline) BOOL ProbePlayPos(CSound* self, int x, int y, int z, BOOL replay)
    {
        const BOOL rc = self->Play(x, y, z, replay);
        g_probeSink = rc ? 1 : 0;
        return rc;
    }

    __declspec(noinline) BOOL ProbeExclusivePlay(CSound* self, BOOL replay)
    {
        const BOOL rc = self->ExclusivePlay(replay);
        g_probeSink = rc ? 1 : 0;
        return rc;
    }

    struct OurAddresses {
        uintptr_t resetVolume;
        uintptr_t playBool;
        uintptr_t playPos;
        uintptr_t exclusivePlay;
    };

    const OurAddresses& GetOurAddresses()
    {
        static const OurAddresses addresses = [] {
            OurAddresses a {};
            a.resetVolume = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeResetVolume));
            a.playBool = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbePlayBool));
            a.playPos = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbePlayPos));
            a.exclusivePlay = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeExclusivePlay));
            if (a.resetVolume == 0 || a.playBool == 0 || a.playPos == 0 || a.exclusivePlay == 0) {
                throw std::runtime_error("sound_mixer_queue: could not resolve our hook addresses");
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

    BOOL __fastcall PlayBoolStub(CSound* self, void*, BOOL replay)
    {
        Log("play " + LabelOf(self) + " replay=" + std::to_string(static_cast<int>(replay)));
        return TRUE;
    }

    BOOL __fastcall PlayPosStub(CSound* self, void*, int x, int y, int z, BOOL replay)
    {
        Log("playpos " + LabelOf(self) + " x=" + std::to_string(x) + " y=" + std::to_string(y) + " z="
            + std::to_string(z) + " replay=" + std::to_string(static_cast<int>(replay)));
        return TRUE;
    }

    BOOL __fastcall ExclusivePlayStub(CSound* self, void*, BOOL replay)
    {
        Log("exclusiveplay " + LabelOf(self) + " replay=" + std::to_string(static_cast<int>(replay)));
        return TRUE;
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

    void LabelNewChannels(const uint8_t* mixer, const std::string& prefix)
    {
        const int32_t size = Get<int32_t>(mixer, kMixerChannelsSize);
        const uint32_t data = Get<uint32_t>(mixer, kMixerChannelsData);
        for (int32_t i = 0; i < size; ++i) {
            const uint32_t ptr = Get<uint32_t>(
                reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(data)), static_cast<size_t>(i) * 4);
            if (ptr != 0) {
                Label(reinterpret_cast<const void*>(static_cast<uintptr_t>(ptr)), prefix + std::to_string(i));
            }
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AB060 CSoundMixer::AddSound

    struct AddSoundInput {
        int initialized;
        int hasSound;
        int existing;
        int channel;
        int priority;
        std::string name;
    };

    void AddSoundCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<AddSoundInput> inputs;
        for (int initialized : { 0, 1 }) {
            for (int hasSound : { 0, 1 }) {
                for (int existing : { 0, 1 }) {
                    AddSoundInput in;
                    in.initialized = initialized;
                    in.hasSound = hasSound;
                    in.existing = existing;
                    in.channel = hasSound ? 3 : 0;
                    in.priority = hasSound ? 77 : 0;
                    char name[96];
                    std::snprintf(name, sizeof(name), "init=%d sound=%d existing=%d", initialized, hasSound, existing);
                    in.name = name;
                    inputs.push_back(in);
                }
            }
        }
        inputs.push_back({ 1, 1, 0, -5, 0, "init=1 sound channel -5 priority 0" });
        inputs.push_back({ 1, 1, 1, 20, 0x7FFFFFFF, "init=1 sound last channel max priority" });

        for (const AddSoundInput& in : inputs) {
            ctx.SetInputs(in.name);

            auto runSide = [&](bool original, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Put<int32_t>(mixer, kMixerInitialized, in.initialized);
                Put<int32_t>(mixer, kMixerFieldC0, 1);
                uint8_t* sound = nullptr;
                if (in.hasSound) {
                    sound = static_cast<uint8_t*>(MakeSound(original, "S", in.channel, in.priority, 0, 0, 0, 0, 0, 0,
                        nullptr));
                }
                if (in.existing) {
                    uint8_t* voice = MakeVoice(original, "V0", nullptr, nullptr, -1, 0x7FFFFFFF);
                    BuildList(original, mixer + kMixerVoices, { voice });
                }
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(kAddSound)(
                            mixer, nullptr, sound);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->AddSound(reinterpret_cast<CSound*>(sound));
                }
                const int32_t count = Get<int32_t>(mixer + kMixerVoices, 0xC);
                uint32_t headData = 0;
                if (count > 0) {
                    const uint32_t node = Get<uint32_t>(mixer + kMixerVoices, 4);
                    headData = Get<uint32_t>(reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(node)), 8);
                    Label(reinterpret_cast<const void*>(static_cast<uintptr_t>(headData)), "NEW");
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " " + DescribeList(mixer + kMixerVoices);
                if (headData != 0) {
                    state += " head="
                        + DescribeVoice(reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(headData)));
                } else {
                    state += " head=none";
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

    // ---------------------------------------------------------------------------
    // 0x7AB130 CSoundMixer::TransferBuffer

    struct TransferInput {
        int voiceCount;
        int matchIndex;
        bool soundHasBuffer;
        std::string name;
    };

    void TransferBufferCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<TransferInput> inputs;
        inputs.push_back({ 0, -1, true, "no voices sound has buffer" });
        inputs.push_back({ 0, -1, false, "no voices sound no buffer" });
        inputs.push_back({ 1, 0, true, "one voice match" });
        inputs.push_back({ 1, -1, true, "one voice no match" });
        inputs.push_back({ 3, 0, true, "three voices match head" });
        inputs.push_back({ 3, 1, true, "three voices match middle" });
        inputs.push_back({ 3, 2, true, "three voices match tail" });
        inputs.push_back({ 3, -1, false, "three voices no match sound no buffer" });

        for (const TransferInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                void* buf = in.soundHasBuffer ? MakeBuffer(original, "B", 1) : nullptr;
                uint8_t* sound = static_cast<uint8_t*>(MakeSound(original, "S", 1, 50, 0, 0, 0, 0, 0, 0, buf));
                uint8_t* otherSound = static_cast<uint8_t*>(MakeSound(original, "S2", 2, 60, 0, 0, 0, 0, 0, 0, nullptr));
                std::vector<void*> voices;
                for (int i = 0; i < in.voiceCount; ++i) {
                    uint8_t* vSound = nullptr;
                    if (i == in.matchIndex) {
                        vSound = sound;
                    } else if ((i & 1) != 0) {
                        vSound = otherSound;
                    }
                    uint8_t* voice = MakeVoice(original, "V" + std::to_string(i), vSound, nullptr, 5 + i, 10 + i);
                    voices.push_back(voice);
                }
                BuildList(original, mixer + kMixerVoices, voices);
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(kTransferBuffer)(
                            mixer, nullptr, sound);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->TransferBuffer(reinterpret_cast<CSound*>(sound));
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " " + DescribeVoiceList(mixer + kMixerVoices) + " sound="
                    + DescribeSoundRaw(sound) + " other=" + DescribeSoundRaw(otherSound);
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
    // 0x7AB2A0 CSoundMixer::GetChannelVolume

    struct ChannelVolumeInput {
        int maxChannels;
        int index;
        std::string name;
    };

    void GetChannelVolumeCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<ChannelVolumeInput> inputs;
        for (int maxChannels : { -2, -1, 0, 1, 3 }) {
            for (int index : { -2, -1, 0, 1, 2, 3, 4 }) {
                ChannelVolumeInput in;
                in.maxChannels = maxChannels;
                in.index = index;
                char name[96];
                std::snprintf(name, sizeof(name), "maxChannels=%d index=%d", maxChannels, index);
                in.name = name;
                inputs.push_back(in);
            }
        }

        for (const ChannelVolumeInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, int& result, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Put<int32_t>(mixer, kMixerMaxChannels, in.maxChannels);
                std::vector<uint8_t*> channels;
                const int count = in.maxChannels >= 0 ? in.maxChannels + 1 : 0;
                for (int i = 0; i < count; ++i) {
                    channels.push_back(MakeChannel(original, "CH" + std::to_string(i), i % 4, 11 + i * 7,
                        i == 0 ? 0 : 100, {}));
                }
                SetMixerChannels(original, mixer, channels);
                if (original) {
                    ctx.CallOriginal([&] {
                        result = reinterpret_cast<int(__fastcall*)(void*, void*, int)>(kGetChannelVolume)(
                            mixer, nullptr, in.index);
                    });
                } else {
                    result = reinterpret_cast<CSoundMixer*>(mixer)->GetChannelVolume(in.index);
                }
                state = DescribeMixerScalars(mixer) + " " + DescribeChannels(mixer);
            };
            int originalResult = 0;
            std::string originalState;
            runSide(true, originalResult, originalState);
            int ourResult = 0;
            std::string ourState;
            runSide(false, ourResult, ourState);
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalResult, ourResult);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AB6B0 CSoundMixer::InitializeChannels

    struct InitChannelsInput {
        int oldMax;
        int oldCount;
        int oldNullIndex;
        int newMax;
        std::string name;
    };

    void InitializeChannelsCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<InitChannelsInput> inputs;
        auto add = [&](int oldMax, int oldCount, int oldNull, int newMax, const char* name) {
            InitChannelsInput in;
            in.oldMax = oldMax;
            in.oldCount = oldCount;
            in.oldNullIndex = oldNull;
            in.newMax = newMax;
            in.name = name;
            inputs.push_back(in);
        };
        add(-1, 0, -1, -1, "old empty new -1");
        add(-1, 0, -1, 0, "old empty new 0");
        add(-1, 0, -1, 2, "old empty new 2");
        add(0, 1, -1, 1, "old 1 new 1");
        add(1, 2, -1, 2, "old 2 new 2");
        add(1, 2, 1, 0, "old 2 null middle new 0");
        add(2, 3, 1, 4, "old 3 null middle new 4");
        add(2, 3, 0, -1, "old 3 null head new -1");
        add(3, 4, -1, 0, "old 4 new 0");
        add(3, 4, 2, 1, "old 4 null third new 1");

        for (const InitChannelsInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Put<int32_t>(mixer, kMixerMaxChannels, in.oldMax);
                std::vector<uint8_t*> channels;
                for (int i = 0; i < in.oldCount; ++i) {
                    if (i == in.oldNullIndex) {
                        channels.push_back(nullptr);
                    } else {
                        channels.push_back(MakeChannel(original, "OLD" + std::to_string(i), 1, 30 + i, 100, {}));
                    }
                }
                SetMixerChannels(original, mixer, channels);
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*, int)>(kInitializeChannels)(
                            mixer, nullptr, in.newMax);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->InitializeChannels(in.newMax);
                }
                LabelNewChannels(mixer, "NEW");
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " " + DescribeChannels(mixer);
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
    // 0x7AB930 CSoundMixer::RemoveWaiting

    struct RemoveWaitingInput {
        std::vector<int> waiting;
        int target;
        std::string name;
    };

    void RemoveWaitingCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<RemoveWaitingInput> inputs;
        inputs.push_back({ { 0 }, 0, "single item removed" });
        inputs.push_back({ { 0, 1, 2 }, 0, "three items remove head" });
        inputs.push_back({ { 0, 1, 2 }, 1, "three items remove middle" });
        inputs.push_back({ { 0, 1, 2 }, 2, "three items remove tail" });
        inputs.push_back({ { 0, 0, 1 }, 0, "duplicate remove first" });
        for (const RemoveWaitingInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                std::vector<uint8_t*> sounds;
                for (size_t i = 0; i < 3; ++i) {
                    sounds.push_back(static_cast<uint8_t*>(
                        MakeSound(original, std::string(1, static_cast<char>('A' + i)), 0, 0, 0, 0, 0, 0, 0, 0,
                            nullptr)));
                }
                std::vector<void*> waiting;
                for (int idx : in.waiting) {
                    waiting.push_back(sounds[static_cast<size_t>(idx)]);
                }
                BuildList(original, mixer + kMixerWaiting, waiting);
                uint8_t* target = sounds[static_cast<size_t>(in.target)];
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(kRemoveWaiting)(
                            mixer, nullptr, target);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->RemoveWaiting(reinterpret_cast<CSound*>(target));
                }
                state = DescribeMixerScalars(mixer) + " waiting=" + DescribeList(mixer + kMixerWaiting)
                    + " " + DescribeVoiceList(mixer + kMixerVoices);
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
    // 0x7AB990 CSoundMixer::SetChannelVolume

    struct VolumeVoiceSpec {
        bool nullNode;
        bool hasSound;
        int ownChannel;
        int soundChannel;
        std::string label;
    };

    struct SetChannelVolumeInput {
        int maxChannels;
        int channel;
        int newVolume;
        int volumeInit;
        int initialVolume;
        std::vector<VolumeVoiceSpec> voices;
        std::string name;
    };

    void SetChannelVolumeCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalReset(kOrigResetVolume,
            reinterpret_cast<const void*>(&ResetVolumeStub));
        oracle_test::EntryPatch ourReset(addresses.resetVolume,
            reinterpret_cast<const void*>(&ResetVolumeStub));

        std::vector<SetChannelVolumeInput> inputs;
        auto add = [&](const char* name, int maxChannels, int channel, int newVolume, int volumeInit, int initialVolume,
                       std::vector<VolumeVoiceSpec> voices) {
            SetChannelVolumeInput in;
            in.name = name;
            in.maxChannels = maxChannels;
            in.channel = channel;
            in.newVolume = newVolume;
            in.volumeInit = volumeInit;
            in.initialVolume = initialVolume;
            in.voices = std::move(voices);
            inputs.push_back(in);
        };
        add("out of range negative", 2, -1, 50, 100, 33, {});
        add("out of range high", 2, 3, 50, 100, 33, {});
        add("clamp negative", 2, 1, -10, 100, 33, {});
        add("clamp zero", 2, 1, 0, 80, 33, {});
        add("half volume init80", 2, 1, 50, 80, 33, {});
        add("clamp high", 2, 2, 150, 33, 33, {});
        add("volume init 0", 0, 0, 50, 0, 33, {});
        add("max -1", -1, 0, 50, 100, 33, {});
        add("voices mixed", 2, 1, 40, 100, 25,
            { { false, false, 1, 0, "V0" }, { false, true, 9, 1, "V1" }, { false, true, 4, 0, "V2" },
                { false, false, 0, 0, "V3" }, { true, false, 0, 0, "VNULL" }, { false, true, 2, 2, "V4" } });
        add("voices out of range", 2, 3, 40, 100, 25,
            { { false, false, 3, 0, "V0" }, { false, true, 0, 3, "V1" } });
        add("voices channel 0 null sound", 0, 0, 75, 60, 25, { { false, false, 0, 0, "V0" } });

        for (const SetChannelVolumeInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Put<int32_t>(mixer, kMixerMaxChannels, in.maxChannels);
                std::vector<uint8_t*> channels;
                const int count = in.maxChannels >= 0 ? in.maxChannels + 1 : 0;
                for (int i = 0; i < count; ++i) {
                    channels.push_back(MakeChannel(original, "CH" + std::to_string(i), 0, in.initialVolume + i,
                        in.volumeInit, {}));
                }
                SetMixerChannels(original, mixer, channels);

                std::vector<uint8_t*> sounds(in.voices.size(), nullptr);
                for (size_t i = 0; i < in.voices.size(); ++i) {
                    if (!in.voices[i].nullNode && in.voices[i].hasSound) {
                        sounds[i] = static_cast<uint8_t*>(MakeSound(original, "S" + std::to_string(i),
                            in.voices[i].soundChannel, 0, 0, 0, 0, 0, 0, 0, nullptr));
                    }
                }
                std::vector<void*> voiceItems;
                for (size_t i = 0; i < in.voices.size(); ++i) {
                    const VolumeVoiceSpec& vs = in.voices[i];
                    if (vs.nullNode) {
                        voiceItems.push_back(nullptr);
                    } else {
                        voiceItems.push_back(MakeVoice(original, vs.label, sounds[i], nullptr, vs.ownChannel, 0));
                    }
                }
                BuildList(original, mixer + kMixerVoices, voiceItems);
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*, int, int)>(kSetChannelVolume)(
                            mixer, nullptr, in.channel, in.newVolume);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->SetChannelVolume(in.channel, in.newVolume);
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " " + DescribeChannels(mixer) + " "
                    + DescribeVoiceList(mixer + kMixerVoices) + " sounds=";
                for (uint8_t* s : sounds) {
                    if (s != nullptr) {
                        state += DescribeSoundRaw(s) + ";";
                    }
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

    // ---------------------------------------------------------------------------
    // Shared scenario types for the two UpdateSoundList overloads.

    struct SoundSpec {
        std::string label;
        int channel = 0;
        int priority = 0;
        int looping = 0;
        uint32_t area = 0;
        int positioned = 0;
        int x = 0;
        int y = 0;
        int z = 0;
        bool hasBuffer = false;
        uint32_t status = 0;
    };

    struct VoiceSpec {
        bool nullNode = false;
        int soundIndex = -1;
        int ownChannel = 0;
        int ownPriority = 0;
        bool hasGhostBuffer = false;
        uint32_t ghostStatus = 0;
        std::string label;
    };

    SoundSpec MakeSoundSpec(const char* label, int looping, uint32_t area, bool hasBuffer, uint32_t status)
    {
        SoundSpec s;
        s.label = label;
        s.looping = looping;
        s.area = area;
        s.hasBuffer = hasBuffer;
        s.status = status;
        return s;
    }

    VoiceSpec MakeVoiceSpec(const char* label, int soundIndex)
    {
        VoiceSpec v;
        v.label = label;
        v.soundIndex = soundIndex;
        return v;
    }

    // Builds every sound/voice object for one side of a sound-list scenario.
    struct ListSideData {
        std::vector<uint8_t*> sounds;
        std::vector<void*> voices;
    };

    ListSideData BuildListSide(bool original, const std::vector<SoundSpec>& soundSpecs,
        const std::vector<VoiceSpec>& voiceSpecs)
    {
        ListSideData data;
        for (const SoundSpec& ss : soundSpecs) {
            void* buffer = ss.hasBuffer ? MakeBuffer(original, ss.label + "_buf", ss.status) : nullptr;
            uint8_t* sound = static_cast<uint8_t*>(MakeSound(original, ss.label, ss.channel, ss.priority, ss.looping,
                ss.area, ss.positioned, ss.x, ss.y, ss.z, buffer));
            data.sounds.push_back(sound);
        }
        for (const VoiceSpec& vs : voiceSpecs) {
            if (vs.nullNode) {
                data.voices.push_back(nullptr);
                continue;
            }
            void* sound = vs.soundIndex >= 0 ? data.sounds[static_cast<size_t>(vs.soundIndex)] : nullptr;
            void* buffer = nullptr;
            if (vs.hasGhostBuffer) {
                buffer = MakeBuffer(original, vs.label + "_vbuf", vs.ghostStatus);
            }
            data.voices.push_back(MakeVoice(original, vs.label, sound, buffer, vs.ownChannel, vs.ownPriority));
        }
        return data;
    }

    // ---------------------------------------------------------------------------
    // 0x7ABBA0 CSoundMixer::UpdateSoundList()

    struct UpdateListInput {
        int fieldC0 = 1;
        int inReleaseAll = 0;
        int inPositionUpdate = 0;
        uint32_t activeArea = 0;
        int maxVoices = 0;
        std::vector<SoundSpec> sounds;
        std::vector<VoiceSpec> voices;
        std::vector<int> looping;
        std::vector<int> waiting;
        std::string name;
    };

    void UpdateSoundListVoidCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origReset(kOrigResetVolume, reinterpret_cast<const void*>(&ResetVolumeStub));
        oracle_test::EntryPatch ourReset(addresses.resetVolume, reinterpret_cast<const void*>(&ResetVolumeStub));
        oracle_test::EntryPatch origPlayBool(kOrigPlayBool, reinterpret_cast<const void*>(&PlayBoolStub));
        oracle_test::EntryPatch ourPlayBool(addresses.playBool, reinterpret_cast<const void*>(&PlayBoolStub));
        oracle_test::EntryPatch origPlayPos(kOrigPlayPos, reinterpret_cast<const void*>(&PlayPosStub));
        oracle_test::EntryPatch ourPlayPos(addresses.playPos, reinterpret_cast<const void*>(&PlayPosStub));

        std::vector<UpdateListInput> inputs;
        auto add = [&](UpdateListInput in) { inputs.push_back(std::move(in)); };

        {
            UpdateListInput in;
            in.name = "bit0 off";
            in.fieldC0 = 0;
            in.maxVoices = 2;
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "already releasing";
            in.fieldC0 = 1;
            in.inReleaseAll = 1;
            in.maxVoices = 2;
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "empty lists";
            in.fieldC0 = 1;
            in.maxVoices = 2;
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "in position update guard";
            in.fieldC0 = 1;
            in.inPositionUpdate = 1;
            in.maxVoices = 1;
            in.sounds = { MakeSoundSpec("S0", 0, 0, true, 1), MakeSoundSpec("S1", 0, 0, true, 0),
                MakeSoundSpec("S2", 0, 0, true, 0), MakeSoundSpec("S3", 0, 0, true, 0) };
            in.voices = { MakeVoiceSpec("V0", 0), MakeVoiceSpec("V1", 1) };
            in.looping = { 2 };
            in.waiting = { 3 };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "voices cleanup";
            in.maxVoices = 5;
            in.sounds = { MakeSoundSpec("S0", 0, 0, true, 1), MakeSoundSpec("S1", 0, 0, true, 0) };
            in.voices = { MakeVoiceSpec("V0", 0), MakeVoiceSpec("V1", 1),
                { false, -1, 3, 4, true, 1, "VG0" }, { false, -1, 5, 6, true, 0, "VG1" } };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "area mismatch looping";
            in.maxVoices = 5;
            in.activeArea = 0x100;
            in.sounds = { MakeSoundSpec("S0", 1, 0x200, true, 1) };
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "area mismatch nonlooping";
            in.maxVoices = 5;
            in.activeArea = 0x100;
            in.sounds = { MakeSoundSpec("S0", 0, 0x200, true, 1) };
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "active area -1 normal";
            in.maxVoices = 5;
            in.activeArea = 0xFFFFFFFFu;
            in.sounds = { MakeSoundSpec("S0", 1, 0x200, true, 1) };
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "sound area 0 normal";
            in.maxVoices = 5;
            in.activeArea = 0x100;
            in.sounds = { MakeSoundSpec("S0", 1, 0, true, 1) };
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "max voices trim";
            in.maxVoices = 1;
            in.sounds = { MakeSoundSpec("S0", 1, 0, true, 1), MakeSoundSpec("S1", 0, 0, true, 1),
                MakeSoundSpec("S2", 1, 0, true, 1) };
            in.voices = { MakeVoiceSpec("V0", 0), MakeVoiceSpec("V1", 1), MakeVoiceSpec("V2", 2) };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "looping reset volume";
            in.maxVoices = 5;
            in.activeArea = 0x100;
            in.sounds = { MakeSoundSpec("S0", 1, 0, false, 0), MakeSoundSpec("S1", 1, 0x100, false, 0),
                MakeSoundSpec("S2", 1, 0x200, false, 0) };
            in.looping = { 0, 1, 2 };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "waiting dispatch";
            in.maxVoices = 5;
            in.activeArea = 0;
            in.sounds = { MakeSoundSpec("S0", 0, 0, true, 1), MakeSoundSpec("S1", 0, 0, false, 0),
                MakeSoundSpec("S2", 0, 0, false, 0) };
            in.sounds[1].positioned = 1;
            in.sounds[1].x = -10;
            in.sounds[1].y = 20;
            in.sounds[1].z = 30;
            in.voices = { MakeVoiceSpec("V0", 0) };
            in.waiting = { 1, 2 };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "waiting area mismatch";
            in.maxVoices = 5;
            in.activeArea = 0x100;
            in.sounds = { MakeSoundSpec("S0", 0, 0x200, true, 0), MakeSoundSpec("S1", 1, 0x200, true, 0),
                MakeSoundSpec("S2", 0, 0x100, false, 0) };
            in.waiting = { 0, 1, 2 };
            add(std::move(in));
        }
        {
            UpdateListInput in;
            in.name = "waiting skipped at cap";
            in.maxVoices = 1;
            in.sounds = { MakeSoundSpec("S0", 0, 0, true, 1), MakeSoundSpec("S1", 0, 0, false, 0) };
            in.voices = { MakeVoiceSpec("V0", 0) };
            in.waiting = { 1 };
            add(std::move(in));
        }

        for (const UpdateListInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Put<int32_t>(mixer, kMixerFieldC0, in.fieldC0);
                Put<int32_t>(mixer, kMixerInReleaseAll, in.inReleaseAll);
                Put<int32_t>(mixer, kMixerInPositionUpdate, in.inPositionUpdate);
                Put<uint32_t>(mixer, kMixerActiveArea, in.activeArea);
                Put<int32_t>(mixer, kMixerMaxVoices, in.maxVoices);
                Put<int32_t>(mixer, kMixerMaxChannels, 4);

                ListSideData data = BuildListSide(original, in.sounds, in.voices);
                std::vector<void*> loopingItems;
                for (int idx : in.looping) {
                    loopingItems.push_back(data.sounds[static_cast<size_t>(idx)]);
                }
                std::vector<void*> waitingItems;
                for (int idx : in.waiting) {
                    waitingItems.push_back(data.sounds[static_cast<size_t>(idx)]);
                }
                BuildList(original, mixer + kMixerVoices, data.voices);
                BuildList(original, mixer + kMixerLooping, loopingItems);
                BuildList(original, mixer + kMixerWaiting, waitingItems);

                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*)>(kUpdateSoundListVoid)(mixer, nullptr);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->UpdateSoundList();
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " voices=" + DescribeList(mixer + kMixerVoices)
                    + " looping=" + DescribeList(mixer + kMixerLooping)
                    + " waiting=" + DescribeList(mixer + kMixerWaiting) + " "
                    + DescribeVoiceList(mixer + kMixerVoices) + " sounds=";
                for (uint8_t* s : data.sounds) {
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

    // ---------------------------------------------------------------------------
    // 0x7ABE30 CSoundMixer::UpdateSoundList(INT)

    struct UpdatePriorityInput {
        int fieldC0 = 1;
        int inReleaseAll = 0;
        uint32_t activeArea = 0;
        int maxVoices = 0;
        int priority = 0;
        std::vector<SoundSpec> sounds;
        std::vector<VoiceSpec> voices;
        std::string name;
    };

    void UpdateSoundListPriorityCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<UpdatePriorityInput> inputs;
        auto add = [&](UpdatePriorityInput in) { inputs.push_back(std::move(in)); };

        {
            UpdatePriorityInput in;
            in.name = "bit0 off";
            in.fieldC0 = 0;
            in.maxVoices = 0;
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "empty max 0 returns false";
            in.fieldC0 = 1;
            in.maxVoices = 0;
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "empty max 1 returns true";
            in.fieldC0 = 1;
            in.maxVoices = 1;
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "release guard initially set";
            in.fieldC0 = 1;
            in.inReleaseAll = 1;
            in.maxVoices = 2;
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "victim lowest priority";
            in.maxVoices = 1;
            in.priority = 50;
            in.sounds = { MakeSoundSpec("S0", 0, 0, true, 1), MakeSoundSpec("S1", 0, 0, true, 1) };
            in.sounds[0].priority = 80;
            in.sounds[1].priority = 10;
            in.voices = { MakeVoiceSpec("V0", 0), MakeVoiceSpec("V1", 1) };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "victim looping added waiting";
            in.maxVoices = 1;
            in.priority = 50;
            in.sounds = { MakeSoundSpec("S0", 1, 0, true, 1) };
            in.sounds[0].priority = 10;
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "no victim returns false";
            in.maxVoices = 1;
            in.priority = 10;
            in.sounds = { MakeSoundSpec("S0", 0, 0, true, 1), MakeSoundSpec("S1", 0, 0, true, 1) };
            in.sounds[0].priority = 10;
            in.sounds[1].priority = 20;
            in.voices = { MakeVoiceSpec("V0", 0), MakeVoiceSpec("V1", 1) };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "nonplaying removed";
            in.maxVoices = 1;
            in.priority = 5;
            in.sounds = { MakeSoundSpec("S0", 0, 0, true, 0) };
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "ghost voice priority";
            in.maxVoices = 1;
            in.priority = 50;
            in.voices = { { false, -1, 7, 10, true, 1, "VG" } };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "area mismatch looping removed waiting";
            in.maxVoices = 5;
            in.priority = 50;
            in.activeArea = 0x100;
            in.sounds = { MakeSoundSpec("S0", 1, 0x200, true, 1) };
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "area mismatch nonlooping removed";
            in.maxVoices = 5;
            in.priority = 50;
            in.activeArea = 0x100;
            in.sounds = { MakeSoundSpec("S0", 0, 0x200, true, 1) };
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "active area -1 normal";
            in.maxVoices = 5;
            in.priority = 50;
            in.activeArea = 0xFFFFFFFFu;
            in.sounds = { MakeSoundSpec("S0", 1, 0x200, true, 1) };
            in.sounds[0].priority = 10;
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "sound area 0 normal";
            in.maxVoices = 5;
            in.priority = 50;
            in.activeArea = 0x100;
            in.sounds = { MakeSoundSpec("S0", 1, 0, true, 1) };
            in.voices = { MakeVoiceSpec("V0", 0) };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "tie keeps first victim";
            in.maxVoices = 2;
            in.priority = 50;
            in.sounds = { MakeSoundSpec("S0", 1, 0, true, 1), MakeSoundSpec("S1", 1, 0, true, 1),
                MakeSoundSpec("S2", 1, 0, true, 1) };
            in.sounds[0].priority = 10;
            in.sounds[1].priority = 10;
            in.sounds[2].priority = 10;
            in.voices = { MakeVoiceSpec("V0", 0), MakeVoiceSpec("V1", 1), MakeVoiceSpec("V2", 2) };
            add(std::move(in));
        }
        {
            UpdatePriorityInput in;
            in.name = "not playing plus victim";
            in.maxVoices = 1;
            in.priority = 50;
            in.sounds = { MakeSoundSpec("S0", 0, 0, true, 0), MakeSoundSpec("S1", 1, 0, true, 1),
                MakeSoundSpec("S2", 0, 0, true, 1) };
            in.sounds[1].priority = 10;
            in.sounds[2].priority = 20;
            in.voices = { MakeVoiceSpec("V0", 0), MakeVoiceSpec("V1", 1), MakeVoiceSpec("V2", 2) };
            add(std::move(in));
        }

        for (const UpdatePriorityInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, int& result, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Put<int32_t>(mixer, kMixerFieldC0, in.fieldC0);
                Put<int32_t>(mixer, kMixerInReleaseAll, in.inReleaseAll);
                Put<uint32_t>(mixer, kMixerActiveArea, in.activeArea);
                Put<int32_t>(mixer, kMixerMaxVoices, in.maxVoices);
                Put<int32_t>(mixer, kMixerMaxChannels, 4);

                ListSideData data = BuildListSide(original, in.sounds, in.voices);
                BuildList(original, mixer + kMixerVoices, data.voices);
                if (original) {
                    ctx.CallOriginal([&] {
                        result = reinterpret_cast<int(__fastcall*)(void*, void*, int)>(kUpdateSoundListPriority)(
                            mixer, nullptr, in.priority);
                    });
                } else {
                    result = reinterpret_cast<CSoundMixer*>(mixer)->UpdateSoundList(in.priority);
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " voices=" + DescribeList(mixer + kMixerVoices)
                    + " waiting=" + DescribeList(mixer + kMixerWaiting) + " "
                    + DescribeVoiceList(mixer + kMixerVoices) + " sounds=";
                for (uint8_t* s : data.sounds) {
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
    // 0x7AC150 CSoundMixer::UpdateQueue

    struct QueueSoundSpec {
        std::string label;
        bool hasBuffer = true;
        uint32_t status = 0;
    };

    struct QueueChannelSpec {
        int type = 0;
        std::vector<int> queue;
    };

    struct UpdateQueueInput {
        int fieldC0 = 1;
        int inQueueUpdate = 0;
        int maxChannels = 0;
        std::vector<QueueSoundSpec> sounds;
        std::vector<QueueChannelSpec> channels;
        std::string name;
    };

    void UpdateQueueCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origPlay(kOrigExclusivePlay,
            reinterpret_cast<const void*>(&ExclusivePlayStub));
        oracle_test::EntryPatch ourPlay(addresses.exclusivePlay,
            reinterpret_cast<const void*>(&ExclusivePlayStub));

        std::vector<UpdateQueueInput> inputs;
        auto add = [&](UpdateQueueInput in) { inputs.push_back(std::move(in)); };

        {
            UpdateQueueInput in;
            in.name = "bit0 off";
            in.fieldC0 = 0;
            in.maxChannels = 1;
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "in queue update guard";
            in.fieldC0 = 1;
            in.inQueueUpdate = 1;
            in.maxChannels = 1;
            in.sounds = { { "S0", true, 0 }, { "S1", true, 0 } };
            in.channels = { { 1, { 0, 1 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "max channels 0";
            in.maxChannels = 0;
            in.channels = { { 1, {} } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "type 1 empty queue";
            in.maxChannels = 1;
            in.channels = { { 1, {} } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "type 2 skipped";
            in.maxChannels = 1;
            in.sounds = { { "S0", true, 0 }, { "S1", true, 1 } };
            in.channels = { { 2, { 0, 1 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "type 0 skipped";
            in.maxChannels = 1;
            in.sounds = { { "S0", true, 0 } };
            in.channels = { { 0, { 0 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "head playing retained";
            in.maxChannels = 1;
            in.sounds = { { "S0", true, 1 }, { "S1", true, 0 } };
            in.channels = { { 1, { 0, 1 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "head playing status 3 retained";
            in.maxChannels = 1;
            in.sounds = { { "S0", true, 3 }, { "S1", true, 0 } };
            in.channels = { { 1, { 0, 1 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "head not playing single removed";
            in.maxChannels = 1;
            in.sounds = { { "S0", true, 0 } };
            in.channels = { { 1, { 0 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "head not playing two next played";
            in.maxChannels = 1;
            in.sounds = { { "S0", true, 2 }, { "S1", true, 0 } };
            in.channels = { { 1, { 0, 1 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "head no buffer treated not playing";
            in.maxChannels = 1;
            in.sounds = { { "S0", false, 0 }, { "S1", true, 0 } };
            in.channels = { { 1, { 0, 1 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "channel at max index excluded";
            in.maxChannels = 1;
            in.sounds = { { "S0", true, 0 }, { "S1", true, 0 } };
            in.channels = { { 0, {} }, { 1, { 0, 1 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "two channels first triggers second retained";
            in.maxChannels = 2;
            in.sounds = { { "S0", true, 0 }, { "S1", true, 0 }, { "S2", true, 1 }, { "S3", true, 0 } };
            in.channels = { { 1, { 0, 1 } }, { 1, { 2, 3 } } };
            add(std::move(in));
        }
        {
            UpdateQueueInput in;
            in.name = "two channels both trigger";
            in.maxChannels = 2;
            in.sounds = { { "S0", true, 0 }, { "S1", true, 0 }, { "S2", true, 0 }, { "S3", true, 0 } };
            in.channels = { { 1, { 0, 1 } }, { 1, { 2, 3 } } };
            add(std::move(in));
        }

        for (const UpdateQueueInput& in : inputs) {
            ctx.SetInputs(in.name);
            auto runSide = [&](bool original, std::string& log, std::string& state) {
                ClearLog();
                ClearLabels();
                uint8_t* mixer = NewBlock(original, kMixerSize);
                PrepareMixer(original, mixer);
                Put<int32_t>(mixer, kMixerFieldC0, in.fieldC0);
                Put<int32_t>(mixer, kMixerInQueueUpdate, in.inQueueUpdate);
                Put<int32_t>(mixer, kMixerMaxChannels, in.maxChannels);
                std::vector<uint8_t*> sounds;
                for (const QueueSoundSpec& ss : in.sounds) {
                    void* buf = ss.hasBuffer ? MakeBuffer(original, ss.label + "_buf", ss.status) : nullptr;
                    sounds.push_back(static_cast<uint8_t*>(MakeSound(original, ss.label, 0, 0, 0, 0, 0, 0, 0, 0,
                        buf)));
                }
                std::vector<uint8_t*> channels;
                for (size_t i = 0; i < in.channels.size(); ++i) {
                    std::vector<void*> queue;
                    for (int idx : in.channels[i].queue) {
                        queue.push_back(sounds[static_cast<size_t>(idx)]);
                    }
                    channels.push_back(MakeChannel(original, "CH" + std::to_string(i), in.channels[i].type,
                        100 - static_cast<int>(i), 100, queue));
                }
                SetMixerChannels(original, mixer, channels);
                if (original) {
                    ctx.CallOriginal([&] {
                        reinterpret_cast<void(__fastcall*)(void*, void*)>(kUpdateQueue)(mixer, nullptr);
                    });
                } else {
                    reinterpret_cast<CSoundMixer*>(mixer)->UpdateQueue();
                }
                log = JoinLog();
                state = DescribeMixerScalars(mixer) + " " + DescribeChannels(mixer) + " sounds=";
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

ORACLE_CASE("sound_mixer_queue/add_sound", smx::AddSoundCase);
ORACLE_CASE("sound_mixer_queue/transfer_buffer", smx::TransferBufferCase);
ORACLE_CASE("sound_mixer_queue/get_channel_volume", smx::GetChannelVolumeCase);
ORACLE_CASE("sound_mixer_queue/initialize_channels", smx::InitializeChannelsCase);
ORACLE_CASE("sound_mixer_queue/remove_waiting", smx::RemoveWaitingCase);
ORACLE_CASE("sound_mixer_queue/set_channel_volume", smx::SetChannelVolumeCase);
ORACLE_CASE("sound_mixer_queue/update_sound_list", smx::UpdateSoundListVoidCase);
ORACLE_CASE("sound_mixer_queue/update_sound_list_priority", smx::UpdateSoundListPriorityCase);
ORACLE_CASE("sound_mixer_queue/update_queue", smx::UpdateQueueCase);
