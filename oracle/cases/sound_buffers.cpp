// Issue #338 batch 12: the two CSound buffer builders, the original's against
// ours:
//
//   0x7A90D0 CSound::Create2DBuffer
//   0x7A9260 CSound::Create3DBuffer
//
// The fixture plants CSound::m_pSoundMixer with a fake CSoundMixer whose
// m_pDirectSound is a fake IDirectSound/IDirectSoundBuffer (and
// IDirectSound3DBuffer) with side-specific raw vtables: the exe calls the
// real COM stdcall slots (+0xC/0x3C/0x40/0x44 and 3D +0x44/0x48/0x4C), the
// our-side shim classes are plain thiscall C++ with shorter tables
// (+0x08/0x2C/0x30/0x34 and 3D +0x0C/0x10/0x14). The channel volume comes
// from a fake CSoundChannel array, CResWave::GetWaveSize and
// CSoundProperties::SetBufferReverbMix are entry-patched recorders, and each
// input scripts the results of CreateSoundBuffer / SetVolume / SetPan /
// QueryInterface / SetFrequency to sweep every failure and fallback arm.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CResWave.h"
#include "CSound.h"
#include "CSoundChannel.h"
#include "CSoundMixer.h"
#include "CSoundProperties.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

constexpr uintptr_t kCreate2DBuffer = 0x7A90D0;
constexpr uintptr_t kCreate3DBuffer = 0x7A9260;
constexpr uintptr_t kOriginalGetWaveSize = 0x77E820;
constexpr uintptr_t kOriginalSetBufferReverbMix = 0x7C2370;
constexpr uintptr_t kOriginalMixerStatic = 0x9060EC;

constexpr size_t kSoundPRes = 0x08;
constexpr size_t kSoundPositioned = 0x14;
constexpr size_t kSoundBuffer = 0x18;
constexpr size_t kSoundFrequency = 0x1C;
constexpr size_t kSoundRange = 0x20;
constexpr size_t kSoundRangeVolume = 0x24;
constexpr size_t kSoundX = 0x28;
constexpr size_t kSoundY = 0x2C;
constexpr size_t kSoundZ = 0x30;
constexpr size_t kSoundPan = 0x34;
constexpr size_t kSoundVolume = 0x38;
constexpr size_t kSoundChannel = 0x40;
constexpr size_t kSound3DPositioning = 0x54;
constexpr size_t kSoundBufferPtr = 0x58;

constexpr size_t kMixerDirectSound = 0x04;
constexpr size_t kMixerChannelsData = 0x58;
constexpr size_t kMixerSoundProperties = 0x128;

volatile int g_probeSink = 0;

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Ptr32(const void* at)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(at));
}

template <class T>
void Put(uint8_t* at, size_t offset, T value)
{
    std::memcpy(at + offset, &value, sizeof(T));
}

template <class T>
T Get(const uint8_t* at, size_t offset)
{
    T value;
    std::memcpy(&value, at + offset, sizeof(T));
    return value;
}

std::vector<std::string> g_log;

void Log(const std::string& line)
{
    g_log.push_back(line);
}

std::string Join(const std::vector<std::string>& lines)
{
    std::string text;
    for (const std::string& line : lines) {
        if (!text.empty()) {
            text += " | ";
        }
        text += line;
    }
    return text;
}

uint32_t FloatBits(float value)
{
    uint32_t bits = 0;
    std::memcpy(&bits, &value, sizeof(bits));
    return bits;
}

std::string SelfOk(const void* self, const void* expected)
{
    return self == expected ? "ok" : "bad";
}

// Scripted call results and fake identity pointers, set per side and input.
const void* g_expectedDevice = nullptr;
const void* g_expectedBuffer = nullptr;
const void* g_expected3D = nullptr;
const void* g_expectedWave = nullptr;
const void* g_expectedFormat = nullptr;
const void* g_expectedReverbProps = nullptr;
void* g_fakeBuffer = nullptr;
void* g_fake3D = nullptr;
uint32_t g_waveSize = 0;

std::vector<int32_t> g_createRcs;
std::vector<int32_t> g_volumeRcs;
std::vector<int32_t> g_panRcs;
std::vector<int32_t> g_freqRcs;
std::vector<int32_t> g_qiRcs;
std::vector<int32_t> g_capsRcs;
size_t g_createIndex = 0;
size_t g_volumeIndex = 0;
size_t g_panIndex = 0;
size_t g_freqIndex = 0;
size_t g_qiIndex = 0;

int32_t NextResult(const std::vector<int32_t>& list, size_t& index, int32_t def)
{
    if (index < list.size()) {
        return list[index++];
    }
    return def;
}

