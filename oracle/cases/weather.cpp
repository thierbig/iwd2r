// CWeather's twelve state bodies, the original's against ours:
//   CWeather::CWeather                0x5553B0
//   CWeather::~CWeather               0x555520
//   CWeather::CancelCurrentWeather    0x555640
//   CWeather::CheckWeather            0x555790
//   CWeather::CompressTime            0x5559D0
//   CWeather::ResetWeather            0x555D60
//   CWeather::SetCurrentWeather       0x556190 (pArea, WORD flags)
//   CWeather::SetRainSound            0x556550
//   CWeather::OnAreaChange            0x556EA0
//   CWeather::Update                  0x556FF0
//   CWeather::UpdateRain              0x5570C0
//   CWeather::UpdateSnow              0x5575D0
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. CWeather's packed layout is the exe's (0x168, fields at the same
// offsets as CWeather.h; every access below is checked by static_assert).
// Unless a case builds the object with the constructor (ctor/dtor), the weather
// is a zeroed block filled by name through the CWeather declaration on both
// sides: the original's from its operator new (0x7FC95B), ours from a zeroed
// byte array. The chitin is a zeroed block linked into g_pChitin (0x8CF6D8)
// and g_pBaldurChitin (0x8CF6DC) with CInfGame at +0x1C54, CNetwork's session
// flags at +0x1032/+0x1033 and a two-byte page-aligned CRITICAL_SECTION at
// +0x394 initialized for the sound destructor's RemoveFromLoopingList. The game
// carries m_worldTime (+0x1B78), visible area slot 0 (+0x37E0/+0x37E2),
// m_pGameAreaMaster (+0x3812) and CGameOptions::m_bWeatherEnabled (+0x446A).
// The area carries CAreaFileHeader (areaType +0x40, rain +0x42, snow +0x44,
// lightning +0x48) and CInfinity at +0x4CC. Ours fills the same named members
// on zeroed storage.
//
// Hooks. Every delegated body is entry-patched on both sides to a recording
// stub: SetWind 0x556970, SetRainSound 0x556550, both SetCurrentWeather
// overloads 0x556190/0x556230, CancelCurrentWeather 0x555640, ResetWeather
// 0x555D60, CheckWeather 0x555790, UpdateRain 0x5570C0, UpdateSnow 0x5575D0,
// CRainStorm/CSnowStorm UnInitialize/Generate/AsynchronousUpdate 0x557E90/
// 0x557C30/0x557A30/0x558470/0x5581B0/0x557FC0, CInfinity::SetCurrentWeather/
// GetViewPosition 0x5D1750/0x5CECB0, CBaldurMessage::WeatherBroadcast 0x436F50
// and CSound IsSoundPlaying/Stop/Play(BOOL)/SetChannel/SetVolume
// 0x7A9AE0/0x7AA910/0x7A9B10/0x7AA4B0/0x7AA730. Ours' addresses are resolved
// from noinline probes. IsSoundPlaying returns a configured per-sound answer;
// the rest record their arguments and return TRUE.
//
// Randomness: each input seeds the original's CRT rand (vanilla.json) and
// ours' iwd2r_srand with the same value, and compares the next draw after the
// call too, which pins the number of draws as well as the rolled values.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CMessage.h"
#include "CNetwork.h"
#include "CSound.h"
#include "CSoundMixer.h"
#include "CTimerWorld.h"
#include "CWeather.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "msvc_rand.h"

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <functional>
#include <memory>
#include <new>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
using SrandFn = void(__cdecl*)(unsigned int);
using RandFn = int(__cdecl*)();

constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr uintptr_t kOriginalSoundMixer = 0x9060EC;

constexpr size_t kChitinSize = 0x5000;
constexpr size_t kGameSize = 0x5000;
constexpr size_t kAreaSize = 0x1000;
constexpr size_t kWeatherSize = 0x168;

// Original offsets.
constexpr size_t kChitinObjectGame = 0x1C54;
constexpr size_t kChitinSoundMixer = 0x3C8;
constexpr size_t kChitinNetwork = 0x952;
constexpr size_t kNetworkSessionOpen = kChitinNetwork + 0x6E0;
constexpr size_t kNetworkHosting = kChitinNetwork + 0x6E1;
constexpr size_t kChitinLock = 0x394;
constexpr size_t kGameWorldTime = 0x1B78;
constexpr size_t kGameVisibleArea = 0x37E0;
constexpr size_t kGameAreas = 0x37E2;
constexpr size_t kGameAreaMaster = 0x3812;
constexpr size_t kGameWeatherEnabled = 0x43EA + 0x80;
constexpr size_t kAreaType = 0x40;
constexpr size_t kAreaRainProbability = 0x42;
constexpr size_t kAreaSnowProbability = 0x44;
constexpr size_t kAreaLightningProbability = 0x48;
constexpr size_t kAreaInfinity = 0x4CC;

// CSound's offsets from its start (CSound.h comments).
constexpr size_t kSoundBLoading = 0x4;
constexpr size_t kSoundPRes = 0x8;
constexpr size_t kSoundResRef = 0xC;
constexpr size_t kSoundVolume = 0x38;
constexpr size_t kSoundChannel = 0x40;
constexpr size_t kSoundPriority = 0x44;
constexpr size_t kSoundLooping = 0x48;
constexpr size_t kSoundArea = 0x60;

constexpr size_t kSndRainOffset = offsetof(CWeather, m_sndRain);
constexpr size_t kSndWindOffset = offsetof(CWeather, m_sndWind);
constexpr size_t kRainStormOffset = offsetof(CWeather, m_rainStorm);
constexpr size_t kSnowStormOffset = offsetof(CWeather, m_snowStorm);

static_assert(sizeof(void*) != 4 || sizeof(CWeather) == kWeatherSize, "CWeather layout");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nCurrentWeather) == 0x4, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nWeatherLevel) == 0x6, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nWeatherEndTime) == 0x8, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nWeatherStageEndTime) == 0xC, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nWeatherDuration) == 0x10, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nLastTimeChecked) == 0x14, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nWindLevel) == 0x18, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_rgbCurrentOverCastColor) == 0x1A, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nDurationCounter) == 0x1E, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_snowStorm) == 0x22, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_rainStorm) == 0x58, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_sndRain) == 0x90, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_sndWind) == 0xF4, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_bWindOn) == 0x158, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_bUpgrading) == 0x159, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nNextTimeToStartChecking) == 0x15A, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nWindVolumeLevel) == 0x15E, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_nRainVolumeLevel) == 0x162, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_bReInitialize) == 0x166, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_snowStorm) == kSnowStormOffset, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_rainStorm) == kRainStormOffset, "");
static_assert(sizeof(void*) != 4 || sizeof(CSound) == 0x64, "CSound layout");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_sndRain) == kSndRainOffset, "");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_sndWind) == kSndWindOffset, "");

// Original and ours entry addresses.
constexpr uintptr_t kOriginalCtor = 0x5553B0;
constexpr uintptr_t kOriginalDtor = 0x555520;
constexpr uintptr_t kOriginalCancelCurrentWeather = 0x555640;
constexpr uintptr_t kOriginalCheckWeather = 0x555790;
constexpr uintptr_t kOriginalCompressTime = 0x5559D0;
constexpr uintptr_t kOriginalResetWeather = 0x555D60;
constexpr uintptr_t kOriginalSetCurrentWeatherFlags = 0x556190;
constexpr uintptr_t kOriginalSetCurrentWeather3 = 0x556230;
constexpr uintptr_t kOriginalSetRainSound = 0x556550;
constexpr uintptr_t kOriginalOnAreaChange = 0x556EA0;
constexpr uintptr_t kOriginalUpdate = 0x556FF0;
constexpr uintptr_t kOriginalUpdateRain = 0x5570C0;
constexpr uintptr_t kOriginalUpdateSnow = 0x5575D0;

constexpr uintptr_t kOriginalSetWind = 0x556970;
constexpr uintptr_t kOriginalRainUninit = 0x557E90;
constexpr uintptr_t kOriginalRainGenerate = 0x557C30;
constexpr uintptr_t kOriginalRainAsync = 0x557A30;
constexpr uintptr_t kOriginalSnowUninit = 0x558470;
constexpr uintptr_t kOriginalSnowGenerate = 0x5581B0;
constexpr uintptr_t kOriginalSnowAsync = 0x557FC0;
constexpr uintptr_t kOriginalInfinitySetWeather = 0x5D1750;
constexpr uintptr_t kOriginalInfinityGetView = 0x5CECB0;
constexpr uintptr_t kOriginalWeatherBroadcast = 0x436F50;
constexpr uintptr_t kOriginalSoundIsPlaying = 0x7A9AE0;
constexpr uintptr_t kOriginalSoundStop = 0x7AA910;
constexpr uintptr_t kOriginalSoundPlay = 0x7A9B10;
constexpr uintptr_t kOriginalSoundSetChannel = 0x7AA4B0;
constexpr uintptr_t kOriginalSoundSetVolume = 0x7AA730;

template <typename T>
T Load(const void* at)
{
    T value;
    std::memcpy(&value, at, sizeof(T));
    return value;
}

template <typename T>
void Store(void* at, const T& value)
{
    std::memcpy(at, &value, sizeof(T));
}

template <typename T>
T LoadGlobal(uintptr_t address)
{
    return Load<T>(reinterpret_cast<const void*>(address));
}

template <typename T>
void StoreGlobal(uintptr_t address, const T& value)
{
    Store<T>(reinterpret_cast<void*>(address), value);
}

uint32_t Ptr32(const void* pointer)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(pointer));
}

void Write8(uint8_t* at, size_t offset, uint8_t value)
{
    at[offset] = value;
}

void Write16(uint8_t* at, size_t offset, uint16_t value)
{
    Store<uint16_t>(at + offset, value);
}

void Write32(uint8_t* at, size_t offset, uint32_t value)
{
    Store<uint32_t>(at + offset, value);
}

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<SrandFn>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

int OriginalRand()
{
    return reinterpret_cast<RandFn>(static_cast<uintptr_t>(kVanillaRand))();
}

// ---------------------------------------------------------------------------
// The shared input.

enum class AreaArg : uint8_t {
    Null = 0,
    Area = 1,
    Other = 2,
};

enum class MasterMode : uint8_t {
    Area = 0,
    Other = 1,
    Null = 2,
};

struct Input {
    std::string name;
    uint32_t seed = 1;

    // CWeather fields.
    uint8_t overCast = 0;
    uint16_t lightningFreq = 0;
    uint16_t currentWeather = 0;
    uint16_t weatherLevel = 0;
    uint32_t weatherEndTime = 0;
    uint32_t weatherStageEndTime = 0;
    uint32_t weatherDuration = 0;
    uint32_t lastTimeChecked = 0;
    uint16_t windLevel = 0;
    uint32_t overCastColor = 0x00FFFFFFu;
    uint32_t durationCounter = 0;
    uint8_t windOn = 0;
    uint8_t upgrading = 0;
    uint32_t nextTimeToStartChecking = 0;
    uint32_t windVolumeLevel = 0;
    uint32_t rainVolumeLevel = 0;
    uint8_t reInitialize = 0;
    uint8_t rainInitialized = 0;
    uint8_t snowInitialized = 0;
    uint16_t rainDensity = 0;
    uint16_t snowDensity = 0;
    uint8_t rainLoading = 0;
    uint8_t rainResRefKind = 0; // 0 empty, 1 "AMB_E11"
    uint8_t windLoading = 0;

    // CSound::IsSoundPlaying stub answers.
    uint8_t rainSoundPlaying = 0;
    uint8_t windSoundPlaying = 0;

    // Game / area / session.
    uint32_t worldTime = 0;
    uint8_t weatherEnabled = 0;
    uint8_t areaType = 0;
    uint16_t rainProbability = 0;
    uint16_t snowProbability = 0;
    uint16_t lightningProbability = 0;
    uint8_t sessionOpen = 0;
    uint8_t sessionHosting = 0;
    uint8_t visibleNull = 0;
    MasterMode master = MasterMode::Area;
    AreaArg areaArg = AreaArg::Area;

    // Stub configuration.
    int32_t viewX = 0;
    int32_t viewY = 0;
    uint32_t flags = 0;
    int32_t rainLevel = 0;
    uint32_t rainLevelPct = 0;
    uint8_t forceOff = 0;
};

