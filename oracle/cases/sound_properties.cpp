// The three CSoundProperties bodies of issue #338 batch 18: Uninit,
// SetEnvironmentPreset and SetBufferReverbMix.
//
// Rows:
//   0x7C22D0 CSoundProperties::Uninit
//   0x7C2310 CSoundProperties::SetEnvironmentPreset
//   0x7C2370 CSoundProperties::SetBufferReverbMix
//
// Side-specific fake COM vtables: the original dispatches __stdcall COM
// objects (IKsPropertySet Release +0x08, Set +0x10, QueryInterface +0x00)
// while ours dispatches the platform/dsound_shim.h C++ interfaces, whose
// IKsPropertySet omits QueryInterface/Get and so has different slot indices.
// SetEnvironmentPreset runs against a zeroed chitin with a fake vtable slot
// 0x108 (GetSoundEnvironment). This file includes engine headers and so must
// not include <windows.h>.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CSoundProperties.h"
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
#include <limits>
#include <string>
#include <utility>
#include <vector>

namespace sprop {
namespace {

    using OriginalNewFn = void*(__cdecl*)(size_t);

    constexpr uintptr_t kOriginalNew = 0x7FC95B;
    constexpr uintptr_t kOriginalChitin = 0x8CF6D8;

    constexpr uintptr_t kUninitFn = 0x7C22D0;
    constexpr uintptr_t kSetEnvironmentPresetFn = 0x7C2310;
    constexpr uintptr_t kSetBufferReverbMixFn = 0x7C2370;

    constexpr size_t kPropsSize = 0x14;
    constexpr size_t kPropsSoundBuffer = 0x0;
    constexpr size_t kPropsKsPropertySet = 0x4;
    constexpr size_t kPropsEAXProperties = 0x8;
    constexpr size_t kPropsMode = 0xC;
    constexpr size_t kPropsPreset = 0x10;

    constexpr size_t kChitinSize = 0x2000;
    constexpr size_t kChitinGetSoundEnvironmentSlot = 0x108;

    constexpr HRESULT kNoInterface = static_cast<HRESULT>(0x80004002);