void LogDesc(const char* what, const DSBUFFERDESC* desc, HRESULT rc)
{
    char buffer[320];
    std::snprintf(buffer, sizeof(buffer),
        "%s desc={size=%lu flags=0x%08lX bytes=%lu reserved=%lu fmt=%s} rc=0x%08lX",
        what, static_cast<unsigned long>(desc != nullptr ? desc->dwSize : 0),
        desc != nullptr ? static_cast<unsigned long>(desc->dwFlags) : 0ul,
        desc != nullptr ? static_cast<unsigned long>(desc->dwBufferBytes) : 0ul,
        desc != nullptr ? static_cast<unsigned long>(desc->dwReserved) : 0ul,
        desc != nullptr && desc->lpwfxFormat == g_expectedFormat ? "ok" : "bad",
        static_cast<unsigned long>(static_cast<uint32_t>(rc)));
    Log(buffer);
}

// ---------------------------------------------------------------------------
// Original (COM stdcall) stubs.

HRESULT __stdcall OrigCreateSoundBuffer(void* self, const DSBUFFERDESC* desc, IDirectSoundBuffer** pp, void* outer)
{
    const int32_t rc = NextResult(g_createRcs, g_createIndex, 0);
    if (rc == 0 && pp != nullptr) {
        *pp = reinterpret_cast<IDirectSoundBuffer*>(g_fakeBuffer);
    }
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "create self=%s outer=%s", SelfOk(self, g_expectedDevice).c_str(),
        outer == nullptr ? "null" : "set");
    Log(buffer);
    LogDesc("origCreate", desc, static_cast<HRESULT>(rc));
    return static_cast<HRESULT>(rc);
}

HRESULT __stdcall OrigQueryInterface(void* self, const void* riid, void** ppv)
{
    const int32_t rc = NextResult(g_qiRcs, g_qiIndex, 0);
    const bool iid3d = riid != nullptr && std::memcmp(riid, &IID_IDirectSound3DBuffer, 16) == 0;
    if (rc >= 0 && ppv != nullptr) {
        *ppv = g_fake3D;
    }
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "qi self=%s iid=%s rc=0x%08lX", SelfOk(self, g_expectedBuffer).c_str(),
        iid3d ? "3d" : "other", static_cast<unsigned long>(static_cast<uint32_t>(rc)));
    Log(buffer);
    return static_cast<HRESULT>(rc);
}

ULONG __stdcall OrigRelease(void* self)
{
    const char* kind = self == g_expectedBuffer ? "buffer" : (self == g_expected3D ? "3d" : "other");
    char buffer[128];
    std::snprintf(buffer, sizeof(buffer), "release self=%s kind=%s", SelfOk(self, self == g_expected3D ? g_expected3D : g_expectedBuffer).c_str(), kind);
    Log(buffer);
    return 0;
}

HRESULT __stdcall OrigSetVolume(void* self, LONG volume)
{
    const int32_t rc = NextResult(g_volumeRcs, g_volumeIndex, 0);
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setVolume self=%s volume=%ld rc=0x%08lX",
        SelfOk(self, g_expectedBuffer).c_str(), static_cast<long>(volume),
        static_cast<unsigned long>(static_cast<uint32_t>(rc)));
    Log(buffer);
    return static_cast<HRESULT>(rc);
}

HRESULT __stdcall OrigSetPan(void* self, LONG pan)
{
    const int32_t rc = NextResult(g_panRcs, g_panIndex, 0);
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setPan self=%s pan=%ld rc=0x%08lX",
        SelfOk(self, g_expectedBuffer).c_str(), static_cast<long>(pan),
        static_cast<unsigned long>(static_cast<uint32_t>(rc)));
    Log(buffer);
    return static_cast<HRESULT>(rc);
}

HRESULT __stdcall OrigSetFrequency(void* self, DWORD frequency)
{
    const int32_t rc = NextResult(g_freqRcs, g_freqIndex, 0);
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setFrequency self=%s frequency=%lu rc=0x%08lX",
        SelfOk(self, g_expectedBuffer).c_str(), static_cast<unsigned long>(frequency),
        static_cast<unsigned long>(static_cast<uint32_t>(rc)));
    Log(buffer);
    return static_cast<HRESULT>(rc);
}

HRESULT __stdcall Orig3DSetMinDistance(void* self, float distance, DWORD apply)
{
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setMinDistance self=%s distance=0x%08lX apply=%lu",
        SelfOk(self, g_expected3D).c_str(), static_cast<unsigned long>(FloatBits(distance)),
        static_cast<unsigned long>(apply));
    Log(buffer);
    return 0;
}

HRESULT __stdcall Orig3DSetMode(void* self, DWORD mode, DWORD apply)
{
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setMode self=%s mode=%lu apply=%lu",
        SelfOk(self, g_expected3D).c_str(), static_cast<unsigned long>(mode), static_cast<unsigned long>(apply));
    Log(buffer);
    return 0;
}

