// Shared fixture for the CSound oracle cases (issue #338 batches 11 and 13):
// fake chitin blocks with kernel32/shim critical sections, the CSoundMixer
// static, hand-built MFC pointer lists, and side-specific IDirectSound /
// IDirectSoundBuffer / IDirectSound3DBuffer fakes (the original's COM
// __stdcall vtables differ from the shim's C++ virtual tables).
//
// This header includes engine headers and so must not include <windows.h>.
#pragma once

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
#include "CVoice.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "msvc_rand.h"
#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <string>
#include <utility>
#include <vector>

namespace sfx {
namespace {

    using OriginalNewFn = void*(__cdecl*)(size_t);
    using SrandFn = void(__cdecl*)(unsigned int);
    using RandFn = int(__cdecl*)();

    constexpr uintptr_t kOriginalNew = 0x7FC95B;
    constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
    constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
    constexpr uintptr_t kOriginalSoundMixer = 0x9060EC;

    // CSound method addresses.
    constexpr uintptr_t kCtorDefault = 0x7A8BB0;
    constexpr uintptr_t kCtorParams = 0x7A8C90;
    constexpr uintptr_t kSetFireForget = 0x7A8F60;
    constexpr uintptr_t kGetPlayTime = 0x7A9A20;
    constexpr uintptr_t kGetStatusFn = 0x7A9AB0;
    constexpr uintptr_t kIsSoundPlayingFn = 0x7A9AE0;
    constexpr uintptr_t kSetChannelFn = 0x7AA4B0;
    constexpr uintptr_t kSetCoordinatesFn = 0x7AA5E0;
    constexpr uintptr_t kSetPriorityFn = 0x7AA6C0;
    constexpr uintptr_t kSetVolumeFn = 0x7AA730;
    constexpr uintptr_t kExclusivePlayFn = 0x7A94F0;
    constexpr uintptr_t kExclusiveStopFn = 0x7A9910;
    constexpr uintptr_t kPlayBoolFn = 0x7A9B10;
    constexpr uintptr_t kPlayPosFn = 0x7A9DB0;
    constexpr uintptr_t kResetVolumeFn = 0x7AA110;
    constexpr uintptr_t kStopFn = 0x7AA910;

    // Original callee addresses patched by the cases.
    constexpr uintptr_t kOrigResWaveDemand = 0x77E790;
    constexpr uintptr_t kOrigResWaveRelease = 0x77E830;
    constexpr uintptr_t kOrigResWaveCopyWaveData = 0x77EA60;
    constexpr uintptr_t kOrigUpdateSoundListVoid = 0x7ABBA0;
    constexpr uintptr_t kOrigUpdateSoundListPriority = 0x7ABE30;
    constexpr uintptr_t kOrigAddSound = 0x7AB060;
    constexpr uintptr_t kOrigUpdateQueue = 0x7AC150;
    constexpr uintptr_t kOrigUpdateSoundPositions = 0x7AC030;
    constexpr uintptr_t kOrigCreate2D = 0x7A90D0;
    constexpr uintptr_t kOrigCreate3D = 0x7A9260;

    constexpr uintptr_t kOrigSqrtTable = 0x9039D8;
    constexpr uintptr_t kOrigCPtrListConstruct = 0x7FB239;

    // Chitin / CDimm offsets used here.
    constexpr size_t kChitinSize = 0x2000;
    constexpr size_t kChitinExitMusicThread = 0x390;
    constexpr size_t kChitinCritical = 0x394;
    constexpr size_t kChitinDimm = 0x542;
    constexpr size_t kChitinKeyTable = kChitinDimm + 0x24C;
    constexpr size_t kKeyEntries = 64;
    constexpr size_t kKeyEntrySize = 0x18;
    constexpr size_t kKeyEntryPRes = 0x8;
    constexpr size_t kKeyEntryId = 0xC;
    constexpr size_t kKeyEntryField10 = 0x10;
    constexpr size_t kKeyEntryResType = 0x12;
    constexpr size_t kKeyEntryUpdated = 0x14;
    constexpr uint16_t kWaveResType = 4;
    constexpr uint32_t kResIdSkip = 0xFF000000u;
    constexpr size_t kResField44 = 0x44;
    constexpr size_t kResId = 0x4C;

    // CSound / CResWave / CSoundMixer / CSoundChannel / CVoice exe offsets
    // (identical in the reconstructed headers; static_asserts below pin them on
    // 32-bit builds).
    constexpr size_t kSoundSize = 0x64;
    constexpr size_t kSoundBLoading = 0x4;
    constexpr size_t kSoundPRes = 0x8;
    constexpr size_t kSoundResRef = 0xC;
    constexpr size_t kSoundPositioned = 0x14;
    constexpr size_t kSoundBufferSize = 0x18;
    constexpr size_t kSoundFrequency = 0x1C;
    constexpr size_t kSoundRange = 0x20;
    constexpr size_t kSoundRangeVolume = 0x24;
    constexpr size_t kSoundX = 0x28;
    constexpr size_t kSoundY = 0x2C;
    constexpr size_t kSoundZ = 0x30;
    constexpr size_t kSoundPan = 0x34;
    constexpr size_t kSoundVolume = 0x38;
    constexpr size_t kSoundField3C = 0x3C;
    constexpr size_t kSoundChannel = 0x40;
    constexpr size_t kSoundPriority = 0x44;
    constexpr size_t kSoundLooping = 0x48;
    constexpr size_t kSoundPitchVariance = 0x4C;
    constexpr size_t kSoundVolumeVariance = 0x50;
    constexpr size_t kSound3DPositioning = 0x54;
    constexpr size_t kSoundSoundBuffer = 0x58;
    constexpr size_t kSoundFireForget = 0x5C;
    constexpr size_t kSoundArea = 0x60;

    constexpr size_t kResSize = 0x68;
    constexpr size_t kResParsed = 0x54;
    constexpr size_t kResWaveNormalSize = 0x58;
    constexpr size_t kResWaveFormat = 0x64;

