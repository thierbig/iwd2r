// The six CSound playback bodies of issue #338 batch 13: ExclusivePlay,
// ExclusiveStop, both Play overloads, ResetVolume and Stop.
//
// Rows:
//   0x7A94F0 CSound::ExclusivePlay
//   0x7A9910 CSound::ExclusiveStop
//   0x7A9B10 CSound::Play(BOOL)
//   0x7A9DB0 CSound::Play(int, int, int, BOOL)
//   0x7AA110 CSound::ResetVolume
//   0x7AA910 CSound::Stop
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CResWave.h"
#include "CSound.h"
#include "CSoundChannel.h"
#include "CSoundMixer.h"
#include "CVoice.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/cases/sound_fixture.h"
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

namespace sfx {
namespace {

    volatile int g_probeSink = 0;

    __declspec(noinline) BOOL ProbeExclusivePlay(CSound* self, BOOL replay)
    {
        const BOOL rc = self->ExclusivePlay(replay);
        g_probeSink = rc;
        return rc;
    }

    __declspec(noinline) BOOL ProbePlayBool(CSound* self, BOOL replay)
    {
        const BOOL rc = self->Play(replay);
        g_probeSink = rc;
        return rc;
    }

    __declspec(noinline) BOOL ProbePlayPos(CSound* self, int x, int y, int z, BOOL replay)
    {
        const BOOL rc = self->Play(x, y, z, replay);
        g_probeSink = rc;
        return rc;
    }

    __declspec(noinline) void ProbeUpdateSoundListVoid(CSoundMixer* self)
    {
        self->UpdateSoundList();
        g_probeSink = 1;
    }

    __declspec(noinline) BOOL ProbeUpdateSoundListPriority(CSoundMixer* self, INT priority)
    {
        const BOOL rc = self->UpdateSoundList(priority);
        g_probeSink = rc;
        return rc;
    }

    __declspec(noinline) void ProbeAddSound(CSoundMixer* self, CSound* sound)
    {
        self->AddSound(sound);
        g_probeSink = 1;
    }

    __declspec(noinline) void ProbeUpdateQueue(CSoundMixer* self)
    {
        self->UpdateQueue();
        g_probeSink = 1;
    }

    __declspec(noinline) BOOL ProbeCreate2D(CSound* self, LPWAVEFORMATEX fmt)
    {
        const BOOL rc = self->Create2DBuffer(fmt);
        g_probeSink = rc;
        return rc;
    }

    __declspec(noinline) BOOL ProbeCreate3D(CSound* self, LPWAVEFORMATEX fmt, float mix)
    {
        const BOOL rc = self->Create3DBuffer(fmt, mix);
        g_probeSink = rc;
        return rc;
    }

    __declspec(noinline) void* ProbeResDemand(CResWave* self)
    {
        void* p = self->Demand();
        g_probeSink = p != nullptr ? 1 : 0;
        return p;
    }

    __declspec(noinline) int ProbeResRelease(CResWave* self)
    {
        const int rc = self->Release();
        g_probeSink = rc;
        return rc;
    }

    __declspec(noinline) int ProbeCopyWaveData(CResWave* self, BYTE* dst)
    {
        const int rc = self->CopyWaveData(dst);
        g_probeSink = rc;
        return rc;
    }

    struct OurAddresses {
        uintptr_t exclusivePlay;
        uintptr_t playBool;
        uintptr_t playPos;
        uintptr_t updateSoundListVoid;
        uintptr_t updateSoundListPriority;
        uintptr_t addSound;
        uintptr_t updateQueue;
        uintptr_t create2D;
        uintptr_t create3D;
        uintptr_t resDemand;
        uintptr_t resRelease;
        uintptr_t copyWaveData;
    };