HRESULT __stdcall Orig3DSetPosition(void* self, float x, float y, float z, DWORD apply)
{
    char buffer[224];
    std::snprintf(buffer, sizeof(buffer), "setPosition self=%s x=0x%08lX y=0x%08lX z=0x%08lX apply=%lu",
        SelfOk(self, g_expected3D).c_str(), static_cast<unsigned long>(FloatBits(x)),
        static_cast<unsigned long>(FloatBits(y)), static_cast<unsigned long>(FloatBits(z)),
        static_cast<unsigned long>(apply));
    Log(buffer);
    return 0;
}

// ---------------------------------------------------------------------------
// Ours (plain thiscall shim) stubs.

HRESULT __fastcall OurCreateSoundBuffer(void* self, void* edx, const DSBUFFERDESC* desc,
    IDirectSoundBuffer** pp, void* outer)
{
    (void)edx;
    const int32_t rc = NextResult(g_createRcs, g_createIndex, 0);
    if (rc == 0 && pp != nullptr) {
        *pp = reinterpret_cast<IDirectSoundBuffer*>(g_fakeBuffer);
    }
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "create self=%s outer=%s", SelfOk(self, g_expectedDevice).c_str(),
        outer == nullptr ? "null" : "set");
    Log(buffer);
    LogDesc("origCreate", desc, static_cast<HRESULT>(rc));
    return static_cast<HRESULT>(rc);
}

HRESULT __fastcall OurQueryInterface(void* self, void* edx, const void* riid, void** ppv)
{
    (void)edx;
    const int32_t rc = NextResult(g_qiRcs, g_qiIndex, 0);
    const bool iid3d = riid != nullptr && std::memcmp(riid, &IID_IDirectSound3DBuffer, 16) == 0;
    if (rc >= 0 && ppv != nullptr) {
        *ppv = g_fake3D;
    }
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "qi self=%s iid=%s rc=0x%08lX", SelfOk(self, g_expectedBuffer).c_str(),
        iid3d ? "3d" : "other", static_cast<unsigned long>(static_cast<uint32_t>(rc)));
    Log(buffer);
    return static_cast<HRESULT>(rc);
}

ULONG __fastcall OurRelease(void* self, void* edx)
{
    (void)edx;
    const char* kind = self == g_expectedBuffer ? "buffer" : (self == g_expected3D ? "3d" : "other");
    char buffer[128];
    std::snprintf(buffer, sizeof(buffer), "release self=%s kind=%s", SelfOk(self, self == g_expected3D ? g_expected3D : g_expectedBuffer).c_str(), kind);
    Log(buffer);
    return 0;
}

HRESULT __fastcall OurSetVolume(void* self, void* edx, LONG volume)
{
    (void)edx;
    const int32_t rc = NextResult(g_volumeRcs, g_volumeIndex, 0);
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setVolume self=%s volume=%ld rc=0x%08lX",
        SelfOk(self, g_expectedBuffer).c_str(), static_cast<long>(volume),
        static_cast<unsigned long>(static_cast<uint32_t>(rc)));
    Log(buffer);
    return static_cast<HRESULT>(rc);
}

HRESULT __fastcall OurSetPan(void* self, void* edx, LONG pan)
{
    (void)edx;
    const int32_t rc = NextResult(g_panRcs, g_panIndex, 0);
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setPan self=%s pan=%ld rc=0x%08lX",
        SelfOk(self, g_expectedBuffer).c_str(), static_cast<long>(pan),
        static_cast<unsigned long>(static_cast<uint32_t>(rc)));
    Log(buffer);
    return static_cast<HRESULT>(rc);
}

HRESULT __fastcall OurSetFrequency(void* self, void* edx, DWORD frequency)
{
    (void)edx;
    const int32_t rc = NextResult(g_freqRcs, g_freqIndex, 0);
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setFrequency self=%s frequency=%lu rc=0x%08lX",
        SelfOk(self, g_expectedBuffer).c_str(), static_cast<unsigned long>(frequency),
        static_cast<unsigned long>(static_cast<uint32_t>(rc)));
    Log(buffer);
    return static_cast<HRESULT>(rc);
}

HRESULT __fastcall Our3DSetMinDistance(void* self, void* edx, float distance, DWORD apply)
{
    (void)edx;
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setMinDistance self=%s distance=0x%08lX apply=%lu",
        SelfOk(self, g_expected3D).c_str(), static_cast<unsigned long>(FloatBits(distance)),
        static_cast<unsigned long>(apply));
    Log(buffer);
    return 0;
}

HRESULT __fastcall Our3DSetMode(void* self, void* edx, DWORD mode, DWORD apply)
{
    (void)edx;
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setMode self=%s mode=%lu apply=%lu",
        SelfOk(self, g_expected3D).c_str(), static_cast<unsigned long>(mode), static_cast<unsigned long>(apply));
    Log(buffer);
    return 0;
}