struct Outcome {
    std::string state;
    std::string log;
    int32_t nextRand = 0;
};

// ---------------------------------------------------------------------------
// Stub state.

std::vector<std::string> g_log;
const uint8_t* g_weatherBase = nullptr;
const uint8_t* g_area = nullptr;
const uint8_t* g_otherArea = nullptr;
const uint8_t* g_infinity = nullptr;
const uint8_t* g_visible = nullptr;
bool g_rainPlaying = false;
bool g_windPlaying = false;
int32_t g_viewX = 0;
int32_t g_viewY = 0;

std::string Hex(uint32_t value)
{
    char buffer[16];
    std::snprintf(buffer, sizeof(buffer), "0x%X", value);
    return buffer;
}

uint32_t OffsetFromWeather(const void* pointer)
{
    if (pointer == nullptr || g_weatherBase == nullptr) {
        return 0;
    }
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(pointer) - reinterpret_cast<uintptr_t>(g_weatherBase));
}

std::string WeatherSelf(const void* self)
{
    return "weather_off=" + Hex(OffsetFromWeather(self));
}

std::string AreaName(const void* pointer)
{
    if (pointer == nullptr) {
        return "null";
    }
    if (pointer == g_area) {
        return "area";
    }
    if (pointer == g_otherArea) {
        return "other";
    }
    return "unknown";
}

void Log(const std::string& line)
{
    g_log.push_back(line);
}

std::string JoinLog()
{
    std::string text;
    for (const std::string& line : g_log) {
        if (!text.empty()) {
            text += " | ";
        }
        text += line;
    }
    return text;
}

// Stub signatures use __fastcall with edx unused, matching __thiscall.

void __fastcall StubSetWind(void* self, void*, int32_t level, uint32_t pct, int32_t reset)
{
    char line[128];
    std::snprintf(line, sizeof(line), "SetWind(level=%d,pct=%u,reset=%d)", static_cast<int16_t>(level), pct, reset);
    Log(std::string(WeatherSelf(self)) + " " + line);
}

void __fastcall StubSetRainSound(void* self, void*, int32_t level, uint32_t pct)
{
    char line[128];
    std::snprintf(line, sizeof(line), "SetRainSound(level=%d,pct=%u)", static_cast<int16_t>(level), pct);
    Log(std::string(WeatherSelf(self)) + " " + line);
}

void __fastcall StubSetCurrentWeatherFlags(void* self, void*, void* area, uint32_t flags)
{
    char line[160];
    std::snprintf(line, sizeof(line), "SetCurrentWeather2(pArea=%s,flags=0x%04X)", AreaName(area).c_str(),
        flags & 0xFFFFu);
    Log(std::string(WeatherSelf(self)) + " " + line);
}

void __fastcall StubSetCurrentWeather3(void* self, void*, void* area, uint32_t time, uint32_t type)
{
    char line[160];
    std::snprintf(line, sizeof(line), "SetCurrentWeather3(pArea=%s,time=%u,type=%u)", AreaName(area).c_str(), time,
        type & 0xFFu);
    Log(std::string(WeatherSelf(self)) + " " + line);
}

void __fastcall StubCancelCurrentWeather(void* self, void*, void* area, uint32_t time)
{
    char line[160];
    std::snprintf(line, sizeof(line), "Cancel(pArea=%s,time=%u)", AreaName(area).c_str(), time);
    Log(std::string(WeatherSelf(self)) + " " + line);
}

void __fastcall StubResetWeather(void* self, void*, void* area)
{
    Log(std::string(WeatherSelf(self)) + " Reset(pArea=" + AreaName(area) + ")");
}

void __fastcall StubCheckWeather(void* self, void*)
{
    Log(std::string(WeatherSelf(self)) + " CheckWeather()");
}

void __fastcall StubUpdateRain(void* self, void*)
{
    Log(std::string(WeatherSelf(self)) + " UpdateRain()");
}

void __fastcall StubUpdateSnow(void* self, void*)
{
    Log(std::string(WeatherSelf(self)) + " UpdateSnow()");
}

uint8_t __fastcall StubRainUninit(void* self, void*)
{
    Log(std::string(WeatherSelf(self)) + " RainUnInit(off=" + Hex(OffsetFromWeather(self)) + ")");
    return 0;
}

uint8_t __fastcall StubSnowUninit(void* self, void*)
{
    Log(std::string(WeatherSelf(self)) + " SnowUnInit(off=" + Hex(OffsetFromWeather(self)) + ")");
    return 0;
}

uint8_t __fastcall StubRainAsync(void* self, void*)
{
    Log(std::string(WeatherSelf(self)) + " RainAsync(off=" + Hex(OffsetFromWeather(self)) + ")");
    return 0;
}

uint8_t __fastcall StubSnowAsync(void* self, void*)
{
    Log(std::string(WeatherSelf(self)) + " SnowAsync(off=" + Hex(OffsetFromWeather(self)) + ")");
    return 0;
}

void __fastcall StubRainGenerate(void* self, void*, const void* point, const void* rect)
{
    const int32_t* p = static_cast<const int32_t*>(point);
    const int32_t* r = static_cast<const int32_t*>(rect);
    char line[256];
    std::snprintf(line, sizeof(line), "RainGenerate(off=%s,pt=%d,%d,rect=%d,%d,%d,%d)",
        Hex(OffsetFromWeather(self)).c_str(), p[0], p[1], r[0], r[1], r[2], r[3]);
    Log(line);
}

void __fastcall StubSnowGenerate(void* self, void*, const void* point, const void* rect)
{
    const int32_t* p = static_cast<const int32_t*>(point);
    const int32_t* r = static_cast<const int32_t*>(rect);
    char line[256];
    std::snprintf(line, sizeof(line), "SnowGenerate(off=%s,pt=%d,%d,rect=%d,%d,%d,%d)",
        Hex(OffsetFromWeather(self)).c_str(), p[0], p[1], r[0], r[1], r[2], r[3]);
    Log(line);
}

void __fastcall StubInfinitySetWeather(void* self, void*, uint32_t color, int32_t weather, int32_t level,
    int32_t lightning)
{
    char line[200];
    std::snprintf(line, sizeof(line), "InfinitySetWeather(%s,color=0x%06X,weather=%d,level=%d,lightning=%d)",
        self == g_infinity ? "infinity ok" : "infinity bad", color & 0xFFFFFFu, weather, level, lightning);
    Log(line);
}

void __fastcall StubInfinityGetView(void* self, void*, int32_t* x, int32_t* y)
{
    Log(std::string("InfinityGetView(") + (self == g_infinity ? "infinity ok" : "infinity bad") + ")");
    if (x != nullptr) {
        *x = g_viewX;
    }
    if (y != nullptr) {
        *y = g_viewY;
    }
}

uint8_t __fastcall StubWeatherBroadcast(void* self, void*, uint32_t flags)
{
    (void)self;
    Log("WeatherBroadcast(flags=" + Hex(flags & 0xFFFFu) + ")");
    return 1;
}

uint8_t __fastcall StubSoundIsPlaying(void* self, void*)
{
    const uint32_t off = OffsetFromWeather(self);
    uint8_t playing = 0;
    if (self != nullptr && reinterpret_cast<const uint8_t*>(self) == g_weatherBase + kSndRainOffset) {
        playing = g_rainPlaying ? 1 : 0;
    } else if (self != nullptr && reinterpret_cast<const uint8_t*>(self) == g_weatherBase + kSndWindOffset) {
        playing = g_windPlaying ? 1 : 0;
    }
    Log("IsSoundPlaying(off=" + Hex(off) + ")->" + std::to_string(playing));
    return playing;
}

uint8_t __fastcall StubSoundStop(void* self, void*)
{
    Log("SoundStop(off=" + Hex(OffsetFromWeather(self)) + ")");
    return 1;
}

uint8_t __fastcall StubSoundPlay(void* self, void*, int32_t replay)
{
    Log("SoundPlay(off=" + Hex(OffsetFromWeather(self)) + ",replay=" + std::to_string(replay) + ")");
    return 1;
}

uint8_t __fastcall StubSoundSetChannel(void* self, void*, int32_t channel, uint32_t area)
{
    char line[160];
    std::snprintf(line, sizeof(line), "SoundSetChannel(off=%s,channel=%d,area=%u)",
        Hex(OffsetFromWeather(self)).c_str(), channel, area);
    Log(line);
    return 1;
}

uint8_t __fastcall StubSoundSetVolume(void* self, void*, int32_t volume)
{
    Log("SoundSetVolume(off=" + Hex(OffsetFromWeather(self)) + ",volume=" + std::to_string(volume) + ")");
    return 1;
}

// ---------------------------------------------------------------------------
// Ours's probe functions (noinline so the first relative call names the
// function to patch).

volatile int g_probeSink = 0;

__declspec(noinline) void ProbeSetWind(CWeather* w, int16_t level, uint32_t pct, uint8_t reset)
{
    w->SetWind(level, pct, reset);
    g_probeSink = 1;
}

__declspec(noinline) void ProbeSetRainSound(CWeather* w, int16_t level, uint32_t pct)
{
    w->SetRainSound(level, pct);
    g_probeSink = 2;
}

__declspec(noinline) void ProbeSetCurrentWeatherFlags(CWeather* w, CGameArea* area, WORD flags)
{
    w->SetCurrentWeather(area, flags);
    g_probeSink = 3;
}

__declspec(noinline) void ProbeSetCurrentWeather3(CWeather* w, CGameArea* area, ULONG time, BYTE type)
{
    w->SetCurrentWeather(area, time, type);
    g_probeSink = 4;
}

__declspec(noinline) void ProbeCancelCurrentWeather(CWeather* w, CGameArea* area, ULONG time)
{
    w->CancelCurrentWeather(area, time);
    g_probeSink = 5;
}

__declspec(noinline) void ProbeResetWeather(CWeather* w, CGameArea* area)
{
    w->ResetWeather(area);
    g_probeSink = 6;
}

__declspec(noinline) void ProbeCheckWeather(CWeather* w)
{
    w->CheckWeather();
    g_probeSink = 7;
}

__declspec(noinline) void ProbeUpdateRain(CWeather* w)
{
    w->UpdateRain();
    g_probeSink = 8;
}

__declspec(noinline) void ProbeUpdateSnow(CWeather* w)
{
    w->UpdateSnow();
    g_probeSink = 9;
}

__declspec(noinline) void ProbeRainUninit(CRainStorm* storm)
{
    storm->UnInitialize();
    g_probeSink = 10;
}

__declspec(noinline) void ProbeRainGenerate(CRainStorm* storm, const CPoint& point, const CRect& rect)
{
    storm->GenerateDrops(point, rect);
    g_probeSink = 11;
}

__declspec(noinline) void ProbeRainAsync(CRainStorm* storm)
{
    storm->AsynchronousUpdate();
    g_probeSink = 12;
}

__declspec(noinline) void ProbeSnowUninit(CSnowStorm* storm)
{
    storm->UnInitialize();
    g_probeSink = 13;
}

__declspec(noinline) void ProbeSnowGenerate(CSnowStorm* storm, const CPoint& point, const CRect& rect)
{
    storm->GenerateFlakes(point, rect);
    g_probeSink = 14;
}

__declspec(noinline) void ProbeSnowAsync(CSnowStorm* storm)
{
    storm->AsynchronousUpdate();
    g_probeSink = 15;
}

__declspec(noinline) void ProbeInfinitySetWeather(CInfinity* infinity, COLORREF color, SHORT weather, int level,
    int lightning)
{
    infinity->SetCurrentWeather(color, weather, level, lightning);
    g_probeSink = 16;
}

__declspec(noinline) void ProbeInfinityGetView(CInfinity* infinity, INT& x, INT& y)
{
    infinity->GetViewPosition(x, y);
    g_probeSink = 17;
}

__declspec(noinline) void ProbeWeatherBroadcast(CBaldurMessage* message, WORD flags)
{
    message->WeatherBroadcast(flags);
    g_probeSink = 18;
}

__declspec(noinline) uint8_t ProbeSoundIsPlaying(CSound* sound)
{
    const uint8_t rc = sound->IsSoundPlaying() ? 1 : 0;
    g_probeSink = 19;
    return rc;
}

