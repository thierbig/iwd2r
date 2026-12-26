// The ten small CSound bodies of issue #338 batch 11: the constructors, the
// status getters, SetFireForget, GetPlayTime, SetChannel, SetCoordinates,
// SetPriority and SetVolume.
//
// Rows:
//   0x7A8BB0 CSound::CSound
//   0x7A8C90 CSound::CSound(CResRef, int, int, int, int, BOOL)
//   0x7A8F60 CSound::SetFireForget
//   0x7A9A20 CSound::GetPlayTime
//   0x7A9AB0 CSound::GetStatus
//   0x7A9AE0 CSound::IsSoundPlaying
//   0x7AA4B0 CSound::SetChannel
//   0x7AA5E0 CSound::SetCoordinates
//   0x7AA6C0 CSound::SetPriority
//   0x7AA730 CSound::SetVolume
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDimmKeyTable.h"
#include "CResWave.h"
#include "CSound.h"
#include "CSoundChannel.h"
#include "CSoundMixer.h"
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

    __declspec(noinline) void ProbeUpdateSoundPositions(CSoundMixer* self)
    {
        self->UpdateSoundPositions();
        g_probeSink = 1;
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

    struct OurAddresses {
        uintptr_t updateSoundPositions;
        uintptr_t playBool;
        uintptr_t playPos;
        uintptr_t updateSoundListVoid;
        uintptr_t resDemand;
        uintptr_t resRelease;
    };

    const OurAddresses& GetOurAddresses()
    {
        static const OurAddresses addresses = [] {
            OurAddresses a {};
            a.updateSoundPositions = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeUpdateSoundPositions));
            a.playBool = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbePlayBool));
            a.playPos = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbePlayPos));
            a.updateSoundListVoid = oracle_test::ResolveProbeCall(
                reinterpret_cast<const void*>(&ProbeUpdateSoundListVoid));
            a.resDemand = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeResDemand));
            a.resRelease = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeResRelease));
            if (a.updateSoundPositions == 0 || a.playBool == 0 || a.playPos == 0 || a.updateSoundListVoid == 0
                || a.resDemand == 0 || a.resRelease == 0) {
                throw std::runtime_error("sound_small: could not resolve our hook addresses");
            }
            return a;
        }();
        return addresses;
    }

    std::string StaticState(bool original, const CaseFixture& cf)
    {
        const uint32_t expected = Ptr32((original ? cf.originalChitin : cf.ourChitin) + 0x3C8);
        const uint32_t actual = original
            ? Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalSoundMixer), 0)
            : Ptr32(CSound::m_pSoundMixer);
        return "mixerStatic=" + std::string(actual == expected ? "chitin+3c8" : Hex32(actual));
    }

    // ---------------------------------------------------------------------------
    // 0x7A8BB0 CSound::CSound

    void CtorDefaultCase(CaseContext& ctx)
    {
        CaseFixture cf;
        ResetCfg();
        ctx.SetInputs("default ctor on 0xAA-filled storage");

        uint8_t* original = OriginalBlock(kSoundSize);
        std::memset(original, 0xAA, kSoundSize);
        ctx.CallOriginal([&] {
            reinterpret_cast<void(__fastcall*)(void*, void*)>(kCtorDefault)(original, nullptr);
        });

        auto* oursStorage = new uint8_t[sizeof(CSound)]();
        std::memset(oursStorage, 0xAA, sizeof(CSound));
        auto* ours = new (oursStorage) CSound();
        (void)ours;

        const std::string originalState = DescribeSound(original, nullptr, nullptr) + " " + StaticState(true, cf);
        const std::string ourState = DescribeSound(oursStorage, nullptr, nullptr) + " " + StaticState(false, cf);
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalState, ourState);
    }

    // ---------------------------------------------------------------------------
    // 0x7A8C90 CSound::CSound(CResRef, int nRange, int nChannel, int nLooping,
    //                         int nPriority, BOOL bPositionedSound)

    struct CtorParamsInput {
        std::string resRef;
        bool tableHasRef = true;
        int nRange = 768;
        int nChannel = 0;
        int nLooping = 0;
        int nPriority = 100;
        int nPositioned = 0;
        std::string name;
    };

    void CtorParamsCase(CaseContext& ctx)
    {
        CaseFixture cf;
        auto* ourChitin = reinterpret_cast<CChitin*>(cf.ourChitin);
        uint8_t* originalEntries = OriginalBlock(kKeyEntries * kKeyEntrySize);
        uint8_t* table = cf.originalChitin + kChitinKeyTable;
        Put<int32_t>(table, 0xC, static_cast<int32_t>(kKeyEntries));
        Put<uint32_t>(table, 0x10, Ptr32(originalEntries));
        auto* ourEntries = new CDimmKeyTableEntry[kKeyEntries]();
        ourChitin->cDimm.m_cKeyTable.m_nEntries = static_cast<int>(kKeyEntries);
        ourChitin->cDimm.m_cKeyTable.m_pEntries = ourEntries;

        uint8_t* originalPrepared = OriginalBlock(kResSize);
        uint8_t* ourPrepared = OursBlock(kResSize);

        std::vector<CtorParamsInput> inputs;
        auto add = [&](const char* name, const char* res, bool hasRef, int range, int channel, int looping, int priority,
                       int positioned) {
            CtorParamsInput in;
            in.name = name;
            in.resRef = res;
            in.tableHasRef = hasRef;
            in.nRange = range;
            in.nChannel = channel;
            in.nLooping = looping;
            in.nPriority = priority;
            in.nPositioned = positioned;
            inputs.push_back(in);
        };
        add("empty resref", "", true, 768, 0, 0, 100, 0);
        add("found default", "TEST", true, 768, 0, 0, 100, 0);
        add("found positioned", "TEST", true, 768, 0, 1, 100, 1);
        add("found lowercase", "test", true, 768, 0, 0, 100, 0);
        add("found eight chars", "ABCDEFGH", true, 768, 0, 0, 100, 0);
        add("missing ref", "TEST", false, 768, 0, 0, 100, 0);
        add("missing lowercase", "test", false, 768, 0, 0, 100, 0);
        add("range 0", "TEST", true, 0, 0, 0, 100, 0);
        add("range -1", "TEST", true, -1, 0, 0, 100, 0);
        add("range 1", "TEST", true, 1, 5, 1, -1, 1);
        add("range large", "TEST", true, 100000, 16, 2, 0x7FFFFFFF, 0);
        add("channel 21", "TEST", true, 768, 21, 0, 0, 0);
        add("looping -1", "TEST", true, 768, 0, -1, 123456, 0);
        add("priority -5", "TEST", true, 768, 1, 0, -5, 0);

        for (const CtorParamsInput& in : inputs) {
            ResetCfg();
            const CResRef resRef(in.resRef.c_str());
            const uint8_t* resBytes = resRef.GetResRef();
            const uint32_t lo = Get<uint32_t>(resBytes, 0);
            const uint32_t hi = Get<uint32_t>(resBytes, 4);
            const std::string key = in.tableHasRef && in.resRef.size() > 0
                ? std::string(reinterpret_cast<const char*>(resBytes), 8)
                : std::string("ZZZZZZZZ");
            const CResRef keyRef(key.c_str());

            Put<uint32_t>(originalPrepared, kResField44, 1);
            Put<uint32_t>(originalPrepared, kResId, kResIdSkip);
            Put<uint32_t>(ourPrepared, kResField44, 1);
            Put<uint32_t>(ourPrepared, kResId, kResIdSkip);
            for (size_t i = 0; i < kKeyEntries; ++i) {
                uint8_t* entry = originalEntries + i * kKeyEntrySize;
                std::memcpy(entry, keyRef.GetResRef(), 8);
                Put<uint32_t>(entry, kKeyEntryPRes, Ptr32(originalPrepared));
                Put<uint32_t>(entry, kKeyEntryId, kResIdSkip);
                Put<uint16_t>(entry, kKeyEntryField10, 0);
                Put<uint16_t>(entry, kKeyEntryResType, kWaveResType);
                Put<uint32_t>(entry, kKeyEntryUpdated, 0);

                CDimmKeyTableEntry& oursEntry = ourEntries[i];
                oursEntry.resRef = keyRef;
                oursEntry.pRes = reinterpret_cast<CRes*>(ourPrepared);
                oursEntry.nID = static_cast<RESID>(kResIdSkip);
                oursEntry.field_10 = 0;
                oursEntry.nResType = kWaveResType;
                oursEntry.bUpdated = 0;
            }

            ctx.SetInputs(in.name + " res=\"" + in.resRef + "\" range=" + std::to_string(in.nRange)
                + " channel=" + std::to_string(in.nChannel) + " looping=" + std::to_string(in.nLooping)
                + " priority=" + std::to_string(in.nPriority) + " positioned=" + std::to_string(in.nPositioned));

            uint8_t* original = OriginalBlock(kSoundSize);
            std::memset(original, 0xAA, kSoundSize);
            ctx.CallOriginal([&] {
                reinterpret_cast<void(__fastcall*)(void*, void*, uint32_t, uint32_t, int, int, int, int, BOOL)>(
                    kCtorParams)(original, nullptr, lo, hi, in.nRange, in.nChannel, in.nLooping, in.nPriority,
                    in.nPositioned);
            });

            auto* ourStorage = OursBlock(kSoundSize);
            std::memset(ourStorage, 0xAA, kSoundSize);
            new (ourStorage) CSound(resRef, in.nRange, in.nChannel, in.nLooping, in.nPriority, in.nPositioned);

            const std::string originalState = DescribeSound(original, originalPrepared, nullptr) + " prepared.field44="
                + std::to_string(Get<uint32_t>(originalPrepared, kResField44)) + " " + StaticState(true, cf);
            const std::string ourState = DescribeSound(ourStorage, ourPrepared, nullptr) + " prepared.field44="
                + std::to_string(Get<uint32_t>(ourPrepared, kResField44)) + " " + StaticState(false, cf);
            ctx.CountInputs(1);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7A8F60 CSound::SetFireForget

    struct FireForgetInput {
        int mixerInit;
        int looping;
        int bNew;
        int channelType;
        int channel;
        std::string name;
    };

    void SetFireForgetCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<FireForgetInput> inputs;
        for (int mixerInit : { 0, 1 }) {
            for (int looping : { 0, 1, -1 }) {
                for (int bNew : { 0, 1, 2 }) {
                    for (int type : { 0, 1, 2, 3 }) {
                        FireForgetInput in;
                        in.mixerInit = mixerInit;
                        in.looping = looping;
                        in.bNew = bNew;
                        in.channelType = type;
                        in.channel = 0;
                        char buf[128];
                        std::snprintf(buf, sizeof(buf), "init=%d looping=%d new=%d type=%d ch=0", mixerInit, looping,
                            bNew, type);
                        in.name = buf;
                        inputs.push_back(in);
                    }
                }
            }
        }
        {
            FireForgetInput in;
            in.mixerInit = 1;
            in.looping = 0;
            in.bNew = 1;
            in.channelType = 1;
            in.channel = 5;
            in.name = "init=1 looping=0 new=1 type=1 ch=5 out-of-range";
            inputs.push_back(in);
        }

        for (const FireForgetInput& in : inputs) {
            ResetCfg();
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.initialized = in.mixerInit;
            ms.maxChannels = 4;
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);

            std::vector<uint8_t*> origChannels;
            std::vector<uint8_t*> ourChannels;
            for (int i = 0; i < 5; ++i) {
                ChannelPair ch = MakeChannelPair();
                SetChannelFields(ch.original, in.channelType, 100, 100);
                SetChannelFields(ch.ours, in.channelType, 100, 100);
                origChannels.push_back(ch.original);
                ourChannels.push_back(ch.ours);
            }
            SetChannels(originalMixer, ourMixer, origChannels, ourChannels);
            SetMixerStatics(originalMixer, ourMixer);

            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            SoundState ss;
            ss.looping = in.looping;
            ss.channel = in.channel;
            ss.fireForget = 0x11;
            ApplySound(original, ss, nullptr, nullptr);
            ApplySound(ours, ss, nullptr, nullptr);

            ctx.SetInputs(in.name);
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*, BOOL)>(kSetFireForget)(
                    original, nullptr, in.bNew);
            });
            const BOOL ourRc = reinterpret_cast<CSound*>(ours)->SetFireForget(in.bNew);
            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, DescribeSound(original, nullptr, nullptr), DescribeSound(ours, nullptr, nullptr));
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7A9A20 CSound::GetPlayTime

    struct PlayTimeInput {
        bool hasPRes;
        bool demandNull;
        uint32_t size;
        uint32_t avg;
        std::string name;
    };

    void GetPlayTimeCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        WAVEFORMATEX wave = {};
        wave.wFormatTag = WAVE_FORMAT_PCM;
        wave.nChannels = 1;
        wave.nSamplesPerSec = 22050;
        wave.nBlockAlign = 2;
        wave.wBitsPerSample = 16;

        std::vector<PlayTimeInput> inputs;
        auto add = [&](const char* name, bool hasPRes, bool demandNull, uint32_t size, uint32_t avg) {
            PlayTimeInput in;
            in.name = name;
            in.hasPRes = hasPRes;
            in.demandNull = demandNull;
            in.size = size;
            in.avg = avg;
            inputs.push_back(in);
        };
        add("no pRes", false, false, 0, 1000);
        add("demand null", true, true, 100, 1000);
        add("zero size", true, false, 0, 1000);
        add("one byte", true, false, 1, 1);
        add("999 bytes", true, false, 999, 1000);
        add("threshold-1", true, false, 4294966, 1);
        add("threshold", true, false, 4294967, 1);
        add("threshold+1", true, false, 4294968, 1);
        add("100k/44100", true, false, 100000, 44100);
        add("threshold-1/44100", true, false, 4294966, 44100);
        add("threshold/44100", true, false, 4294967, 44100);
        add("threshold+1/44100", true, false, 4294968, 44100);
        add("max size avg 1", true, false, 0xFFFFFFFFu, 1);
        add("max size avg max", true, false, 0xFFFFFFFFu, 0xFFFFFFFFu);
        add("odd size avg 7", true, false, 1234567, 7);

        oracle_test::EntryPatch originalDemand(kOrigResWaveDemand, reinterpret_cast<const void*>(&ResDemandStub));
        oracle_test::EntryPatch originalRelease(kOrigResWaveRelease, reinterpret_cast<const void*>(&ResReleaseStub));
        oracle_test::EntryPatch ourDemand(addresses.resDemand, reinterpret_cast<const void*>(&ResDemandStub));
        oracle_test::EntryPatch ourRelease(addresses.resRelease, reinterpret_cast<const void*>(&ResReleaseStub));

        for (const PlayTimeInput& in : inputs) {
            ResetCfg();
            g_cfg.demandNull = in.demandNull;
            wave.nAvgBytesPerSec = in.avg;

            uint8_t* originalPRes = nullptr;
            uint8_t* ourPRes = nullptr;
            if (in.hasPRes) {
                originalPRes = OriginalBlock(kResSize);
                InitFakePRes(originalPRes, MakeOriginalResVtable());
                ourPRes = reinterpret_cast<uint8_t*>(new FakeResWave());
                Put<int32_t>(originalPRes, kResParsed, 1);
                Put<uint32_t>(originalPRes, kResWaveNormalSize, in.size);
                Put<uint32_t>(originalPRes, kResWaveFormat, Ptr32(&wave));
                Put<int32_t>(ourPRes, kResParsed, 1);
                Put<uint32_t>(ourPRes, kResWaveNormalSize, in.size);
                Put<uint32_t>(ourPRes, kResWaveFormat, Ptr32(&wave));
            }

            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            SoundState ss;
            ss.hasPRes = in.hasPRes;
            ss.resRef = "TEST";
            ApplySound(original, ss, originalPRes, nullptr);
            ApplySound(ours, ss, ourPRes, nullptr);

            ctx.SetInputs(in.name + " size=" + std::to_string(in.size) + " avg=" + std::to_string(in.avg));
            g_log.clear();
            g_expectedPRes = originalPRes;
            DWORD originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<DWORD(__fastcall*)(void*, void*)>(kGetPlayTime)(original, nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            g_expectedPRes = ourPRes;
            const DWORD ourRc = reinterpret_cast<CSound*>(ours)->GetPlayTime();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<uint32_t>(originalRc), static_cast<uint32_t>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, DescribeSound(original, originalPRes, nullptr),
                DescribeSound(ours, ourPRes, nullptr));
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7A9AB0 CSound::GetStatus and 0x7A9AE0 CSound::IsSoundPlaying

    struct BufferStatusInput {
        bool hasBuffer;
        uint32_t status;
        std::string name;
    };

    std::vector<BufferStatusInput> BufferStatusInputs()
    {
        std::vector<BufferStatusInput> inputs;
        inputs.push_back({ false, 0, "no buffer" });
        for (uint32_t status : { 0u, 1u, 2u, 3u, 4u, 0x80000000u, 0x80000001u, 0xFFFFFFFFu }) {
            char buf[64];
            std::snprintf(buf, sizeof(buf), "buffer status 0x%X", status);
            inputs.push_back({ true, status, buf });
        }
        return inputs;
    }

    void GetStatusCase(CaseContext& ctx)
    {
        CaseFixture cf;
        void* originalBuffer = BufferFor(true);
        void* ourBuffer = BufferFor(false);
        for (const BufferStatusInput& in : BufferStatusInputs()) {
            ResetCfg();
            g_cfg.bufferStatus = in.status;
            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            SoundState ss;
            ss.hasBuffer = in.hasBuffer;
            ApplySound(original, ss, nullptr, originalBuffer);
            ApplySound(ours, ss, nullptr, ourBuffer);

            ctx.SetInputs(in.name);
            g_log.clear();
            g_expectedBuffer = originalBuffer;
            DWORD originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<DWORD(__fastcall*)(void*, void*)>(kGetStatusFn)(original, nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            g_expectedBuffer = ourBuffer;
            const DWORD ourRc = reinterpret_cast<CSound*>(ours)->GetStatus();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<uint32_t>(originalRc), static_cast<uint32_t>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
        }
    }

    void IsSoundPlayingCase(CaseContext& ctx)
    {
        CaseFixture cf;
        void* originalBuffer = BufferFor(true);
        void* ourBuffer = BufferFor(false);
        for (const BufferStatusInput& in : BufferStatusInputs()) {
            ResetCfg();
            g_cfg.bufferStatus = in.status;
            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            SoundState ss;
            ss.hasBuffer = in.hasBuffer;
            ApplySound(original, ss, nullptr, originalBuffer);
            ApplySound(ours, ss, nullptr, ourBuffer);

            ctx.SetInputs(in.name);
            g_log.clear();
            g_expectedBuffer = originalBuffer;
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*)>(kIsSoundPlayingFn)(original, nullptr);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            g_expectedBuffer = ourBuffer;
            const BOOL ourRc = reinterpret_cast<CSound*>(ours)->IsSoundPlaying();
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AA4B0 CSound::SetChannel

    struct SetChannelInput {
        int mixerInit;
        int fireForget;
        int newChannel;
        int channelType;
        int channelCount;
        int initialChannel;
        int32_t initialPriority;
        uint32_t area;
        std::string name;
    };

    void SetChannelCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<SetChannelInput> inputs;
        auto add = [&](const char* name, int mixerInit, int fireForget, int newChannel, int channelType, int channelCount,
                       int initialChannel, int32_t initialPriority, uint32_t area) {
            SetChannelInput in;
            in.name = name;
            in.mixerInit = mixerInit;
            in.fireForget = fireForget;
            in.newChannel = newChannel;
            in.channelType = channelType;
            in.channelCount = channelCount;
            in.initialChannel = initialChannel;
            in.initialPriority = initialPriority;
            in.area = area;
            inputs.push_back(in);
        };
        add("mixer off", 0, 0, 1, 0, 16, 9, 0x12345678, 0x11111111);
        add("mixer off fire-forget", 0, 1, 1, 1, 16, 9, 0x12345678, 0x11111111);
        add("in range type0", 1, 0, 1, 0, 16, 9, 0x12345678, 0);
        add("in range type1 no ff", 1, 0, 1, 1, 16, 9, 0x12345678, 0);
        add("in range type2 no ff", 1, 0, 2, 2, 16, 9, 0x12345678, 0xDEADBEEF);
        add("in range type3 no ff", 1, 0, 3, 3, 16, 9, 0x12345678, 0xDEADBEEF);
        add("in range type1 ff", 1, 1, 1, 1, 16, 9, 0x12345678, 0xDEADBEEF);
        add("in range type0 ff", 1, 1, 1, 0, 16, 9, 0x12345678, 0xDEADBEEF);
        add("in range type2 ff", 1, 1, 1, 2, 16, 9, 0x12345678, 0xDEADBEEF);
        add("in range type3 ff", 1, 1, 1, 3, 16, 9, 0x12345678, 0xDEADBEEF);
        add("channel -1 clamp", 1, 0, -1, 0, 16, 9, 100, 0);
        add("channel -2 clamp", 1, 0, -2, 0, 4, 9, 100, 0);
        add("channel at max", 1, 0, 4, 0, 16, 9, 100, 0);
        add("channel high", 1, 0, 5, 0, 4, 9, 100, 0);
        add("clamp count 1", 1, 0, 4, 0, 1, 9, 100, 0);
        add("clamp count 0", 1, 0, 4, 0, 0, 9, 100, 0);
        add("clamp count 255", 1, 0, 4, 0, 255, 9, 100, 0);
        add("clamp ff type1", 1, 1, -1, 1, 16, 9, 0x12345678, 0);
        add("clamp ff type0", 1, 1, -1, 0, 16, 9, 0x12345678, 0);
        add("negative priority ff", 1, 1, 1, 1, 16, 9, -777, 0);
        add("negative priority no ff", 1, 0, 1, 0, 16, 9, -777, 0);
        add("count 4 type1 ff", 1, 1, 2, 1, 4, 0, 0x12345678, 0);
        add("count 21 type3 no ff", 1, 0, 15, 3, 21, 0, 0, 5);

        for (const SetChannelInput& in : inputs) {
            ResetCfg();
            g_cfg.channelCount = static_cast<uint8_t>(in.channelCount);
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.initialized = in.mixerInit;
            ms.maxChannels = 4;
            ApplyMixer(originalMixer, ms);
            ApplyMixer(ourMixer, ms);
            std::vector<uint8_t*> origChannels;
            std::vector<uint8_t*> ourChannels;
            for (int i = 0; i < 5; ++i) {
                ChannelPair ch = MakeChannelPair();
                SetChannelFields(ch.original, in.channelType, 100, 100);
                SetChannelFields(ch.ours, in.channelType, 100, 100);
                origChannels.push_back(ch.original);
                ourChannels.push_back(ch.ours);
            }
            SetChannels(originalMixer, ourMixer, origChannels, ourChannels);
            SetMixerStatics(originalMixer, ourMixer);

            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            SoundState ss;
            ss.fireForget = in.fireForget;
            ss.channel = in.initialChannel;
            ss.priority = in.initialPriority;
            ApplySound(original, ss, nullptr, nullptr);
            ApplySound(ours, ss, nullptr, nullptr);

            ctx.SetInputs(in.name);
            g_log.clear();
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*, int, DWORD_PTR)>(kSetChannelFn)(
                    original, nullptr, in.newChannel, static_cast<DWORD_PTR>(in.area));
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            const BOOL ourRc = reinterpret_cast<CSound*>(ours)->SetChannel(in.newChannel,
                static_cast<DWORD_PTR>(in.area));
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, DescribeSound(original, nullptr, nullptr), DescribeSound(ours, nullptr, nullptr));
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AA5E0 CSound::SetCoordinates

    struct CoordinatesInput {
        int mixerInit;
        int positioned;
        int b3D;
        bool hasBuffer;
        uint32_t status;
        bool qi3D;
        int x;
        int y;
        int z;
        std::string name;
    };

    void SetCoordinatesCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalPatch(kOrigUpdateSoundPositions,
            reinterpret_cast<const void*>(&UpdateSoundPositionsStub));
        oracle_test::EntryPatch ourPatch(addresses.updateSoundPositions,
            reinterpret_cast<const void*>(&UpdateSoundPositionsStub));

        std::vector<CoordinatesInput> inputs;
        auto add = [&](const char* name, int mixerInit, int positioned, int b3D, bool hasBuffer, uint32_t status,
                       bool qi, int x, int y, int z) {
            CoordinatesInput in;
            in.name = name;
            in.mixerInit = mixerInit;
            in.positioned = positioned;
            in.b3D = b3D;
            in.hasBuffer = hasBuffer;
            in.status = status;
            in.qi3D = qi;
            in.x = x;
            in.y = y;
            in.z = z;
            inputs.push_back(in);
        };
        add("plain mixer on", 1, 0, 0, false, 0, true, 10, 20, 30);
        add("plain mixer off", 0, 0, 0, false, 0, true, 10, 20, 30);
        add("positioned no 3d", 1, 1, 0, true, 0, true, -5, 0, 7);
        add("3d not positioned", 1, 0, 1, true, 0, true, 1, 2, 3);
        add("3d playing qi ok", 1, 1, 1, true, 1, true, 100, -200, 300);
        add("3d playing qi fail", 1, 1, 1, true, 1, false, 100, -200, 300);
        add("3d not playing", 1, 1, 1, true, 0, true, 100, -200, 300);
        add("3d no buffer", 1, 1, 1, false, 0, true, 4, 5, 6);
        add("3d playing mixer off", 0, 1, 1, true, 1, true, 4, 5, 6);
        add("3d playing status 3", 1, 1, 1, true, 3, true, -1, -1, -1);
        add("3d playing status other", 1, 1, 1, true, 2, true, 7, 8, 9);

        for (const CoordinatesInput& in : inputs) {
            ResetCfg();
            g_cfg.bufferStatus = in.status;
            g_cfg.qi3DSucceeds = in.qi3D;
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
            SoundState ss;
            ss.positioned = in.positioned;
            ss.b3DPositioning = in.b3D;
            ss.hasBuffer = in.hasBuffer;
            ApplySound(original, ss, nullptr, originalBuffer);
            ApplySound(ours, ss, nullptr, ourBuffer);

            ctx.SetInputs(in.name);
            g_log.clear();
            g_expectedMixer = originalMixer;
            g_expectedBuffer = originalBuffer;
            g_expected3D = Buffer3DFor(true);
            g_side3D = Buffer3DFor(true);
            ctx.CallOriginal([&] {
                reinterpret_cast<void(__fastcall*)(void*, void*, int, int, int)>(kSetCoordinatesFn)(
                    original, nullptr, in.x, in.y, in.z);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            g_expectedMixer = ourMixer;
            g_expectedBuffer = ourBuffer;
            g_expected3D = Buffer3DFor(false);
            g_side3D = Buffer3DFor(false);
            reinterpret_cast<CSound*>(ours)->SetCoordinates(in.x, in.y, in.z);
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, DescribeSound(original, nullptr, originalBuffer),
                DescribeSound(ours, nullptr, ourBuffer));
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AA6C0 CSound::SetPriority

    struct PriorityInput {
        int priority;
        int channel;
        int channelCount;
        std::string name;
    };

    void SetPriorityCase(CaseContext& ctx)
    {
        CaseFixture cf;
        std::vector<PriorityInput> inputs;
        for (int priority : { 0, 1, 50, 99, 100, 255 }) {
            for (int channel : { -1, 0, 1, 15, 20 }) {
                PriorityInput in;
                in.priority = priority;
                in.channel = channel;
                in.channelCount = 16;
                char buf[80];
                std::snprintf(buf, sizeof(buf), "prio=%d channel=%d count=16", priority, channel);
                in.name = buf;
                inputs.push_back(in);
            }
        }
        inputs.push_back({ 99, 0, 1, "count 1" });
        inputs.push_back({ 100, 0, 1, "count 1 clamp" });
        inputs.push_back({ 0, 0, 21, "count 21" });
        inputs.push_back({ 255, 15, 21, "count 21 last" });
        inputs.push_back({ 42, 0, 255, "count 255" });
        inputs.push_back({ 42, 30, 21, "channel beyond count" });

        for (const PriorityInput& in : inputs) {
            ResetCfg();
            g_cfg.channelCount = static_cast<uint8_t>(in.channelCount);
            uint8_t* original = OriginalBlock(kSoundSize);
            uint8_t* ours = OursBlock(kSoundSize);
            SoundState ss;
            ss.channel = in.channel;
            ss.priority = 0x1234;
            ApplySound(original, ss, nullptr, nullptr);
            ApplySound(ours, ss, nullptr, nullptr);

            ctx.SetInputs(in.name);
            g_log.clear();
            ctx.CallOriginal([&] {
                reinterpret_cast<void(__fastcall*)(void*, void*, BYTE)>(kSetPriorityFn)(
                    original, nullptr, static_cast<BYTE>(in.priority));
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            reinterpret_cast<CSound*>(ours)->SetPriority(static_cast<BYTE>(in.priority));
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, DescribeSound(original, nullptr, nullptr), DescribeSound(ours, nullptr, nullptr));
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7AA730 CSound::SetVolume

    struct SetVolumeInput {
        int mixerInit;
        bool hasBuffer;
        int newVolume;
        int channelVol;
        int oldVolume;
        int positioned;
        int rangeVolume;
        int looping;
        int fireForget;
        LONG hrSetVolume;
        LONG hrStop;
        bool waiting;
        std::string resRef;
        std::string name;
    };

    void SetVolumeCase(CaseContext& ctx)
    {
        CaseFixture cf;
        const OurAddresses& addresses = GetOurAddresses();
        oracle_test::EntryPatch originalPlayBool(kPlayBoolFn, reinterpret_cast<const void*>(&PlayBoolStub));
        oracle_test::EntryPatch originalPlayPos(kPlayPosFn, reinterpret_cast<const void*>(&PlayPosStub));
        oracle_test::EntryPatch ourPlayBool(addresses.playBool, reinterpret_cast<const void*>(&PlayBoolStub));
        oracle_test::EntryPatch ourPlayPos(addresses.playPos, reinterpret_cast<const void*>(&PlayPosStub));
        oracle_test::EntryPatch originalUpdateList(kOrigUpdateSoundListVoid,
            reinterpret_cast<const void*>(&UpdateSoundListVoidStub));
        oracle_test::EntryPatch ourUpdateList(addresses.updateSoundListVoid,
            reinterpret_cast<const void*>(&UpdateSoundListVoidStub));

        std::vector<SetVolumeInput> inputs;
        auto add = [&](const char* name, int mixerInit, bool hasBuffer, int newVolume, int channelVol, int oldVolume,
                       int positioned, int rangeVolume, int looping, LONG hrSetVolume, LONG hrStop, bool waiting,
                       const char* resRef) {
            SetVolumeInput in;
            in.name = name;
            in.mixerInit = mixerInit;
            in.hasBuffer = hasBuffer;
            in.newVolume = newVolume;
            in.channelVol = channelVol;
            in.oldVolume = oldVolume;
            in.positioned = positioned;
            in.rangeVolume = rangeVolume;
            in.looping = looping;
            in.fireForget = 0;
            in.hrSetVolume = hrSetVolume;
            in.hrStop = hrStop;
            in.waiting = waiting;
            in.resRef = resRef;
            inputs.push_back(in);
        };
        add("mixer off", 0, true, 50, 100, 33, 0, 0, 0, 0, 0, false, "TEST");
        add("buffer unpositioned ok", 1, true, 50, 100, 33, 0, 0, 0, 0, 0, false, "TEST");
        add("buffer positioned ok", 1, true, 50, 80, 33, 1, 100, 0, 0, 0, false, "TEST");
        add("buffer positioned zero range", 1, true, 50, 80, 33, 1, 0, 0, 0, 0, false, "TEST");
        add("buffer negative hr", 1, true, 50, 100, 33, 0, 0, 0, static_cast<LONG>(0x80004005), 0, false, "TEST");
        add("buffer positive hr 1", 1, true, 50, 100, 33, 0, 0, 0, 1, 0, false, "TEST");
        add("buffer positioned positive hr 1", 1, true, 50, 100, 33, 1, 100, 0, 1, 0, false, "TEST");
        add("buffer volume zero waiting", 1, true, 0, 100, 33, 0, 0, 0, 0, 0, true, "TEST");
        add("buffer volume zero not waiting", 1, true, 0, 100, 33, 0, 0, 0, 0, 0, false, "TEST");
        add("buffer volume zero empty ref", 1, true, 0, 100, 33, 0, 0, 0, 0, 0, true, "");
        add("buffer channel zero waiting", 1, true, 50, 0, 33, 0, 0, 0, 0, static_cast<LONG>(0x80004005), true, "TEST");
        add("buffer channel zero stop fail", 1, true, 50, 0, 33, 0, 0, 0, 0, 1, true, "TEST");
        add("buffer negative volume", 1, true, -5, 100, 33, 0, 0, 0, 0, 0, false, "TEST");
        add("no buffer audible loop", 1, false, 50, 100, 33, 0, 0, 1, 0, 0, false, "TEST");
        add("no buffer positioned audible", 1, false, 50, 100, 33, 1, 100, 1, 0, 0, false, "TEST");
        add("no buffer vol zero", 1, false, 0, 100, 33, 0, 0, 1, 0, 0, false, "TEST");
        add("no buffer channel zero", 1, false, 50, 0, 33, 0, 0, 1, 0, 0, false, "TEST");
        add("no buffer not looping", 1, false, 50, 100, 33, 0, 0, 0, 0, 0, false, "TEST");
        add("no buffer mixer off", 0, false, 50, 100, 33, 0, 0, 1, 0, 0, false, "TEST");
        add("no buffer negative volume", 1, false, -1, 100, 33, 0, 0, 1, 0, 0, false, "TEST");
        add("buffer negative channel vol old", 1, true, 1, 100, 0, 0, 0, 0, 0, 0, false, "TEST");
        add("buffer positioned range 50", 1, true, 25, 60, 100, 1, 50, 0, 0, 0, false, "TEST");

        for (const SetVolumeInput& in : inputs) {
            ResetCfg();
            g_cfg.hrSetVolume = in.hrSetVolume;
            g_cfg.hrStop = in.hrStop;
            uint8_t* originalMixer = OriginalBlock(kMixerSize);
            uint8_t* ourMixer = OursBlock(kMixerSize);
            MixerState ms;
            ms.initialized = in.mixerInit;
            ms.maxChannels = 0;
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
            ss.volume = in.oldVolume;
            ss.positioned = in.positioned;
            ss.rangeVolume = in.rangeVolume;
            ss.looping = in.looping;
            ss.fireForget = in.fireForget;
            ss.resRef = in.resRef;
            ss.channel = 0;
            ss.x = 10;
            ss.y = 20;
            ss.z = 30;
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
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*, int)>(kSetVolumeFn)(
                    original, nullptr, in.newVolume);
            });
            const std::string originalLog = JoinLog();

            g_log.clear();
            g_expectedSound = ours;
            g_expectedMixer = ourMixer;
            g_expectedBuffer = ourBuffer;
            const BOOL ourRc = reinterpret_cast<CSound*>(ours)->SetVolume(in.newVolume);
            const std::string ourLog = JoinLog();

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, DescribeSound(original, nullptr, originalBuffer),
                DescribeSound(ours, nullptr, ourBuffer));
            oracle::Compare(ctx,
                DescribeList(originalMixer + kMixerWaiting, { { original, "SOUND" } }),
                DescribeList(ourMixer + kMixerWaiting, { { ours, "SOUND" } }));
        }
    }

} // namespace
ORACLE_CASE("sound_small/ctor_default", CtorDefaultCase);
ORACLE_CASE("sound_small/ctor_params", CtorParamsCase);
ORACLE_CASE("sound_small/set_fire_forget", SetFireForgetCase);
ORACLE_CASE("sound_small/get_play_time", GetPlayTimeCase);
ORACLE_CASE("sound_small/get_status", GetStatusCase);
ORACLE_CASE("sound_small/is_sound_playing", IsSoundPlayingCase);
ORACLE_CASE("sound_small/set_channel", SetChannelCase);
ORACLE_CASE("sound_small/set_coordinates", SetCoordinatesCase);
ORACLE_CASE("sound_small/set_priority", SetPriorityCase);
ORACLE_CASE("sound_small/set_volume", SetVolumeCase);
} // namespace sfx