HRESULT __fastcall Our3DSetPosition(void* self, void* edx, float x, float y, float z, DWORD apply)
{
    (void)edx;
    char buffer[224];
    std::snprintf(buffer, sizeof(buffer), "setPosition self=%s x=0x%08lX y=0x%08lX z=0x%08lX apply=%lu",
        SelfOk(self, g_expected3D).c_str(), static_cast<unsigned long>(FloatBits(x)),
        static_cast<unsigned long>(FloatBits(y)), static_cast<unsigned long>(FloatBits(z)),
        static_cast<unsigned long>(apply));
    Log(buffer);
    return 0;
}

// Shared recorders for entry-patched callees.

DWORD __fastcall GetWaveSizeStub(void* self, void* edx)
{
    (void)edx;
    char buffer[128];
    std::snprintf(buffer, sizeof(buffer), "waveSize self=%s bytes=%lu", SelfOk(self, g_expectedWave).c_str(),
        static_cast<unsigned long>(g_waveSize));
    Log(buffer);
    return g_waveSize;
}

BOOL __fastcall ReverbMixStub(void* self, void* edx, void* soundBuffer3D, float mix)
{
    (void)edx;
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "reverbMix self=%s buffer3D=%s mix=0x%08lX",
        SelfOk(self, g_expectedReverbProps).c_str(),
        soundBuffer3D == g_expected3D ? "ok" : "bad", static_cast<unsigned long>(FloatBits(mix)));
    Log(buffer);
    return TRUE;
}

// Probes for our addresses.
__declspec(noinline) DWORD ProbeGetWaveSize(CResWave* self)
{
    const DWORD value = self->GetWaveSize();
    g_probeSink = value;
    return value;
}

__declspec(noinline) BOOL ProbeSetBufferReverbMix(CSoundProperties* self, IDirectSound3DBuffer* buffer, float mix)
{
    const BOOL result = self->SetBufferReverbMix(buffer, mix);
    g_probeSink = result;
    return result;
}

struct OurAddresses {
    uintptr_t getWaveSize;
    uintptr_t setBufferReverbMix;
};

const OurAddresses& GetOurAddresses()
{
    static const OurAddresses addresses = [] {
        OurAddresses a {};
        a.getWaveSize = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeGetWaveSize));
        a.setBufferReverbMix = oracle_test::ResolveProbeCall(
            reinterpret_cast<const void*>(&ProbeSetBufferReverbMix));
        if (a.getWaveSize == 0 || a.setBufferReverbMix == 0) {
            throw std::runtime_error("sound_buffers: could not resolve our hook addresses");
        }
        return a;
    }();
    return addresses;
}

struct Vtables {
    void* origDevice[0x24 / 4] = {};
    void* origBuffer[0x4C / 4] = {};
    void* origBuffer3D[0x50 / 4] = {};
    void* ourDevice[0x0C / 4] = {};
    void* ourBuffer[0x44 / 4] = {};
    void* ourBuffer3D[0x18 / 4] = {};
};

Vtables& GetVtables()
{
    static Vtables tables = [] {
        Vtables t;
        t.origDevice[0x0C / 4] = reinterpret_cast<void*>(&OrigCreateSoundBuffer);
        t.origBuffer[0x00 / 4] = reinterpret_cast<void*>(&OrigQueryInterface);
        t.origBuffer[0x08 / 4] = reinterpret_cast<void*>(&OrigRelease);
        t.origBuffer[0x3C / 4] = reinterpret_cast<void*>(&OrigSetVolume);
        t.origBuffer[0x40 / 4] = reinterpret_cast<void*>(&OrigSetPan);
        t.origBuffer[0x44 / 4] = reinterpret_cast<void*>(&OrigSetFrequency);
        t.origBuffer3D[0x00 / 4] = reinterpret_cast<void*>(&OrigQueryInterface);
        t.origBuffer3D[0x08 / 4] = reinterpret_cast<void*>(&OrigRelease);
        t.origBuffer3D[0x44 / 4] = reinterpret_cast<void*>(&Orig3DSetMinDistance);
        t.origBuffer3D[0x48 / 4] = reinterpret_cast<void*>(&Orig3DSetMode);
        t.origBuffer3D[0x4C / 4] = reinterpret_cast<void*>(&Orig3DSetPosition);
        t.ourDevice[0x08 / 4] = reinterpret_cast<void*>(&OurCreateSoundBuffer);
        t.ourBuffer[0x00 / 4] = reinterpret_cast<void*>(&OurQueryInterface);
        t.ourBuffer[0x08 / 4] = reinterpret_cast<void*>(&OurRelease);
        t.ourBuffer[0x2C / 4] = reinterpret_cast<void*>(&OurSetVolume);
        t.ourBuffer[0x30 / 4] = reinterpret_cast<void*>(&OurSetPan);
        t.ourBuffer[0x34 / 4] = reinterpret_cast<void*>(&OurSetFrequency);
        t.ourBuffer3D[0x00 / 4] = reinterpret_cast<void*>(&OurQueryInterface);
        t.ourBuffer3D[0x08 / 4] = reinterpret_cast<void*>(&OurRelease);
        t.ourBuffer3D[0x0C / 4] = reinterpret_cast<void*>(&Our3DSetMinDistance);
        t.ourBuffer3D[0x10 / 4] = reinterpret_cast<void*>(&Our3DSetMode);
        t.ourBuffer3D[0x14 / 4] = reinterpret_cast<void*>(&Our3DSetPosition);
        return t;
    }();
    return tables;
}