    constexpr size_t kMixerSize = 0x200;
    constexpr size_t kMixerDirectSound = 0x4;
    constexpr size_t kMixerInitialized = 0x3C;
    constexpr size_t kMixerInLoopingUpdate = 0x44;
    constexpr size_t kMixerChannels = 0x54;
    constexpr size_t kMixerChannelsData = 0x58;
    constexpr size_t kMixerChannelsSize = 0x5C;
    constexpr size_t kMixerChannelsMax = 0x60;
    constexpr size_t kMixerLooping = 0x68;
    constexpr size_t kMixerVoices = 0x84;
    constexpr size_t kMixerWaiting = 0xA0;
    constexpr size_t kMixerFieldC0 = 0xC0;
    constexpr size_t kMixerMaxChannels = 0xD8;
    constexpr size_t kMixerMaxVoices = 0xDC;
    constexpr size_t kMixerPanRange = 0xE0;
    constexpr size_t kMixerX = 0xE4;
    constexpr size_t kMixerY = 0xE8;
    constexpr size_t kMixerZ = 0xEC;
    constexpr size_t kMixerActiveArea = 0xF0;
    constexpr size_t kMixerPreset = 0x138;
    constexpr size_t kMixerEAX = 0x140;

    constexpr size_t kChannelType = 0x4;
    constexpr size_t kChannelVolume = 0x8;
    constexpr size_t kChannelVolumeInit = 0xC;
    constexpr size_t kChannelQueue = 0x10;
    constexpr size_t kVoiceSound = 0x4;
    constexpr size_t kVoiceSoundBuffer = 0x8;
    constexpr size_t kVoiceChannel = 0xC;