    const OurAddresses& GetOurAddresses()
    {
        static const OurAddresses addresses = [] {
            OurAddresses a {};
            a.exclusivePlay = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeExclusivePlay));
            a.playBool = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbePlayBool));
            a.playPos = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbePlayPos));
            a.updateSoundListVoid = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeUpdateSoundListVoid));
            a.updateSoundListPriority = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeUpdateSoundListPriority));
            a.addSound = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeAddSound));
            a.updateQueue = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeUpdateQueue));
            a.create2D = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCreate2D));
            a.create3D = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCreate3D));
            a.resDemand = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeResDemand));
            a.resRelease = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeResRelease));
            a.copyWaveData = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCopyWaveData));
            if (a.exclusivePlay == 0 || a.playBool == 0 || a.playPos == 0 || a.updateSoundListVoid == 0
                || a.updateSoundListPriority == 0 || a.addSound == 0 || a.updateQueue == 0 || a.create2D == 0
                || a.create3D == 0 || a.resDemand == 0 || a.resRelease == 0 || a.copyWaveData == 0) {
                throw std::runtime_error("sound_play: could not resolve our hook addresses");
            }
            return a;
        }();
        return addresses;
    }

    void SetPRes(uint8_t* res, const void* vtable, bool parsed, void* waveFormat)
    {
        if (vtable != nullptr) {
            InitFakePRes(res, vtable);
        }
        Put<int32_t>(res, kResParsed, parsed ? 1 : 0);
        Put<uint32_t>(res, kResWaveFormat, waveFormat != nullptr ? Ptr32(waveFormat) : 0);
        Put<uint32_t>(res, kResField44, 1);
        Put<uint32_t>(res, kResId, kResIdSkip);
    }

    void SetResRefBytes(const std::string& text)
    {
        const CResRef ref(text.c_str());
        std::memcpy(g_resRef, ref.GetResRef(), 8);
    }

    // ---------------------------------------------------------------------------
    // 0x7A94F0 CSound::ExclusivePlay

    struct EPVoice {
        bool containsThis = false;
    };

    struct EPInput {
        bool mixerInit = true;
        bool hasDirectSound = true;
        bool hasPRes = true;
        std::string resRef = "TEST";
        bool parsed = true;
        bool demandNull = false;
        uint32_t samplesPerSec = 22050;
        int32_t volume = 100;
        int32_t channelVol = 100;
        int32_t channel = 0;
        bool fieldC0Bit0 = false;
        bool voiceList = false;
        bool voiceContainsThis = false;
        bool bReplay = false;
        uint32_t bufferStatus = 0;
        int32_t positioned = 0;
        int32_t rangeVolume = 0;
        LONG hrSetVolume = 0;
        int32_t pitchVariance = 0;
        uint32_t seed = 1;
        LONG hrSetCurrentPosition = 0;
        LONG hrSetFrequency = 0;
        LONG hrPlay = 0;
        int32_t looping = 0;
        bool waiting = false;
        BOOL updateListResult = TRUE;
        BOOL create2DResult = TRUE;
        BOOL create3DResult = TRUE;
        int32_t field3C = 0;
        int32_t frequency = 44;
        BOOL eaxActive = FALSE;
        BOOL is3DSound = FALSE;
        bool eaxProps = false;
        int32_t preset = 3;
        float reverbMix = 0.5f;
        int copyWaveBytes = 0;
        int32_t priority = 100;
        std::string name;
    };

    void ExclusivePlayCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origDemand(kOrigResWaveDemand, reinterpret_cast<const void*>(&ResDemandStub));
        oracle_test::EntryPatch origRelease(kOrigResWaveRelease, reinterpret_cast<const void*>(&ResReleaseStub));
        oracle_test::EntryPatch origCopy(kOrigResWaveCopyWaveData, reinterpret_cast<const void*>(&CopyWaveDataStub));
        oracle_test::EntryPatch origUpdatePrio(kOrigUpdateSoundListPriority,
            reinterpret_cast<const void*>(&UpdateSoundListPriorityStub));
        oracle_test::EntryPatch origAdd(kOrigAddSound, reinterpret_cast<const void*>(&AddSoundStub));
        oracle_test::EntryPatch origCreate2D(kOrigCreate2D, reinterpret_cast<const void*>(&Create2DStub));
        oracle_test::EntryPatch origCreate3D(kOrigCreate3D, reinterpret_cast<const void*>(&Create3DStub));
        oracle_test::EntryPatch ourDemand(addresses.resDemand, reinterpret_cast<const void*>(&ResDemandStub));
        oracle_test::EntryPatch ourRelease(addresses.resRelease, reinterpret_cast<const void*>(&ResReleaseStub));
        oracle_test::EntryPatch ourCopy(addresses.copyWaveData, reinterpret_cast<const void*>(&CopyWaveDataStub));
        oracle_test::EntryPatch ourUpdatePrio(addresses.updateSoundListPriority,
            reinterpret_cast<const void*>(&UpdateSoundListPriorityStub));
        oracle_test::EntryPatch ourAdd(addresses.addSound, reinterpret_cast<const void*>(&AddSoundStub));
        oracle_test::EntryPatch ourCreate2D(addresses.create2D, reinterpret_cast<const void*>(&Create2DStub));
        oracle_test::EntryPatch ourCreate3D(addresses.create3D, reinterpret_cast<const void*>(&Create3DStub));

        std::vector<EPInput> inputs;
        {
            EPInput base;
            base.name = "nonfound 2d success";
            inputs.push_back(base);

            EPInput in = base;
            in.name = "mixer off";
            in.mixerInit = false;
            inputs.push_back(in);

            in = base;
            in.name = "direct sound null";
            in.hasDirectSound = false;
            inputs.push_back(in);

            in = base;
            in.name = "no pRes";
            in.hasPRes = false;
            inputs.push_back(in);

            in = base;
            in.name = "BLANK resref";
            in.resRef = "BLANK";
            inputs.push_back(in);

            in = base;
            in.name = "volume zero";
            in.volume = 0;
            inputs.push_back(in);

            in = base;
            in.name = "volume negative";
            in.volume = -5;
            inputs.push_back(in);

            in = base;
            in.name = "channel volume zero";
            in.channelVol = 0;
            inputs.push_back(in);

            in = base;
            in.name = "parsed false";
            in.parsed = false;
            inputs.push_back(in);

            in = base;
            in.name = "demand null parsed true";
            in.demandNull = true;
            inputs.push_back(in);

            in = base;
            in.name = "update list false";
            in.updateListResult = FALSE;
            inputs.push_back(in);

            in = base;
            in.name = "create2d false";
            in.create2DResult = FALSE;
            inputs.push_back(in);

            in = base;
            in.name = "copy data fails 1190";
            in.copyWaveBytes = 1190;
            inputs.push_back(in);

            in = base;
            in.name = "copy data returns 100";
            in.copyWaveBytes = 100;
            inputs.push_back(in);

            in = base;
            in.name = "field3C already set";
            in.field3C = 1;
            in.frequency = 33;
            inputs.push_back(in);

            in = base;
            in.name = "samples 44100";
            in.samplesPerSec = 44100;
            inputs.push_back(in);

            in = base;
            in.name = "samples 1000";
            in.samplesPerSec = 1000;
            inputs.push_back(in);

            in = base;
            in.name = "samples 499";
            in.samplesPerSec = 499;
            inputs.push_back(in);

            in = base;
            in.name = "samples 0";
            in.samplesPerSec = 0;
            inputs.push_back(in);

            in = base;
            in.name = "eax arm 3d";
            in.eaxActive = TRUE;
            in.is3DSound = TRUE;
            in.eaxProps = true;
            in.reverbMix = 0.75f;
            in.preset = 5;
            inputs.push_back(in);

            in = base;
            in.name = "eax false";
            in.is3DSound = TRUE;
            in.eaxProps = true;
            inputs.push_back(in);

            in = base;
            in.name = "is3d false";
            in.eaxActive = TRUE;
            in.eaxProps = true;
            inputs.push_back(in);

            in = base;
            in.name = "eax props zero";
            in.eaxActive = TRUE;
            in.is3DSound = TRUE;
            inputs.push_back(in);

            in = base;
            in.name = "create3d false";
            in.eaxActive = TRUE;
            in.is3DSound = TRUE;
            in.eaxProps = true;
            in.create3DResult = FALSE;
            inputs.push_back(in);

            in = base;
            in.name = "setcurrentposition fails positive";
            in.hrSetCurrentPosition = 1;
            inputs.push_back(in);

            in = base;
            in.name = "setcurrentposition fails negative";
            in.hrSetCurrentPosition = static_cast<LONG>(0x80004005);
            inputs.push_back(in);

            in = base;
            in.name = "play fails";
            in.hrPlay = 1;
            inputs.push_back(in);

            in = base;
            in.name = "play fails negative";
            in.hrPlay = static_cast<LONG>(0x80004005);
            inputs.push_back(in);

            in = base;
            in.name = "looping play";
            in.looping = 1;
            inputs.push_back(in);

            in = base;
            in.name = "waiting removed";
            in.waiting = true;
            in.resRef = "TEST";
            inputs.push_back(in);

            in = base;
            in.name = "waiting empty ref";
            in.waiting = true;
            in.resRef = "";
            inputs.push_back(in);

            in = base;
            in.name = "waiting not member";
            in.resRef = "TEST";
            inputs.push_back(in);
        }

        for (int loop = 0; loop < 2; ++loop) {
            for (uint32_t status : { 0u, 1u, 2u, 3u }) {
                for (int replay = 0; replay < 2; ++replay) {
                    EPInput in;
                    in.name = std::string("found ") + (loop ? "looping " : "nonlooping ") + "status="
                        + std::to_string(status) + " replay=" + std::to_string(replay);
                    in.mixerInit = true;
                    in.fieldC0Bit0 = true;
                    in.voiceList = true;
                    in.voiceContainsThis = true;
                    in.bufferStatus = status;
                    in.bReplay = replay != 0;
                    in.looping = loop;
                    in.positioned = 1;
                    in.rangeVolume = 80;
                    in.volume = 50;
                    in.channelVol = 80;
                    inputs.push_back(in);
                }
            }
        }

        {
            EPInput in;
            in.name = "found setvolume fails positive";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.hrSetVolume = 1;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found setvolume fails negative";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.hrSetVolume = static_cast<LONG>(0x80004005);
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found positioned range";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.positioned = 1;
            in.rangeVolume = 75;
            in.volume = 40;
            in.channelVol = 90;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found positioned range vol zero";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.positioned = 1;
            in.rangeVolume = 0;
            in.volume = 40;
            in.channelVol = 90;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found setcurrentposition fails";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.hrSetCurrentPosition = 1;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found wait removed";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.waiting = true;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found wait not member";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found pitch variance";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.pitchVariance = 60;
            in.seed = 7;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found pitch setfrequency fails";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.pitchVariance = 10;
            in.hrSetFrequency = 1;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found pitch clamp low";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.pitchVariance = 100;
            in.frequency = 1;
            in.seed = 3;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "found pitch clamp high";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = true;
            in.pitchVariance = 100;
            in.frequency = 95;
            in.seed = 5;
            inputs.push_back(in);
        }
        for (uint32_t seed : { 1u, 2u, 3u, 4u, 5u, 41u, 12345u }) {
            EPInput in;
            in.name = "nonfound pitch seed " + std::to_string(seed);
            in.pitchVariance = 40;
            in.seed = seed;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "nonfound pitch setfrequency fails";
            in.pitchVariance = 40;
            in.hrSetFrequency = 1;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "cell scan off but voice present";
            in.fieldC0Bit0 = false;
            in.voiceList = true;
            in.voiceContainsThis = true;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "cell scan on voice other";
            in.fieldC0Bit0 = true;
            in.voiceList = true;
            in.voiceContainsThis = false;
            inputs.push_back(in);
        }
        {
            EPInput in;
            in.name = "cell scan on empty voices";
            in.fieldC0Bit0 = true;
            in.voiceList = false;
            in.voiceContainsThis = false;
            inputs.push_back(in);
        }

        WAVEFORMATEX wave = {};
        wave.wFormatTag = WAVE_FORMAT_PCM;
        wave.nChannels = 1;
        wave.nBlockAlign = 2;
        wave.wBitsPerSample = 16;
        wave.nSamplesPerSec = 22050;

        for (const EPInput& in : inputs) {
            ResetCfg();
            g_cfg.bufferStatus = in.bufferStatus;
            g_cfg.hrSetVolume = in.hrSetVolume;
            g_cfg.hrSetCurrentPosition = in.hrSetCurrentPosition;
            g_cfg.hrSetFrequency = in.hrSetFrequency;
            g_cfg.hrPlay = in.hrPlay;
            g_cfg.updateListPriorityResult = in.updateListResult;
            g_cfg.create2DResult = in.create2DResult;
            g_cfg.create3DResult = in.create3DResult;
            g_cfg.copyWaveBytes = in.copyWaveBytes;
            g_cfg.demandNull = in.demandNull;
            g_cfg.eaxActive = in.eaxActive;
            g_cfg.is3DSound = in.is3DSound;
            g_cfg.reverbMix = in.reverbMix;
            wave.nSamplesPerSec = in.samplesPerSec;
            SetResRefBytes(in.resRef);

            const bool bFound = in.fieldC0Bit0 && in.voiceContainsThis;
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.initialized = in.mixerInit;
            ms.directSound = in.hasDirectSound;
            ms.fieldC0 = in.fieldC0Bit0 ? 1 : 0;
            ms.maxChannels = 0;
            ms.x = 0;
            ms.y = 0;
            ms.preset = in.preset;
            ms.eaxProps = in.eaxProps ? 1 : 0;
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);
            ChannelPair ch = MakeChannelPair();
            SetChannelFields(ch.original, 0, in.channelVol, 100);
            SetChannelFields(ch.ours, 0, in.channelVol, 100);
            SetChannels(originalMixer, ourMixer, { ch.original }, { ch.ours });
            SetMixerStatics(originalMixer, ourMixer);

            void* originalBuffer = BufferFor(true);
            void* ourBuffer = BufferFor(false);
            void* originalVTable = MakeOriginalResVtable();
            uint8_t* originalPRes = nullptr;
            uint8_t* ourPRes = nullptr;
            if (in.hasPRes) {
                originalPRes = OriginalBlock(kResSize);
                auto* ourResObject = new FakeResWave();
                ourPRes = reinterpret_cast<uint8_t*>(ourResObject);
                SetPRes(originalPRes, originalVTable, in.parsed, &wave);
                SetPRes(ourPRes, nullptr, in.parsed, &wave);
            }
            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            SoundState ss;
            ss.hasPRes = in.hasPRes;
            ss.resRef = in.resRef;
            ss.positioned = in.positioned;
            ss.range = 768;
            ss.rangeVolume = in.rangeVolume;
            ss.x = 99;
            ss.y = 98;
            ss.z = 97;
            ss.volume = in.volume;
            ss.field3C = in.field3C;
            ss.channel = in.channel;
            ss.priority = in.priority;
            ss.looping = in.looping;
            ss.pitchVariance = in.pitchVariance;
            ss.frequency = in.frequency;
            ss.hasBuffer = bFound;
            ss.fireForget = 0;
            ss.area = 0;
            ApplySound(original, ss, originalPRes, originalBuffer);
            ApplySound(ours, ss, ourPRes, ourBuffer);

            uint8_t* originalOther = nullptr;
            uint8_t* ourOther = nullptr;
            if (in.voiceList) {
                originalOther = OriginalBlock(kSoundSize);
                ourOther = OursBlock(kSoundSize);
                uint8_t* targetOrig = in.voiceContainsThis ? original : originalOther;
                uint8_t* targetOurs = in.voiceContainsThis ? ours : ourOther;
                uint8_t* voiceOrig = MakeVoice(true, targetOrig);
                uint8_t* voiceOurs = MakeVoice(false, targetOurs);
                BuildOriginalList(originalMixer + kMixerVoices, { voiceOrig });
                BuildOursList(ourMixer + kMixerVoices, { voiceOurs });
            }
            if (in.waiting) {
                BuildOriginalList(originalMixer + kMixerWaiting, { original });
                BuildOursList(ourMixer + kMixerWaiting, { ours });
            }

            ctx.SetInputs(in.name);
            g_log.clear();
            g_expectedSound = original;
            g_expectedMixer = originalMixer;
            g_expectedPRes = originalPRes;
            g_expectedBuffer = originalBuffer;
            g_sideBuffer = originalBuffer;
            int originalNext = 0;
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                OriginalSrand(in.seed);
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*, BOOL)>(kExclusivePlayFn)(
                    original, nullptr, in.bReplay);
                originalNext = OriginalRand();
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            g_expectedSound = ours;
            g_expectedMixer = ourMixer;
            g_expectedPRes = ourPRes;
            g_expectedBuffer = ourBuffer;
            g_sideBuffer = ourBuffer;
            iwd2r_srand(in.seed);
            const BOOL ourRc = reinterpret_cast<CSound*>(ours)->ExclusivePlay(in.bReplay);
            const int ourNext = iwd2r_rand();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalNext, ourNext);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, DescribeSound(original, originalPRes, originalBuffer),
                DescribeSound(ours, ourPRes, ourBuffer));

            const std::vector<std::pair<const void*, std::string>> origWait = { { original, "SOUND" } };
            const std::vector<std::pair<const void*, std::string>> ourWait = { { ours, "SOUND" } };
            oracle::Compare(ctx, DescribeList(originalMixer + kMixerWaiting, origWait),
                DescribeList(ourMixer + kMixerWaiting, ourWait));
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7A9910 CSound::ExclusiveStop

    struct ExclusiveStopInput {
        bool waiting = false;
        bool resRefEmpty = false;
        bool hasBuffer = false;
        LONG hrStop = 0;
        std::string name;
    };

    void ExclusiveStopCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origUpdate(kOrigUpdateSoundListVoid,
            reinterpret_cast<const void*>(&UpdateSoundListVoidStub));
        oracle_test::EntryPatch ourUpdate(addresses.updateSoundListVoid,
            reinterpret_cast<const void*>(&UpdateSoundListVoidStub));

        std::vector<ExclusiveStopInput> inputs;
        inputs.push_back({ false, false, false, 0, "not waiting no buffer" });
        inputs.push_back({ false, false, true, 0, "not waiting buffer stop ok" });
        inputs.push_back({ false, false, true, 1, "not waiting buffer stop fail positive" });
        inputs.push_back({ false, false, true, static_cast<LONG>(0x80004005), "not waiting buffer stop fail negative" });
        inputs.push_back({ true, false, false, 0, "waiting no buffer" });
        inputs.push_back({ true, false, true, 0, "waiting buffer stop ok" });
        inputs.push_back({ true, false, true, 1, "waiting buffer stop fail positive" });
        inputs.push_back({ true, true, true, 0, "waiting empty ref buffer" });
        inputs.push_back({ true, true, false, 0, "waiting empty ref no buffer" });

        for (const ExclusiveStopInput& in : inputs) {
            ResetCfg();
            g_cfg.hrStop = in.hrStop;
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.initialized = 1;
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);
            SetMixerStatics(originalMixer, ourMixer);

            void* originalBuffer = BufferFor(true);
            void* ourBuffer = BufferFor(false);
            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            SoundState ss;
            ss.resRef = in.resRefEmpty ? "" : "TEST";
            ss.hasBuffer = in.hasBuffer;
            ApplySound(original, ss, nullptr, originalBuffer);
            ApplySound(ours, ss, nullptr, ourBuffer);
            if (in.waiting) {
                BuildOriginalList(originalMixer + kMixerWaiting, { original });
                BuildOursList(ourMixer + kMixerWaiting, { ours });
            }

            ctx.SetInputs(in.name);
            g_log.clear();
            g_expectedMixer = originalMixer;
            g_expectedBuffer = originalBuffer;
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*)>(kExclusiveStopFn)(original, nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            g_expectedMixer = ourMixer;
            g_expectedBuffer = ourBuffer;
            const BOOL ourRc = reinterpret_cast<CSound*>(ours)->ExclusiveStop();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, DescribeSound(original, nullptr, originalBuffer),
                DescribeSound(ours, nullptr, ourBuffer));
            oracle::Compare(ctx, DescribeList(originalMixer + kMixerWaiting, { { original, "SOUND" } }),
                DescribeList(ourMixer + kMixerWaiting, { { ours, "SOUND" } }));
        }
    }

    // ---------------------------------------------------------------------------
    // Shared fixture for the two Play overloads.

    struct VoiceSpec {
        int channel = 0;
        bool playing = false;
    };

    struct PlayInput {
        int fieldC0 = 1;
        int mixerInit = 1;
        uint32_t area = 5;
        uint32_t activeArea = 5;
        int looping = 0;
        bool loopHasThis = false;
        bool loopHasOther = false;
        int channel = 0;
        int channelType = 0;
        int channelVol = 100;
        bool queueHasOther = false;
        bool bReplay = false;
        std::vector<VoiceSpec> voices;
        BOOL exclusiveResult = TRUE;
        int soundPositioned = 0;
        bool hasBuffer = false;
        // Positional-play fields.
        int x = 0;
        int y = 0;
        int z = 0;
        int range = 100;
        int mixerX = 0;
        int mixerY = 0;
        int panRange = 100;
        std::string name;
    };

    std::string PlayName(bool positional, const PlayInput& in)
    {
        (void)positional;
        return in.name;
    }

    void RunPlayOne(CaseContext& ctx, bool positional, const PlayInput& in)
    {
        ResetCfg();
        g_cfg.exclusivePlayResult = in.exclusiveResult;
        g_cfg.bufferStatus = 1;

        uint8_t* originalMixer = OriginalBlock(kMixerSize);
        uint8_t* ourMixer = OursBlock(kMixerSize);
        MixerState ms;
        ms.initialized = in.mixerInit;
        ms.fieldC0 = in.fieldC0;
        ms.maxChannels = 0;
        ms.x = in.mixerX;
        ms.y = in.mixerY;
        ms.z = 0;
        ms.activeArea = in.activeArea;
        ms.panRange = in.panRange;
        ApplyMixer(originalMixer, ms);
        ApplyMixer(ourMixer, ms);

        const int channelCount = in.channel + 1 > 4 ? in.channel + 1 : 4;
        std::vector<uint8_t*> origChannels;
        std::vector<uint8_t*> ourChannels;
        for (int i = 0; i < channelCount; ++i) {
            ChannelPair ch = MakeChannelPair();
            SetChannelFields(ch.original, in.channelType, in.channelVol, 100);
            SetChannelFields(ch.ours, in.channelType, in.channelVol, 100);
            origChannels.push_back(ch.original);
            ourChannels.push_back(ch.ours);
        }
        SetChannels(originalMixer, ourMixer, origChannels, ourChannels);
        SetMixerStatics(originalMixer, ourMixer);
        ms.maxChannels = channelCount - 1;
        ApplyMixer(originalMixer, ms);
        ApplyMixer(ourMixer, ms);
        ChannelPair ch = { origChannels[0], ourChannels[0], in.channelType, in.channelVol, 100 };

        void* originalBuffer = BufferFor(true);
        void* ourBuffer = BufferFor(false);
        uint8_t* original = OriginalBlock(kSoundSize);
        uint8_t* ours = OursBlock(kSoundSize);
        SoundState ss;
        ss.resRef = "TEST";
        ss.positioned = in.soundPositioned;
        ss.channel = in.channel;
        ss.looping = in.looping;
        ss.range = in.range;
        ss.x = in.x;
        ss.y = in.y;
        ss.z = in.z;
        ss.volume = 100;
        ss.area = in.area;
        ss.hasBuffer = in.hasBuffer;
        ApplySound(original, ss, nullptr, originalBuffer);
        ApplySound(ours, ss, nullptr, ourBuffer);

        uint8_t* originalOther = OriginalBlock(kSoundSize);
        uint8_t* ourOther = OursBlock(kSoundSize);
        std::vector<void*> origLoop;
        std::vector<void*> ourLoop;
        if (in.loopHasOther) {
            origLoop.push_back(originalOther);
            ourLoop.push_back(ourOther);
        }
        if (in.loopHasThis) {
            origLoop.push_back(original);
            ourLoop.push_back(ours);
        }
        if (!origLoop.empty()) {
            BuildOriginalList(originalMixer + kMixerLooping, origLoop);
            BuildOursList(ourMixer + kMixerLooping, ourLoop);
        }

        if (in.queueHasOther) {
            BuildOriginalList(ch.original + kChannelQueue, { originalOther });
            BuildOursList(ch.ours + kChannelQueue, { ourOther });
        }

        std::vector<uint8_t*> origVoices;
        std::vector<uint8_t*> ourVoices;
        for (const VoiceSpec& spec : in.voices) {
            uint8_t* targetOrig = MakeVoiceTarget(true, spec.channel, spec.playing, originalBuffer);
            uint8_t* targetOurs = MakeVoiceTarget(false, spec.channel, spec.playing, ourBuffer);
            origVoices.push_back(MakeVoice(true, targetOrig));
            ourVoices.push_back(MakeVoice(false, targetOurs));
        }
        std::vector<void*> origVoiceList(origVoices.begin(), origVoices.end());
        std::vector<void*> ourVoiceList(ourVoices.begin(), ourVoices.end());
        if (!origVoiceList.empty()) {
            BuildOriginalList(originalMixer + kMixerVoices, origVoiceList);
            BuildOursList(ourMixer + kMixerVoices, ourVoiceList);
        }

        ctx.SetInputs(PlayName(positional, in));
        g_log.clear();
        g_expectedSound = original;
        g_expectedMixer = originalMixer;
        g_expectedBuffer = originalBuffer;
        g_sideBuffer = originalBuffer;
        BOOL originalRc = 0;
        ctx.CallOriginal([&] {
            if (positional) {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*, int, int, int, BOOL)>(kPlayPosFn)(
                    original, nullptr, in.x, in.y, in.z, in.bReplay);
            } else {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*, BOOL)>(kPlayBoolFn)(
                    original, nullptr, in.bReplay);
            }
        });
        const std::string originalLog = JoinLog();

        g_log.clear();
        g_expectedSound = ours;
        g_expectedMixer = ourMixer;
        g_expectedBuffer = ourBuffer;
        g_sideBuffer = ourBuffer;
        const BOOL ourRc = positional ? reinterpret_cast<CSound*>(ours)->Play(in.x, in.y, in.z, in.bReplay)
                                      : reinterpret_cast<CSound*>(ours)->Play(in.bReplay);
        const std::string ourLog = JoinLog();

        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, DescribeSound(original, nullptr, originalBuffer), DescribeSound(ours, nullptr, ourBuffer));

        std::vector<std::pair<const void*, std::string>> origLoopLabels = {
            { original, "SOUND" }, { originalOther, "OTHER" }
        };
        std::vector<std::pair<const void*, std::string>> ourLoopLabels = {
            { ours, "SOUND" }, { ourOther, "OTHER" }
        };
        oracle::Compare(ctx, DescribeList(originalMixer + kMixerLooping, origLoopLabels),
            DescribeList(ourMixer + kMixerLooping, ourLoopLabels));
        oracle::Compare(ctx, DescribeList(ch.original + kChannelQueue, origLoopLabels),
            DescribeList(ch.ours + kChannelQueue, ourLoopLabels));

        std::vector<std::pair<const void*, std::string>> origVoiceLabels;
        std::vector<std::pair<const void*, std::string>> ourVoiceLabels;
        for (size_t i = 0; i < origVoices.size(); ++i) {
            origVoiceLabels.push_back({ origVoices[i], "V" + std::to_string(i) });
            ourVoiceLabels.push_back({ ourVoices[i], "V" + std::to_string(i) });
        }
        oracle::Compare(ctx, DescribeList(originalMixer + kMixerVoices, origVoiceLabels),
            DescribeList(ourMixer + kMixerVoices, ourVoiceLabels));
    }

    void PlayBoolCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origExclusive(kExclusivePlayFn, reinterpret_cast<const void*>(&ExclusivePlayStub));
        oracle_test::EntryPatch origQueue(kOrigUpdateQueue, reinterpret_cast<const void*>(&UpdateQueueStub));
        oracle_test::EntryPatch ourExclusive(addresses.exclusivePlay,
            reinterpret_cast<const void*>(&ExclusivePlayStub));
        oracle_test::EntryPatch ourQueue(addresses.updateQueue, reinterpret_cast<const void*>(&UpdateQueueStub));

        std::vector<PlayInput> inputs;
        auto add = [&](PlayInput in) { inputs.push_back(std::move(in)); };
        {
            PlayInput in;
            in.name = "fieldC0 bit0 clear";
            in.fieldC0 = 2;
            add(in);
        }
        {
            PlayInput in;
            in.name = "mixer off";
            in.mixerInit = 0;
            add(in);
        }
        {
            PlayInput in;
            in.name = "area mismatch";
            in.area = 5;
            in.activeArea = 6;
            add(in);
        }
        {
            PlayInput in;
            in.name = "area nonzero match";
            in.area = 5;
            in.activeArea = 5;
            in.soundPositioned = 1;
            add(in);
        }
        {
            PlayInput in;
            in.name = "area zero";
            in.area = 0;
            in.activeArea = 5;
            add(in);
        }
        for (int loop = 0; loop < 2; ++loop) {
            for (int hasThis = 0; hasThis < 2; ++hasThis) {
                for (int hasOther = 0; hasOther < 2; ++hasOther) {
                    PlayInput in;
                    in.name = "looping=" + std::to_string(loop) + " hasThis=" + std::to_string(hasThis) + " hasOther="
                        + std::to_string(hasOther);
                    in.looping = loop;
                    in.loopHasThis = hasThis != 0;
                    in.loopHasOther = hasOther != 0;
                    in.soundPositioned = 1;
                    add(in);
                }
            }
        }
        for (int replay = 0; replay < 2; ++replay) {
            for (int queue = 0; queue < 2; ++queue) {
                for (int exclusive = 0; exclusive < 2; ++exclusive) {
                    PlayInput in;
                    in.name = "type1 replay=" + std::to_string(replay) + " queue=" + std::to_string(queue)
                        + " exclusive=" + std::to_string(exclusive);
                    in.channelType = 1;
                    in.bReplay = replay != 0;
                    in.queueHasOther = queue != 0;
                    in.exclusiveResult = exclusive ? TRUE : FALSE;
                    add(in);
                }
            }
        }
        for (int voiceCase = 0; voiceCase < 7; ++voiceCase) {
            PlayInput in;
            in.name = "type2 voices case " + std::to_string(voiceCase);
            in.channelType = 2;
            in.channel = 3;
            in.bReplay = false;
            switch (voiceCase) {
            case 0:
                break;
            case 1:
                in.voices.push_back({ 0, true });
                break;
            case 2:
                in.voices.push_back({ 3, false });
                break;
            case 3:
                in.voices.push_back({ 3, true });
                break;
            case 4:
                in.voices.push_back({ 1, true });
                in.voices.push_back({ 3, true });
                break;
            case 5:
                in.voices.push_back({ 3, false });
                in.voices.push_back({ 3, false });
                break;
            case 6:
                in.voices.push_back({ 1, true });
                in.voices.push_back({ 2, true });
                break;
            }
            add(in);
        }
        for (int replay = 0; replay < 2; ++replay) {
            for (int voiceCase = 0; voiceCase < 6; ++voiceCase) {
                PlayInput in;
                in.name = "type3 replay=" + std::to_string(replay) + " voiceCase=" + std::to_string(voiceCase);
                in.channelType = 3;
                in.channel = 3;
                in.bReplay = replay != 0;
                switch (voiceCase) {
                case 0:
                    break;
                case 1:
                    in.voices.push_back({ 0, true });
                    break;
                case 2:
                    in.voices.push_back({ 3, true });
                    break;
                case 3:
                    in.voices.push_back({ 3, true });
                    in.voices.push_back({ 1, true });
                    in.voices.push_back({ 3, true });
                    break;
                case 4:
                    in.voices.push_back({ 2, true });
                    in.voices.push_back({ 3, false });
                    break;
                case 5:
                    in.voices.push_back({ 3, true });
                    in.voices.push_back({ 3, true });
                    break;
                }
                add(in);
            }
        }
        {
            PlayInput in;
            in.name = "type0 exclusive false";
            in.channelType = 0;
            in.exclusiveResult = FALSE;
            add(in);
        }
        {
            PlayInput in;
            in.name = "type0 exclusive true";
            in.channelType = 0;
            add(in);
        }

        for (const PlayInput& in : inputs) {
            RunPlayOne(ctx, false, in);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7A9DB0 CSound::Play(int, int, int, BOOL)

    void PlayPosCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origExclusive(kExclusivePlayFn, reinterpret_cast<const void*>(&ExclusivePlayStub));
        oracle_test::EntryPatch origQueue(kOrigUpdateQueue, reinterpret_cast<const void*>(&UpdateQueueStub));
        oracle_test::EntryPatch ourExclusive(addresses.exclusivePlay,
            reinterpret_cast<const void*>(&ExclusivePlayStub));
        oracle_test::EntryPatch ourQueue(addresses.updateQueue, reinterpret_cast<const void*>(&UpdateQueueStub));

        std::vector<PlayInput> inputs;
        auto add = [&](PlayInput in) { inputs.push_back(std::move(in)); };
        auto base = [] {
            PlayInput in;
            in.area = 5;
            in.activeArea = 5;
            in.mixerInit = 1;
            in.fieldC0 = 1;
            in.soundPositioned = 0;
            in.x = 10;
            in.y = 20;
            in.z = 30;
            in.range = 100;
            in.mixerX = 0;
            in.mixerY = 0;
            in.panRange = 100;
            return in;
        };
        {
            PlayInput in = base();
            in.name = "mixer off";
            in.mixerInit = 0;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "area zero";
            in.area = 0;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "area mismatch";
            in.activeArea = 6;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "basic inside";
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "buffer inside setpan";
            in.hasBuffer = true;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "listener x negative";
            in.mixerX = -1;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "negative x out of bounds";
            in.x = -1;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "negative y out of bounds";
            in.y = -1;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "negative range out of bounds";
            in.range = -10;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "range zero";
            in.range = 0;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "distance equal range";
            in.x = 100;
            in.y = 0;
            in.range = 100;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "distance outside range";
            in.x = 101;
            in.y = 0;
            in.range = 100;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "distance inside dy";
            in.x = 3;
            in.y = 4;
            in.range = 100;
            in.mixerX = 0;
            in.mixerY = 0;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "distance inside large range";
            in.x = 500;
            in.y = 500;
            in.range = 1000;
            in.mixerX = 0;
            in.mixerY = 0;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "negative dx pan";
            in.x = 10;
            in.y = 20;
            in.mixerX = 50;
            in.mixerY = 20;
            in.range = 100;
            in.panRange = 200;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "negative pan range";
            in.x = 10;
            in.y = 20;
            in.mixerX = 0;
            in.mixerY = 0;
            in.range = 100;
            in.panRange = -100;
            add(in);
        }
        {
            PlayInput in = base();
            in.name = "pan range 1";
            in.x = 10;
            in.y = 20;
            in.mixerX = 0;
            in.mixerY = 0;
            in.range = 100;
            in.panRange = 1;
            add(in);
        }
        for (int loop = 0; loop < 2; ++loop) {
            for (int hasThis = 0; hasThis < 2; ++hasThis) {
                PlayInput in = base();
                in.name = "looping=" + std::to_string(loop) + " hasThis=" + std::to_string(hasThis);
                in.looping = loop;
                in.loopHasThis = hasThis != 0;
                add(in);
            }
        }
        for (int replay = 0; replay < 2; ++replay) {
            for (int queue = 0; queue < 2; ++queue) {
                for (int exclusive = 0; exclusive < 2; ++exclusive) {
                    PlayInput in = base();
                    in.name = "type1 replay=" + std::to_string(replay) + " queue=" + std::to_string(queue)
                        + " exclusive=" + std::to_string(exclusive);
                    in.channelType = 1;
                    in.bReplay = replay != 0;
                    in.queueHasOther = queue != 0;
                    in.exclusiveResult = exclusive ? TRUE : FALSE;
                    add(in);
                }
            }
        }
        for (int voiceCase = 0; voiceCase < 6; ++voiceCase) {
            PlayInput in = base();
            in.name = "type2 voice case " + std::to_string(voiceCase);
            in.channelType = 2;
            in.channel = 3;
            switch (voiceCase) {
            case 0:
                break;
            case 1:
                in.voices.push_back({ 0, true });
                break;
            case 2:
                in.voices.push_back({ 3, false });
                break;
            case 3:
                in.voices.push_back({ 3, true });
                break;
            case 4:
                in.voices.push_back({ 1, true });
                in.voices.push_back({ 3, true });
                break;
            case 5:
                in.voices.push_back({ 3, false });
                in.voices.push_back({ 3, false });
                break;
            }
            add(in);
        }
        for (int voiceCase = 0; voiceCase < 5; ++voiceCase) {
            PlayInput in = base();
            in.name = "type3 voice case " + std::to_string(voiceCase);
            in.channelType = 3;
            in.channel = 3;
            switch (voiceCase) {
            case 0:
                break;
            case 1:
                in.voices.push_back({ 0, true });
                break;
            case 2:
                in.voices.push_back({ 3, true });
                break;
            case 3:
                in.voices.push_back({ 3, true });
                in.voices.push_back({ 1, true });
                in.voices.push_back({ 3, true });
                break;
            case 4:
                in.voices.push_back({ 3, false });
                in.voices.push_back({ 2, true });
                break;
            }
            add(in);
        }

        for (const PlayInput& in : inputs) {
            RunPlayOne(ctx, true, in);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AA110 CSound::ResetVolume

    struct ResetInput {
        int mixerInit = 1;
        bool hasBuffer = false;
        int volume = 100;
        int channelVol = 100;
        int looping = 0;
        int positioned = 0;
        int b3D = 0;
        uint32_t area = 0;
        int mixerX = 0;
        int mixerY = 0;
        int x = 0;
        int y = 0;
        int z = 0;
        int range = 100;
        int rangeVolume = 0;
        int pan = 0;
        int panRange = 100;
        bool waiting = false;
        std::string resRef = "TEST";
        LONG hrSetVolume = 0;
        LONG hrStop = 0;
        std::string name;
    };

    void ResetVolumeCase(CaseContext& ctx)
    {
        CaseFixture cf;
        InitSqrtTable(true);
        InitSqrtTable(false);
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origPlayBool(kPlayBoolFn, reinterpret_cast<const void*>(&PlayBoolStub));
        oracle_test::EntryPatch origPlayPos(kPlayPosFn, reinterpret_cast<const void*>(&PlayPosStub));
        oracle_test::EntryPatch origUpdate(kOrigUpdateSoundListVoid,
            reinterpret_cast<const void*>(&UpdateSoundListVoidStub));
        oracle_test::EntryPatch ourPlayBool(addresses.playBool, reinterpret_cast<const void*>(&PlayBoolStub));
        oracle_test::EntryPatch ourPlayPos(addresses.playPos, reinterpret_cast<const void*>(&PlayPosStub));
        oracle_test::EntryPatch ourUpdate(addresses.updateSoundListVoid,
            reinterpret_cast<const void*>(&UpdateSoundListVoidStub));

        std::vector<ResetInput> inputs;
        auto add = [&](ResetInput in) { inputs.push_back(std::move(in)); };
        {
            ResetInput in;
            in.name = "mixer off";
            in.mixerInit = 0;
            add(in);
        }
        {
            ResetInput in;
            in.name = "no buffer volume zero";
            in.volume = 0;
            add(in);
        }
        {
            ResetInput in;
            in.name = "no buffer negative volume";
            in.volume = -1;
            add(in);
        }
        {
            ResetInput in;
            in.name = "no buffer channel zero";
            in.channelVol = 0;
            add(in);
        }
        {
            ResetInput in;
            in.name = "no buffer not looping";
            in.volume = 50;
            in.looping = 0;
            add(in);
        }
        {
            ResetInput in;
            in.name = "no buffer play bool";
            in.volume = 50;
            in.looping = 1;
            in.positioned = 0;
            in.x = 11;
            in.y = 22;
            in.z = 33;
            add(in);
        }
        {
            ResetInput in;
            in.name = "no buffer play pos";
            in.volume = 50;
            in.looping = 1;
            in.positioned = 1;
            in.x = 11;
            in.y = 22;
            in.z = 33;
            add(in);
        }
        for (int which = 0; which < 6; ++which) {
            ResetInput in;
            in.hasBuffer = true;
            in.volume = 50;
            in.channelVol = 80;
            switch (which) {
            case 0:
                in.name = "buffer nonpositioned setvolume ok";
                in.positioned = 0;
                in.b3D = 0;
                break;
            case 1:
                in.name = "buffer nonpositioned setvolume positive fail";
                in.positioned = 0;
                in.b3D = 0;
                in.hrSetVolume = 1;
                break;
            case 2:
                in.name = "buffer nonpositioned setvolume negative fail";
                in.positioned = 0;
                in.b3D = 0;
                in.hrSetVolume = static_cast<LONG>(0x80004005);
                break;
            case 3:
                in.name = "buffer positioned 3d setvolume";
                in.positioned = 1;
                in.b3D = 1;
                break;
            case 4:
                in.name = "buffer nonpositioned b3d setvolume";
                in.positioned = 0;
                in.b3D = 1;
                break;
            case 5:
                in.name = "buffer positioned 3d setvolume fail";
                in.positioned = 1;
                in.b3D = 1;
                in.hrSetVolume = 1;
                break;
            }
            add(in);
        }
        {
            ResetInput in;
            in.name = "buffer volume zero waiting";
            in.hasBuffer = true;
            in.volume = 0;
            in.waiting = true;
            add(in);
        }
        {
            ResetInput in;
            in.name = "buffer volume zero not waiting";
            in.hasBuffer = true;
            in.volume = 0;
            in.waiting = false;
            add(in);
        }
        {
            ResetInput in;
            in.name = "buffer volume zero empty ref";
            in.hasBuffer = true;
            in.volume = 0;
            in.waiting = true;
            in.resRef = "";
            add(in);
        }
        {
            ResetInput in;
            in.name = "buffer channel zero stop fail positive";
            in.hasBuffer = true;
            in.channelVol = 0;
            in.waiting = true;
            in.hrStop = 1;
            add(in);
        }
        {
            ResetInput in;
            in.name = "buffer channel zero stop fail negative";
            in.hasBuffer = true;
            in.channelVol = 0;
            in.hrStop = static_cast<LONG>(0x80004005);
            add(in);
        }
        {
            ResetInput in;
            in.name = "positioned area zero";
            in.hasBuffer = true;
            in.positioned = 1;
            in.b3D = 0;
            in.area = 0;
            add(in);
        }
        {
            ResetInput in;
            in.name = "positioned listener negative";
            in.hasBuffer = true;
            in.positioned = 1;
            in.b3D = 0;
            in.area = 5;
            in.mixerX = -1;
            in.waiting = true;
            add(in);
        }
        {
            ResetInput in;
            in.name = "positioned listener negative empty ref";
            in.hasBuffer = true;
            in.positioned = 1;
            in.b3D = 0;
            in.area = 5;
            in.mixerX = -1;
            in.waiting = true;
            in.resRef = "";
            add(in);
        }
        auto positional = [](const char* name, int mixerX, int mixerY, int x, int y, int range, int panRange) {
            ResetInput in;
            in.name = name;
            in.hasBuffer = true;
            in.positioned = 1;
            in.b3D = 0;
            in.area = 5;
            in.mixerX = mixerX;
            in.mixerY = mixerY;
            in.x = x;
            in.y = y;
            in.z = 0;
            in.range = range;
            in.panRange = panRange;
            return in;
        };
        add(positional("positioned origin", 0, 0, 0, 0, 100, 100));
        add(positional("positioned dx50", 0, 0, 50, 0, 100, 200));
        add(positional("positioned dy3", 0, 0, 0, 3, 100, 100));
        add(positional("positioned dy4 dx3", 0, 0, 3, 4, 100, 100));
        add(positional("positioned boundary", 0, 0, 100, 0, 100, 100));
        add(positional("positioned outside", 0, 0, 101, 0, 100, 100));
        add(positional("positioned outside waiting", 0, 0, 101, 0, 100, 100));
        add(positional("positioned negative dx", 50, 20, 10, 20, 100, 200));
        add(positional("positioned negative pan range", 0, 0, 10, 20, 100, -100));
        add(positional("positioned pan range 1", 0, 0, 10, 20, 100, 1));
        add(positional("positioned large range 500", 0, 0, 250, 250, 500, 100));
        add(positional("positioned large range 1000", 0, 0, 500, 500, 1000, 100));
        add(positional("positioned range 700", 0, 0, 350, 350, 700, 100));
        add(positional("positioned range 0", 0, 0, 1, 1, 0, 100));
        {
            ResetInput in = positional("positioned outside waiting member", 0, 0, 101, 0, 100, 100);
            in.waiting = true;
            add(in);
        }
        {
            ResetInput in = positional("positioned origin waiting member", 0, 0, 0, 0, 100, 100);
            in.waiting = true;
            add(in);
        }
        {
            ResetInput in = positional("positioned setvolume fail", 0, 0, 50, 0, 100, 200);
            in.hrSetVolume = 1;
            add(in);
        }
        {
            ResetInput in = positional("positioned setvolume fail negative", 0, 0, 50, 0, 100, 200);
            in.hrSetVolume = static_cast<LONG>(0x80004005);
            add(in);
        }

        for (const ResetInput& in : inputs) {
            ResetCfg();
            g_cfg.hrSetVolume = in.hrSetVolume;
            g_cfg.hrStop = in.hrStop;
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.initialized = in.mixerInit;
            ms.maxChannels = 0;
            ms.x = in.mixerX;
            ms.y = in.mixerY;
            ms.panRange = in.panRange;
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            ChannelPair ch = MakeChannelPair();
            SetChannelFields(ch.original, 0, in.channelVol, 100);
            SetChannelFields(ch.ours, 0, in.channelVol, 100);
            SetChannels(originalMixer, ourMixer, { ch.original }, { ch.ours });
            SetMixerStatics(originalMixer, ourMixer);

            void* originalBuffer = BufferFor(true);
            void* ourBuffer = BufferFor(false);
            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            SoundState ss;
            ss.hasBuffer = in.hasBuffer;
            ss.resRef = in.resRef;
            ss.positioned = in.positioned;
            ss.b3DPositioning = in.b3D;
            ss.volume = in.volume;
            ss.channel = 0;
            ss.looping = in.looping;
            ss.area = in.area;
            ss.x = in.x;
            ss.y = in.y;
            ss.z = in.z;
            ss.range = in.range;
            ss.rangeVolume = in.rangeVolume;
            ss.pan = in.pan;
            ApplySound(original, ss, nullptr, originalBuffer);
            ApplySound(ours, ss, nullptr, ourBuffer);
            if (in.waiting) {
                BuildOriginalList(originalMixer + kMixerWaiting, { original });
                BuildOursList(ourMixer + kMixerWaiting, { ours });
            }

            ctx.SetInputs(in.name);
            g_log.clear();
            g_expectedSound = original;
            g_expectedMixer = originalMixer;
            g_expectedBuffer = originalBuffer;
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*)>(kResetVolumeFn)(original, nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            g_expectedSound = ours;
            g_expectedMixer = ourMixer;
            g_expectedBuffer = ourBuffer;
            const BOOL ourRc = reinterpret_cast<CSound*>(ours)->ResetVolume();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, DescribeSound(original, nullptr, originalBuffer),
                DescribeSound(ours, nullptr, ourBuffer));
            oracle::Compare(ctx, DescribeList(originalMixer + kMixerWaiting, { { original, "SOUND" } }),
                DescribeList(ourMixer + kMixerWaiting, { { ours, "SOUND" } }));
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AA910 CSound::Stop

    struct StopInput {
        int mixerInit = 1;
        int looping = 0;
        bool loopHasThis = false;
        bool loopHasOther = false;
        bool hasBuffer = false;
        LONG hrStop = 0;
        bool waiting = false;
        bool resRefEmpty = false;
        std::string name;
    };

    void StopCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch origUpdate(kOrigUpdateSoundListVoid,
            reinterpret_cast<const void*>(&UpdateSoundListVoidStub));
        oracle_test::EntryPatch ourUpdate(addresses.updateSoundListVoid,
            reinterpret_cast<const void*>(&UpdateSoundListVoidStub));

        std::vector<StopInput> inputs;
        for (int mixerInit = 0; mixerInit < 2; ++mixerInit) {
            for (int looping = 0; looping < 2; ++looping) {
                for (int hasThis = 0; hasThis < 2; ++hasThis) {
                    for (int hasOther = 0; hasOther < 2; ++hasOther) {
                        StopInput in;
                        in.mixerInit = mixerInit;
                        in.looping = looping;
                        in.loopHasThis = hasThis != 0;
                        in.loopHasOther = hasOther != 0;
                        in.name = "init=" + std::to_string(mixerInit) + " loop=" + std::to_string(looping)
                            + " this=" + std::to_string(hasThis) + " other=" + std::to_string(hasOther);
                        inputs.push_back(in);
                    }
                }
            }
        }
        for (int which = 0; which < 8; ++which) {
            StopInput in;
            in.mixerInit = 1;
            in.looping = 0;
            in.hasBuffer = true;
            switch (which) {
            case 0:
                in.name = "buffer stop ok";
                break;
            case 1:
                in.name = "buffer stop positive fail";
                in.hrStop = 1;
                break;
            case 2:
                in.name = "buffer stop negative fail";
                in.hrStop = static_cast<LONG>(0x80004005);
                break;
            case 3:
                in.name = "waiting buffer stop ok";
                in.waiting = true;
                break;
            case 4:
                in.name = "waiting buffer stop fail";
                in.waiting = true;
                in.hrStop = 1;
                break;
            case 5:
                in.name = "waiting empty ref buffer";
                in.waiting = true;
                in.resRefEmpty = true;
                break;
            case 6:
                in.name = "waiting no buffer";
                in.waiting = true;
                in.hasBuffer = false;
                break;
            case 7:
                in.name = "waiting and looping";
                in.waiting = true;
                in.looping = 1;
                in.loopHasThis = true;
                in.hasBuffer = true;
                break;
            }
            inputs.push_back(in);
        }

        for (const StopInput& in : inputs) {
            ResetCfg();
            g_cfg.hrStop = in.hrStop;
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.initialized = in.mixerInit;
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);
            SetMixerStatics(originalMixer, ourMixer);

            void* originalBuffer = BufferFor(true);
            void* ourBuffer = BufferFor(false);
            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            uint8_t* originalOther = OriginalBlock(kSoundSize);
            uint8_t* ourOther = OursBlock(kSoundSize);
            SoundState ss;
            ss.resRef = in.resRefEmpty ? "" : "TEST";
            ss.looping = in.looping;
            ss.hasBuffer = in.hasBuffer;
            ApplySound(original, ss, nullptr, originalBuffer);
            ApplySound(ours, ss, nullptr, ourBuffer);
            std::vector<void*> origLoop;
            std::vector<void*> ourLoop;
            if (in.loopHasOther) {
                origLoop.push_back(originalOther);
                ourLoop.push_back(ourOther);
            }
            if (in.loopHasThis) {
                origLoop.push_back(original);
                ourLoop.push_back(ours);
            }
            if (!origLoop.empty()) {
                BuildOriginalList(originalMixer + kMixerLooping, origLoop);
                BuildOursList(ourMixer + kMixerLooping, ourLoop);
            }
            if (in.waiting) {
                BuildOriginalList(originalMixer + kMixerWaiting, { original });
                BuildOursList(ourMixer + kMixerWaiting, { ours });
            }

            ctx.SetInputs(in.name);
            g_log.clear();
            g_expectedSound = original;
            g_expectedMixer = originalMixer;
            g_expectedBuffer = originalBuffer;
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*)>(kStopFn)(original, nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            g_expectedSound = ours;
            g_expectedMixer = ourMixer;
            g_expectedBuffer = ourBuffer;
            const BOOL ourRc = reinterpret_cast<CSound*>(ours)->Stop();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, DescribeSound(original, nullptr, originalBuffer),
                DescribeSound(ours, nullptr, ourBuffer));
            oracle::Compare(ctx, DescribeList(originalMixer + kMixerLooping, { { original, "SOUND" }, { originalOther, "OTHER" } }),
                DescribeList(ourMixer + kMixerLooping, { { ours, "SOUND" }, { ourOther, "OTHER" } }));
            oracle::Compare(ctx, DescribeList(originalMixer + kMixerWaiting, { { original, "SOUND" } }),
                DescribeList(ourMixer + kMixerWaiting, { { ours, "SOUND" } }));
            oracle::Compare(ctx, MixerInt(originalMixer, kMixerInLoopingUpdate),
                MixerInt(ourMixer, kMixerInLoopingUpdate));
        }
    }

} // namespace
ORACLE_CASE("sound_play/exclusive_play", ExclusivePlayCase);
ORACLE_CASE("sound_play/exclusive_stop", ExclusiveStopCase);
ORACLE_CASE("sound_play/play_bool", PlayBoolCase);
ORACLE_CASE("sound_play/play_pos", PlayPosCase);
ORACLE_CASE("sound_play/reset_volume", ResetVolumeCase);
ORACLE_CASE("sound_play/stop", StopCase);
} // namespace sfx