struct BufferInput {
    std::string name;
    int32_t waveSize;
    uint32_t bufferBytes;
    uint16_t channel;
    uint8_t positioned;
    uint32_t rangeVolume;
    int32_t volume;
    uint32_t frequency;
    int32_t pan;
    int32_t x;
    int32_t y;
    int32_t z;
    float mix;
    std::vector<int32_t> createRcs;
    std::vector<int32_t> volumeRcs;
    std::vector<int32_t> panRcs;
    std::vector<int32_t> freqRcs;
    std::vector<int32_t> qiRcs;
};

BufferInput BaseInput()
{
    BufferInput in;
    in.waveSize = 0x1234;
    in.bufferBytes = 0x1234;
    in.channel = 0;
    in.positioned = 0;
    in.rangeVolume = 100;
    in.volume = 100;
    in.frequency = 22050;
    in.pan = 0;
    in.x = 100;
    in.y = -200;
    in.z = 300;
    in.mix = 0.0f;
    in.createRcs = { 0 };
    in.volumeRcs = { 0 };
    in.panRcs = { 0 };
    in.freqRcs = { 0 };
    in.qiRcs = { 0 };
    return in;
}

std::vector<BufferInput> Create2DInputs()
{
    std::vector<BufferInput> inputs;
    auto add = [&](const BufferInput& in) { inputs.push_back(in); };
    BufferInput in = BaseInput();
    in.name = "non positioned default";
    in.channel = 1;
    in.volume = 80;
    in.frequency = 44100;
    in.pan = -25;
    add(in);
    in = BaseInput();
    in.name = "positioned volume";
    in.positioned = 1;
    in.rangeVolume = 50;
    in.channel = 2;
    in.volume = 73;
    add(in);
    in = BaseInput();
    in.name = "positioned range zero";
    in.positioned = 1;
    in.rangeVolume = 0;
    in.channel = 1;
    in.volume = 100;
    add(in);
    in = BaseInput();
    in.name = "positioned range 200 volume 0";
    in.positioned = 1;
    in.rangeVolume = 200;
    in.channel = 3;
    in.volume = 0;
    add(in);
    in = BaseInput();
    in.name = "create fails";
    in.createRcs = { static_cast<int32_t>(0x80004005u) };
    add(in);
    in = BaseInput();
    in.name = "set volume fails";
    in.volumeRcs = { static_cast<int32_t>(0x80004005u) };
    in.frequency = 11025;
    add(in);
    in = BaseInput();
    in.name = "positioned set volume fails";
    in.positioned = 1;
    in.rangeVolume = 50;
    in.volume = 50;
    in.volumeRcs = { static_cast<int32_t>(0x8878000Au) };
    add(in);
    in = BaseInput();
    in.name = "set pan fails";
    in.panRcs = { static_cast<int32_t>(0x80004005u) };
    add(in);
    in = BaseInput();
    in.name = "set frequency fails";
    in.freqRcs = { static_cast<int32_t>(0x80004005u) };
    add(in);
    in = BaseInput();
    in.name = "zero buffer zero frequency";
    in.waveSize = 0;
    in.bufferBytes = 0;
    in.frequency = 0;
    in.pan = 0;
    in.volume = 0;
    in.channel = 1;
    add(in);
    in = BaseInput();
    in.name = "large values";
    in.waveSize = 0x7FFFFFFF;
    in.bufferBytes = 0x7FFFFFFF;
    in.frequency = 0xFFFFFFFF;
    in.pan = 100000;
    in.volume = 100000;
    in.channel = 0;
    in.positioned = 1;
    in.rangeVolume = 300;
    add(in);
    return inputs;
}