    static_assert(sizeof(void*) != 4 || sizeof(CSound) == kSoundSize, "CSound size");
    static_assert(sizeof(void*) != 4 || sizeof(CResWave) == kResSize, "CResWave size");
    static_assert(sizeof(void*) != 4 || offsetof(CSound, pSoundBuffer) == kSoundSoundBuffer, "CSound pSoundBuffer");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_lLooping) == kMixerLooping, "CSoundMixer m_lLooping");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_lVoices) == kMixerVoices, "CSoundMixer m_lVoices");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_lWaiting) == kMixerWaiting, "CSoundMixer m_lWaiting");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundChannel, m_lQueue) == kChannelQueue, "CSoundChannel m_lQueue");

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

    inline void OriginalSrand(unsigned int seed)
    {
        reinterpret_cast<SrandFn>(static_cast<uintptr_t>(kVanillaSrand))(seed);
    }

    inline int OriginalRand()
    {
        return reinterpret_cast<RandFn>(static_cast<uintptr_t>(kVanillaRand))();
    }

    inline uint8_t* OriginalBlock(size_t size)
    {
        auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
        std::memset(at, 0, size);
        return at;
    }

    inline uint8_t* OursBlock(size_t size)
    {
        auto* at = new uint8_t[size]();
        return at;
    }

    inline uint8_t* NewBlock(bool original, size_t size)
    {
        return original ? OriginalBlock(size) : OursBlock(size);
    }

    inline std::string Hex32(uint32_t value)
    {
        char text[16];
        std::snprintf(text, sizeof(text), "0x%X", value);
        return text;
    }

    inline std::string HexBytes(const void* data, size_t size)
    {
        const uint8_t* bytes = static_cast<const uint8_t*>(data);
        std::string text;
        char one[4];
        for (size_t i = 0; i < size; ++i) {
            std::snprintf(one, sizeof(one), "%02X", static_cast<unsigned>(bytes[i]));
            text += one;
        }
        return text;
    }

    inline std::string Name8(const std::string& name)
    {
        uint8_t bytes[8];
        std::memset(bytes, 0, sizeof(bytes));
        const size_t n = name.size() < 8 ? name.size() : 8;
        std::memcpy(bytes, name.data(), n);
        return HexBytes(bytes, 8);
    }

    inline std::string FloatBits(float value)
    {
        uint32_t bits;
        std::memcpy(&bits, &value, sizeof(bits));
        return Hex32(bits);
    }

    // ---------------------------------------------------------------------------
    // Log and stub configuration.

    std::vector<std::string> g_log;
    const void* g_expectedSound = nullptr;
    const void* g_expectedMixer = nullptr;
    const void* g_expectedPRes = nullptr;
    const void* g_expectedBuffer = nullptr;
    const void* g_expected3D = nullptr;
    void* g_sideBuffer = nullptr;
    void* g_side3D = nullptr;
    uint8_t g_resRef[8] = {};
    uint8_t g_scratch[16] = {};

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
        uint32_t bufferStatus = 0;
        LONG hrSetVolume = 0;
        LONG hrSetPan = 0;
        LONG hrSetFrequency = 0;
        LONG hrStop = 0;
        LONG hrPlay = 0;
        LONG hrSetCurrentPosition = 0;
        LONG hrLock = 0;
        LONG hrUnlock = 0;
        bool qi3DSucceeds = true;
        BOOL updateListPriorityResult = TRUE;
        BOOL create2DResult = TRUE;
        BOOL create3DResult = TRUE;
        BOOL playResult = TRUE;
        BOOL exclusivePlayResult = TRUE;
        int copyWaveBytes = 0;
        bool demandNull = false;
        uint8_t channelCount = 16;
        BOOL is3DSound = FALSE;
        BOOL eaxActive = FALSE;
        float reverbMix = 0.0f;
    };

    StubConfig g_cfg;

    void ResetCfg()
    {
        g_cfg = StubConfig();
        g_log.clear();
        g_expectedSound = nullptr;
        g_expectedMixer = nullptr;
        g_expectedPRes = nullptr;
        g_expectedBuffer = nullptr;
        g_expected3D = nullptr;
        g_sideBuffer = nullptr;
        g_side3D = nullptr;
        std::memset(g_scratch, 0, sizeof(g_scratch));
    }

    // ---------------------------------------------------------------------------
    // Fake DirectSound objects.

    constexpr HRESULT kNoInterface = static_cast<HRESULT>(0x80004002);

    class OursBuffer : public IDirectSoundBuffer {
    public:
        HRESULT QueryInterface(REFIID, LPVOID* ppv) override;
        ULONG AddRef() override { return 1; }
        ULONG Release() override;
        HRESULT GetCaps(LPDSBCAPS) override { return DS_OK; }
        HRESULT GetCurrentPosition(LPDWORD, LPDWORD) override { return DS_OK; }
        HRESULT GetVolume(LONG*) override { return DS_OK; }
        HRESULT GetStatus(LPDWORD out) override;
        HRESULT Lock(DWORD off, DWORD bytes, LPVOID* p1, LPDWORD b1, LPVOID* p2, LPDWORD b2, DWORD flags) override;
        HRESULT Play(DWORD r1, DWORD prio, DWORD flags) override;
        HRESULT SetCurrentPosition(DWORD pos) override;
        HRESULT SetFormat(const WAVEFORMATEX*) override { return DS_OK; }
        HRESULT SetVolume(LONG volume) override;
        HRESULT SetPan(LONG pan) override;
        HRESULT SetFrequency(DWORD freq) override;
        HRESULT Stop() override;
        HRESULT Unlock(LPVOID p1, DWORD b1, LPVOID p2, DWORD b2) override;
        HRESULT Restore() override { return DS_OK; }
    };

    class Ours3DBuffer : public IDirectSound3DBuffer {
    public:
        HRESULT QueryInterface(REFIID, LPVOID* ppv) override
        {
            if (ppv != nullptr) {
                *ppv = nullptr;
            }
            return kNoInterface;
        }
        ULONG AddRef() override { return 1; }
        ULONG Release() override;
        HRESULT SetMinDistance(D3DVALUE, DWORD) override { return DS_OK; }
        HRESULT SetMode(DWORD, DWORD) override { return DS_OK; }
        HRESULT SetPosition(D3DVALUE x, D3DVALUE y, D3DVALUE z, DWORD apply) override;
    };

    OursBuffer g_oursBuffer;
    Ours3DBuffer g_ours3D;

    struct RawFakeObject {
        void* vptr;
        uint32_t pad[7];
    };

    RawFakeObject g_origBufferObj;
    RawFakeObject g_orig3DObj;
    void* g_origBufferVtable[24];
    void* g_orig3DVtable[32];
    void* g_chitinVtable[68];
    void* g_voiceVtable[4];
    bool g_stubsInitialized = false;

    void LogBufMethod(const char* method, const void* self, const std::string& args)
    {
        Log(std::string("buf.") + method + " self=" + SelfWord(self, g_expectedBuffer) + (args.empty() ? "" : " " + args));
    }

    HRESULT OursBuffer::QueryInterface(REFIID, LPVOID* ppv)
    {
        const bool ok = g_cfg.qi3DSucceeds;
        LogBufMethod("qi", this, std::string("ok=") + (ok ? "1" : "0"));
        if (ok) {
            if (ppv != nullptr) {
                *ppv = g_side3D;
            }
            return DS_OK;
        }
        if (ppv != nullptr) {
            *ppv = nullptr;
        }
        return kNoInterface;
    }

    ULONG OursBuffer::Release()
    {
        LogBufMethod("release", this, "");
        return 0;
    }

    HRESULT OursBuffer::GetStatus(LPDWORD out)
    {
        if (out != nullptr) {
            *out = g_cfg.bufferStatus;
        }
        LogBufMethod("getstatus", this, "status=" + Hex32(g_cfg.bufferStatus));
        return DS_OK;
    }

    HRESULT OursBuffer::Lock(DWORD off, DWORD bytes, LPVOID* p1, LPDWORD b1, LPVOID* p2, LPDWORD b2, DWORD flags)
    {
        LogBufMethod("lock", this,
            "off=" + std::to_string(off) + " bytes=" + std::to_string(bytes) + " flags=" + std::to_string(flags));
        if (g_cfg.hrLock == DS_OK) {
            if (p1 != nullptr) {
                *p1 = g_scratch;
            }
            if (b1 != nullptr) {
                *b1 = bytes;
            }
            if (p2 != nullptr) {
                *p2 = nullptr;
            }
            if (b2 != nullptr) {
                *b2 = 0;
            }
        }
        return g_cfg.hrLock;
    }

    HRESULT OursBuffer::Play(DWORD r1, DWORD prio, DWORD flags)
    {
        LogBufMethod("play", this,
            "reserved=" + std::to_string(r1) + " priority=" + std::to_string(prio) + " flags=" + std::to_string(flags));
        return g_cfg.hrPlay;
    }

    HRESULT OursBuffer::SetCurrentPosition(DWORD pos)
    {
        LogBufMethod("setcurrentposition", this, "pos=" + std::to_string(pos));
        return g_cfg.hrSetCurrentPosition;
    }

    HRESULT OursBuffer::SetVolume(LONG volume)
    {
        LogBufMethod("setvolume", this, "volume=" + std::to_string(volume));
        return g_cfg.hrSetVolume;
    }

    HRESULT OursBuffer::SetPan(LONG pan)
    {
        LogBufMethod("setpan", this, "pan=" + std::to_string(pan));
        return g_cfg.hrSetPan;
    }

    HRESULT OursBuffer::SetFrequency(DWORD freq)
    {
        LogBufMethod("setfrequency", this, "freq=" + std::to_string(freq));
        return g_cfg.hrSetFrequency;
    }

    HRESULT OursBuffer::Stop()
    {
        LogBufMethod("stop", this, "");
        return g_cfg.hrStop;
    }

    HRESULT OursBuffer::Unlock(LPVOID p1, DWORD b1, LPVOID p2, DWORD b2)
    {
        LogBufMethod("unlock", this,
            "p1=" + std::string(p1 == nullptr ? "null" : "set") + " b1=" + std::to_string(b1) + " p2="
                + std::string(p2 == nullptr ? "null" : "set") + " b2=" + std::to_string(b2));
        return g_cfg.hrUnlock;
    }

    ULONG Ours3DBuffer::Release()
    {
        Log(std::string("3d.release self=") + SelfWord(this, g_expected3D));
        return 0;
    }

    HRESULT Ours3DBuffer::SetPosition(D3DVALUE x, D3DVALUE y, D3DVALUE z, DWORD apply)
    {
        Log(std::string("3d.setposition self=") + SelfWord(this, g_expected3D) + " x=" + FloatBits(x) + " y="
            + FloatBits(y) + " z=" + FloatBits(z) + " apply=" + std::to_string(apply));
        return DS_OK;
    }

    HRESULT __stdcall OrigBufQueryInterface(void* self, const GUID*, void** ppv)
    {
        const bool ok = g_cfg.qi3DSucceeds;
        LogBufMethod("qi", self, std::string("ok=") + (ok ? "1" : "0"));
        if (ok) {
            if (ppv != nullptr) {
                *ppv = g_side3D;
            }
            return DS_OK;
        }
        if (ppv != nullptr) {
            *ppv = nullptr;
        }
        return kNoInterface;
    }

    ULONG __stdcall OrigBufAddRef(void*)
    {
        return 1;
    }

    ULONG __stdcall OrigBufRelease(void* self)
    {
        LogBufMethod("release", self, "");
        return 0;
    }

    HRESULT __stdcall OrigBufGetStatus(void* self, DWORD* out)
    {
        if (out != nullptr) {
            *out = g_cfg.bufferStatus;
        }
        LogBufMethod("getstatus", self, "status=" + Hex32(g_cfg.bufferStatus));
        return DS_OK;
    }

    HRESULT __stdcall OrigBufLock(void* self, DWORD off, DWORD bytes, LPVOID* p1, LPDWORD b1, LPVOID* p2, LPDWORD b2,
        DWORD flags)
    {
        LogBufMethod("lock", self,
            "off=" + std::to_string(off) + " bytes=" + std::to_string(bytes) + " flags=" + std::to_string(flags));
        if (g_cfg.hrLock == DS_OK) {
            if (p1 != nullptr) {
                *p1 = g_scratch;
            }
            if (b1 != nullptr) {
                *b1 = bytes;
            }
            if (p2 != nullptr) {
                *p2 = nullptr;
            }
            if (b2 != nullptr) {
                *b2 = 0;
            }
        }
        return g_cfg.hrLock;
    }

    HRESULT __stdcall OrigBufPlay(void* self, DWORD r1, DWORD prio, DWORD flags)
    {
        LogBufMethod("play", self,
            "reserved=" + std::to_string(r1) + " priority=" + std::to_string(prio) + " flags=" + std::to_string(flags));
        return g_cfg.hrPlay;
    }

    HRESULT __stdcall OrigBufSetCurrentPosition(void* self, DWORD pos)
    {
        LogBufMethod("setcurrentposition", self, "pos=" + std::to_string(pos));
        return g_cfg.hrSetCurrentPosition;
    }

    HRESULT __stdcall OrigBufSetVolume(void* self, LONG volume)
    {
        LogBufMethod("setvolume", self, "volume=" + std::to_string(volume));
        return g_cfg.hrSetVolume;
    }

    HRESULT __stdcall OrigBufSetPan(void* self, LONG pan)
    {
        LogBufMethod("setpan", self, "pan=" + std::to_string(pan));
        return g_cfg.hrSetPan;
    }

    HRESULT __stdcall OrigBufSetFrequency(void* self, DWORD freq)
    {
        LogBufMethod("setfrequency", self, "freq=" + std::to_string(freq));
        return g_cfg.hrSetFrequency;
    }

    HRESULT __stdcall OrigBufStop(void* self)
    {
        LogBufMethod("stop", self, "");
        return g_cfg.hrStop;
    }

    HRESULT __stdcall OrigBufUnlock(void* self, LPVOID p1, DWORD b1, LPVOID p2, DWORD b2)
    {
        LogBufMethod("unlock", self,
            "p1=" + std::string(p1 == nullptr ? "null" : "set") + " b1=" + std::to_string(b1) + " p2="
                + std::string(p2 == nullptr ? "null" : "set") + " b2=" + std::to_string(b2));
        return g_cfg.hrUnlock;
    }

    ULONG __stdcall Orig3DRelease(void* self)
    {
        Log(std::string("3d.release self=") + SelfWord(self, g_expected3D));
        return 0;
    }

    HRESULT __stdcall Orig3DSetPosition(void* self, float x, float y, float z, DWORD apply)
    {
        Log(std::string("3d.setposition self=") + SelfWord(self, g_expected3D) + " x=" + FloatBits(x) + " y="
            + FloatBits(y) + " z=" + FloatBits(z) + " apply=" + std::to_string(apply));
        return DS_OK;
    }

    // Fake chitin virtuals (slot offsets are the same in the exe and our
    // reconstructed CChitin).
    uint32_t __fastcall ChitinNumChannels(void*, void*)
    {
        Log("chitin.numchannels count=" + std::to_string(static_cast<unsigned>(g_cfg.channelCount)));
        return g_cfg.channelCount;
    }

    BOOL __fastcall ChitinIs3DSound(void*, void*, int channel)
    {
        Log("chitin.is3d channel=" + std::to_string(channel) + " answer=" + std::to_string(g_cfg.is3DSound ? 1 : 0));
        return g_cfg.is3DSound;
    }

    float __fastcall ChitinReverbMix(void*, void*, int channel, int preset)
    {
        Log("chitin.reverb channel=" + std::to_string(channel) + " preset=" + std::to_string(preset));
        return g_cfg.reverbMix;
    }

    BOOL __fastcall ChitinEAXActive(void*, void*)
    {
        Log(std::string("chitin.eax=") + (g_cfg.eaxActive ? "1" : "0"));
        return g_cfg.eaxActive;
    }

    void __fastcall ChitinTranslateTypeNoOp(void*, void*, uint32_t, void*)
    {
    }

    // Fake CRes virtual GetResRef (slot 0x1C). The original passes the hidden
    // sret pointer on the stack (twelve bytes returned through it); ours uses a
    // C++ stub with the compiler's own return convention.
    void __fastcall OriginalResGetResRefStub(void* self, void*, void* sret)
    {
        Log(std::string("res.getresref self=") + SelfWord(self, g_expectedPRes) + " ref=" + HexBytes(g_resRef, 8));
        if (sret != nullptr) {
            std::memcpy(sret, g_resRef, 8);
        }
    }

    class FakeResWave : public CResWave {
    public:
        CResRef GetResRef() override
        {
            Log(std::string("res.getresref self=") + SelfWord(this, g_expectedPRes) + " ref=" + HexBytes(g_resRef, 8));
            CResRef ref;
            std::memcpy(const_cast<BYTE*>(ref.GetResRef()), g_resRef, 8);
            return ref;
        }
    };

    void* __fastcall ResDemandStub(void* self, void*)
    {
        Log(std::string("res.demand self=") + SelfWord(self, g_expectedPRes) + " null=" + (g_cfg.demandNull ? "1" : "0"));
        return g_cfg.demandNull ? nullptr : self;
    }

    int __fastcall ResReleaseStub(void* self, void*)
    {
        Log(std::string("res.release self=") + SelfWord(self, g_expectedPRes));
        return 0;
    }

    int __fastcall CopyWaveDataStub(void* self, void*, void* dest)
    {
        Log(std::string("res.copywavedata self=") + SelfWord(self, g_expectedPRes) + " dest="
            + (dest != nullptr ? "set" : "null") + " returns=" + std::to_string(g_cfg.copyWaveBytes));
        return g_cfg.copyWaveBytes;
    }

    BOOL __fastcall PlayBoolStub(void* self, void*, BOOL replay)
    {
        Log(std::string("sound.play_bool self=") + SelfWord(self, g_expectedSound) + " replay=" + std::to_string(replay));
        return g_cfg.playResult;
    }

    BOOL __fastcall PlayPosStub(void* self, void*, int x, int y, int z, BOOL replay)
    {
        Log(std::string("sound.play_pos self=") + SelfWord(self, g_expectedSound) + " x=" + std::to_string(x) + " y="
            + std::to_string(y) + " z=" + std::to_string(z) + " replay=" + std::to_string(replay));
        return g_cfg.playResult;
    }

    BOOL __fastcall ExclusivePlayStub(void* self, void*, BOOL replay)
    {
        Log(std::string("sound.exclusiveplay self=") + SelfWord(self, g_expectedSound) + " replay="
            + std::to_string(replay));
        return g_cfg.exclusivePlayResult;
    }

    void __fastcall UpdateSoundListVoidStub(void* self, void*)
    {
        Log(std::string("mixer.updatelist self=") + SelfWord(self, g_expectedMixer));
    }

    BOOL __fastcall UpdateSoundListPriorityStub(void* self, void*, INT priority)
    {
        Log(std::string("mixer.updatelist_prio self=") + SelfWord(self, g_expectedMixer) + " priority="
            + std::to_string(priority) + " returns=" + std::to_string(g_cfg.updateListPriorityResult ? 1 : 0));
        return g_cfg.updateListPriorityResult;
    }

    void __fastcall AddSoundStub(void* self, void*, void* sound)
    {
        Log(std::string("mixer.addsound self=") + SelfWord(self, g_expectedMixer) + " sound="
            + SelfWord(sound, g_expectedSound));
    }

    void __fastcall UpdateQueueStub(void* self, void*)
    {
        Log(std::string("mixer.updatequeue self=") + SelfWord(self, g_expectedMixer));
    }

    void __fastcall UpdateSoundPositionsStub(void* self, void*)
    {
        Log(std::string("mixer.updatepositions self=") + SelfWord(self, g_expectedMixer));
    }

    BOOL __fastcall Create2DStub(void* self, void*, void* fmt)
    {
        const BOOL result = g_cfg.create2DResult;
        Log(std::string("sound.create2d self=") + SelfWord(self, g_expectedSound) + " fmt="
            + (fmt != nullptr ? "set" : "null") + " returns=" + std::to_string(result ? 1 : 0));
        if (result && self != nullptr) {
            Put<uint32_t>(static_cast<uint8_t*>(self), kSoundSoundBuffer, Ptr32(g_sideBuffer));
        }
        return result;
    }

    BOOL __fastcall Create3DStub(void* self, void*, void* fmt, float mix)
    {
        const BOOL result = g_cfg.create3DResult;
        Log(std::string("sound.create3d self=") + SelfWord(self, g_expectedSound) + " fmt="
            + (fmt != nullptr ? "set" : "null") + " mix=" + FloatBits(mix) + " returns="
            + std::to_string(result ? 1 : 0));
        if (result && self != nullptr) {
            Put<uint32_t>(static_cast<uint8_t*>(self), kSoundSoundBuffer, Ptr32(g_sideBuffer));
        }
        return result;
    }

    void* __fastcall VoiceDeleteStub(void* self, void*, uint32_t flags)
    {
        Log("voice.delete flags=" + std::to_string(static_cast<unsigned long>(flags)));
        return self;
    }

    void* __fastcall VoiceNoOpStub(void*, void*)
    {
        return nullptr;
    }

    void EnsureStubs()
    {
        if (g_stubsInitialized) {
            return;
        }
        g_stubsInitialized = true;
        for (void*& slot : g_chitinVtable) {
            slot = reinterpret_cast<void*>(&ChitinTranslateTypeNoOp);
        }
        g_chitinVtable[0xB8 / 4] = reinterpret_cast<void*>(&ChitinNumChannels);
        g_chitinVtable[0xFC / 4] = reinterpret_cast<void*>(&ChitinIs3DSound);
        g_chitinVtable[0x100 / 4] = reinterpret_cast<void*>(&ChitinReverbMix);
        g_chitinVtable[0x104 / 4] = reinterpret_cast<void*>(&ChitinEAXActive);

        std::memset(g_origBufferVtable, 0, sizeof(g_origBufferVtable));
        g_origBufferVtable[0] = reinterpret_cast<void*>(&OrigBufQueryInterface);
        g_origBufferVtable[1] = reinterpret_cast<void*>(&OrigBufAddRef);
        g_origBufferVtable[2] = reinterpret_cast<void*>(&OrigBufRelease);
        g_origBufferVtable[0x24 / 4] = reinterpret_cast<void*>(&OrigBufGetStatus);
        g_origBufferVtable[0x2C / 4] = reinterpret_cast<void*>(&OrigBufLock);
        g_origBufferVtable[0x30 / 4] = reinterpret_cast<void*>(&OrigBufPlay);
        g_origBufferVtable[0x34 / 4] = reinterpret_cast<void*>(&OrigBufSetCurrentPosition);
        g_origBufferVtable[0x3C / 4] = reinterpret_cast<void*>(&OrigBufSetVolume);
        g_origBufferVtable[0x40 / 4] = reinterpret_cast<void*>(&OrigBufSetPan);
        g_origBufferVtable[0x44 / 4] = reinterpret_cast<void*>(&OrigBufSetFrequency);
        g_origBufferVtable[0x48 / 4] = reinterpret_cast<void*>(&OrigBufStop);
        g_origBufferVtable[0x4C / 4] = reinterpret_cast<void*>(&OrigBufUnlock);
        g_origBufferObj.vptr = g_origBufferVtable;

        std::memset(g_orig3DVtable, 0, sizeof(g_orig3DVtable));
        g_orig3DVtable[0x08 / 4] = reinterpret_cast<void*>(&Orig3DRelease);
        g_orig3DVtable[0x4C / 4] = reinterpret_cast<void*>(&Orig3DSetPosition);
        g_orig3DObj.vptr = g_orig3DVtable;

        for (void*& slot : g_voiceVtable) {
            slot = reinterpret_cast<void*>(&VoiceNoOpStub);
        }
        g_voiceVtable[1] = reinterpret_cast<void*>(&VoiceDeleteStub);
    }

    void* BufferFor(bool original)
    {
        return original ? static_cast<void*>(&g_origBufferObj) : static_cast<void*>(&g_oursBuffer);
    }

    void* Buffer3DFor(bool original)
    {
        return original ? static_cast<void*>(&g_orig3DObj) : static_cast<void*>(&g_ours3D);
    }

    void* VoiceVtable()
    {
        return g_voiceVtable;
    }

    // ---------------------------------------------------------------------------
    // Fake object construction helpers (raw exe offsets on both sides).

    struct CaseFixture {
        uint8_t* originalChitin = nullptr;
        uint8_t* ourChitin = nullptr;
        CChitin* savedChitin = nullptr;
        CBaldurChitin* savedBaldur = nullptr;
        CSoundMixer* savedMixer = nullptr;

        CaseFixture()
        {
            EnsureStubs();
            savedChitin = g_pChitin;
            savedBaldur = g_pBaldurChitin;
            savedMixer = CSound::m_pSoundMixer;

            originalChitin = OriginalBlock(kChitinSize);
            Put<uint32_t>(originalChitin, 0, Ptr32(g_chitinVtable));
            InitializeOriginalCriticalSection(originalChitin + kChitinCritical);
            Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(originalChitin));
            Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, Ptr32(originalChitin));

            auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CBaldurChitin)));
            std::memset(storage, 0, sizeof(CBaldurChitin));
            ourChitin = storage;
            Put<uint32_t>(ourChitin, 0, Ptr32(g_chitinVtable));
            auto* ours = reinterpret_cast<CChitin*>(ourChitin);
            InitializeCriticalSection(&ours->field_394);
            g_pChitin = ours;
            g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(ourChitin);
            CSound::m_pSoundMixer = nullptr;
            Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalSoundMixer), 0, 0);
        }

        ~CaseFixture()
        {
            g_pChitin = savedChitin;
            g_pBaldurChitin = savedBaldur;
            CSound::m_pSoundMixer = savedMixer;
        }
    };

    void InitOriginalList(void* listBase)
    {
        reinterpret_cast<void(__fastcall*)(void*, void*, int)>(kOrigCPtrListConstruct)(listBase, nullptr, 10);
    }

    void SetMixerStatics(uint8_t* originalMixer, uint8_t* ourMixer)
    {
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalSoundMixer), 0, originalMixer != nullptr ? Ptr32(originalMixer) : 0);
        CSound::m_pSoundMixer = reinterpret_cast<CSoundMixer*>(ourMixer);
        if (originalMixer != nullptr) {
            InitOriginalList(originalMixer + kMixerLooping);
            InitOriginalList(originalMixer + kMixerVoices);
            InitOriginalList(originalMixer + kMixerWaiting);
        }
    }

    struct SoundState {
        uint32_t bLoading = 0;
        bool hasPRes = false;
        std::string resRef = "TEST";
        int32_t positioned = 0;
        int32_t bufferSize = 0;
        int32_t frequency = 44;
        int32_t range = 768;
        int32_t rangeVolume = 0;
        int32_t x = 0;
        int32_t y = 0;
        int32_t z = 0;
        int32_t pan = 0;
        int32_t volume = 100;
        int32_t field3C = 0;
        int32_t channel = 0;
        int32_t priority = 0x7FFFFFFF;
        int32_t looping = 0;
        int32_t pitchVariance = 0;
        int32_t volumeVariance = 0;
        int32_t b3DPositioning = 0;
        bool hasBuffer = false;
        int32_t fireForget = 0;
        uint32_t area = 0;
    };

    void ApplySound(uint8_t* sound, const SoundState& s, void* pRes, void* buffer)
    {
        Put<uint32_t>(sound, kSoundBLoading, s.bLoading);
        Put<uint32_t>(sound, kSoundPRes, s.hasPRes ? Ptr32(pRes) : 0);
        const CResRef ref(s.resRef.c_str());
        std::memcpy(sound + kSoundResRef, ref.GetResRef(), 8);
        Put<int32_t>(sound, kSoundPositioned, s.positioned);
        Put<int32_t>(sound, kSoundBufferSize, s.bufferSize);
        Put<int32_t>(sound, kSoundFrequency, s.frequency);
        Put<int32_t>(sound, kSoundRange, s.range);
        Put<int32_t>(sound, kSoundRangeVolume, s.rangeVolume);
        Put<int32_t>(sound, kSoundX, s.x);
        Put<int32_t>(sound, kSoundY, s.y);
        Put<int32_t>(sound, kSoundZ, s.z);
        Put<int32_t>(sound, kSoundPan, s.pan);
        Put<int32_t>(sound, kSoundVolume, s.volume);
        Put<int32_t>(sound, kSoundField3C, s.field3C);
        Put<int32_t>(sound, kSoundChannel, s.channel);
        Put<int32_t>(sound, kSoundPriority, s.priority);
        Put<int32_t>(sound, kSoundLooping, s.looping);
        Put<int32_t>(sound, kSoundPitchVariance, s.pitchVariance);
        Put<int32_t>(sound, kSoundVolumeVariance, s.volumeVariance);
        Put<int32_t>(sound, kSound3DPositioning, s.b3DPositioning);
        Put<uint32_t>(sound, kSoundSoundBuffer, s.hasBuffer ? Ptr32(buffer) : 0);
        Put<int32_t>(sound, kSoundFireForget, s.fireForget);
        Put<uint32_t>(sound, kSoundArea, s.area);
    }

    // A CResWave fake whose only virtual (GetResRef, slot 0x1C) is ResGetResRefStub.
    void InitFakePRes(uint8_t* res, const void* vtable)
    {
        Put<uint32_t>(res, 0, Ptr32(vtable));
    }

    void* MakeOriginalResVtable()
    {
        static void* table[16] = {};
        static bool init = false;
        if (!init) {
            init = true;
            for (void*& slot : table) {
                slot = reinterpret_cast<void*>(&VoiceNoOpStub);
            }
            table[0x1C / 4] = reinterpret_cast<void*>(&OriginalResGetResRefStub);
        }
        return table;
    }

    struct MixerState {
        int32_t initialized = 0;
        bool directSound = true;
        int32_t inLoopingUpdate = 0;
        int32_t fieldC0 = 0;
        int32_t maxChannels = -1;
        int32_t maxVoices = 0;
        int32_t panRange = 100;
        int32_t x = 0;
        int32_t y = 0;
        int32_t z = 0;
        uint32_t activeArea = 0;
        int32_t preset = 0;
        int32_t eaxProps = 0;
    };

    void ApplyMixer(uint8_t* mixer, const MixerState& m)
    {
        Put<uint32_t>(mixer, kMixerDirectSound, m.directSound ? 1u : 0u);
        Put<int32_t>(mixer, kMixerInitialized, m.initialized);
        Put<int32_t>(mixer, kMixerInLoopingUpdate, m.inLoopingUpdate);
        Put<int32_t>(mixer, kMixerFieldC0, m.fieldC0);
        Put<int32_t>(mixer, kMixerMaxChannels, m.maxChannels);
        Put<int32_t>(mixer, kMixerMaxVoices, m.maxVoices);
        Put<int32_t>(mixer, kMixerPanRange, m.panRange);
        Put<int32_t>(mixer, kMixerX, m.x);
        Put<int32_t>(mixer, kMixerY, m.y);
        Put<int32_t>(mixer, kMixerZ, m.z);
        Put<uint32_t>(mixer, kMixerActiveArea, m.activeArea);
        Put<int32_t>(mixer, kMixerPreset, m.preset);
        Put<int32_t>(mixer, kMixerEAX, m.eaxProps);
    }

    void SetChannels(uint8_t* originalMixer, uint8_t* ourMixer, const std::vector<uint8_t*>& originalChannels,
        const std::vector<uint8_t*>& ourChannels)
    {
        const size_t n = originalChannels.size();
        auto** oa = new uint8_t*[n == 0 ? 1 : n]();
        auto** ua = new uint8_t*[n == 0 ? 1 : n]();
        for (size_t i = 0; i < n; ++i) {
            oa[i] = originalChannels[i];
            ua[i] = ourChannels[i];
        }
        Put<uint32_t>(originalMixer, kMixerChannelsData, Ptr32(oa));
        Put<int32_t>(originalMixer, kMixerChannelsSize, static_cast<int32_t>(n));
        Put<int32_t>(originalMixer, kMixerChannelsMax, static_cast<int32_t>(n));
        Put<uint32_t>(ourMixer, kMixerChannelsData, Ptr32(ua));
        Put<int32_t>(ourMixer, kMixerChannelsSize, static_cast<int32_t>(n));
        Put<int32_t>(ourMixer, kMixerChannelsMax, static_cast<int32_t>(n));
    }

    void SetChannelFields(uint8_t* channel, int32_t type, int32_t volume, int32_t volumeInit)
    {
        Put<int32_t>(channel, kChannelType, type);
        Put<int32_t>(channel, kChannelVolume, volume);
        Put<int32_t>(channel, kChannelVolumeInit, volumeInit);
    }

    struct ChannelPair {
        uint8_t* original = nullptr;
        uint8_t* ours = nullptr;
        int32_t type = 0;
        int32_t volume = 100;
        int32_t volumeInit = 100;
    };

    ChannelPair MakeChannelPair()
    {
        ChannelPair pair;
        pair.original = OriginalBlock(0x30);
        pair.ours = OursBlock(0x30);
        InitOriginalList(pair.original + kChannelQueue);
        SetChannelFields(pair.original, pair.type, pair.volume, pair.volumeInit);
        SetChannelFields(pair.ours, pair.type, pair.volume, pair.volumeInit);
        return pair;
    }

    void BuildOriginalList(uint8_t* listBase, const std::vector<void*>& items)
    {
        uint8_t* previous = nullptr;
        for (void* item : items) {
            uint8_t* node = OriginalBlock(0x10);
            Put<uint32_t>(node, 0, 0);
            Put<uint32_t>(node, 4, Ptr32(previous));
            Put<uint32_t>(node, 8, Ptr32(item));
            if (previous != nullptr) {
                Put<uint32_t>(previous, 0, Ptr32(node));
            } else {
                Put<uint32_t>(listBase, 4, Ptr32(node));
            }
            previous = node;
        }
        if (previous != nullptr) {
            Put<uint32_t>(listBase, 8, Ptr32(previous));
        }
        Put<int32_t>(listBase, 0xC, static_cast<int32_t>(items.size()));
    }

    void BuildOursList(uint8_t* listBase, const std::vector<void*>& items)
    {
        auto* list = reinterpret_cast<CObList*>(listBase);
        for (void* item : items) {
            list->AddTail(reinterpret_cast<CObject*>(item));
        }
    }

    std::string DescribeList(const uint8_t* listBase, const std::vector<std::pair<const void*, std::string>>& labels)
    {
        const int32_t count = Get<int32_t>(listBase, 0xC);
        uint32_t node = Get<uint32_t>(listBase, 4);
        std::string text = "count=" + std::to_string(count) + " [";
        size_t guard = 0;
        bool first = true;
        while (node != 0 && guard < 64) {
            const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(node));
            const uint32_t data = Get<uint32_t>(at, 8);
            std::string name = "OTHER";
            for (const auto& label : labels) {
                if (Ptr32(label.first) == data) {
                    name = label.second;
                    break;
                }
            }
            if (!first) {
                text += ",";
            }
            first = false;
            text += name;
            node = Get<uint32_t>(at, 0);
            ++guard;
        }
        text += "]";
        return text;
    }

    uint8_t* MakeVoice(bool original, uint8_t* targetSound)
    {
        uint8_t* voice = NewBlock(original, 0x14);
        Put<uint32_t>(voice, 0, Ptr32(g_voiceVtable));
        Put<uint32_t>(voice, kVoiceSound, targetSound != nullptr ? Ptr32(targetSound) : 0);
        return voice;
    }

    uint8_t* MakeVoiceTarget(bool original, int32_t channel, bool playing, void* buffer)
    {
        uint8_t* sound = NewBlock(original, kSoundSize);
        Put<int32_t>(sound, kSoundChannel, channel);
        if (playing) {
            Put<uint32_t>(sound, kSoundSoundBuffer, Ptr32(buffer));
        }
        return sound;
    }

    std::string DescribeSound(const uint8_t* s, const void* pRes, const void* buffer)
    {
        const uint32_t p = Get<uint32_t>(s, kSoundPRes);
        const uint32_t buf = Get<uint32_t>(s, kSoundSoundBuffer);
        std::string pText = p == 0 ? "null" : (p == Ptr32(pRes) ? "expected" : "other");
        std::string bText = buf == 0 ? "null" : (buf == Ptr32(buffer) ? "expected" : "other");
        char line[512];
        std::snprintf(line, sizeof(line),
            "bLoading=%u pRes=%s res=%s pos=%d bn=%d freq=%d range=%d rv=%d xyz=%d,%d,%d pan=%d vol=%d f3C=%d "
            "ch=%d prio=%d loop=%d pv=%d vv=%d b3d=%d buf=%s ff=%d area=%u",
            static_cast<unsigned>(Get<uint32_t>(s, kSoundBLoading)), pText.c_str(),
            HexBytes(s + kSoundResRef, 8).c_str(), static_cast<int>(Get<int32_t>(s, kSoundPositioned)),
            static_cast<int>(Get<int32_t>(s, kSoundBufferSize)), static_cast<int>(Get<int32_t>(s, kSoundFrequency)),
            static_cast<int>(Get<int32_t>(s, kSoundRange)), static_cast<int>(Get<int32_t>(s, kSoundRangeVolume)),
            static_cast<int>(Get<int32_t>(s, kSoundX)), static_cast<int>(Get<int32_t>(s, kSoundY)),
            static_cast<int>(Get<int32_t>(s, kSoundZ)), static_cast<int>(Get<int32_t>(s, kSoundPan)),
            static_cast<int>(Get<int32_t>(s, kSoundVolume)), static_cast<int>(Get<int32_t>(s, kSoundField3C)),
            static_cast<int>(Get<int32_t>(s, kSoundChannel)), static_cast<int>(Get<int32_t>(s, kSoundPriority)),
            static_cast<int>(Get<int32_t>(s, kSoundLooping)), static_cast<int>(Get<int32_t>(s, kSoundPitchVariance)),
            static_cast<int>(Get<int32_t>(s, kSoundVolumeVariance)),
            static_cast<int>(Get<int32_t>(s, kSound3DPositioning)), bText.c_str(),
            static_cast<int>(Get<int32_t>(s, kSoundFireForget)), static_cast<unsigned>(Get<uint32_t>(s, kSoundArea)));
        (void)buffer;
        return line;
    }

    std::string DescribeChannel(const uint8_t* ch, const std::vector<std::pair<const void*, std::string>>& labels)
    {
        char line[256];
        std::snprintf(line, sizeof(line), "type=%d vol=%d init=%d queue=%s",
            static_cast<int>(Get<int32_t>(ch, kChannelType)), static_cast<int>(Get<int32_t>(ch, kChannelVolume)),
            static_cast<int>(Get<int32_t>(ch, kChannelVolumeInit)),
            DescribeList(ch + kChannelQueue, labels).c_str());
        return line;
    }

    inline int32_t MixerInt(const uint8_t* m, size_t off)
    {
        return Get<int32_t>(m, off);
    }

    void InitSqrtTable(bool original)
    {
        uint8_t* base = original ? reinterpret_cast<uint8_t*>(kOrigSqrtTable) : &CSoundMixer::m_tSqrtTable[0];
        for (int i = 0; i <= 10000; ++i) {
            base[i] = static_cast<uint8_t>(std::sqrt(static_cast<double>(i)));
        }
    }

} // namespace
} // namespace sfx