__declspec(noinline) uint8_t ProbeSoundStop(CSound* sound)
{
    const uint8_t rc = sound->Stop() ? 1 : 0;
    g_probeSink = 20;
    return rc;
}

__declspec(noinline) uint8_t ProbeSoundPlay(CSound* sound, BOOL replay)
{
    const uint8_t rc = sound->Play(replay) ? 1 : 0;
    g_probeSink = 21;
    return rc;
}

__declspec(noinline) uint8_t ProbeSoundSetChannel(CSound* sound, int channel, DWORD_PTR area)
{
    const uint8_t rc = sound->SetChannel(channel, area) ? 1 : 0;
    g_probeSink = 22;
    return rc;
}

__declspec(noinline) uint8_t ProbeSoundSetVolume(CSound* sound, int volume)
{
    const uint8_t rc = sound->SetVolume(volume) ? 1 : 0;
    g_probeSink = 23;
    return rc;
}

struct OurAddresses {
    uintptr_t setWind = 0;
    uintptr_t setRainSound = 0;
    uintptr_t setCurrentWeatherFlags = 0;
    uintptr_t setCurrentWeather3 = 0;
    uintptr_t cancel = 0;
    uintptr_t reset = 0;
    uintptr_t check = 0;
    uintptr_t updateRain = 0;
    uintptr_t updateSnow = 0;
    uintptr_t rainUninit = 0;
    uintptr_t rainGenerate = 0;
    uintptr_t rainAsync = 0;
    uintptr_t snowUninit = 0;
    uintptr_t snowGenerate = 0;
    uintptr_t snowAsync = 0;
    uintptr_t infinitySetWeather = 0;
    uintptr_t infinityGetView = 0;
    uintptr_t weatherBroadcast = 0;
    uintptr_t soundIsPlaying = 0;
    uintptr_t soundStop = 0;
    uintptr_t soundPlay = 0;
    uintptr_t soundSetChannel = 0;
    uintptr_t soundSetVolume = 0;
};

uintptr_t Resolve(const void* probe)
{
    const uintptr_t address = oracle_test::ResolveProbeCall(probe);
    if (address == 0) {
        throw std::runtime_error("weather: could not resolve our hook address");
    }
    return address;
}

const OurAddresses& OursAddresses()
{
    static const OurAddresses addresses = [] {
        OurAddresses a;
        a.setWind = Resolve(reinterpret_cast<const void*>(&ProbeSetWind));
        a.setRainSound = Resolve(reinterpret_cast<const void*>(&ProbeSetRainSound));
        a.setCurrentWeatherFlags = Resolve(reinterpret_cast<const void*>(&ProbeSetCurrentWeatherFlags));
        a.setCurrentWeather3 = Resolve(reinterpret_cast<const void*>(&ProbeSetCurrentWeather3));
        a.cancel = Resolve(reinterpret_cast<const void*>(&ProbeCancelCurrentWeather));
        a.reset = Resolve(reinterpret_cast<const void*>(&ProbeResetWeather));
        a.check = Resolve(reinterpret_cast<const void*>(&ProbeCheckWeather));
        a.updateRain = Resolve(reinterpret_cast<const void*>(&ProbeUpdateRain));
        a.updateSnow = Resolve(reinterpret_cast<const void*>(&ProbeUpdateSnow));
        a.rainUninit = Resolve(reinterpret_cast<const void*>(&ProbeRainUninit));
        a.rainGenerate = Resolve(reinterpret_cast<const void*>(&ProbeRainGenerate));
        a.rainAsync = Resolve(reinterpret_cast<const void*>(&ProbeRainAsync));
        a.snowUninit = Resolve(reinterpret_cast<const void*>(&ProbeSnowUninit));
        a.snowGenerate = Resolve(reinterpret_cast<const void*>(&ProbeSnowGenerate));
        a.snowAsync = Resolve(reinterpret_cast<const void*>(&ProbeSnowAsync));
        a.infinitySetWeather = Resolve(reinterpret_cast<const void*>(&ProbeInfinitySetWeather));
        a.infinityGetView = Resolve(reinterpret_cast<const void*>(&ProbeInfinityGetView));
        a.weatherBroadcast = Resolve(reinterpret_cast<const void*>(&ProbeWeatherBroadcast));
        a.soundIsPlaying = Resolve(reinterpret_cast<const void*>(&ProbeSoundIsPlaying));
        a.soundStop = Resolve(reinterpret_cast<const void*>(&ProbeSoundStop));
        a.soundPlay = Resolve(reinterpret_cast<const void*>(&ProbeSoundPlay));
        a.soundSetChannel = Resolve(reinterpret_cast<const void*>(&ProbeSoundSetChannel));
        a.soundSetVolume = Resolve(reinterpret_cast<const void*>(&ProbeSoundSetVolume));
        return a;
    }();
    return addresses;
}

class Patches {
public:
    void Add(uintptr_t address, const void* target)
    {
        patches_.push_back(std::make_unique<oracle_test::EntryPatch>(address, target));
    }

    void Both(uintptr_t originalAddress, uintptr_t ourAddress, const void* target)
    {
        Add(originalAddress, target);
        Add(ourAddress, target);
    }

private:
    std::vector<std::unique_ptr<oracle_test::EntryPatch>> patches_;
};

// ---------------------------------------------------------------------------
// Environment fixtures.

struct OriginalEnv {
    uint8_t* chitin = nullptr;
    uint8_t* game = nullptr;
    uint8_t* area = nullptr;
    uint8_t* other = nullptr;
    uint8_t visibleNull = 0;
    uint32_t savedChitin = 0;
    uint32_t savedBaldur = 0;
    uint32_t savedMixer = 0;

    explicit OriginalEnv(const Input& in)
    {
        visibleNull = in.visibleNull;
        savedChitin = LoadGlobal<uint32_t>(kOriginalChitin);
        savedBaldur = LoadGlobal<uint32_t>(kOriginalBaldurChitin);
        savedMixer = LoadGlobal<uint32_t>(kOriginalSoundMixer);
        chitin = OriginalBlock(kChitinSize);
        game = OriginalBlock(kGameSize);
        area = OriginalBlock(kAreaSize);
        other = OriginalBlock(kAreaSize);
        Write32(chitin, kChitinObjectGame, Ptr32(game));
        Write8(chitin, kNetworkSessionOpen, in.sessionOpen ? 1 : 0);
        Write8(chitin, kNetworkHosting, in.sessionHosting ? 1 : 0);
        InitializeOriginalCriticalSection(chitin + kChitinLock);
        StoreGlobal<uint32_t>(kOriginalChitin, Ptr32(chitin));
        StoreGlobal<uint32_t>(kOriginalBaldurChitin, Ptr32(chitin));
        StoreGlobal<uint32_t>(kOriginalSoundMixer, Ptr32(chitin + kChitinSoundMixer));

        Write32(game, kGameWorldTime, in.worldTime);
        Write8(game, kGameVisibleArea, 0);
        Write32(game, kGameAreas, in.visibleNull ? 0 : Ptr32(area));
        uint32_t master = 0;
        if (in.master == MasterMode::Area) {
            master = Ptr32(area);
        } else if (in.master == MasterMode::Other) {
            master = Ptr32(other);
        }
        Write32(game, kGameAreaMaster, master);
        Write32(game, kGameWeatherEnabled, in.weatherEnabled ? 1u : 0u);

        Write16(area, kAreaType, in.areaType);
        Write16(area, kAreaRainProbability, in.rainProbability);
        Write16(area, kAreaSnowProbability, in.snowProbability);
        Write16(area, kAreaLightningProbability, in.lightningProbability);
    }

    ~OriginalEnv()
    {
        StoreGlobal<uint32_t>(kOriginalChitin, savedChitin);
        StoreGlobal<uint32_t>(kOriginalBaldurChitin, savedBaldur);
        StoreGlobal<uint32_t>(kOriginalSoundMixer, savedMixer);
    }

    uint8_t* AreaArg(const Input& in) const
    {
        switch (in.areaArg) {
        case AreaArg::Null:
            return nullptr;
        case AreaArg::Other:
            return other;
        case AreaArg::Area:
            break;
        }
        return area;
    }
};

struct OurEnv {
    uint8_t* chitin = nullptr;
    uint8_t* game = nullptr;
    uint8_t* area = nullptr;
    uint8_t* other = nullptr;
    uint8_t visibleNull = 0;
    CBaldurChitin* savedBaldur = nullptr;
    CChitin* savedChitin = nullptr;
    CSoundMixer* savedMixer = nullptr;
    bool lockInitialized = false;

    explicit OurEnv(const Input& in)
    {
        visibleNull = in.visibleNull;
        savedBaldur = g_pBaldurChitin;
        savedChitin = g_pChitin;
        savedMixer = CSound::m_pSoundMixer;
        chitin = new uint8_t[sizeof(CBaldurChitin)]();
        game = new uint8_t[sizeof(CInfGame)]();
        area = new uint8_t[sizeof(CGameArea)]();
        other = new uint8_t[sizeof(CGameArea)]();
        auto* chit = reinterpret_cast<CBaldurChitin*>(chitin);
        chit->m_pObjectGame = reinterpret_cast<CInfGame*>(game);
        chit->cNetwork.m_bConnectionEstablished = in.sessionOpen ? 1 : 0;
        chit->cNetwork.m_bIsHost = in.sessionHosting ? 1 : 0;
        InitializeCriticalSection(reinterpret_cast<CRITICAL_SECTION*>(chitin + kChitinLock));
        lockInitialized = true;
        g_pChitin = reinterpret_cast<CChitin*>(chit);
        g_pBaldurChitin = chit;
        CSound::m_pSoundMixer = reinterpret_cast<CSoundMixer*>(chitin + kChitinSoundMixer);

        auto* g = reinterpret_cast<CInfGame*>(game);
        g->m_worldTime.m_gameTime = in.worldTime;
        g->m_visibleArea = 0;
        g->m_gameAreas[0] = in.visibleNull ? nullptr : reinterpret_cast<CGameArea*>(area);
        if (in.master == MasterMode::Area) {
            g->m_pGameAreaMaster = reinterpret_cast<CGameArea*>(area);
        } else if (in.master == MasterMode::Other) {
            g->m_pGameAreaMaster = reinterpret_cast<CGameArea*>(other);
        } else {
            g->m_pGameAreaMaster = nullptr;
        }
        g->m_cOptions.m_bWeatherEnabled = in.weatherEnabled ? 1 : 0;

        auto* a = reinterpret_cast<CGameArea*>(area);
        a->m_header.m_areaType = in.areaType;
        a->m_header.m_rainProbability = in.rainProbability;
        a->m_header.m_snowProbability = in.snowProbability;
        a->m_header.m_lightningProbability = in.lightningProbability;
    }

    ~OurEnv()
    {
        if (lockInitialized) {
            DeleteCriticalSection(reinterpret_cast<CRITICAL_SECTION*>(chitin + kChitinLock));
        }
        g_pBaldurChitin = savedBaldur;
        g_pChitin = savedChitin;
        CSound::m_pSoundMixer = savedMixer;
        delete[] chitin;
        delete[] game;
        delete[] area;
        delete[] other;
    }

    CGameArea* AreaArg(const Input& in) const
    {
        switch (in.areaArg) {
        case AreaArg::Null:
            return nullptr;
        case AreaArg::Other:
            return reinterpret_cast<CGameArea*>(other);
        case AreaArg::Area:
            break;
        }
        return reinterpret_cast<CGameArea*>(area);
    }
};

const uint8_t* SentinelSnow()
{
    static uint8_t dummy = 0;
    return &dummy;
}

const uint8_t* SentinelRain()
{
    static uint8_t dummy = 0;
    return &dummy;
}