std::vector<BufferInput> Create3DInputs()
{
    std::vector<BufferInput> inputs;
    auto add = [&](const BufferInput& in) { inputs.push_back(in); };
    BufferInput in = BaseInput();
    in.name = "non positioned qi success reverb";
    in.mix = 0.5f;
    add(in);
    in = BaseInput();
    in.name = "non positioned qi failure";
    in.qiRcs = { static_cast<int32_t>(0x80004005u) };
    in.channel = 1;
    in.volume = 60;
    add(in);
    in = BaseInput();
    in.name = "positioned qi success";
    in.positioned = 1;
    in.x = -5;
    in.y = 6;
    in.z = -7;
    in.channel = 2;
    in.volume = 90;
    in.mix = 1.0f;
    add(in);
    in = BaseInput();
    in.name = "positioned qi failure range 50";
    in.positioned = 1;
    in.rangeVolume = 50;
    in.channel = 1;
    in.volume = 80;
    in.qiRcs = { static_cast<int32_t>(0x80004005u) };
    add(in);
    in = BaseInput();
    in.name = "positioned qi failure range 200";
    in.positioned = 1;
    in.rangeVolume = 200;
    in.channel = 3;
    in.volume = 40;
    in.qiRcs = { static_cast<int32_t>(0x80004005u) };
    add(in);
    in = BaseInput();
    in.name = "create3d fails fallback 2d ok";
    in.createRcs = { static_cast<int32_t>(0x80004005u), 0 };
    in.channel = 1;
    in.volume = 33;
    add(in);
    in = BaseInput();
    in.name = "create3d fails fallback 2d create fails";
    in.createRcs = { static_cast<int32_t>(0x80004005u), static_cast<int32_t>(0x80004005u) };
    add(in);
    in = BaseInput();
    in.name = "positioned set volume fails fallback";
    in.positioned = 1;
    in.rangeVolume = 50;
    in.volume = 50;
    in.createRcs = { 0, 0 };
    in.volumeRcs = { static_cast<int32_t>(0x80004005u), 0 };
    add(in);
    in = BaseInput();
    in.name = "positioned set frequency fails fallback";
    in.positioned = 1;
    in.rangeVolume = 50;
    in.volume = 50;
    in.createRcs = { 0, 0 };
    in.freqRcs = { static_cast<int32_t>(0x80004005u), 0 };
    add(in);
    in = BaseInput();
    in.name = "non positioned set volume fails fallback";
    in.volume = 75;
    in.createRcs = { 0, 0 };
    in.volumeRcs = { static_cast<int32_t>(0x80004005u), 0 };
    add(in);
    in = BaseInput();
    in.name = "final qi success then fallback reverb";
    in.qiRcs = { static_cast<int32_t>(0x80004005u), 0 };
    in.mix = -0.25f;
    add(in);
    in = BaseInput();
    in.name = "final qi failure no reverb";
    in.qiRcs = { 0, static_cast<int32_t>(0x80004005u) };
    add(in);
    in = BaseInput();
    in.name = "mix clamp one point five";
    in.mix = 1.5f;
    add(in);
    return inputs;
}

struct Globals {
    const void* device = nullptr;
    const void* buffer = nullptr;
    const void* buffer3D = nullptr;
    const void* wave = nullptr;
    const void* reverbProps = nullptr;
    void* fakeBuffer = nullptr;
    void* fake3D = nullptr;
    uint32_t waveSize = 0;
    const void* expectedDevice = nullptr;
    const void* expectedBuffer = nullptr;
    const void* expected3D = nullptr;
    const void* expectedWave = nullptr;
    const void* expectedFormat = nullptr;
    const void* expectedReverbProps = nullptr;
    void* gFakeBuffer = nullptr;
    void* gFake3D = nullptr;
    uint32_t gWaveSize = 0;
};

void Publish(const Globals& g)
{
    g_expectedDevice = g.expectedDevice;
    g_expectedBuffer = g.expectedBuffer;
    g_expected3D = g.expected3D;
    g_expectedWave = g.expectedWave;
    g_expectedFormat = g.expectedFormat;
    g_expectedReverbProps = g.expectedReverbProps;
    g_fakeBuffer = g.gFakeBuffer;
    g_fake3D = g.gFake3D;
    g_waveSize = g.gWaveSize;
}

void ResetScript(const BufferInput& in)
{
    g_createRcs = in.createRcs;
    g_volumeRcs = in.volumeRcs;
    g_panRcs = in.panRcs;
    g_freqRcs = in.freqRcs;
    g_qiRcs = in.qiRcs;
    g_createIndex = 0;
    g_volumeIndex = 0;
    g_panIndex = 0;
    g_freqIndex = 0;
    g_qiIndex = 0;
}

uint32_t Ptr32(const void* p);

std::string DescribeSoundOriginal(const uint8_t* sound)
{
    char buffer[256];
    const uint32_t ptr = Get<uint32_t>(sound, kSoundBufferPtr);
    const char* ptrText = ptr == 0 ? "null" : (ptr == Ptr32(g_fakeBuffer) ? "buffer" : "other");
    std::snprintf(buffer, sizeof(buffer), "buffer=%ld 3d=%ld pBuf=%s positioned=%ld",
        static_cast<long>(Get<int32_t>(sound, kSoundBuffer)),
        static_cast<long>(Get<int32_t>(sound, kSound3DPositioning)), ptrText,
        static_cast<long>(Get<int32_t>(sound, kSoundPositioned)));
    return buffer;
}

std::string DescribeSoundOurs(const CSound* sound)
{
    char buffer[256];
    const char* ptrText = sound->pSoundBuffer == nullptr ? "null"
                                                         : (reinterpret_cast<void*>(sound->pSoundBuffer) == g_fakeBuffer ? "buffer" : "other");
    std::snprintf(buffer, sizeof(buffer), "buffer=%ld 3d=%ld pBuf=%s positioned=%ld",
        static_cast<long>(sound->m_nBuffer), static_cast<long>(sound->m_b3DPositioning), ptrText,
        static_cast<long>(sound->m_bPositionedSound));
    return buffer;
}

