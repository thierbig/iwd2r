// Shared fixture for the CSoundMixer oracle cases (issue #338 batches 15 and
// 16): raw exe-offset mixer, channel, voice and sound blocks, fake chitin
// blocks with kernel32/shim critical sections, MFC list builders and
// side-specific DirectSound fakes (the exe calls COM __stdcall vtables, the
// shim classes are C++ thiscall virtuals with different slot layouts).
//
// This header includes engine headers and so must not include <windows.h>.
#pragma once

#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CSound.h"
#include "CSoundChannel.h"
#include "CSoundMixer.h"
#include "CSoundProperties.h"
#include "CVoice.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <string>
#include <utility>
#include <vector>

namespace smx {
namespace {

    using OriginalNewFn = void*(__cdecl*)(size_t);
    constexpr uintptr_t kOriginalNew = 0x7FC95B;
    constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
    constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
    constexpr uintptr_t kOriginalSoundMixer = 0x9060EC;
    constexpr uintptr_t kOrigCPtrListConstruct = 0x7FB239;
    constexpr uintptr_t kOrigSqrtTable = 0x9039D8;

    constexpr uintptr_t kOrigMusicClose = 0x7D4510;
    constexpr uintptr_t kOrigSoundClose = 0x7D1970;

    // Target addresses.
    constexpr uintptr_t kCtor = 0x7AAD80;
    constexpr uintptr_t kDtor = 0x7AAF50;
    constexpr uintptr_t kAddSound = 0x7AB060;
    constexpr uintptr_t kTransferBuffer = 0x7AB130;
    constexpr uintptr_t kCleanUp = 0x7AB1E0;
    constexpr uintptr_t kGetChannelVolume = 0x7AB2A0;
    constexpr uintptr_t kInitializeChannels = 0x7AB6B0;
    constexpr uintptr_t kReleaseAll = 0x7AB7D0;
    constexpr uintptr_t kRemoveWaiting = 0x7AB930;
    constexpr uintptr_t kSetChannelVolume = 0x7AB990;
    constexpr uintptr_t kSetListenPosition = 0x7ABA90;
    constexpr uintptr_t kSetPanRange = 0x7ABB40;
    constexpr uintptr_t kUpdateSoundListVoid = 0x7ABBA0;
    constexpr uintptr_t kUpdateSoundListPriority = 0x7ABE30;
    constexpr uintptr_t kUpdateSoundPositions = 0x7AC030;
    constexpr uintptr_t kUpdateQueue = 0x7AC150;

    // Original CSound callees patched by the cases.
    constexpr uintptr_t kOrigResetVolume = 0x7AA110;
    constexpr uintptr_t kOrigExclusivePlay = 0x7A94F0;
    constexpr uintptr_t kOrigPlayBool = 0x7A9B10;
    constexpr uintptr_t kOrigPlayPos = 0x7A9DB0;

    // Chitin / mixer / sound offsets from the exe.
    constexpr size_t kChitinSize = 0x2000;
    constexpr size_t kChitinExitMusicThread = 0x390;
    constexpr size_t kChitinCritical = 0x394;

    constexpr size_t kSoundSize = 0x64;
    constexpr size_t kSoundPRes = 0x08;
    constexpr size_t kSoundResRef = 0x0C;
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

    constexpr size_t kMixerSize = 0x200;
    constexpr size_t kMixerDirectSound = 0x04;
    constexpr size_t kMixerPrimary = 0x08;
    constexpr size_t kMixerInitialized = 0x3C;
    constexpr size_t kMixerField40 = 0x40;
    constexpr size_t kMixerInLoopingUpdate = 0x44;
    constexpr size_t kMixerInPositionUpdate = 0x48;
    constexpr size_t kMixerInReleaseAll = 0x4C;
    constexpr size_t kMixerInQueueUpdate = 0x50;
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
    constexpr size_t kMixerMusicSlots = 0x100;
    constexpr size_t kMixerMusicSlotsData = 0x104;
    constexpr size_t kMixerMusicSlotsSize = 0x108;
    constexpr size_t kMixerMusicSlotsMax = 0x10C;
    constexpr size_t kMixerMusicSlotsGrow = 0x110;
    constexpr size_t kMixerMusicPath = 0x114;
    constexpr size_t kMixerMusicInitialized = 0x118;
    constexpr size_t kMixerCurrentSong = 0x11C;
    constexpr size_t kMixerNumSongs = 0x120;
    constexpr size_t kMixerLastSong = 0x124;
    constexpr size_t kMixerSoundBuffer = 0x128;
    constexpr size_t kMixerKsPropertySet = 0x12C;
    constexpr size_t kMixerSoundPropertiesEAX = 0x130;
    constexpr size_t kMixerListener = 0x13C;
    constexpr size_t kMixerEAXProperties = 0x140;
    constexpr size_t kMixerField178 = 0x178;