void FillWeather(uint8_t* raw, const Input& in)
{
    std::memset(raw, 0, kWeatherSize);
    auto* w = reinterpret_cast<CWeather*>(raw);
    w->m_bOverCast = in.overCast;
    w->m_nLightningFreq = in.lightningFreq;
    w->m_nCurrentWeather = in.currentWeather;
    w->m_nWeatherLevel = in.weatherLevel;
    w->m_nWeatherEndTime = in.weatherEndTime;
    w->m_nWeatherStageEndTime = in.weatherStageEndTime;
    w->m_nWeatherDuration = in.weatherDuration;
    w->m_nLastTimeChecked = in.lastTimeChecked;
    w->m_nWindLevel = in.windLevel;
    w->m_rgbCurrentOverCastColor = in.overCastColor;
    w->m_nDurationCounter = in.durationCounter;
    w->m_bWindOn = in.windOn;
    w->m_bUpgrading = in.upgrading;
    w->m_nNextTimeToStartChecking = in.nextTimeToStartChecking;
    w->m_nWindVolumeLevel = in.windVolumeLevel;
    w->m_nRainVolumeLevel = in.rainVolumeLevel;
    w->m_bReInitialize = in.reInitialize;
    w->m_snowStorm.m_pSnowFlakes = in.snowInitialized
        ? reinterpret_cast<CSnowFlake*>(const_cast<uint8_t*>(SentinelSnow()))
        : nullptr;
    w->m_snowStorm.m_nCurrentDensity = in.snowDensity;
    w->m_rainStorm.m_pRainDrops = in.rainInitialized
        ? reinterpret_cast<CRainDrop*>(const_cast<uint8_t*>(SentinelRain()))
        : nullptr;
    w->m_rainStorm.m_nCurrentDensity = in.rainDensity;

    uint8_t* rain = raw + kSndRainOffset;
    Write32(rain, kSoundBLoading, in.rainLoading);
    Write32(rain, kSoundPRes, 0);
    std::memset(rain + kSoundResRef, 0, 8);
    if (in.rainResRefKind == 1) {
        std::memcpy(rain + kSoundResRef, "AMB_E11", 7);
    }
    uint8_t* wind = raw + kSndWindOffset;
    Write32(wind, kSoundBLoading, in.windLoading);
    Write32(wind, kSoundPRes, 0);
    std::memset(wind + kSoundResRef, 0, 8);
}

std::string SoundState(const uint8_t* raw, size_t offset)
{
    const uint8_t* s = raw + offset;
    const uint8_t* rr = s + kSoundResRef;
    char buffer[512];
    std::snprintf(buffer, sizeof(buffer),
        "loading=%u,pres=%d,rr=%02X%02X%02X%02X%02X%02X%02X%02X,pos=%d,buf=%u,freq=%d,range=%d,rangeVol=%d,"
        "xyz=%d,%d,%d,pan=%d,vol=%d,f3c=%d,ch=%d,pri=%d,loop=%d,pitch=%d,volvar=%d,pos3d=%d,pbuf=%d,ff=%d,area=%u",
        Load<uint32_t>(s + kSoundBLoading), Load<uint32_t>(s + kSoundPRes) != 0 ? 1 : 0, rr[0], rr[1], rr[2], rr[3],
        rr[4], rr[5], rr[6], rr[7], Load<int32_t>(s + 0x14), Load<uint32_t>(s + 0x18),
        Load<int32_t>(s + 0x1C), Load<int32_t>(s + 0x20), Load<int32_t>(s + 0x24), Load<int32_t>(s + 0x28),
        Load<int32_t>(s + 0x2C), Load<int32_t>(s + 0x30), Load<int32_t>(s + 0x34), Load<int32_t>(s + kSoundVolume),
        Load<int32_t>(s + 0x3C), Load<int32_t>(s + kSoundChannel), Load<int32_t>(s + kSoundPriority),
        Load<int32_t>(s + kSoundLooping), Load<int32_t>(s + 0x4C), Load<int32_t>(s + 0x50),
        Load<int32_t>(s + 0x54), Load<uint32_t>(s + 0x58) != 0 ? 1 : 0, Load<int32_t>(s + 0x5C),
        Load<uint32_t>(s + kSoundArea));
    return buffer;
}
std::string DescribeWeather(const uint8_t* raw)
{
    const auto* w = reinterpret_cast<const CWeather*>(raw);
    char buffer[2048];
    std::snprintf(buffer, sizeof(buffer),
        "overcast=%u,lightning=%u,weather=%u,level=%u,end=%u,stage=%u,dur=%u,last=%u,windLevel=%u,color=0x%06X,"
        "counter=%u,windOn=%u,upgrading=%u,nextCheck=%u,windVol=%u,rainVol=%u,reinit=%u,"
        "snow={init=%d,den=%u,rect=%d,%d,%d,%d},rain={init=%d,den=%u,rect=%d,%d,%d,%d,gust=%d},"
        "sndRain={%s},sndWind={%s}",
        w->m_bOverCast, w->m_nLightningFreq, w->m_nCurrentWeather, w->m_nWeatherLevel, w->m_nWeatherEndTime,
        w->m_nWeatherStageEndTime, w->m_nWeatherDuration, w->m_nLastTimeChecked, w->m_nWindLevel,
        w->m_rgbCurrentOverCastColor & 0xFFFFFFu, w->m_nDurationCounter, w->m_bWindOn, w->m_bUpgrading,
        w->m_nNextTimeToStartChecking, w->m_nWindVolumeLevel, w->m_nRainVolumeLevel, w->m_bReInitialize,
        w->m_snowStorm.m_pSnowFlakes != nullptr ? 1 : 0, w->m_snowStorm.m_nCurrentDensity,
        w->m_snowStorm.m_rOldWorldViewPort.left, w->m_snowStorm.m_rOldWorldViewPort.top,
        w->m_snowStorm.m_rOldWorldViewPort.right, w->m_snowStorm.m_rOldWorldViewPort.bottom,
        w->m_rainStorm.m_pRainDrops != nullptr ? 1 : 0, w->m_rainStorm.m_nCurrentDensity,
        w->m_rainStorm.m_rOldWorldViewPort.left, w->m_rainStorm.m_rOldWorldViewPort.top,
        w->m_rainStorm.m_rOldWorldViewPort.right, w->m_rainStorm.m_rOldWorldViewPort.bottom,
        w->m_rainStorm.m_nWindGustCounter, SoundState(raw, kSndRainOffset).c_str(),
        SoundState(raw, kSndWindOffset).c_str());
    return buffer;
}

void ConfigureStubs(const Input& in, const uint8_t* weather, const uint8_t* area, const uint8_t* other,
    const uint8_t* infinity, const uint8_t* visible)
{
    g_log.clear();
    g_weatherBase = weather;
    g_area = area;
    g_otherArea = other;
    g_infinity = infinity;
    g_visible = visible;
    g_rainPlaying = in.rainSoundPlaying != 0;
    g_windPlaying = in.windSoundPlaying != 0;
    g_viewX = in.viewX;
    g_viewY = in.viewY;
}

void FinishOutcome(Outcome& out, const uint8_t* weather)
{
    out.state = DescribeWeather(weather);
    out.log = JoinLog();
}

void CompareOutcome(CaseContext& ctx, const Outcome& original, const Outcome& ours)
{
    oracle::Compare(ctx, original.state, ours.state);
    oracle::Compare(ctx, original.log, ours.log);
    oracle::Compare(ctx, original.nextRand, ours.nextRand);
}

// Convenience: run a patched original and our side with identical fixtures.
using MakePatchesFn = std::function<void(Patches&)>;

template <typename RunOriginal, typename RunOurs>
void RunOne(CaseContext& ctx, const Input& in, MakePatchesFn makePatches, RunOriginal runOriginal, RunOurs runOurs)
{
    ctx.SetInputs(in.name);
    Outcome original;
    ctx.CallOriginal([&] {
        OriginalEnv env(in);
        uint8_t* weather = OriginalBlock(kWeatherSize);
        runOriginal(env, weather, original, in, makePatches);
    });
    Outcome ours;
    {
        OurEnv env(in);
        uint8_t* weather = new uint8_t[kWeatherSize]();
        runOurs(env, weather, ours, in, makePatches);
        delete[] weather;
    }
    ctx.CountInputs(1);
    CompareOutcome(ctx, original, ours);
}

// ---------------------------------------------------------------------------
// 0x5553B0 CWeather::CWeather

void CtorCase(CaseContext& ctx)
{
    Input in;
    in.name = "ctor on zeroed storage";
    ctx.SetInputs(in.name);

    Outcome original;
    ctx.CallOriginal([&] {
        OriginalEnv env(in);
        uint8_t* weather = OriginalBlock(kWeatherSize);
        reinterpret_cast<void(__fastcall*)(void*, void*)>(kOriginalCtor)(weather, nullptr);
        FinishOutcome(original, weather);
    });

    Outcome ours;
    {
        OurEnv env(in);
        uint8_t* storage = new uint8_t[sizeof(CWeather)]();
        auto* weather = new (storage) CWeather();
        FinishOutcome(ours, storage);
        weather->~CWeather();
        delete[] storage;
    }
    ctx.CountInputs(1);
    CompareOutcome(ctx, original, ours);
}

// ---------------------------------------------------------------------------
// 0x555520 CWeather::~CWeather

void DtorCase(CaseContext& ctx)
{
    for (int variant = 0; variant < 3; ++variant) {
        Input in;
        in.name = "dtor variant " + std::to_string(variant);
        in.windOn = variant == 1 ? 1 : 0;
        in.rainLoading = variant == 2 ? 1 : 0;
        in.currentWeather = variant == 2 ? 1 : 0;
        in.weatherLevel = variant == 2 ? 4 : 0;
        in.rainVolumeLevel = variant == 2 ? 230 : 0;
        in.windVolumeLevel = variant == 1 ? 120 : 0;
        in.overCastColor = variant == 2 ? 0x123456 : 0xFFFFFF;

        ctx.SetInputs(in.name);
        Outcome original;
        ctx.CallOriginal([&] {
            OriginalEnv env(in);
            uint8_t* weather = OriginalBlock(kWeatherSize);
            auto* w = reinterpret_cast<CWeather*>(weather);
            reinterpret_cast<void(__fastcall*)(void*, void*)>(kOriginalCtor)(weather, nullptr);
            w->m_bWindOn = in.windOn;
            w->m_nCurrentWeather = in.currentWeather;
            w->m_nWeatherLevel = in.weatherLevel;
            w->m_nRainVolumeLevel = in.rainVolumeLevel;
            w->m_nWindVolumeLevel = in.windVolumeLevel;
            w->m_rgbCurrentOverCastColor = in.overCastColor;
            ConfigureStubs(in, weather, env.area, env.other, env.area + kAreaInfinity, env.area);
            g_log.clear();
            {
                Patches patches;
                patches.Both(kOriginalSetWind, OursAddresses().setWind, reinterpret_cast<const void*>(&StubSetWind));
                patches.Both(kOriginalSetRainSound, OursAddresses().setRainSound,
                    reinterpret_cast<const void*>(&StubSetRainSound));
                reinterpret_cast<void(__fastcall*)(void*, void*)>(kOriginalDtor)(weather, nullptr);
            }
            FinishOutcome(original, weather);
        });

        Outcome ours;
        {
            OurEnv env(in);
            uint8_t* storage = new uint8_t[sizeof(CWeather)]();
            auto* w = new (storage) CWeather();
            w->m_bWindOn = in.windOn;
            w->m_nCurrentWeather = in.currentWeather;
            w->m_nWeatherLevel = in.weatherLevel;
            w->m_nRainVolumeLevel = in.rainVolumeLevel;
            w->m_nWindVolumeLevel = in.windVolumeLevel;
            w->m_rgbCurrentOverCastColor = in.overCastColor;
            auto* area = reinterpret_cast<CGameArea*>(env.area);
            ConfigureStubs(in, storage, env.area, env.other, reinterpret_cast<const uint8_t*>(&area->m_cInfinity),
                env.area);
            g_log.clear();
            {
                Patches patches;
                patches.Both(kOriginalSetWind, OursAddresses().setWind, reinterpret_cast<const void*>(&StubSetWind));
                patches.Both(kOriginalSetRainSound, OursAddresses().setRainSound,
                    reinterpret_cast<const void*>(&StubSetRainSound));
                w->~CWeather();
            }
            FinishOutcome(ours, storage);
            delete[] storage;
        }
        ctx.CountInputs(1);
        CompareOutcome(ctx, original, ours);
    }
}

// ---------------------------------------------------------------------------
// 0x555640 CWeather::CancelCurrentWeather