uint32_t Ptr32(const void* p);

void RunCase(CaseContext& ctx, bool is3D)
{
    const OurAddresses& addresses = GetOurAddresses();
    Vtables& tables = GetVtables();
    const std::vector<BufferInput> inputs = is3D ? Create3DInputs() : Create2DInputs();

    uint32_t savedOriginalMixer = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalMixerStatic), 0);
    CSoundMixer* savedOurMixer = CSound::m_pSoundMixer;
    struct MixerRestore {
        uint32_t original;
        CSoundMixer* ours;
        ~MixerRestore()
        {
            Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalMixerStatic), 0, original);
            CSound::m_pSoundMixer = ours;
        }
    } mixerRestore { savedOriginalMixer, savedOurMixer };

    for (const BufferInput& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        // Original side.
        uint8_t* origMixer = OriginalBlock(0x200);
        uint8_t* origDevice = OriginalBlock(0x40);
        uint8_t* origBuffer = OriginalBlock(0x40);
        uint8_t* origBuffer3D = OriginalBlock(0x40);
        uint8_t* origWave = OriginalBlock(0x40);
        Put<uint32_t>(origDevice, 0, Ptr32(tables.origDevice));
        Put<uint32_t>(origBuffer, 0, Ptr32(tables.origBuffer));
        Put<uint32_t>(origBuffer3D, 0, Ptr32(tables.origBuffer3D));
        Put<uint32_t>(origMixer, kMixerDirectSound, Ptr32(origDevice));
        std::vector<uint8_t*> origChannels;
        uint8_t* origChannelArray = OriginalBlock(4 * 4);
        const int32_t volumes[4] = { 100, 37, 0, 77 };
        for (int i = 0; i < 4; ++i) {
            uint8_t* ch = OriginalBlock(0x30);
            Put<int32_t>(ch, 8, volumes[i]);
            origChannels.push_back(ch);
            Put<uint32_t>(origChannelArray, static_cast<size_t>(i) * 4, Ptr32(ch));
        }
        Put<uint32_t>(origMixer, kMixerChannelsData, Ptr32(origChannelArray));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalMixerStatic), 0, Ptr32(origMixer));

        Globals g {};
        g.expectedDevice = origDevice;
        g.expectedBuffer = origBuffer;
        g.expected3D = origBuffer3D;
        g.expectedWave = origWave;
        g.expectedReverbProps = origMixer + kMixerSoundProperties;
        g.gFakeBuffer = origBuffer;
        g.gFake3D = origBuffer3D;
        g.gWaveSize = static_cast<uint32_t>(in.waveSize);
        Publish(g);
        ResetScript(in);

        std::string originalState;
        ctx.CallOriginal([&] {
            uint8_t* sound = OriginalBlock(0x80);
            Put<uint32_t>(sound, kSoundPRes, Ptr32(origWave));
            Put<uint32_t>(sound, kSoundPositioned, in.positioned);
            Put<int32_t>(sound, kSoundChannel, in.channel);
            Put<int32_t>(sound, kSoundRangeVolume, static_cast<int32_t>(in.rangeVolume));
            Put<int32_t>(sound, kSoundVolume, in.volume);
            Put<int32_t>(sound, kSoundFrequency, static_cast<int32_t>(in.frequency));
            Put<int32_t>(sound, kSoundPan, in.pan);
            Put<int32_t>(sound, kSoundX, in.x);
            Put<int32_t>(sound, kSoundY, in.y);
            Put<int32_t>(sound, kSoundZ, in.z);
            Put<int32_t>(sound, kSoundBuffer, 0x11111111);
            Put<int32_t>(sound, kSound3DPositioning, 0x01010101);
            Put<uint32_t>(sound, kSoundBufferPtr, 0);
            WAVEFORMATEX format {};
            format.wFormatTag = 1;
            format.nChannels = 2;
            format.nSamplesPerSec = 44100;
            g_expectedFormat = &format;
            BOOL result = FALSE;
            {
                oracle_test::EntryPatch wavePatch(kOriginalGetWaveSize,
                    reinterpret_cast<const void*>(&GetWaveSizeStub));
                oracle_test::EntryPatch reverbPatch(kOriginalSetBufferReverbMix,
                    reinterpret_cast<const void*>(&ReverbMixStub));
                if (is3D) {
                    result = reinterpret_cast<BOOL(__fastcall*)(void*, void*, WAVEFORMATEX*, float)>(
                        kCreate3DBuffer)(sound, nullptr, &format, in.mix);
                } else {
                    result = reinterpret_cast<BOOL(__fastcall*)(void*, void*, WAVEFORMATEX*)>(
                        kCreate2DBuffer)(sound, nullptr, &format);
                }
            }
            char buf[256];
            std::snprintf(buf, sizeof(buf), "result=%d ", static_cast<int>(result));
            originalState = std::string(buf) + DescribeSoundOriginal(sound);
        });
        const std::string originalLog = Join(g_log);

        // Our side.
        g_log.clear();
        auto* ourMixerStorage = new uint8_t[sizeof(CSoundMixer)]();
        auto* ourDeviceStorage = new uint8_t[0x40]();
        auto* ourBufferStorage = new uint8_t[0x40]();
        auto* ourBuffer3DStorage = new uint8_t[0x40]();
        auto* ourWaveStorage = new uint8_t[0x40]();
        auto* ourChannelArrayStorage = new uint8_t[4 * 4]();
        std::vector<uint8_t*> ourChannels;
        Put<uint32_t>(ourDeviceStorage, 0, Ptr32(tables.ourDevice));
        Put<uint32_t>(ourBufferStorage, 0, Ptr32(tables.ourBuffer));
        Put<uint32_t>(ourBuffer3DStorage, 0, Ptr32(tables.ourBuffer3D));
        Put<uint32_t>(ourMixerStorage, kMixerDirectSound, Ptr32(ourDeviceStorage));
        for (int i = 0; i < 4; ++i) {
            auto* ch = new uint8_t[0x30]();
            Put<int32_t>(ch, 8, volumes[i]);
            ourChannels.push_back(ch);
            Put<uint32_t>(ourChannelArrayStorage, static_cast<size_t>(i) * 4, Ptr32(ch));
        }
        Put<uint32_t>(ourMixerStorage, kMixerChannelsData, Ptr32(ourChannelArrayStorage));
        CSound::m_pSoundMixer = reinterpret_cast<CSoundMixer*>(ourMixerStorage);

        g = Globals {};
        g.expectedDevice = ourDeviceStorage;
        g.expectedBuffer = ourBufferStorage;
        g.expected3D = ourBuffer3DStorage;
        g.expectedWave = ourWaveStorage;
        g.expectedReverbProps = ourMixerStorage + kMixerSoundProperties;
        g.gFakeBuffer = ourBufferStorage;
        g.gFake3D = ourBuffer3DStorage;
        g.gWaveSize = static_cast<uint32_t>(in.waveSize);
        Publish(g);
        ResetScript(in);

        auto* soundStorage = new uint8_t[sizeof(CSound)]();
        auto* sound = reinterpret_cast<CSound*>(soundStorage);
        sound->pRes = reinterpret_cast<CResWave*>(ourWaveStorage);
        sound->m_bPositionedSound = in.positioned;
        sound->m_nChannel = in.channel;
        sound->m_nRangeVolume = static_cast<int>(in.rangeVolume);
        sound->m_nVolume = in.volume;
        sound->m_dwFrequency = static_cast<int>(in.frequency);
        sound->m_nPan = in.pan;
        sound->m_nXCoordinate = in.x;
        sound->m_nYCoordinate = in.y;
        sound->m_nZCoordinate = in.z;
        sound->m_nBuffer = 0x11111111;
        sound->m_b3DPositioning = 0x01010101;
        sound->pSoundBuffer = nullptr;
        WAVEFORMATEX format {};
        format.wFormatTag = 1;
        format.nChannels = 2;
        format.nSamplesPerSec = 44100;
        g_expectedFormat = &format;
        BOOL ourResult = FALSE;
        {
            oracle_test::EntryPatch wavePatch(addresses.getWaveSize,
                reinterpret_cast<const void*>(&GetWaveSizeStub));
            oracle_test::EntryPatch reverbPatch(addresses.setBufferReverbMix,
                reinterpret_cast<const void*>(&ReverbMixStub));
            if (is3D) {
                ourResult = sound->CSound::Create3DBuffer(&format, in.mix);
            } else {
                ourResult = sound->CSound::Create2DBuffer(&format);
            }
        }
        const std::string ourLog = Join(g_log);
        char buf[256];
        std::snprintf(buf, sizeof(buf), "result=%d ", static_cast<int>(ourResult));
        const std::string ourState = std::string(buf) + DescribeSoundOurs(sound);

        delete[] soundStorage;
        delete[] ourChannelArrayStorage;
        for (uint8_t* ch : ourChannels) {
            delete[] ch;
        }
        delete[] ourWaveStorage;
        delete[] ourBuffer3DStorage;
        delete[] ourBufferStorage;
        delete[] ourDeviceStorage;
        delete[] ourMixerStorage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalState, ourState);
    }
    (void)addresses;
}

void Create2DBufferCase(CaseContext& ctx)
{
    RunCase(ctx, false);
}

void Create3DBufferCase(CaseContext& ctx)
{
    RunCase(ctx, true);
}

} // namespace

ORACLE_CASE("sound_buffers/create_2d_buffer", Create2DBufferCase);
ORACLE_CASE("sound_buffers/create_3d_buffer", Create3DBufferCase);