    constexpr size_t kChannelType = 0x04;
    constexpr size_t kChannelVolume = 0x08;
    constexpr size_t kChannelVolumeInit = 0x0C;
    constexpr size_t kChannelQueue = 0x10;
    constexpr size_t kChannelSize = 0x2C;

    constexpr size_t kVoiceSound = 0x04;
    constexpr size_t kVoiceSoundBuffer = 0x08;
    constexpr size_t kVoiceChannel = 0x0C;
    constexpr size_t kVoicePriority = 0x10;
    constexpr size_t kVoiceSize = 0x14;

    static_assert(sizeof(void*) != 4 || sizeof(CSoundMixer) == 0x17A, "CSoundMixer size");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_aChannels) == kMixerChannels, "m_aChannels");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_lLooping) == kMixerLooping, "m_lLooping");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_lVoices) == kMixerVoices, "m_lVoices");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_lWaiting) == kMixerWaiting, "m_lWaiting");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_aMusicSlots) == kMixerMusicSlots, "m_aMusicSlots");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_sMusicPath) == kMixerMusicPath, "m_sMusicPath");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, m_pDirectSound3DListener) == kMixerListener,
        "m_pDirectSound3DListener");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundMixer, field_178) == kMixerField178, "field_178");
    static_assert(sizeof(void*) != 4 || sizeof(CSoundChannel) == kChannelSize, "CSoundChannel size");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundChannel, m_lQueue) == kChannelQueue, "m_lQueue");
    static_assert(sizeof(void*) != 4 || sizeof(CVoice) == kVoiceSize, "CVoice size");
    static_assert(sizeof(void*) != 4 || sizeof(CSound) == kSoundSize, "CSound size");
    static_assert(sizeof(void*) != 4 || offsetof(CChitin, field_394) == kChitinCritical, "chitin critical");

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

    inline std::string FloatBits(float value)
    {
        uint32_t bits;
        std::memcpy(&bits, &value, sizeof(bits));
        return Hex32(bits);
    }

    inline std::vector<std::string> g_log;
    struct LabelEntry {
        const void* ptr;
        std::string name;
    };
    inline std::vector<LabelEntry> g_labels;

    inline void ClearLog()
    {
        g_log.clear();
    }

    inline void ClearLabels()
    {
        g_labels.clear();
    }

    inline void Label(const void* ptr, const std::string& name)
    {
        if (ptr != nullptr) {
            g_labels.push_back({ ptr, name });
        }
    }

    inline std::string LabelOf(const void* ptr)
    {
        if (ptr == nullptr) {
            return "null";
        }
        for (const LabelEntry& entry : g_labels) {
            if (entry.ptr == ptr) {
                return entry.name;
            }
        }
        return "?";
    }

    inline void Log(const std::string& line)
    {
        g_log.push_back(line);
    }

    inline std::string JoinLog()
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

    inline void LogRelease(const void* self)
    {
        Log("release " + LabelOf(self));
    }

    inline void LogGetStatus(const void* self, uint32_t status)
    {
        Log("getstatus " + LabelOf(self) + " " + Hex32(status));
    }

    inline void LogListenerSetPosition(const void* self, float x, float y, float z, uint32_t apply)
    {
        Log("listener.setposition self=" + LabelOf(self) + " x=" + FloatBits(x) + " y=" + FloatBits(y) + " z="
            + FloatBits(z) + " apply=" + std::to_string(apply));
    }

    // ---------------------------------------------------------------------------
    // Fake DirectSound objects.

    constexpr HRESULT kNoInterface = static_cast<HRESULT>(0x80004002);

    class OursBuffer : public IDirectSoundBuffer {
    public:
        uint32_t status = 0;
        HRESULT QueryInterface(REFIID, LPVOID* ppv) override
        {
            if (ppv != nullptr) {
                *ppv = nullptr;
            }
            return kNoInterface;
        }
        ULONG AddRef() override { return 1; }
        ULONG Release() override
        {
            LogRelease(this);
            return 0;
        }
        HRESULT GetCaps(LPDSBCAPS) override { return DS_OK; }
        HRESULT GetCurrentPosition(LPDWORD, LPDWORD) override { return DS_OK; }
        HRESULT GetVolume(LONG*) override { return DS_OK; }
        HRESULT GetStatus(LPDWORD out) override
        {
            if (out != nullptr) {
                *out = status;
            }
            LogGetStatus(this, status);
            return DS_OK;
        }
        HRESULT Lock(DWORD, DWORD, LPVOID*, LPDWORD, LPVOID*, LPDWORD, DWORD) override { return DS_OK; }
        HRESULT Play(DWORD, DWORD, DWORD) override { return DS_OK; }
        HRESULT SetCurrentPosition(DWORD) override { return DS_OK; }
        HRESULT SetFormat(const WAVEFORMATEX*) override { return DS_OK; }
        HRESULT SetVolume(LONG) override { return DS_OK; }
        HRESULT SetPan(LONG) override { return DS_OK; }
        HRESULT SetFrequency(DWORD) override { return DS_OK; }
        HRESULT Stop() override { return DS_OK; }
        HRESULT Unlock(LPVOID, DWORD, LPVOID, DWORD) override { return DS_OK; }
        HRESULT Restore() override { return DS_OK; }
    };

    class OursDevice : public IDirectSound {
    public:
        ULONG AddRef() override { return 1; }
        ULONG Release() override
        {
            LogRelease(this);
            return 0;
        }
        HRESULT CreateSoundBuffer(LPCDSBUFFERDESC, IDirectSoundBuffer**, LPVOID) override { return DS_OK; }
        HRESULT GetCaps(LPDSCAPS) override { return DS_OK; }
        HRESULT DuplicateSoundBuffer(IDirectSoundBuffer*, IDirectSoundBuffer**) override { return DS_OK; }
        HRESULT SetCooperativeLevel(HWND, DWORD) override { return DS_OK; }
        HRESULT Compact() override { return DS_OK; }
        HRESULT Initialize(const GUID*) override { return DS_OK; }
    };

    class OursKsProps : public IKsPropertySet {
    public:
        ULONG AddRef() override { return 1; }
        ULONG Release() override
        {
            LogRelease(this);
            return 0;
        }
        HRESULT Set(REFGUID, ULONG, LPVOID, ULONG, LPVOID, ULONG) override { return DS_OK; }
        HRESULT QuerySupport(REFGUID, ULONG, ULONG*) override { return DS_OK; }
    };

    class OursListener : public IDirectSound3DListener {
    public:
        HRESULT QueryInterface(REFIID, LPVOID* ppv) override
        {
            if (ppv != nullptr) {
                *ppv = nullptr;
            }
            return kNoInterface;
        }
        ULONG AddRef() override { return 1; }
        ULONG Release() override
        {
            LogRelease(this);
            return 0;
        }
        HRESULT SetOrientation(D3DVALUE, D3DVALUE, D3DVALUE, D3DVALUE, D3DVALUE, D3DVALUE, DWORD) override
        {
            return DS_OK;
        }
        HRESULT SetPosition(D3DVALUE x, D3DVALUE y, D3DVALUE z, DWORD apply) override
        {
            LogListenerSetPosition(this, x, y, z, apply);
            return DS_OK;
        }
    };

    // Original COM stubs (__stdcall, this first on the stack).
    inline ULONG __stdcall OrigComReleaseStub(void* self)
    {
        LogRelease(self);
        return 0;
    }

    inline HRESULT __stdcall OrigBufGetStatusStub(void* self, DWORD* out)
    {
        const uint32_t status = Get<uint32_t>(static_cast<const uint8_t*>(self), 8);
        if (out != nullptr) {
            *out = status;
        }
        LogGetStatus(self, status);
        return DS_OK;
    }

    inline HRESULT __stdcall OrigListenerSetPositionStub(void* self, float x, float y, float z, DWORD apply)
    {
        LogListenerSetPosition(self, x, y, z, apply);
        return DS_OK;
    }

    // Method bodies for the original's CObject-derived voice/channel vtables.
    inline void* __fastcall VoiceDeleteStub(void* self, void*, uint32_t flags)
    {
        Log("delete " + LabelOf(self) + " flags=" + std::to_string(static_cast<unsigned long>(flags)));
        return self;
    }

    inline void* __fastcall ChannelDeleteStub(void* self, void*, uint32_t flags)
    {
        Log("delete " + LabelOf(self) + " flags=" + std::to_string(static_cast<unsigned long>(flags)));
        return self;
    }

    inline void* __fastcall NoopMethodStub(void* self, void*)
    {
        return self;
    }

    inline void* __fastcall TranslateTypeNoop(void*, void*, uint32_t, void*)
    {
        return nullptr;
    }

    inline void* g_origBufferVtable[16];
    inline void* g_origComVtable[16];
    inline void* g_origListenerVtable[24];
    inline void* g_chitinVtable[68];
    inline void* g_voiceVtable[8];
    inline void* g_channelVtable[8];

    inline void EnsureStubs()
    {
        static bool initialized = false;
        if (initialized) {
            return;
        }
        initialized = true;
        for (void*& slot : g_origBufferVtable) {
            slot = reinterpret_cast<void*>(&NoopMethodStub);
        }
        g_origBufferVtable[2] = reinterpret_cast<void*>(&OrigComReleaseStub);
        g_origBufferVtable[0x24 / 4] = reinterpret_cast<void*>(&OrigBufGetStatusStub);

        for (void*& slot : g_origComVtable) {
            slot = reinterpret_cast<void*>(&NoopMethodStub);
        }
        g_origComVtable[2] = reinterpret_cast<void*>(&OrigComReleaseStub);

        for (void*& slot : g_origListenerVtable) {
            slot = reinterpret_cast<void*>(&NoopMethodStub);
        }
        g_origListenerVtable[2] = reinterpret_cast<void*>(&OrigComReleaseStub);
        g_origListenerVtable[0x38 / 4] = reinterpret_cast<void*>(&OrigListenerSetPositionStub);

        for (void*& slot : g_chitinVtable) {
            slot = reinterpret_cast<void*>(&TranslateTypeNoop);
        }
        for (void*& slot : g_voiceVtable) {
            slot = reinterpret_cast<void*>(&NoopMethodStub);
        }
        g_voiceVtable[1] = reinterpret_cast<void*>(&VoiceDeleteStub);
        for (void*& slot : g_channelVtable) {
            slot = reinterpret_cast<void*>(&NoopMethodStub);
        }
        g_channelVtable[1] = reinterpret_cast<void*>(&ChannelDeleteStub);
    }

    inline void* MakeBuffer(bool original, const std::string& label, uint32_t status)
    {
        if (original) {
            uint8_t* p = OriginalBlock(0x20);
            Put<uint32_t>(p, 0, Ptr32(g_origBufferVtable));
            Put<uint32_t>(p, 8, status);
            Label(p, label);
            return p;
        }
        auto* b = new OursBuffer();
        b->status = status;
        Label(b, label);
        return b;
    }

    inline void* MakeDevice(bool original, const std::string& label)
    {
        if (original) {
            uint8_t* p = OriginalBlock(0x20);
            Put<uint32_t>(p, 0, Ptr32(g_origComVtable));
            Label(p, label);
            return p;
        }
        auto* d = new OursDevice();
        Label(d, label);
        return d;
    }

    inline void* MakeKsProps(bool original, const std::string& label)
    {
        if (original) {
            uint8_t* p = OriginalBlock(0x20);
            Put<uint32_t>(p, 0, Ptr32(g_origComVtable));
            Label(p, label);
            return p;
        }
        auto* k = new OursKsProps();
        Label(k, label);
        return k;
    }

    inline void* MakeListener(bool original, const std::string& label)
    {
        if (original) {
            uint8_t* p = OriginalBlock(0x40);
            Put<uint32_t>(p, 0, Ptr32(g_origListenerVtable));
            Label(p, label);
            return p;
        }
        auto* l = new OursListener();
        Label(l, label);
        return l;
    }

    // ---------------------------------------------------------------------------
    // MFC list helpers.

    inline void InitOriginalList(void* listBase)
    {
        reinterpret_cast<void(__fastcall*)(void*, void*, int)>(kOrigCPtrListConstruct)(listBase, nullptr, 10);
    }

    inline void FillOriginalList(uint8_t* listBase, const std::vector<void*>& items)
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

    inline void FillOursList(uint8_t* listBase, const std::vector<void*>& items)
    {
        auto* list = reinterpret_cast<CObList*>(listBase);
        for (void* item : items) {
            list->AddTail(reinterpret_cast<CObject*>(item));
        }
    }

    // Initializes a raw mixer's three lists on the original side and leaves
    // the zeroed ours-side fields alone.
    inline void PrepareMixer(bool original, uint8_t* mixer)
    {
        if (original) {
            InitOriginalList(mixer + kMixerLooping);
            InitOriginalList(mixer + kMixerVoices);
            InitOriginalList(mixer + kMixerWaiting);
        } else {
            new (mixer + kMixerLooping) CObList();
            new (mixer + kMixerVoices) CObList();
            new (mixer + kMixerWaiting) CObList();
        }
    }

    inline void BuildList(bool original, uint8_t* listBase, const std::vector<void*>& items)
    {
        if (original) {
            FillOriginalList(listBase, items);
        } else {
            FillOursList(listBase, items);
        }
    }

    inline std::string DescribeList(const uint8_t* listBase)
    {
        const int32_t count = Get<int32_t>(listBase, 0xC);
        uint32_t node = Get<uint32_t>(listBase, 4);
        std::string text = "count=" + std::to_string(count) + " [";
        size_t guard = 0;
        bool first = true;
        while (node != 0 && guard < 128) {
            const uint8_t* at = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(node));
            const uint32_t data = Get<uint32_t>(at, 8);
            if (!first) {
                text += ",";
            }
            first = false;
            text += LabelOf(reinterpret_cast<const void*>(static_cast<uintptr_t>(data)));
            node = Get<uint32_t>(at, 0);
            ++guard;
        }
        text += "]";
        return text;
    }

    inline uint8_t* MakeVoice(bool original, const std::string& label, void* sound, void* buffer, int32_t channel,
        int32_t priority)
    {
        uint8_t* v = NewBlock(original, 0x14);
        Put<uint32_t>(v, 0, Ptr32(g_voiceVtable));
        Put<uint32_t>(v, kVoiceSound, sound != nullptr ? Ptr32(sound) : 0);
        Put<uint32_t>(v, kVoiceSoundBuffer, buffer != nullptr ? Ptr32(buffer) : 0);
        Put<int32_t>(v, kVoiceChannel, channel);
        Put<int32_t>(v, kVoicePriority, priority);
        Label(v, label);
        return v;
    }

    inline uint8_t* MakeChannel(bool original, const std::string& label, int32_t type, int32_t volume,
        int32_t volumeInit, const std::vector<void*>& queue)
    {
        uint8_t* ch = NewBlock(original, 0x30);
        Put<uint32_t>(ch, 0, Ptr32(g_channelVtable));
        Put<int32_t>(ch, kChannelType, type);
        Put<int32_t>(ch, kChannelVolume, volume);
        Put<int32_t>(ch, kChannelVolumeInit, volumeInit);
        if (original) {
            InitOriginalList(ch + kChannelQueue);
            FillOriginalList(ch + kChannelQueue, queue);
        } else {
            FillOursList(ch + kChannelQueue, queue);
        }
        Label(ch, label);
        return ch;
    }

    inline void* MakeSound(bool original, const std::string& label, int32_t channel, int32_t priority, int32_t looping,
        uint32_t area, int32_t positioned, int32_t x, int32_t y, int32_t z, void* buffer)
    {
        uint8_t* s = NewBlock(original, kSoundSize);
        Put<int32_t>(s, kSoundPositioned, positioned);
        Put<int32_t>(s, kSoundX, x);
        Put<int32_t>(s, kSoundY, y);
        Put<int32_t>(s, kSoundZ, z);
        Put<int32_t>(s, kSoundVolume, 100);
        Put<int32_t>(s, kSoundChannel, channel);
        Put<int32_t>(s, kSoundPriority, priority);
        Put<int32_t>(s, kSoundLooping, looping);
        Put<uint32_t>(s, kSoundSoundBuffer, buffer != nullptr ? Ptr32(buffer) : 0);
        Put<uint32_t>(s, kSoundArea, area);
        Label(s, label);
        return s;
    }

    inline void SetMixerChannels(bool original, uint8_t* mixer, const std::vector<uint8_t*>& channels)
    {
        const size_t n = channels.size();
        const size_t bytes = (n == 0 ? 1 : n) * 4;
        uint8_t* data;
        if (original) {
            data = OriginalBlock(bytes);
        } else {
            data = static_cast<uint8_t*>(::operator new(bytes));
            std::memset(data, 0, bytes);
        }
        for (size_t i = 0; i < n; ++i) {
            Put<uint32_t>(data, i * 4, Ptr32(channels[i]));
        }
        Put<uint32_t>(mixer, kMixerChannelsData, Ptr32(data));
        Put<int32_t>(mixer, kMixerChannelsSize, static_cast<int32_t>(n));
        Put<int32_t>(mixer, kMixerChannelsMax, static_cast<int32_t>(n));
    }

    inline std::string DescribeSoundRaw(const uint8_t* s)
    {
        const uint32_t buffer = Get<uint32_t>(s, kSoundSoundBuffer);
        const uint32_t pRes = Get<uint32_t>(s, kSoundPRes);
        char line[512];
        std::snprintf(line, sizeof(line),
            "loading=%u pRes=%s res=%s pos=%d bn=%d freq=%d range=%d rv=%d xyz=%d,%d,%d pan=%d vol=%d f3C=%d "
            "ch=%d prio=%d loop=%d pv=%d vv=%d b3d=%d buf=%s ff=%d area=%u",
            static_cast<unsigned>(Get<uint32_t>(s, 0)),
            pRes == 0 ? "null" : LabelOf(reinterpret_cast<const void*>(static_cast<uintptr_t>(pRes))).c_str(),
            HexBytes(s + kSoundResRef, 8).c_str(), static_cast<int>(Get<int32_t>(s, kSoundPositioned)),
            static_cast<int>(Get<int32_t>(s, kSoundBufferSize)), static_cast<int>(Get<int32_t>(s, kSoundFrequency)),
            static_cast<int>(Get<int32_t>(s, kSoundRange)), static_cast<int>(Get<int32_t>(s, kSoundRangeVolume)),
            static_cast<int>(Get<int32_t>(s, kSoundX)), static_cast<int>(Get<int32_t>(s, kSoundY)),
            static_cast<int>(Get<int32_t>(s, kSoundZ)), static_cast<int>(Get<int32_t>(s, kSoundPan)),
            static_cast<int>(Get<int32_t>(s, kSoundVolume)), static_cast<int>(Get<int32_t>(s, kSoundField3C)),
            static_cast<int>(Get<int32_t>(s, kSoundChannel)), static_cast<int>(Get<int32_t>(s, kSoundPriority)),
            static_cast<int>(Get<int32_t>(s, kSoundLooping)), static_cast<int>(Get<int32_t>(s, kSoundPitchVariance)),
            static_cast<int>(Get<int32_t>(s, kSoundVolumeVariance)),
            static_cast<int>(Get<int32_t>(s, kSound3DPositioning)),
            buffer == 0 ? "null" : LabelOf(reinterpret_cast<const void*>(static_cast<uintptr_t>(buffer))).c_str(),
            static_cast<int>(Get<int32_t>(s, kSoundFireForget)), static_cast<unsigned>(Get<uint32_t>(s, kSoundArea)));
        return line;
    }

    inline std::string DescribeVoice(const uint8_t* v)
    {
        const uint32_t sound = Get<uint32_t>(v, kVoiceSound);
        const uint32_t buffer = Get<uint32_t>(v, kVoiceSoundBuffer);
        char line[256];
        std::snprintf(line, sizeof(line), "sound=%s buf=%s ch=%d prio=%d",
            sound == 0 ? "null" : LabelOf(reinterpret_cast<const void*>(static_cast<uintptr_t>(sound))).c_str(),
            buffer == 0 ? "null" : LabelOf(reinterpret_cast<const void*>(static_cast<uintptr_t>(buffer))).c_str(),
            static_cast<int>(Get<int32_t>(v, kVoiceChannel)), static_cast<int>(Get<int32_t>(v, kVoicePriority)));
        return line;
    }

    inline std::string DescribeChannel(const uint8_t* ch)
    {
        char line[512];
        std::snprintf(line, sizeof(line), "type=%d vol=%d init=%d queue=%s",
            static_cast<int>(Get<int32_t>(ch, kChannelType)), static_cast<int>(Get<int32_t>(ch, kChannelVolume)),
            static_cast<int>(Get<int32_t>(ch, kChannelVolumeInit)),
            DescribeList(ch + kChannelQueue).c_str());
        return line;
    }

    inline std::string DescribeChannels(const uint8_t* mixer)
    {
        const int32_t size = Get<int32_t>(mixer, kMixerChannelsSize);
        const uint32_t data = Get<uint32_t>(mixer, kMixerChannelsData);
        std::string text = "size=" + std::to_string(size) + " max="
            + std::to_string(Get<int32_t>(mixer, kMixerChannelsMax)) + " [";
        for (int32_t i = 0; i < size; ++i) {
            if (i != 0) {
                text += "; ";
            }
            const uint32_t ptr = Get<uint32_t>(reinterpret_cast<const uint8_t*>(
                                                   static_cast<uintptr_t>(data)),
                static_cast<size_t>(i) * 4);
            if (ptr == 0) {
                text += "null";
            } else {
                const uint8_t* ch = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(ptr));
                text += LabelOf(ch) + "{" + DescribeChannel(ch) + "}";
            }
        }
        text += "]";
        return text;
    }

    inline std::string DescribeMixerScalars(const uint8_t* m)
    {
        static const size_t offsets[] = { 0x00, 0x3C, 0x40, 0x44, 0x48, 0x4C, 0x50, 0xBC, 0xC0, 0xC4, 0xC8, 0xCC, 0xD0,
            0xD4, 0xD8, 0xDC, 0xE0, 0xE4, 0xE8, 0xEC, 0xF0, 0xF4, 0xF8, 0xFC, 0x108, 0x10C, 0x110, 0x118, 0x11C,
            0x120, 0x124, 0x130, 0x134, 0x138, 0x140, 0x144, 0x148, 0x14C, 0x16C, 0x170, 0x174 };
        std::string text;
        for (size_t off : offsets) {
            if (!text.empty()) {
                text += " ";
            }
            char one[24];
            std::snprintf(one, sizeof(one), "%02zX=%08X", off, Get<uint32_t>(m, off));
            text += one;
        }
        char last[24];
        std::snprintf(last, sizeof(last), " 178=%02X", static_cast<unsigned>(m[kMixerField178]));
        text += last;
        return text;
    }

    inline std::string DescribeMusicPath(const uint8_t* m)
    {
        const uint32_t p = Get<uint32_t>(m, kMixerMusicPath);
        if (p == 0) {
            return "<null>";
        }
        const char* text = reinterpret_cast<const char*>(static_cast<uintptr_t>(p));
        return std::string("\"") + (text != nullptr ? text : "<bad>") + "\"";
    }

    inline uint64_t SqrtTableHash(const uint8_t* table)
    {
        uint64_t hash = 1469598103934665603ULL;
        for (size_t i = 0; i <= 10000; ++i) {
            hash ^= table[i];
            hash *= 1099511628211ULL;
        }
        return hash;
    }

    inline void InitSqrtTable(bool original)
    {
        uint8_t* base = original ? reinterpret_cast<uint8_t*>(kOrigSqrtTable) : &CSoundMixer::m_tSqrtTable[0];
        for (int i = 0; i <= 10000; ++i) {
            base[i] = static_cast<uint8_t>(std::sqrt(static_cast<double>(i)));
        }
    }

    // ---------------------------------------------------------------------------
    // Chitin fixture.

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

    inline void SetMixerStatics(uint8_t* originalMixer, uint8_t* ourMixer)
    {
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalSoundMixer), 0,
            originalMixer != nullptr ? Ptr32(originalMixer) : 0);
        CSound::m_pSoundMixer = reinterpret_cast<CSoundMixer*>(ourMixer);
    }

} // namespace
} // namespace smx