void CancelCase(CaseContext& ctx)
{
    const uint16_t weathers[] = { 0, 1, 2 };
    const uint8_t areaTypes[] = { 0, 4 };
    for (int weatherIdx = 0; weatherIdx < 3; ++weatherIdx) {
        for (int areaIdx = 0; areaIdx < 2; ++areaIdx) {
            for (int areaArgIdx = 0; areaArgIdx < 2; ++areaArgIdx) {
                for (int session = 0; session < 4; ++session) {
                    Input in;
                    in.currentWeather = weathers[weatherIdx];
                    in.weatherLevel = 8;
                    in.lightningFreq = 0x40;
                    in.overCastColor = 0x112233;
                    in.windVolumeLevel = 150;
                    in.rainVolumeLevel = 150;
                    in.windOn = 1;
                    in.upgrading = 1;
                    in.durationCounter = 77;
                    in.windLevel = 32;
                    in.lastTimeChecked = 123;
                    in.nextTimeToStartChecking = 456;
                    in.areaType = areaTypes[areaIdx];
                    in.areaArg = areaArgIdx == 0 ? AreaArg::Null : AreaArg::Area;
                    in.master = MasterMode::Area;
                    in.sessionOpen = (session & 1) ? 1 : 0;
                    in.sessionHosting = (session & 2) ? 1 : 0;
                    in.worldTime = 9001;
                    in.seed = static_cast<uint32_t>(11 + weatherIdx * 31 + areaIdx * 7 + areaArgIdx * 3 + session);
                    in.rainInitialized = 1;
                    in.snowInitialized = 1;
                    in.name = "cancel weather=" + std::to_string(in.currentWeather) + " areaType="
                        + std::to_string(in.areaType) + " area=" + (in.areaArg == AreaArg::Null ? "null" : "area")
                        + " session=" + std::to_string(session);

                    auto makePatches = [](Patches& patches) {
                        const OurAddresses& ours = OursAddresses();
                        patches.Both(kOriginalRainUninit, ours.rainUninit,
                            reinterpret_cast<const void*>(&StubRainUninit));
                        patches.Both(kOriginalSnowUninit, ours.snowUninit,
                            reinterpret_cast<const void*>(&StubSnowUninit));
                        patches.Both(kOriginalSetWind, ours.setWind, reinterpret_cast<const void*>(&StubSetWind));
                        patches.Both(kOriginalSetRainSound, ours.setRainSound,
                            reinterpret_cast<const void*>(&StubSetRainSound));
                        patches.Both(kOriginalInfinitySetWeather, ours.infinitySetWeather,
                            reinterpret_cast<const void*>(&StubInfinitySetWeather));
                        patches.Both(kOriginalWeatherBroadcast, ours.weatherBroadcast,
                            reinterpret_cast<const void*>(&StubWeatherBroadcast));
                    };
                    RunOne(
                        ctx, in,
                        [&](Patches& patches) { makePatches(patches); },
                        [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                            FillWeather(weather, input);
                            ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity,
                                env.visibleNull ? nullptr : env.area);
                            Patches patches;
                            mk(patches);
                            OriginalSrand(input.seed);
                            reinterpret_cast<void(__fastcall*)(void*, void*, void*, uint32_t)>(
                                kOriginalCancelCurrentWeather)(weather, nullptr, env.AreaArg(input), input.worldTime);
                            out.nextRand = OriginalRand();
                            FinishOutcome(out, weather);
                        },
                        [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                            FillWeather(weather, input);
                            auto* area = reinterpret_cast<CGameArea*>(env.area);
                            ConfigureStubs(input, weather, env.area, env.other,
                                reinterpret_cast<const uint8_t*>(&area->m_cInfinity),
                                input.visibleNull ? nullptr : env.area);
                            Patches patches;
                            mk(patches);
                            iwd2r_srand(input.seed);
                            reinterpret_cast<CWeather*>(weather)->CancelCurrentWeather(env.AreaArg(input),
                                input.worldTime);
                            out.nextRand = iwd2r_rand();
                            FinishOutcome(out, weather);
                        });
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x555790 CWeather::CheckWeather

void CheckWeatherCase(CaseContext& ctx)
{
    const uint16_t rainProbs[] = { 0, 1, 50, 100, 101, 0x7FFF, 0x8000, 0xFFFF };
    const uint16_t snowProbs[] = { 0, 1, 50, 100, 0x8000 };
    const uint32_t hour = CTimerWorld::TIMESCALE_MSEC_PER_HOUR;
    for (int enabledIdx = 0; enabledIdx < 2; ++enabledIdx) {
        for (int visibleIdx = 0; visibleIdx < 2; ++visibleIdx) {
            for (int gate = 0; gate < 5; ++gate) {
                for (int areaTypeIdx = 0; areaTypeIdx < 2; ++areaTypeIdx) {
                    for (int probIdx = 0; probIdx < 8; ++probIdx) {
                        for (int snowIdx = 0; snowIdx < 5; ++snowIdx) {
                            if (((probIdx + snowIdx + gate + enabledIdx + visibleIdx + areaTypeIdx) % 3) != 0) {
                                continue; // keep the cross-product compact but broad
                            }
                            Input in;
                            in.weatherEnabled = enabledIdx == 1 ? 1 : 0;
                            in.visibleNull = visibleIdx == 0 ? 0 : 1;
                            in.areaType = areaTypeIdx == 1 ? 0x4 : 0;
                            in.rainProbability = rainProbs[probIdx];
                            in.snowProbability = snowProbs[snowIdx];
                            switch (gate) {
                            case 0:
                                in.worldTime = hour * 3;
                                in.lastTimeChecked = hour * 3;
                                in.nextTimeToStartChecking = hour * 2;
                                break;
                            case 1:
                                in.worldTime = hour * 3;
                                in.lastTimeChecked = hour * 3 - 1;
                                in.nextTimeToStartChecking = hour * 3 + 1;
                                break;
                            case 2:
                                in.worldTime = hour * 3 + 1;
                                in.lastTimeChecked = hour * 3;
                                in.nextTimeToStartChecking = hour * 2;
                                break;
                            case 3:
                                in.worldTime = hour * 3;
                                in.lastTimeChecked = hour * 3 - 1;
                                in.nextTimeToStartChecking = hour * 3;
                                break;
                            default:
                                in.worldTime = hour * 3 + 77;
                                in.lastTimeChecked = hour * 3;
                                in.nextTimeToStartChecking = hour * 3 + 10;
                                break;
                            }
                            in.seed = static_cast<uint32_t>(in.rainProbability * 131u + in.snowProbability * 17u
                                + gate + probIdx * 5u + snowIdx * 11u);
                            in.master = MasterMode::Area;
                            in.areaArg = AreaArg::Area;
                            in.name = "check enabled=" + std::to_string(enabledIdx)
                                + " visible=" + std::to_string(!in.visibleNull) + " gate=" + std::to_string(gate)
                                + " areaType=" + std::to_string(in.areaType)
                                + " rain=" + std::to_string(in.rainProbability)
                                + " snow=" + std::to_string(in.snowProbability);

                            RunOne(
                                ctx, in,
                                [](Patches& patches) {
                                    const OurAddresses& ours = OursAddresses();
                                    patches.Both(kOriginalSetCurrentWeather3, ours.setCurrentWeather3,
                                        reinterpret_cast<const void*>(&StubSetCurrentWeather3));
                                },
                                [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                                    FillWeather(weather, input);
                                    ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity,
                                        input.visibleNull ? nullptr : env.area);
                                    Patches patches;
                                    mk(patches);
                                    OriginalSrand(input.seed);
                                    reinterpret_cast<void(__fastcall*)(void*, void*)>(kOriginalCheckWeather)(
                                        weather, nullptr);
                                    out.nextRand = OriginalRand();
                                    FinishOutcome(out, weather);
                                },
                                [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                                    FillWeather(weather, input);
                                    auto* area = reinterpret_cast<CGameArea*>(env.area);
                                    ConfigureStubs(input, weather, env.area, env.other,
                                        reinterpret_cast<const uint8_t*>(&area->m_cInfinity),
                                        input.visibleNull ? nullptr : env.area);
                                    Patches patches;
                                    mk(patches);
                                    iwd2r_srand(input.seed);
                                    reinterpret_cast<CWeather*>(weather)->CheckWeather();
                                    out.nextRand = iwd2r_rand();
                                    FinishOutcome(out, weather);
                                });
                        }
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5559D0 CWeather::CompressTime

void CompressTimeCase(CaseContext& ctx)
{
    const uint16_t transition = CWeather::WEATHER_TRANSITION_TIME;
    const uint32_t duration = 5000;
    const uint32_t time = 100000;
    // AdvanceWeatherLevel computes nTime = time + 6*T + duration - endTime.
    struct Arm {
        const char* label;
        uint32_t nTime;
        int session; // 0 closed, 1 open
        int current;
        int masterMode;
        uint32_t seed;
    };
    const uint32_t d = duration;
    const uint32_t t = transition;
    std::vector<Arm> arms = {
        { "level0 upgrading", 50, 0, 1, 0, 3 },
        { "level0 upgrading session", 50, 1, 2, 0, 7 },
        { "level0 downgrading", d + 5 * t + 50, 0, 1, 0, 11 },
        { "level4 upgrading", t + 50, 0, 1, 0, 13 },
        { "level4 upgrading mp", t + 90, 1, 2, 0, 17 },
        { "level4 downgrading", d + 4 * t + 50, 0, 1, 0, 19 },
        { "level8 upgrading", 2 * t + 50, 0, 1, 0, 23 },
        { "level8 downgrading", d + 3 * t + 50, 0, 2, 0, 29 },
        { "level12 early", 3 * t + 50, 0, 1, 0, 31 },
        { "level12 mid", 5000, 1, 2, 0, 37 },
        { "level12 near end", d + 3 * t - 50, 0, 1, 0, 41 },
        { "expired level4", 0, 0, 1, 0, 43 },
    };
    for (const Arm& arm : arms) {
        for (int weather = 1; weather <= 2; ++weather) {
            Input in;
            in.currentWeather = static_cast<uint16_t>(weather);
            in.master = arm.masterMode == 0 ? MasterMode::Area : MasterMode::Other;
            in.areaArg = AreaArg::Area;
            in.worldTime = time;
            in.weatherDuration = duration;
            in.weatherEndTime = time + 6u * t + duration - arm.nTime;
            in.weatherLevel = 0;
            in.upgrading = 0;
            in.durationCounter = 45;
            in.overCastColor = 0x101010;
            in.sessionOpen = arm.session ? 1 : 0;
            in.sessionHosting = 0;
            in.lastTimeChecked = 1;
            in.rainDensity = 3;
            in.snowDensity = 5;
            in.seed = arm.seed + static_cast<uint32_t>(weather * 100);
            if (std::strcmp(arm.label, "expired level4") == 0) {
                // Make the expiry guard true: time > endTime (and no overflow).
                in.weatherEndTime = time - 1;
                in.worldTime = time;
            }
            in.name = std::string("compress ") + arm.label + " weather=" + std::to_string(weather);

            RunOne(
                ctx, in,
                [](Patches& patches) {
                    const OurAddresses& ours = OursAddresses();
                    patches.Both(kOriginalCancelCurrentWeather, ours.cancel,
                        reinterpret_cast<const void*>(&StubCancelCurrentWeather));
                    patches.Both(kOriginalSetWind, ours.setWind, reinterpret_cast<const void*>(&StubSetWind));
                    patches.Both(kOriginalSetRainSound, ours.setRainSound,
                        reinterpret_cast<const void*>(&StubSetRainSound));
                    patches.Both(kOriginalInfinitySetWeather, ours.infinitySetWeather,
                        reinterpret_cast<const void*>(&StubInfinitySetWeather));
                },
                [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                    FillWeather(weather, input);
                    ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity,
                        input.visibleNull ? nullptr : env.area);
                    Patches patches;
                    mk(patches);
                    OriginalSrand(input.seed);
                    reinterpret_cast<void(__fastcall*)(void*, void*)>(kOriginalCompressTime)(weather, nullptr);
                    out.nextRand = OriginalRand();
                    FinishOutcome(out, weather);
                },
                [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                    FillWeather(weather, input);
                    auto* area = reinterpret_cast<CGameArea*>(env.area);
                    ConfigureStubs(input, weather, env.area, env.other,
                        reinterpret_cast<const uint8_t*>(&area->m_cInfinity),
                        input.visibleNull ? nullptr : env.area);
                    Patches patches;
                    mk(patches);
                    iwd2r_srand(input.seed);
                    reinterpret_cast<CWeather*>(weather)->CompressTime();
                    out.nextRand = iwd2r_rand();
                    FinishOutcome(out, weather);
                });
        }
    }
    // currentWeather == 0 returns before touching the game.
    {
        Input in;
        in.currentWeather = 0;
        in.master = MasterMode::Area;
        in.worldTime = time;
        in.weatherEndTime = time;
        in.name = "compress weather=0 early return";
        RunOne(
            ctx, in,
            [](Patches& patches) {
                const OurAddresses& ours = OursAddresses();
                patches.Both(kOriginalCancelCurrentWeather, ours.cancel,
                    reinterpret_cast<const void*>(&StubCancelCurrentWeather));
                patches.Both(kOriginalSetWind, ours.setWind, reinterpret_cast<const void*>(&StubSetWind));
                patches.Both(kOriginalSetRainSound, ours.setRainSound,
                    reinterpret_cast<const void*>(&StubSetRainSound));
                patches.Both(kOriginalInfinitySetWeather, ours.infinitySetWeather,
                    reinterpret_cast<const void*>(&StubInfinitySetWeather));
            },
            [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                FillWeather(weather, input);
                ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity, env.area);
                Patches patches;
                mk(patches);
                OriginalSrand(input.seed);
                reinterpret_cast<void(__fastcall*)(void*, void*)>(kOriginalCompressTime)(weather, nullptr);
                out.nextRand = OriginalRand();
                FinishOutcome(out, weather);
            },
            [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                FillWeather(weather, input);
                auto* area = reinterpret_cast<CGameArea*>(env.area);
                ConfigureStubs(input, weather, env.area, env.other,
                    reinterpret_cast<const uint8_t*>(&area->m_cInfinity), env.area);
                Patches patches;
                mk(patches);
                iwd2r_srand(input.seed);
                reinterpret_cast<CWeather*>(weather)->CompressTime();
                out.nextRand = iwd2r_rand();
                FinishOutcome(out, weather);
            });
    }
}

// ---------------------------------------------------------------------------
// 0x555D60 CWeather::ResetWeather

void ResetWeatherCase(CaseContext& ctx)
{
    const uint16_t levels[] = { 0, 4, 8, 12 };
    struct Gate {
        const char* label;
        uint16_t weather;
        uint8_t reinit;
        uint8_t enabled;
        uint8_t areaType;
        uint8_t areaArg; // 0 null, 1 area, 2 other
        MasterMode master;
        uint8_t drops;
        uint8_t flakes;
        uint8_t session;
    };
    std::vector<Gate> gates = {
        { "weather0 early", 0, 1, 1, 4, 1, MasterMode::Area, 0, 0, 0 },
        { "area null early", 1, 1, 1, 4, 0, MasterMode::Area, 0, 0, 0 },
        { "area other early", 1, 1, 1, 4, 2, MasterMode::Area, 0, 0, 0 },
        { "indoor cancel", 1, 1, 1, 0, 1, MasterMode::Area, 0, 0, 0 },
        { "disabled return", 1, 1, 0, 4, 1, MasterMode::Area, 0, 0, 0 },
        { "no reinit setcurrent", 1, 0, 1, 4, 1, MasterMode::Area, 0, 0, 0 },
        { "no reinit session", 2, 0, 1, 4, 1, MasterMode::Area, 1, 1, 1 },
    };
    for (const Gate& gate : gates) {
        for (int weather = 1; weather <= 2; ++weather) {
            if (gate.weather != 0 && weather != gate.weather) {
                continue;
            }
            Input in;
            in.currentWeather = gate.weather;
            in.weatherLevel = 0;
            in.upgrading = 1;
            in.worldTime = 20000;
            in.weatherDuration = 3000;
            in.weatherEndTime = 23000;
            in.weatherStageEndTime = 15000;
            in.durationCounter = 99;
            in.lastTimeChecked = 1234;
            in.overCastColor = 0x100000;
            in.lightningFreq = 0x40;
            in.reInitialize = gate.reinit;
            in.weatherEnabled = gate.enabled;
            in.areaType = gate.areaType;
            in.areaArg = static_cast<AreaArg>(gate.areaArg);
            in.master = gate.master;
            in.rainInitialized = gate.drops;
            in.snowInitialized = gate.flakes;
            in.sessionOpen = gate.session;
            in.sessionHosting = 0;
            in.viewX = 321;
            in.viewY = -45;
            in.rainVolumeLevel = 88;
            in.windVolumeLevel = 77;
            in.seed = static_cast<uint32_t>(101 + gate.areaType + gate.areaArg * 7 + gate.drops * 13
                + gate.flakes * 17 + gate.session * 19 + weather);
            in.name = std::string("reset ") + gate.label + " weather=" + std::to_string(in.currentWeather);
            RunOne(
                ctx, in,
                [](Patches& patches) {
                    const OurAddresses& ours = OursAddresses();
                    patches.Both(kOriginalCancelCurrentWeather, ours.cancel,
                        reinterpret_cast<const void*>(&StubCancelCurrentWeather));
                    patches.Both(kOriginalSetWind, ours.setWind, reinterpret_cast<const void*>(&StubSetWind));
                    patches.Both(kOriginalSetRainSound, ours.setRainSound,
                        reinterpret_cast<const void*>(&StubSetRainSound));
                    patches.Both(kOriginalInfinitySetWeather, ours.infinitySetWeather,
                        reinterpret_cast<const void*>(&StubInfinitySetWeather));
                    patches.Both(kOriginalInfinityGetView, ours.infinityGetView,
                        reinterpret_cast<const void*>(&StubInfinityGetView));
                    patches.Both(kOriginalRainGenerate, ours.rainGenerate,
                        reinterpret_cast<const void*>(&StubRainGenerate));
                    patches.Both(kOriginalSnowGenerate, ours.snowGenerate,
                        reinterpret_cast<const void*>(&StubSnowGenerate));
                },
                [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                    FillWeather(weather, input);
                    ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity, env.area);
                    Patches patches;
                    mk(patches);
                    OriginalSrand(input.seed);
                    reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(kOriginalResetWeather)(
                        weather, nullptr, env.AreaArg(input));
                    out.nextRand = OriginalRand();
                    FinishOutcome(out, weather);
                },
                [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                    FillWeather(weather, input);
                    auto* area = reinterpret_cast<CGameArea*>(env.area);
                    ConfigureStubs(input, weather, env.area, env.other,
                        reinterpret_cast<const uint8_t*>(&area->m_cInfinity), env.area);
                    Patches patches;
                    mk(patches);
                    iwd2r_srand(input.seed);
                    reinterpret_cast<CWeather*>(weather)->ResetWeather(env.AreaArg(input));
                    out.nextRand = iwd2r_rand();
                    FinishOutcome(out, weather);
                });
        }
    }
    // Headless matrix through the re-initialization table.
    for (uint16_t level : levels) {
        for (int upgrading = 0; upgrading < 2; ++upgrading) {
            if (level == 12 && upgrading == 0) {
                continue;
            }
            for (int weather = 1; weather <= 2; ++weather) {
                for (int areaTypeIdx = 0; areaTypeIdx < 2; ++areaTypeIdx) {
                    for (int initIdx = 0; initIdx < 2; ++initIdx) {
                        for (int session = 0; session < 2; ++session) {
                            Input in;
                            in.name = "reset level=" + std::to_string(level) + " up=" + std::to_string(upgrading)
                                + " weather=" + std::to_string(weather)
                                + " areaType=" + std::to_string(areaTypeIdx * 4)
                                + " resumed=" + std::to_string(initIdx)
                                + " session=" + std::to_string(session);
                            in.currentWeather = static_cast<uint16_t>(weather);
                            in.weatherLevel = level;
                            in.upgrading = static_cast<uint8_t>(upgrading);
                            in.reInitialize = 1;
                            in.weatherEnabled = 1;
                            in.areaType = areaTypeIdx ? 4 : 0;
                            in.worldTime = 40000 + level * 3;
                            in.weatherDuration = 4000;
                            in.weatherEndTime = 45000;
                            in.durationCounter = 0;
                            in.lastTimeChecked = 10;
                            in.overCastColor = 0x200000;
                            in.areaArg = AreaArg::Area;
                            in.master = MasterMode::Area;
                            in.rainInitialized = static_cast<uint8_t>(weather == 1 ? initIdx : 0);
                            in.snowInitialized = static_cast<uint8_t>(weather == 2 ? initIdx : 0);
                            in.sessionOpen = session ? 1 : 0;
                            in.sessionHosting = 0;
                            in.viewX = 11;
                            in.viewY = 22;
                            in.seed = static_cast<uint32_t>(level * 37 + upgrading * 5 + weather * 11 + areaTypeIdx * 3
                                + initIdx * 7 + session * 13 + 1000);
                            RunOne(
                                ctx, in,
                                [](Patches& patches) {
                                    const OurAddresses& ours = OursAddresses();
                                    patches.Both(kOriginalCancelCurrentWeather, ours.cancel,
                                        reinterpret_cast<const void*>(&StubCancelCurrentWeather));
                                    patches.Both(kOriginalSetWind, ours.setWind,
                                        reinterpret_cast<const void*>(&StubSetWind));
                                    patches.Both(kOriginalSetRainSound, ours.setRainSound,
                                        reinterpret_cast<const void*>(&StubSetRainSound));
                                    patches.Both(kOriginalInfinitySetWeather, ours.infinitySetWeather,
                                        reinterpret_cast<const void*>(&StubInfinitySetWeather));
                                    patches.Both(kOriginalInfinityGetView, ours.infinityGetView,
                                        reinterpret_cast<const void*>(&StubInfinityGetView));
                                    patches.Both(kOriginalRainGenerate, ours.rainGenerate,
                                        reinterpret_cast<const void*>(&StubRainGenerate));
                                    patches.Both(kOriginalSnowGenerate, ours.snowGenerate,
                                        reinterpret_cast<const void*>(&StubSnowGenerate));
                                },
                                [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                                    FillWeather(weather, input);
                                    ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity,
                                        env.area);
                                    Patches patches;
                                    mk(patches);
                                    OriginalSrand(input.seed);
                                    reinterpret_cast<void(__fastcall*)(void*, void*, void*)>(
                                        kOriginalResetWeather)(weather, nullptr, env.AreaArg(input));
                                    out.nextRand = OriginalRand();
                                    FinishOutcome(out, weather);
                                },
                                [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                                    FillWeather(weather, input);
                                    auto* area = reinterpret_cast<CGameArea*>(env.area);
                                    ConfigureStubs(input, weather, env.area, env.other,
                                        reinterpret_cast<const uint8_t*>(&area->m_cInfinity), env.area);
                                    Patches patches;
                                    mk(patches);
                                    iwd2r_srand(input.seed);
                                    reinterpret_cast<CWeather*>(weather)->ResetWeather(env.AreaArg(input));
                                    out.nextRand = iwd2r_rand();
                                    FinishOutcome(out, weather);
                                });
                        }
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x556190 CWeather::SetCurrentWeather(CGameArea*, WORD)

void SetCurrentWeatherFlagsCase(CaseContext& ctx)
{
    const uint16_t flagsList[] = { 0x0000, 0x0001, 0x0002, 0x0100, 0x0051, 0x0043, 0x00C3, 0x01FF, 0xFFFF };
    for (int session = 0; session < 4; ++session) {
        for (int enabled = 0; enabled < 2; ++enabled) {
            for (int areaArg = 0; areaArg < 2; ++areaArg) {
                for (int flagIdx = 0; flagIdx < 9; ++flagIdx) {
                    if (((flagIdx + session + enabled + areaArg) % 2) != 0) {
                        continue;
                    }
                    Input in;
                    in.sessionOpen = (session & 1) ? 1 : 0;
                    in.sessionHosting = (session & 2) ? 1 : 0;
                    in.weatherEnabled = enabled ? 1 : 0;
                    in.areaArg = areaArg ? AreaArg::Area : AreaArg::Null;
                    in.master = MasterMode::Area;
                    in.worldTime = 5555;
                    in.flags = flagsList[flagIdx];
                    in.rainVolumeLevel = 11;
                    in.currentWeather = 2;
                    in.upgrading = 0;
                    in.nextTimeToStartChecking = 99;
                    in.name = "setflags session=" + std::to_string(session) + " enabled=" + std::to_string(enabled)
                        + " area=" + (areaArg ? "area" : "null") + " flags=0x" + Hex(flagsList[flagIdx]);
                    RunOne(
                        ctx, in,
                        [](Patches& patches) {
                            const OurAddresses& ours = OursAddresses();
                            patches.Both(kOriginalCancelCurrentWeather, ours.cancel,
                                reinterpret_cast<const void*>(&StubCancelCurrentWeather));
                            patches.Both(kOriginalResetWeather, ours.reset,
                                reinterpret_cast<const void*>(&StubResetWeather));
                        },
                        [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                            FillWeather(weather, input);
                            ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity,
                                env.area);
                            Patches patches;
                            mk(patches);
                            OriginalSrand(input.seed);
                            reinterpret_cast<void(__fastcall*)(void*, void*, void*, uint32_t)>(
                                kOriginalSetCurrentWeatherFlags)(weather, nullptr, env.AreaArg(input),
                                input.flags);
                            out.nextRand = OriginalRand();
                            FinishOutcome(out, weather);
                        },
                        [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                            FillWeather(weather, input);
                            auto* area = reinterpret_cast<CGameArea*>(env.area);
                            ConfigureStubs(input, weather, env.area, env.other,
                                reinterpret_cast<const uint8_t*>(&area->m_cInfinity), env.area);
                            Patches patches;
                            mk(patches);
                            iwd2r_srand(input.seed);
                            reinterpret_cast<CWeather*>(weather)->SetCurrentWeather(env.AreaArg(input),
                                static_cast<WORD>(input.flags));
                            out.nextRand = iwd2r_rand();
                            FinishOutcome(out, weather);
                        });
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x556550 CWeather::SetRainSound

void SetRainSoundCase(CaseContext& ctx)
{
    const int16_t levels[] = { 0, 4, 8, 12, 1, 16, 32 };
    const uint32_t pcts[] = { 0, 1, 75, 149, 150, 151, 300, 1000 };
    const uint8_t resRefs[] = { 0, 1 };
    for (int16_t level : levels) {
        for (uint32_t pct : pcts) {
            for (int playing = 0; playing < 2; ++playing) {
                for (int areaTypeIdx = 0; areaTypeIdx < 2; ++areaTypeIdx) {
                    for (int resIdx = 0; resIdx < 2; ++resIdx) {
                        if (level == 0 && pct != 0 && pct != 150) {
                            continue; // pct is ignored for level 0
                        }
                        if (playing == 1 && resIdx == 1 && level != 0) {
                            continue; // playing skips the resref path; one arm enough
                        }
                        Input in;
                        in.name = "rainsound level=" + std::to_string(level) + " pct=" + std::to_string(pct)
                            + " playing=" + std::to_string(playing)
                            + " areaType=" + std::to_string(areaTypeIdx ? 4 : 0)
                            + " rr=" + std::to_string(resIdx ? 1 : 0);
                        in.rainLevel = level;
                        in.rainLevelPct = pct;
                        in.rainSoundPlaying = static_cast<uint8_t>(playing);
                        in.areaType = areaTypeIdx ? 4 : 0;
                        // Non-zero levels with a stopped sound execute the inline
                        // SetResRef; pre-seed SOUND_RAIN there so it short-circuits
                        // without the engine's CDimm resource manager.
                        in.rainResRefKind = level != 0 ? 1 : resRefs[resIdx];
                        in.rainLoading = resIdx == 1 ? 1 : 0;
                        in.master = MasterMode::Area;
                        in.areaArg = AreaArg::Area;
                        in.rainVolumeLevel = 777;
                        in.windVolumeLevel = 888;
                        in.seed = static_cast<uint32_t>(level * 13 + pct * 3 + playing * 17 + areaTypeIdx * 29
                            + resIdx * 31 + 500);
                        RunOne(
                            ctx, in,
                            [](Patches& patches) {
                                const OurAddresses& ours = OursAddresses();
                                patches.Both(kOriginalSoundIsPlaying, ours.soundIsPlaying,
                                    reinterpret_cast<const void*>(&StubSoundIsPlaying));
                                patches.Both(kOriginalSoundStop, ours.soundStop,
                                    reinterpret_cast<const void*>(&StubSoundStop));
                                patches.Both(kOriginalSoundPlay, ours.soundPlay,
                                    reinterpret_cast<const void*>(&StubSoundPlay));
                                patches.Both(kOriginalSoundSetChannel, ours.soundSetChannel,
                                    reinterpret_cast<const void*>(&StubSoundSetChannel));
                                patches.Both(kOriginalSoundSetVolume, ours.soundSetVolume,
                                    reinterpret_cast<const void*>(&StubSoundSetVolume));
                            },
                            [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                                FillWeather(weather, input);
                                ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity,
                                    env.area);
                                Patches patches;
                                mk(patches);
                                OriginalSrand(input.seed);
                                reinterpret_cast<void(__fastcall*)(void*, void*, int32_t, uint32_t)>(
                                    kOriginalSetRainSound)(weather, nullptr, input.rainLevel, input.rainLevelPct);
                                out.nextRand = OriginalRand();
                                FinishOutcome(out, weather);
                            },
                            [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                                FillWeather(weather, input);
                                auto* area = reinterpret_cast<CGameArea*>(env.area);
                                ConfigureStubs(input, weather, env.area, env.other,
                                    reinterpret_cast<const uint8_t*>(&area->m_cInfinity), env.area);
                                Patches patches;
                                mk(patches);
                                iwd2r_srand(input.seed);
                                reinterpret_cast<CWeather*>(weather)->SetRainSound(static_cast<SHORT>(input.rainLevel),
                                    input.rainLevelPct);
                                out.nextRand = iwd2r_rand();
                                FinishOutcome(out, weather);
                            });
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x556EA0 CWeather::OnAreaChange

void OnAreaChangeCase(CaseContext& ctx)
{
    const uint16_t weathers[] = { 0, 1, 2, 3 };
    const uint16_t levels[] = { 0, 4, 8, 12, 2 };
    for (uint16_t weather : weathers) {
        for (int forceOff = 0; forceOff < 2; ++forceOff) {
            for (int areaTypeIdx = 0; areaTypeIdx < 2; ++areaTypeIdx) {
                for (int playing = 0; playing < 2; ++playing) {
                    for (int windOn = 0; windOn < 2; ++windOn) {
                        for (uint16_t level : levels) {
                            if (weather != 1 && (forceOff != 0 || areaTypeIdx != 0 || playing != 0 || windOn != 0 || level != 0)) {
                                continue; // currentWeather != 1 is a no-op; one arm each
                            }
                            Input in;
                            in.name = "onareachange weather=" + std::to_string(weather)
                                + " forceOff=" + std::to_string(forceOff)
                                + " areaType=" + std::to_string(areaTypeIdx ? 4 : 0)
                                + " playing=" + std::to_string(playing)
                                + " windOn=" + std::to_string(windOn) + " level=" + std::to_string(level);
                            in.currentWeather = weather;
                            in.forceOff = static_cast<uint8_t>(forceOff);
                            in.areaType = areaTypeIdx ? 4 : 0;
                            in.rainSoundPlaying = static_cast<uint8_t>(playing);
                            in.windOn = static_cast<uint8_t>(windOn);
                            in.weatherLevel = level;
                            in.windVolumeLevel = 111;
                            in.rainVolumeLevel = 222;
                            in.master = MasterMode::Area;
                            in.areaArg = AreaArg::Area;
                            in.seed = static_cast<uint32_t>(weather * 31 + forceOff * 7 + areaTypeIdx * 3
                                + playing * 5 + windOn * 11 + level * 13 + 700);
                            RunOne(
                                ctx, in,
                                [](Patches& patches) {
                                    const OurAddresses& ours = OursAddresses();
                                    patches.Both(kOriginalSoundIsPlaying, ours.soundIsPlaying,
                                        reinterpret_cast<const void*>(&StubSoundIsPlaying));
                                    patches.Both(kOriginalSetWind, ours.setWind,
                                        reinterpret_cast<const void*>(&StubSetWind));
                                    patches.Both(kOriginalSetRainSound, ours.setRainSound,
                                        reinterpret_cast<const void*>(&StubSetRainSound));
                                },
                                [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                                    FillWeather(weather, input);
                                    ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity,
                                        env.area);
                                    Patches patches;
                                    mk(patches);
                                    OriginalSrand(input.seed);
                                    reinterpret_cast<void(__fastcall*)(void*, void*, int32_t)>(
                                        kOriginalOnAreaChange)(weather, nullptr, input.forceOff);
                                    out.nextRand = OriginalRand();
                                    FinishOutcome(out, weather);
                                },
                                [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                                    FillWeather(weather, input);
                                    auto* area = reinterpret_cast<CGameArea*>(env.area);
                                    ConfigureStubs(input, weather, env.area, env.other,
                                        reinterpret_cast<const uint8_t*>(&area->m_cInfinity), env.area);
                                    Patches patches;
                                    mk(patches);
                                    iwd2r_srand(input.seed);
                                    reinterpret_cast<CWeather*>(weather)->OnAreaChange(input.forceOff);
                                    out.nextRand = iwd2r_rand();
                                    FinishOutcome(out, weather);
                                });
                        }
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x556FF0 CWeather::Update

void UpdateCase(CaseContext& ctx)
{
    const uint16_t weathers[] = { 0, 1, 2, 3 };
    for (uint16_t weather : weathers) {
        for (int enabled = 0; enabled < 2; ++enabled) {
            for (int levelIdx = 0; levelIdx < 2; ++levelIdx) {
                for (int initIdx = 0; initIdx < 2; ++initIdx) {
                    Input in;
                    in.name = "update weather=" + std::to_string(weather) + " enabled=" + std::to_string(enabled)
                        + " level=" + std::to_string(levelIdx ? 8 : 0)
                        + " stormInit=" + std::to_string(initIdx);
                    in.currentWeather = weather;
                    in.weatherEnabled = static_cast<uint8_t>(enabled);
                    in.weatherLevel = levelIdx ? 8 : 0;
                    in.rainInitialized = static_cast<uint8_t>(initIdx);
                    in.snowInitialized = static_cast<uint8_t>(initIdx);
                    in.worldTime = 3333;
                    in.areaType = 4;
                    in.master = MasterMode::Area;
                    in.areaArg = AreaArg::Area;
                    RunOne(
                        ctx, in,
                        [](Patches& patches) {
                            const OurAddresses& ours = OursAddresses();
                            patches.Both(kOriginalUpdateRain, ours.updateRain,
                                reinterpret_cast<const void*>(&StubUpdateRain));
                            patches.Both(kOriginalUpdateSnow, ours.updateSnow,
                                reinterpret_cast<const void*>(&StubUpdateSnow));
                            patches.Both(kOriginalCheckWeather, ours.check,
                                reinterpret_cast<const void*>(&StubCheckWeather));
                            patches.Both(kOriginalCancelCurrentWeather, ours.cancel,
                                reinterpret_cast<const void*>(&StubCancelCurrentWeather));
                            patches.Both(kOriginalRainAsync, ours.rainAsync,
                                reinterpret_cast<const void*>(&StubRainAsync));
                            patches.Both(kOriginalSnowAsync, ours.snowAsync,
                                reinterpret_cast<const void*>(&StubSnowAsync));
                            patches.Both(kOriginalRainUninit, ours.rainUninit,
                                reinterpret_cast<const void*>(&StubRainUninit));
                            patches.Both(kOriginalSnowUninit, ours.snowUninit,
                                reinterpret_cast<const void*>(&StubSnowUninit));
                            patches.Both(kOriginalSetWind, ours.setWind,
                                reinterpret_cast<const void*>(&StubSetWind));
                            patches.Both(kOriginalSetRainSound, ours.setRainSound,
                                reinterpret_cast<const void*>(&StubSetRainSound));
                            patches.Both(kOriginalSetCurrentWeather3, ours.setCurrentWeather3,
                                reinterpret_cast<const void*>(&StubSetCurrentWeather3));
                            patches.Both(kOriginalInfinitySetWeather, ours.infinitySetWeather,
                                reinterpret_cast<const void*>(&StubInfinitySetWeather));
                            patches.Both(kOriginalWeatherBroadcast, ours.weatherBroadcast,
                                reinterpret_cast<const void*>(&StubWeatherBroadcast));
                        },
                        [](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                            FillWeather(weather, input);
                            ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity,
                                env.area);
                            Patches patches;
                            mk(patches);
                            OriginalSrand(input.seed);
                            reinterpret_cast<void(__fastcall*)(void*, void*)>(kOriginalUpdate)(weather, nullptr);
                            out.nextRand = OriginalRand();
                            FinishOutcome(out, weather);
                        },
                        [](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                            FillWeather(weather, input);
                            auto* area = reinterpret_cast<CGameArea*>(env.area);
                            ConfigureStubs(input, weather, env.area, env.other,
                                reinterpret_cast<const uint8_t*>(&area->m_cInfinity), env.area);
                            Patches patches;
                            mk(patches);
                            iwd2r_srand(input.seed);
                            reinterpret_cast<CWeather*>(weather)->Update();
                            out.nextRand = iwd2r_rand();
                            FinishOutcome(out, weather);
                        });
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x5570C0 CWeather::UpdateRain and 0x5575D0 CWeather::UpdateSnow

struct UpdateStageInput {
    std::string name;
    uint16_t currentWeather;
    uint16_t weatherLevel;
    uint8_t upgrading;
    uint32_t time;
    uint32_t lastTimeChecked;
    uint32_t stageEndTime;
    uint32_t durationCounter;
    uint32_t weatherDuration;
    uint32_t weatherEndTime;
    uint32_t seed;
    uint16_t areaType;
    uint16_t rainProbability;
    uint8_t sessionOpen;
    MasterMode master;
    uint8_t visibleNull;
};

std::vector<UpdateStageInput> UpdateInputs(bool snow)
{
    std::vector<UpdateStageInput> inputs;
    const uint32_t H = CTimerWorld::TIMESCALE_MSEC_PER_HOUR;
    auto add = [&](const std::string& name, int currentWeather, int level, int upgrading, uint32_t time,
                   uint32_t last, uint32_t stageEnd, uint32_t counter, uint32_t duration, uint32_t endTime,
                   uint32_t seed, int areaType = 4, int rainProb = 0, int sessionOpen = 0,
                   MasterMode master = MasterMode::Area, int visibleNull = 0) {
        UpdateStageInput in;
        in.name = std::to_string(snow ? 1 : 0) + ":" + name;
        in.currentWeather = static_cast<uint16_t>(currentWeather);
        in.weatherLevel = static_cast<uint16_t>(level);
        in.upgrading = static_cast<uint8_t>(upgrading);
        in.time = time;
        in.lastTimeChecked = last;
        in.stageEndTime = stageEnd;
        in.durationCounter = counter;
        in.weatherDuration = duration;
        in.weatherEndTime = endTime;
        in.seed = seed;
        in.areaType = static_cast<uint16_t>(areaType);
        in.rainProbability = static_cast<uint16_t>(rainProb);
        in.sessionOpen = static_cast<uint8_t>(sessionOpen);
        in.master = master;
        in.visibleNull = static_cast<uint8_t>(visibleNull);
        inputs.push_back(in);
    };

    const uint32_t baseTime = 100000;
    add("null master", 1, 4, 1, baseTime, baseTime - 10, baseTime + 50, 10, 5000, baseTime + 6000, 1,
        4, 0, 0, MasterMode::Null);
    add("time not advanced", 1, 4, 1, baseTime, baseTime, baseTime + 50, 10, 5000, baseTime + 6000, 2);
    add("cancel then continue", 1, 4, 1, baseTime, baseTime - 10, baseTime + 50, 10, 5000, baseTime - 5, 3);
    add("cancel on level0 downgrade", 1, 0, 0, baseTime, baseTime - 10, baseTime - 1, 0, 5000, baseTime - 100, 4);
    add("cancel on level12 active", 1, 12, 0, baseTime, baseTime - 10, baseTime + 3000, 0, 5000,
        baseTime - 100, 5, 4, 100, 0);

    // Level 0: upgrading active/transition and downgrading active/expired.
    for (int up = 0; up < 2; ++up) {
        for (uint32_t counter : { 0u, 37u, 75u, 149u, 150u, 200u, 301u }) {
            add("level0 active up=" + std::to_string(up) + " c=" + std::to_string(counter), 1, 0, up, baseTime,
                baseTime - 13, baseTime + 500, counter, 5000, baseTime + 6000, 10u + up * 100u + counter);
        }
        add("level0 transition up=" + std::to_string(up), 1, 0, up, baseTime, baseTime - 13, baseTime, 40, 5000,
            baseTime + 6000, 20u + up);
        add("level0 transition other weather up=" + std::to_string(up), 2, 0, up, baseTime, baseTime - 13,
            baseTime, 40, 5000, baseTime + 6000, 24u + up);
    }
    for (uint32_t counter : { 0u, 1u, 74u, 149u, 150u, 300u }) {
        add("level0 downgrade active c=" + std::to_string(counter), 1, 0, 0, baseTime, baseTime - 7, baseTime + 500,
            counter, 5000, baseTime + 6000, 30u + counter);
    }

    // Levels 4 and 8: active and transition, up and down.
    for (int level : { 4, 8 }) {
        for (int up = 0; up < 2; ++up) {
            for (uint32_t counter : { 0u, 13u, 75u, 149u, 150u, 250u }) {
                add("level" + std::to_string(level) + " active up=" + std::to_string(up)
                        + " c=" + std::to_string(counter),
                    1, level, up, baseTime, baseTime - 11, baseTime + 400, counter, 5000, baseTime + 6000,
                    40u + level * 10u + up * 50u + counter);
            }
            add("level" + std::to_string(level) + " transition up=" + std::to_string(up), 1, level, up, baseTime,
                baseTime - 11, baseTime, 50, 5000, baseTime + 6000, 45u + level * 10u + up);
        }
    }
    for (int level : { 0, 4, 8, 12, 2 }) {
        add("level" + std::to_string(level) + " area off", 1, level, 1, baseTime, baseTime - 10, baseTime + 50, 20,
            5000, baseTime + 6000, 50u + level, 0);
    }

    // Level 12 active: hourly reroll gates and probability/seed arms.
    for (int boundary = 0; boundary < 2; ++boundary) {
        for (int sessionOpen = 0; sessionOpen < 2; ++sessionOpen) {
            for (int prob : { 0, 50, 100, 0x8000, 0xFFFF }) {
                for (uint32_t seed : { 1u, 7u, 42u }) {
                    const uint32_t time = boundary ? H * 5 : H * 5 + 17;
                    add("level12 active boundary=" + std::to_string(boundary) + " open="
                            + std::to_string(sessionOpen) + " prob=" + std::to_string(prob)
                            + " seed=" + std::to_string(seed),
                        1, 12, 0, time, time - 10, time + 5000, 0, 5000, time + 20000, seed, 4, prob, sessionOpen);
                }
            }
        }
    }
    add("level12 transition", 1, 12, 0, baseTime, baseTime - 10, baseTime, 30, 5000, baseTime + 20000, 77);
    add("level12 transition other", 2, 12, 0, baseTime, baseTime - 10, baseTime - 1, 30, 5000,
        baseTime + 20000, 78);
    for (int boundary = 0; boundary < 2; ++boundary) {
        const uint32_t time = boundary ? H * 6 : H * 6 + 3;
        for (uint32_t seed : { 1u, 2u, 3u, 4u, 5u }) {
            add("level12 prob 100 boundary=" + std::to_string(boundary) + " seed=" + std::to_string(seed), 1, 12, 0,
                time, time - 25, time + 10000, 0, 10000, time + 40000, seed, 4, 100);
        }
    }
    return inputs;
}
void UpdateStageCase(CaseContext& ctx, bool snow)
{
    const std::vector<UpdateStageInput> inputs = UpdateInputs(snow);
    for (const UpdateStageInput& stage : inputs) {
        Input in;
        in.name = (snow ? "update_snow " : "update_rain ") + stage.name;
        in.currentWeather = stage.currentWeather;
        in.weatherLevel = stage.weatherLevel;
        in.upgrading = stage.upgrading;
        in.worldTime = stage.time;
        in.lastTimeChecked = stage.lastTimeChecked;
        in.weatherStageEndTime = stage.stageEndTime;
        in.durationCounter = stage.durationCounter;
        in.weatherDuration = stage.weatherDuration;
        in.weatherEndTime = stage.weatherEndTime;
        in.seed = stage.seed;
        in.areaType = static_cast<uint8_t>(stage.areaType);
        in.rainProbability = stage.rainProbability;
        in.sessionOpen = stage.sessionOpen;
        in.master = stage.master;
        in.visibleNull = stage.visibleNull;
        in.overCastColor = 0x123456;
        in.lightningFreq = 0x40;
        in.rainDensity = 12;
        in.snowDensity = 34;
        in.rainVolumeLevel = 55;
        in.windVolumeLevel = 66;
        in.rainInitialized = 1;
        in.snowInitialized = 1;
        in.master = stage.master;
        in.areaArg = AreaArg::Area;
        in.master = stage.master;

        RunOne(
            ctx, in,
            [](Patches& patches) {
                const OurAddresses& ours = OursAddresses();
                patches.Both(kOriginalCancelCurrentWeather, ours.cancel,
                    reinterpret_cast<const void*>(&StubCancelCurrentWeather));
                patches.Both(kOriginalSetWind, ours.setWind, reinterpret_cast<const void*>(&StubSetWind));
                patches.Both(kOriginalSetRainSound, ours.setRainSound,
                    reinterpret_cast<const void*>(&StubSetRainSound));
                patches.Both(kOriginalInfinitySetWeather, ours.infinitySetWeather,
                    reinterpret_cast<const void*>(&StubInfinitySetWeather));
            },
            [snow](OriginalEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                FillWeather(weather, input);
                ConfigureStubs(input, weather, env.area, env.other, env.area + kAreaInfinity,
                    input.visibleNull ? nullptr : env.area);
                Patches patches;
                mk(patches);
                OriginalSrand(input.seed);
                reinterpret_cast<void(__fastcall*)(void*, void*)>(
                    snow ? kOriginalUpdateSnow : kOriginalUpdateRain)(weather, nullptr);
                out.nextRand = OriginalRand();
                FinishOutcome(out, weather);
            },
            [snow](OurEnv& env, uint8_t* weather, Outcome& out, const Input& input, MakePatchesFn mk) {
                FillWeather(weather, input);
                auto* area = reinterpret_cast<CGameArea*>(env.area);
                ConfigureStubs(input, weather, env.area, env.other,
                    reinterpret_cast<const uint8_t*>(&area->m_cInfinity),
                    input.visibleNull ? nullptr : env.area);
                Patches patches;
                mk(patches);
                iwd2r_srand(input.seed);
                if (snow) {
                    reinterpret_cast<CWeather*>(weather)->UpdateSnow();
                } else {
                    reinterpret_cast<CWeather*>(weather)->UpdateRain();
                }
                out.nextRand = iwd2r_rand();
                FinishOutcome(out, weather);
            });
    }
}

void UpdateRainCase(CaseContext& ctx) { UpdateStageCase(ctx, false); }
void UpdateSnowCase(CaseContext& ctx) { UpdateStageCase(ctx, true); }

} // namespace

ORACLE_CASE("weather/ctor", CtorCase);
ORACLE_CASE("weather/dtor", DtorCase);
ORACLE_CASE("weather/cancel_current_weather", CancelCase);
ORACLE_CASE("weather/check_weather", CheckWeatherCase);
ORACLE_CASE("weather/compress_time", CompressTimeCase);
ORACLE_CASE("weather/reset_weather", ResetWeatherCase);
ORACLE_CASE("weather/set_current_weather_flags", SetCurrentWeatherFlagsCase);
ORACLE_CASE("weather/set_rain_sound", SetRainSoundCase);
ORACLE_CASE("weather/on_area_change", OnAreaChangeCase);
ORACLE_CASE("weather/update", UpdateCase);
ORACLE_CASE("weather/update_rain", UpdateRainCase);
ORACLE_CASE("weather/update_snow", UpdateSnowCase);