    static_assert(sizeof(void*) != 4 || offsetof(CSoundProperties, m_pSoundBuffer) == kPropsSoundBuffer,
        "CSoundProperties m_pSoundBuffer");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundProperties, m_pKsPropertySet) == kPropsKsPropertySet,
        "CSoundProperties m_pKsPropertySet");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundProperties, m_dwEAXProperties) == kPropsEAXProperties,
        "CSoundProperties m_dwEAXProperties");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundProperties, m_nMode) == kPropsMode,
        "CSoundProperties m_nMode");
    static_assert(sizeof(void*) != 4 || offsetof(CSoundProperties, m_nPreset) == kPropsPreset,
        "CSoundProperties m_nPreset");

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

    inline std::string Hex32(uint32_t value)
    {
        char text[16];
        std::snprintf(text, sizeof(text), "0x%X", value);
        return text;
    }

    inline std::string HexBytes(const void* data, size_t size)
    {
        if (data == nullptr) {
            return "<null>";
        }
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

    // ---------------------------------------------------------------------------
    // Log and stub configuration.

    std::vector<std::string> g_log;
    const void* g_expectedChitin = nullptr;
    const void* g_expectedBuffer = nullptr;
    const void* g_expectedKs = nullptr;
    const void* g_expected3D = nullptr;
    void* g_sideKs = nullptr;

    struct StubConfig {
        bool qiSucceeds = true;
        HRESULT hrSet = DS_OK;
        int envPresetReturn = 0;
    };

    StubConfig g_cfg;

    void ResetCfg()
    {
        g_cfg = StubConfig();
        g_log.clear();
        g_expectedChitin = nullptr;
        g_expectedBuffer = nullptr;
        g_expectedKs = nullptr;
        g_expected3D = nullptr;
        g_sideKs = nullptr;
    }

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

    std::string DescribeSet(const void* self, const void* expected, const GUID* guid, ULONG propId,
        const void* instance, ULONG cbInstance, const void* data, ULONG cbData, HRESULT hr)
    {
        std::string line = std::string("ks.set self=") + SelfWord(self, expected) + " guid="
            + HexBytes(guid, sizeof(GUID)) + " prop=" + std::to_string(static_cast<unsigned long>(propId)) + " inst="
            + (instance != nullptr ? "set" : "null") + " cbi=" + std::to_string(static_cast<unsigned long>(cbInstance))
            + " data=" + HexBytes(data, cbData < 16 ? static_cast<size_t>(cbData) : 16) + " cbd="
            + std::to_string(static_cast<unsigned long>(cbData)) + " returns=" + Hex32(static_cast<uint32_t>(hr));
        return line;
    }

    // ---------------------------------------------------------------------------
    // Ours-side fakes (shim C++ virtual interfaces).

    class OursKsPropertySet : public IKsPropertySet {
    public:
        ULONG AddRef() override { return 1; }
        ULONG Release() override
        {
            Log(std::string("ks.release self=") + SelfWord(this, g_expectedKs));
            return 0;
        }
        HRESULT Set(REFGUID guidPropSet, ULONG dwPropID, LPVOID pInstanceData, ULONG cbInstanceData,
            LPVOID pPropData, ULONG cbPropData) override
        {
            const HRESULT hr = g_cfg.hrSet;
            Log(DescribeSet(this, g_expectedKs, &guidPropSet, dwPropID, pInstanceData,
                static_cast<ULONG>(cbInstanceData), pPropData, static_cast<ULONG>(cbPropData), hr));
            return hr;
        }
        HRESULT QuerySupport(REFGUID, ULONG, ULONG*) override { return DS_OK; }
    };

    class OursBuffer : public IDirectSoundBuffer {
    public:
        HRESULT QueryInterface(REFIID, LPVOID*) override { return kNoInterface; }
        ULONG AddRef() override { return 1; }
        ULONG Release() override
        {
            Log(std::string("buffer.release self=") + SelfWord(this, g_expectedBuffer));
            return 0;
        }
        HRESULT GetCaps(LPDSBCAPS) override { return DS_OK; }
        HRESULT GetCurrentPosition(LPDWORD, LPDWORD) override { return DS_OK; }
        HRESULT GetVolume(LONG*) override { return DS_OK; }
        HRESULT GetStatus(LPDWORD) override { return DS_OK; }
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

    class Ours3DBuffer : public IDirectSound3DBuffer {
    public:
        HRESULT QueryInterface(REFIID riid, LPVOID* ppvObj) override
        {
            const bool ok = g_cfg.qiSucceeds;
            Log(std::string("3d.qi self=") + SelfWord(this, g_expected3D) + " iid=" + HexBytes(&riid, sizeof(GUID))
                + " ok=" + (ok ? "1" : "0"));
            if (ok) {
                if (ppvObj != nullptr) {
                    *ppvObj = g_sideKs;
                }
                return DS_OK;
            }
            if (ppvObj != nullptr) {
                *ppvObj = nullptr;
            }
            return kNoInterface;
        }
        ULONG AddRef() override { return 1; }
        ULONG Release() override
        {
            Log(std::string("3d.release self=") + SelfWord(this, g_expected3D));
            return 0;
        }
        HRESULT SetMinDistance(D3DVALUE, DWORD) override { return DS_OK; }
        HRESULT SetMode(DWORD, DWORD) override { return DS_OK; }
        HRESULT SetPosition(D3DVALUE, D3DVALUE, D3DVALUE, DWORD) override { return DS_OK; }
    };

    OursKsPropertySet g_oursKs;
    OursBuffer g_oursBuffer;
    Ours3DBuffer g_ours3D;

    // ---------------------------------------------------------------------------
    // Original-side fakes (raw __stdcall COM vtables).

    struct RawFakeObject {
        void* vptr;
        uint32_t pad[7];
    };

    RawFakeObject g_origBufferObj;
    RawFakeObject g_origKsObj;
    RawFakeObject g_orig3DObj;
    void* g_origBufferVtable[8];
    void* g_origKsVtable[8];
    void* g_orig3DVtable[8];
    void* g_chitinVtable[68];
    bool g_stubsInitialized = false;

    HRESULT __stdcall OrigNoOpStub()
    {
        return 0;
    }

    ULONG __stdcall OrigBufferRelease(void* self)
    {
        Log(std::string("buffer.release self=") + SelfWord(self, g_expectedBuffer));
        return 0;
    }

    ULONG __stdcall OrigKsRelease(void* self)
    {
        Log(std::string("ks.release self=") + SelfWord(self, g_expectedKs));
        return 0;
    }

    HRESULT __stdcall OrigKsSet(void* self, const GUID* guidPropSet, ULONG dwPropID, LPVOID pInstanceData,
        ULONG cbInstanceData, LPVOID pPropData, ULONG cbPropData)
    {
        const HRESULT hr = g_cfg.hrSet;
        Log(DescribeSet(self, g_expectedKs, guidPropSet, dwPropID, pInstanceData, cbInstanceData, pPropData, cbPropData,
            hr));
        return hr;
    }

    HRESULT __stdcall Orig3DQueryInterface(void* self, const GUID* riid, void** ppvObj)
    {
        const bool ok = g_cfg.qiSucceeds;
        Log(std::string("3d.qi self=") + SelfWord(self, g_expected3D) + " iid=" + HexBytes(riid, sizeof(GUID))
            + " ok=" + (ok ? "1" : "0"));
        if (ok) {
            if (ppvObj != nullptr) {
                *ppvObj = g_sideKs;
            }
            return DS_OK;
        }
        if (ppvObj != nullptr) {
            *ppvObj = nullptr;
        }
        return kNoInterface;
    }

    int __fastcall ChitinGetSoundEnvironmentStub(void* self, void* edx, EAXPRESET* preset, int environment)
    {
        (void)edx;
        Log(std::string("chitin.getsoundenv self=") + SelfWord(self, g_expectedChitin) + " env="
            + std::to_string(environment));
        if (preset != nullptr) {
            preset->dwEnvironment = 100 + environment;
            preset->fVolume = 0.5f;
            preset->fDecayTime = 1.25f;
            preset->fDaming = -2.0f;
        }
        return g_cfg.envPresetReturn;
    }

    void __fastcall ChitinNoOpStub(void*, void*)
    {
    }

    void EnsureStubs()
    {
        if (g_stubsInitialized) {
            return;
        }
        g_stubsInitialized = true;
        for (void*& slot : g_chitinVtable) {
            slot = reinterpret_cast<void*>(&ChitinNoOpStub);
        }
        g_chitinVtable[kChitinGetSoundEnvironmentSlot / 4] = reinterpret_cast<void*>(&ChitinGetSoundEnvironmentStub);

        for (void*& slot : g_origBufferVtable) {
            slot = reinterpret_cast<void*>(&OrigNoOpStub);
        }
        g_origBufferVtable[0x08 / 4] = reinterpret_cast<void*>(&OrigBufferRelease);
        g_origBufferObj.vptr = g_origBufferVtable;

        for (void*& slot : g_origKsVtable) {
            slot = reinterpret_cast<void*>(&OrigNoOpStub);
        }
        g_origKsVtable[0x08 / 4] = reinterpret_cast<void*>(&OrigKsRelease);
        g_origKsVtable[0x10 / 4] = reinterpret_cast<void*>(&OrigKsSet);
        g_origKsObj.vptr = g_origKsVtable;

        for (void*& slot : g_orig3DVtable) {
            slot = reinterpret_cast<void*>(&OrigNoOpStub);
        }
        g_orig3DVtable[0x00 / 4] = reinterpret_cast<void*>(&Orig3DQueryInterface);
        g_orig3DObj.vptr = g_orig3DVtable;
    }

    void* BufferFor(bool original)
    {
        return original ? static_cast<void*>(&g_origBufferObj) : static_cast<void*>(&g_oursBuffer);
    }

    void* KsFor(bool original)
    {
        return original ? static_cast<void*>(&g_origKsObj) : static_cast<void*>(&g_oursKs);
    }

    void* Buffer3DFor(bool original)
    {
        return original ? static_cast<void*>(&g_orig3DObj) : static_cast<void*>(&g_ours3D);
    }

    // ---------------------------------------------------------------------------
    // Fake chitin with a vtable for GetSoundEnvironment (slot 0x108).

    struct ChitinFixture {
        uint8_t* originalChitin = nullptr;
        uint8_t* ourChitin = nullptr;
        CChitin* savedChitin = nullptr;
        CBaldurChitin* savedBaldur = nullptr;
        uint32_t savedOriginalChitin = 0;

        ChitinFixture()
        {
            EnsureStubs();
            savedChitin = g_pChitin;
            savedBaldur = g_pBaldurChitin;
            savedOriginalChitin = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalChitin), 0);

            originalChitin = OriginalBlock(kChitinSize);
            Put<uint32_t>(originalChitin, 0, Ptr32(g_chitinVtable));
            Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(originalChitin));

            ourChitin = static_cast<uint8_t*>(::operator new(sizeof(CChitin)));
            std::memset(ourChitin, 0, sizeof(CChitin));
            Put<uint32_t>(ourChitin, 0, Ptr32(g_chitinVtable));
            g_pChitin = reinterpret_cast<CChitin*>(ourChitin);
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
    // CSoundProperties state helpers.

    struct PropsState {
        bool hasBuffer = false;
        bool hasKs = false;
        uint32_t eaxProperties = 0;
        int32_t mode = 0;
        int32_t preset = 0;
    };

    void ApplyProps(uint8_t* props, const PropsState& s, void* buffer, void* ks)
    {
        Put<uint32_t>(props, kPropsSoundBuffer, s.hasBuffer ? Ptr32(buffer) : 0);
        Put<uint32_t>(props, kPropsKsPropertySet, s.hasKs ? Ptr32(ks) : 0);
        Put<uint32_t>(props, kPropsEAXProperties, s.eaxProperties);
        Put<int32_t>(props, kPropsMode, s.mode);
        Put<int32_t>(props, kPropsPreset, s.preset);
    }

    std::string PtrWord(uint32_t value, const void* expected)
    {
        if (value == 0) {
            return "null";
        }
        if (value == Ptr32(expected)) {
            return "expected";
        }
        return Hex32(value);
    }

    std::string DescribeProps(const uint8_t* props, const void* expectedBuffer, const void* expectedKs)
    {
        return "buffer=" + PtrWord(Get<uint32_t>(props, kPropsSoundBuffer), expectedBuffer) + " ks="
            + PtrWord(Get<uint32_t>(props, kPropsKsPropertySet), expectedKs) + " eax="
            + Hex32(Get<uint32_t>(props, kPropsEAXProperties)) + " mode="
            + std::to_string(Get<int32_t>(props, kPropsMode)) + " preset="
            + std::to_string(Get<int32_t>(props, kPropsPreset));
    }

    // ---------------------------------------------------------------------------
    // 0x7C22D0 CSoundProperties::Uninit

    void UninitCase(CaseContext& ctx)
    {
        EnsureStubs();
        for (bool hasBuffer : { false, true }) {
            for (bool hasKs : { false, true }) {
                ResetCfg();
                uint8_t* original = OriginalBlock(kPropsSize);
                uint8_t* ours = OursBlock(kPropsSize);
                PropsState s;
                s.hasBuffer = hasBuffer;
                s.hasKs = hasKs;
                s.eaxProperties = 0xA5A5A5A5u;
                s.mode = 7;
                s.preset = 11;
                ApplyProps(original, s, BufferFor(true), KsFor(true));
                ApplyProps(ours, s, BufferFor(false), KsFor(false));

                ctx.SetInputs("buffer=" + std::to_string(hasBuffer) + " ks=" + std::to_string(hasKs));
                g_log.clear();
                g_expectedBuffer = BufferFor(true);
                g_expectedKs = KsFor(true);
                ctx.CallOriginal([&] {
                    reinterpret_cast<void(__fastcall*)(void*, void*)>(kUninitFn)(original, nullptr);
                });
                const std::string originalLog = JoinLog();
                const std::string originalState = DescribeProps(original, BufferFor(true), KsFor(true));

                g_log.clear();
                g_expectedBuffer = BufferFor(false);
                g_expectedKs = KsFor(false);
                reinterpret_cast<CSoundProperties*>(ours)->Uninit();
                const std::string ourLog = JoinLog();
                const std::string ourState = DescribeProps(ours, BufferFor(false), KsFor(false));

                ctx.CountInputs(1);
                oracle::Compare(ctx, originalLog, ourLog);
                oracle::Compare(ctx, originalState, ourState);
            }
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7C2310 CSoundProperties::SetEnvironmentPreset

    struct EnvPresetInput {
        uint32_t flags;
        int32_t initialPreset;
        int environment;
        HRESULT hrSet;
        int envReturn;
        std::string name;
    };

    void SetEnvironmentPresetCase(CaseContext& ctx)
    {
        ChitinFixture cf;
        std::vector<EnvPresetInput> inputs;
        auto add = [&](const char* name, uint32_t flags, int32_t initialPreset, int environment, HRESULT hrSet,
                       int envReturn) {
            inputs.push_back({ flags, initialPreset, environment, hrSet, envReturn, name });
        };
        add("flag off", 0x0u, 0x1234, 5, DS_OK, 77);
        add("other flag only", 0x2u, 0x1234, 5, DS_OK, 77);
        add("ok generic", 0x1u, 0x1234, 0, DS_OK, 3);
        add("ok env 25", 0x1u, 0x1234, 25, DS_OK, 99);
        add("positive hr succeeds", 0x1u, 0x1234, 7, 1, 42);
        add("negative hr fails", 0x1u, 0x1234, 7, static_cast<HRESULT>(0x80004005), 42);
        add("negative hr keeps initial", 0x1u, 0x7777, 12, static_cast<HRESULT>(0x80004005), -5);
        add("all flags ok", 0xFFFFFFFFu, 0, 9, DS_OK, -7);
        add("all flags fail", 0xFFFFFFFFu, 0x55, 9, static_cast<HRESULT>(0x80070057), 123);
        add("ok env negative", 0x3u, 0, -1, DS_OK, -123);

        for (const EnvPresetInput& in : inputs) {
            ResetCfg();
            g_cfg.hrSet = in.hrSet;
            g_cfg.envPresetReturn = in.envReturn;
            uint8_t* original = OriginalBlock(kPropsSize);
            uint8_t* ours = OursBlock(kPropsSize);
            PropsState s;
            s.hasBuffer = false;
            s.hasKs = true;
            s.eaxProperties = in.flags;
            s.mode = 4;
            s.preset = in.initialPreset;
            ApplyProps(original, s, nullptr, KsFor(true));
            ApplyProps(ours, s, nullptr, KsFor(false));

            ctx.SetInputs(in.name + " flags=" + Hex32(in.flags) + " initial=" + std::to_string(in.initialPreset)
                + " env=" + std::to_string(in.environment) + " hr=" + Hex32(static_cast<uint32_t>(in.hrSet))
                + " ret=" + std::to_string(in.envReturn));
            g_log.clear();
            g_expectedChitin = cf.originalChitin;
            g_expectedKs = KsFor(true);
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*, int)>(kSetEnvironmentPresetFn)(
                    original, nullptr, in.environment);
            });
            const std::string originalLog = JoinLog();
            const std::string originalState = DescribeProps(original, nullptr, KsFor(true));

            g_log.clear();
            g_expectedChitin = cf.ourChitin;
            g_expectedKs = KsFor(false);
            const BOOL ourRc = reinterpret_cast<CSoundProperties*>(ours)->SetEnvironmentPreset(in.environment);
            const std::string ourLog = JoinLog();
            const std::string ourState = DescribeProps(ours, nullptr, KsFor(false));

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

    // ---------------------------------------------------------------------------
    // 0x7C2370 CSoundProperties::SetBufferReverbMix

    struct ReverbMixInput {
        uint32_t flags;
        float mix;
        bool qiSucceeds;
        HRESULT hrSet;
        std::string name;
    };

    void SetBufferReverbMixCase(CaseContext& ctx)
    {
        EnsureStubs();
        const float nan = std::numeric_limits<float>::quiet_NaN();
        const float inf = std::numeric_limits<float>::infinity();

        std::vector<ReverbMixInput> inputs;
        auto add = [&](const char* name, uint32_t flags, float mix, bool qi, HRESULT hrSet) {
            inputs.push_back({ flags, mix, qi, hrSet, name });
        };
        add("flag off", 0x0u, 0.5f, true, DS_OK);
        add("other flag only", 0x1u, 0.5f, true, DS_OK);
        add("qi fail", 0x2u, 0.5f, false, DS_OK);
        add("ok 0.5", 0x2u, 0.5f, true, DS_OK);
        add("positive hr succeeds", 0x2u, 0.25f, true, 1);
        add("negative hr fails", 0x2u, 0.25f, true, static_cast<HRESULT>(0x80004005));
        add("all flags 0.75", 0xFFFFFFFFu, 0.75f, true, DS_OK);
        add("flag 6 ok", 0x6u, 0.125f, true, DS_OK);
        add("mix -2", 0x2u, -2.0f, true, DS_OK);
        add("mix -1.5", 0x2u, -1.5f, true, DS_OK);
        add("mix -1", 0x2u, -1.0f, true, DS_OK);
        add("mix -0.5", 0x2u, -0.5f, true, DS_OK);
        add("mix -0.0", 0x2u, -0.0f, true, DS_OK);
        add("mix 0", 0x2u, 0.0f, true, DS_OK);
        add("mix 0.25", 0x2u, 0.25f, true, DS_OK);
        add("mix 1", 0x2u, 1.0f, true, DS_OK);
        add("mix 1.5", 0x2u, 1.5f, true, DS_OK);
        add("mix 2", 0x2u, 2.0f, true, DS_OK);
        add("mix NaN", 0x2u, nan, true, DS_OK);
        add("mix +inf", 0x2u, inf, true, DS_OK);
        add("mix -inf", 0x2u, -inf, true, DS_OK);
        add("mix NaN qi fail", 0x2u, nan, false, DS_OK);

        for (const ReverbMixInput& in : inputs) {
            ResetCfg();
            g_cfg.qiSucceeds = in.qiSucceeds;
            g_cfg.hrSet = in.hrSet;
            uint8_t* original = OriginalBlock(kPropsSize);
            uint8_t* ours = OursBlock(kPropsSize);
            PropsState s;
            s.hasBuffer = true;
            s.hasKs = true;
            s.eaxProperties = in.flags;
            s.mode = 2;
            s.preset = 8;
            ApplyProps(original, s, BufferFor(true), KsFor(true));
            ApplyProps(ours, s, BufferFor(false), KsFor(false));

            ctx.SetInputs(in.name + " flags=" + Hex32(in.flags) + " mix=" + FloatBits(in.mix) + " qi="
                + (in.qiSucceeds ? "1" : "0") + " hr=" + Hex32(static_cast<uint32_t>(in.hrSet)));
            g_log.clear();
            g_expected3D = Buffer3DFor(true);
            g_expectedKs = KsFor(true);
            g_sideKs = KsFor(true);
            BOOL originalRc = 0;
            ctx.CallOriginal([&] {
                originalRc = reinterpret_cast<BOOL(__fastcall*)(void*, void*, void*, float)>(
                    kSetBufferReverbMixFn)(original, nullptr, Buffer3DFor(true), in.mix);
            });
            const std::string originalLog = JoinLog();
            const std::string originalState = DescribeProps(original, BufferFor(true), KsFor(true));

            g_log.clear();
            g_expected3D = Buffer3DFor(false);
            g_expectedKs = KsFor(false);
            g_sideKs = KsFor(false);
            const BOOL ourRc = reinterpret_cast<CSoundProperties*>(ours)->SetBufferReverbMix(
                reinterpret_cast<LPDIRECTSOUND3DBUFFER>(Buffer3DFor(false)), in.mix);
            const std::string ourLog = JoinLog();
            const std::string ourState = DescribeProps(ours, BufferFor(false), KsFor(false));

            ctx.CountInputs(1);
            oracle::Compare(ctx, static_cast<int>(originalRc), static_cast<int>(ourRc));
            oracle::Compare(ctx, originalLog, ourLog);
            oracle::Compare(ctx, originalState, ourState);
        }
    }

} // namespace
ORACLE_CASE("sound_properties/uninit", UninitCase);
ORACLE_CASE("sound_properties/set_environment_preset", SetEnvironmentPresetCase);
ORACLE_CASE("sound_properties/set_buffer_reverb_mix", SetBufferReverbMixCase);
} // namespace sprop
