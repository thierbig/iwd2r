// The two weather/world render bodies of the oracle batches, the original's
// against ours: CGameStatic::Render (0x4CA970) and CRainStorm::Render
// (0x557D90).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// CGameStatic::Render. The object is zeroed raw storage of sizeof(CGameStatic)
// (0x194) with m_pArea at +0x12, the position at +0x06/+0x0A/+0x0E, the static
// header at +0x6E (flags +0x34, timeOfDayVisible +0x24, translucency +0x3A)
// and m_vidCell at +0xBA (CVidCell.h / CGameStatic.h pins). The area is a
// zeroed CGameArea with CInfinity at +0x4CC (nCurrentX +0x90, nCurrentY +0x94,
// rViewPort +0x48) and CVisibilityMap at +0x860 (m_pMap +0, m_nWidth +6,
// m_nHeight +8, m_nMapSize +0xA). The visibility map holds real bytes so both
// sides run the real PointToTile/IsTileExplored/IsTileVisible code. The
// original's chitin/game are zeroed blocks behind g_pChitin/g_pBaldurChitin
// (game +0x1B78 holds CTimerWorld::m_gameTime, chitin +0x91C holds
// CVideo::m_bIs3dAccelerated); ours uses zeroed CBaldurChitin/CInfGame storage
// with the same members set by name. The CInfinity FX* calls, CGameArea::
// GetTintColor, CVidImage::SetTintColor and the two CVidCell getters are
// entry-patched on both sides to recording stubs, so the body under test owns
// the flags arithmetic, clipping and call order; the compared result is the
// call log, the outputs the getters filled and CVidCell::dword_8BAC88.
//
// CRainStorm::Render. The storm is zeroed raw storage (m_pRainDrops +0,
// m_nCurrentDensity +4; the critical section at +0x18 is bypassed by
// entry-patching the original's CSingleLock ctor/lock/unlock to no-ops, while
// ours constructs its own CCriticalSection). g_pBaldurChitin's game
// (+0x1C54) has m_visibleArea (+0x37E0) and m_gameAreas (+0x37E2); the
// visible area's CInfinity rViewPort (+0x514) is the rect BKLock receives.
// CVidInf::BKLock/BKRender/BKUnlock are entry-patched on both sides to
// recording stubs; the drops are zeroed CRainDrop storage and the compared
// result is the call log and each drop's written colour.
//
// Calling conventions (objdump of the vanilla exe): CGameStatic::Render
// `ret 0xc`; CRainStorm::Render `ret 0x10`; CVidInf::BKLock `ret 4`, BKUnlock
// plain ret, BKRender `ret 0x10`; the CInfinity FX methods `ret 0x14` (FXPrep,
// FXRender), `ret 8` (FXLock), `ret 0xc` (FXUnlock), `ret 0x1c` (FXBltFrom);
// CVidCell getters `ret 8`; CVidImage::SetTintColor `ret 4`.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameArea.h"
#include "CGameStatic.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CParticle.h"
#include "CVidCell.h"
#include "CVidImage.h"
#include "CVidInf.h"
#include "CVisibility.h"
#include "CWeather.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr size_t kChitinSize = 0x2000;
constexpr size_t kChitinObjectGame = 0x1C54;
constexpr size_t kChitinVideoAccel = 0x91C;
constexpr size_t kGameSize = 0x4000;
constexpr size_t kGameWorldTime = 0x1B78;
constexpr size_t kGameVisibleArea = 0x37E0;
constexpr size_t kGameAreas = 0x37E2;
constexpr size_t kAreaSize = 0xB40;
constexpr size_t kAreaInfinity = 0x4CC;
constexpr size_t kAreaVisibility = 0x860;
constexpr size_t kInfCurrentX = 0x90;
constexpr size_t kInfCurrentY = 0x94;
constexpr size_t kInfViewPort = 0x48;
constexpr size_t kVisMap = 0x00;
constexpr size_t kVisWidth = 0x06;
constexpr size_t kVisHeight = 0x08;
constexpr size_t kVisSize = 0x0A;

// CGameStatic / CGameObject / CAreaFileStaticObject offsets.
constexpr size_t kObjectPosX = 0x06;
constexpr size_t kObjectPosY = 0x0A;
constexpr size_t kObjectPosZ = 0x0E;
constexpr size_t kObjectArea = 0x12;
constexpr size_t kObjectListType = 0x1A;
constexpr size_t kStaticHeader = 0x6E;
constexpr size_t kHeaderTimeOfDay = 0x24;
constexpr size_t kHeaderFlags = 0x34;
constexpr size_t kHeaderTranslucency = 0x3A;
constexpr size_t kStaticVidCell = 0xBA;
constexpr size_t kStaticSize = 0x194;
constexpr size_t kStaticGlobalLighting = 0x8BAC88;

// CRainStorm offsets and CVidCell::dword_8BAC88.
constexpr size_t kStormDrops = 0x00;
constexpr size_t kStormDensity = 0x04;
constexpr size_t kDropStride = 0x2E;
constexpr size_t kDropColor = 0x06;

// Original addresses.
constexpr uintptr_t kStaticRender = 0x4CA970;
constexpr uintptr_t kRainStormRender = 0x557D90;
constexpr uintptr_t kOrigGetTintColor = 0x470F10;
constexpr uintptr_t kOrigSetTintColor = 0x7ACD60;
constexpr uintptr_t kOrigGetCenter = 0x7AD520;
constexpr uintptr_t kOrigGetFrameSize = 0x7AD800;
constexpr uintptr_t kOrigFXPrep = 0x5CE130;
constexpr uintptr_t kOrigFXLock = 0x5CE1F0;
constexpr uintptr_t kOrigFXRender = 0x5CE280;
constexpr uintptr_t kOrigFXUnlock = 0x5CE930;
constexpr uintptr_t kOrigGetGlobalLighting = 0x5CE960;
constexpr uintptr_t kOrigFXBltFrom = 0x5CE0A0;
constexpr uintptr_t kOrigBKLock = 0x79DD50;
constexpr uintptr_t kOrigBKUnlock = 0x79DDE0;
constexpr uintptr_t kOrigBKRender = 0x79E060;
constexpr uintptr_t kOrigSingleLockCtor = 0x7E6CBB;
constexpr uintptr_t kOrigSingleLockLock = 0x7E6CE2;
constexpr uintptr_t kOrigSingleLockUnlock = 0x7E6CF7;

volatile int g_probeSink = 0;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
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

std::string RectText(const CRect& r)
{
    char text[128];
    std::snprintf(text, sizeof(text), "[%d,%d,%d,%d]", r.left, r.top, r.right, r.bottom);
    return text;
}

std::string RectText(const CRect* r)
{
    if (r == nullptr) {
        return "null";
    }
    return RectText(*r);
}

std::string PointText(const CPoint& pt)
{
    char text[64];
    std::snprintf(text, sizeof(text), "(%d,%d)", pt.x, pt.y);
    return text;
}

std::string JoinLog(const std::vector<std::string>& log)
{
    std::string text;
    for (const std::string& line : log) {
        if (!text.empty()) {
            text += " | ";
        }
        text += line;
    }
    return text;
}

struct OriginalGlobalsGuard {
    uint32_t chitin;
    uint32_t baldur;

    OriginalGlobalsGuard()
    {
        chitin = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalChitin), 0);
        baldur = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalBaldurChitin), 0);
    }
    ~OriginalGlobalsGuard()
    {
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, chitin);
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, baldur);
    }
};

// ---------------------------------------------------------------------------
// CGameStatic::Render recording stubs

std::vector<std::string> g_log;
void* g_expectedInfinity = nullptr;
void* g_expectedCell = nullptr;
void* g_expectedArea = nullptr;
void* g_expectedVidInf = nullptr;
int32_t g_lockResult = 1;
CPoint g_center(0, 0);
CSize g_frame(0, 0);
uint32_t g_tintResult = 0;
uint32_t g_lightResult = 0;

uint32_t __fastcall GetTintColorStubRet(void* self, void*, const CPoint* pt, uint32_t listType)
{
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "getTint self=%s pt=%s listType=%u -> %u",
        self == g_expectedArea ? "ok" : "bad", PointText(*pt).c_str(), static_cast<unsigned>(listType),
        static_cast<unsigned>(g_tintResult));
    g_log.push_back(buffer);
    return g_tintResult;
}

void __fastcall SetTintColorStub(void* self, void*, uint32_t color)
{
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "setTint self=%s color=0x%08X",
        self == g_expectedCell ? "ok" : "bad", static_cast<unsigned>(color));
    g_log.push_back(buffer);
}

int32_t __fastcall GetCenterStub(void* self, void*, CPoint* out, uint32_t demanded)
{
    if (out != nullptr) {
        *out = g_center;
    }
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "center self=%s demanded=%u pt=%s",
        self == g_expectedCell ? "ok" : "bad", static_cast<unsigned>(demanded),
        PointText(g_center).c_str());
    g_log.push_back(buffer);
    return 1;
}

int32_t __fastcall GetFrameSizeStub(void* self, void*, CSize* out, uint32_t demanded)
{
    if (out != nullptr) {
        *out = g_frame;
    }
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "frameSize self=%s demanded=%u size=(%ld,%ld)",
        self == g_expectedCell ? "ok" : "bad", static_cast<unsigned>(demanded),
        static_cast<long>(g_frame.cx), static_cast<long>(g_frame.cy));
    g_log.push_back(buffer);
    return 1;
}

int32_t __fastcall FXPrepStub(void* self, void*, CRect* rect, uint32_t flags, int32_t surface,
    const CPoint* pos, const CPoint* ref)
{
    char buffer[256];
    std::snprintf(buffer, sizeof(buffer), "fxPrep self=%s rect=%s flags=0x%08X surface=%d pos=%s ref=%s",
        self == g_expectedInfinity ? "ok" : "bad", RectText(rect).c_str(), static_cast<unsigned>(flags),
        static_cast<int>(surface), PointText(*pos).c_str(), PointText(*ref).c_str());
    g_log.push_back(buffer);
    return 1;
}

int32_t __fastcall FXLockStub(void* self, void*, CRect* rect, uint32_t flags)
{
    char buffer[200];
    std::snprintf(buffer, sizeof(buffer), "fxLock self=%s rect=%s flags=0x%08X -> %d",
        self == g_expectedInfinity ? "ok" : "bad", RectText(rect).c_str(), static_cast<unsigned>(flags),
        static_cast<int>(g_lockResult));
    g_log.push_back(buffer);
    return g_lockResult;
}

int32_t __fastcall FXRenderStub(void* self, void*, void* cell, int32_t refX, int32_t refY,
    uint32_t flags, int32_t trans)
{
    char buffer[200];
    std::snprintf(buffer, sizeof(buffer), "fxRender self=%s cell=%s ref=(%d,%d) flags=0x%08X trans=%d",
        self == g_expectedInfinity ? "ok" : "bad", cell == g_expectedCell ? "ok" : "bad",
        static_cast<int>(refX), static_cast<int>(refY), static_cast<unsigned>(flags), static_cast<int>(trans));
    g_log.push_back(buffer);
    return 1;
}

int32_t __fastcall FXUnlockStub(void* self, void*, uint32_t flags, const CRect* rect, const CPoint* ref)
{
    char buffer[220];
    std::snprintf(buffer, sizeof(buffer), "fxUnlock self=%s flags=0x%08X rect=%s ref=%s",
        self == g_expectedInfinity ? "ok" : "bad", static_cast<unsigned>(flags), RectText(rect).c_str(),
        PointText(*ref).c_str());
    g_log.push_back(buffer);
    return 1;
}

uint32_t __fastcall GetGlobalLightingStub(void* self, void*)
{
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "getGlobalLighting self=%s -> 0x%08X",
        self == g_expectedInfinity ? "ok" : "bad", static_cast<unsigned>(g_lightResult));
    g_log.push_back(buffer);
    return g_lightResult;
}

int32_t __fastcall FXBltFromStub(void* self, void*, int32_t surface, CRect* rect, int32_t x, int32_t y,
    int32_t refX, int32_t refY, uint32_t flags)
{
    char buffer[256];
    std::snprintf(buffer, sizeof(buffer),
        "fxBltFrom self=%s surface=%d rect=%s pos=(%d,%d) ref=(%d,%d) flags=0x%08X",
        self == g_expectedInfinity ? "ok" : "bad", static_cast<int>(surface), RectText(rect).c_str(),
        static_cast<int>(x), static_cast<int>(y), static_cast<int>(refX), static_cast<int>(refY),
        static_cast<unsigned>(flags));
    g_log.push_back(buffer);
    return 1;
}

// Our addresses, resolved through never-called probes.
__declspec(noinline) void ProbeGetTintColor(CGameArea* self, const CPoint* pt, BYTE listType)
{
    g_probeSink = static_cast<int>(self->GetTintColor(*pt, listType));
}
__declspec(noinline) void ProbeSetTintColor(CVidImage* self, COLORREF color)
{
    self->SetTintColor(color);
    g_probeSink = 1;
}
__declspec(noinline) void ProbeGetCenter(CVidCell* self, CPoint* out, BOOLEAN demanded)
{
    g_probeSink = self->GetCurrentCenterPoint(*out, demanded);
}
__declspec(noinline) void ProbeGetFrameSize(CVidCell* self, CSize* out, BOOLEAN demanded)
{
    g_probeSink = self->GetCurrentFrameSize(*out, demanded);
}
__declspec(noinline) void ProbeFXPrep(CInfinity* self, CRect* rect, DWORD flags, INT surface, const CPoint* pos,
    const CPoint* ref)
{
    g_probeSink = self->FXPrep(*rect, flags, surface, *pos, *ref);
}
__declspec(noinline) void ProbeFXLock(CInfinity* self, CRect* rect, DWORD flags)
{
    g_probeSink = self->FXLock(*rect, flags);
}
__declspec(noinline) void ProbeFXRender(CInfinity* self, CVidCell* cell, INT refX, INT refY, DWORD flags,
    INT trans)
{
    g_probeSink = self->FXRender(cell, refX, refY, flags, trans);
}
__declspec(noinline) void ProbeFXUnlock(CInfinity* self, DWORD flags, const CRect* rect, const CPoint* ref)
{
    g_probeSink = self->FXUnlock(flags, rect, *ref);
}
__declspec(noinline) void ProbeGetGlobalLighting(CInfinity* self)
{
    g_probeSink = static_cast<int>(self->GetGlobalLighting());
}
__declspec(noinline) void ProbeFXBltFrom(CInfinity* self, INT surface, CRect* rect, INT x, INT y, INT refX,
    INT refY, DWORD flags)
{
    g_probeSink = self->FXBltFrom(surface, *rect, x, y, refX, refY, flags);
}

uintptr_t OurAddress(const void* probe)
{
    const uintptr_t address = oracle_test::ResolveProbeCall(probe);
    return address;
}

struct PatchSet {
    std::vector<std::unique_ptr<oracle_test::EntryPatch>> patches;
    void add(uintptr_t address, const void* target)
    {
        patches.emplace_back(new oracle_test::EntryPatch(address, target));
    }
    void addOur(const void* probe, const void* target, const char* name)
    {
        const uintptr_t address = OurAddress(probe);
        if (address == 0) {
            throw std::runtime_error(std::string("world_renders: cannot resolve ") + name);
        }
        add(address, target);
    }
};

// ---------------------------------------------------------------------------
// CGameStatic::Render fixture

struct StaticInput {
    std::string name;
    uint32_t timeOfDayVisible = 0;
    uint32_t headerFlags = 0x1;
    uint16_t translucency = 0;
    int32_t posX = 0;
    int32_t posY = 0;
    int32_t posZ = 0;
    uint8_t listType = 0;
    uint32_t gameTime = 0;
    bool accel3d = false;
    uint8_t visMap[16] = {};
    int16_t visWidth = 4;
    int16_t visHeight = 4;
    int32_t visSize = 16;
    int32_t currentX = 0;
    int32_t currentY = 0;
    CRect viewPort = CRect(0, 0, 640, 480);
    int32_t centerX = 0;
    int32_t centerY = 0;
    int32_t frameCx = 64;
    int32_t frameCy = 64;
    int32_t lockResult = 1;
    uint32_t tint = 0x00112233;
    uint32_t lighting = 0x00445566;
    int32_t surface = 0;
};

struct StaticOutcome {
    std::string log;
    uint32_t lightingStatic = 0;
};

void PlantStaticObject(uint8_t* object, void* area, int32_t vidSurface, const StaticInput& in)
{
    Put<uint8_t>(object, 0x04, 0x30); // TYPE_STATIC
    Put<int32_t>(object, kObjectPosX, in.posX);
    Put<int32_t>(object, kObjectPosY, in.posY);
    Put<int32_t>(object, kObjectPosZ, in.posZ);
    Put<uint32_t>(object, kObjectArea, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(area)));
    Put<uint8_t>(object, kObjectListType, in.listType);
    Put<uint32_t>(object, kStaticHeader + kHeaderTimeOfDay, in.timeOfDayVisible);
    Put<uint32_t>(object, kStaticHeader + kHeaderFlags, in.headerFlags);
    Put<uint16_t>(object, kStaticHeader + kHeaderTranslucency, in.translucency);
    (void)vidSurface;
}

void PlantArea(uint8_t* area, const StaticInput& in, uint8_t* visMap)
{
    Put<int32_t>(area, kAreaInfinity + kInfCurrentX, in.currentX);
    Put<int32_t>(area, kAreaInfinity + kInfCurrentY, in.currentY);
    Put<int32_t>(area, kAreaInfinity + kInfViewPort + 0, in.viewPort.left);
    Put<int32_t>(area, kAreaInfinity + kInfViewPort + 4, in.viewPort.top);
    Put<int32_t>(area, kAreaInfinity + kInfViewPort + 8, in.viewPort.right);
    Put<int32_t>(area, kAreaInfinity + kInfViewPort + 12, in.viewPort.bottom);
    Put<uint32_t>(area, kAreaVisibility + kVisMap, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(visMap)));
    Put<int16_t>(area, kAreaVisibility + kVisWidth, in.visWidth);
    Put<int16_t>(area, kAreaVisibility + kVisHeight, in.visHeight);
    Put<int32_t>(area, kAreaVisibility + kVisSize, in.visSize);
}

void PlantOurArea(CGameArea* area, const StaticInput& in, uint8_t* visMap)
{
    area->m_cInfinity.nCurrentX = in.currentX;
    area->m_cInfinity.nCurrentY = in.currentY;
    area->m_cInfinity.rViewPort = in.viewPort;
    area->m_visibility.m_pMap = visMap;
    area->m_visibility.m_nWidth = in.visWidth;
    area->m_visibility.m_nHeight = in.visHeight;
    area->m_visibility.m_nMapSize = in.visSize;
}

void ConfigureStubs(const StaticInput& in)
{
    g_lockResult = in.lockResult;
    g_center = CPoint(in.centerX, in.centerY);
    g_frame = CSize(in.frameCx, in.frameCy);
    g_tintResult = in.tint;
    g_lightResult = in.lighting;
}

StaticOutcome RunStaticOriginal(const StaticInput& in)
{
    StaticOutcome out;
    uint8_t visMap[16];
    std::memcpy(visMap, in.visMap, sizeof(visMap));

    OriginalGlobalsGuard guard;
    uint8_t* chitin = OriginalBlock(kChitinSize);
    uint8_t* game = OriginalBlock(kGameSize);
    Put<uint32_t>(chitin, kChitinObjectGame, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game)));
    Put<uint32_t>(game, kGameWorldTime, in.gameTime);
    Put<int32_t>(chitin, kChitinVideoAccel, in.accel3d ? 1 : 0);
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0,
        static_cast<uint32_t>(reinterpret_cast<uintptr_t>(chitin)));
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
        static_cast<uint32_t>(reinterpret_cast<uintptr_t>(chitin)));

    uint8_t* area = OriginalBlock(kAreaSize);
    PlantArea(area, in, visMap);
    uint8_t* object = OriginalBlock(kStaticSize);
    PlantStaticObject(object, area, in.surface, in);

    // Keep the original .data static at a known value per input.
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kStaticGlobalLighting), 0, 0);

    g_log.clear();
    g_expectedArea = area;
    g_expectedInfinity = area + kAreaInfinity;
    g_expectedCell = object + kStaticVidCell;
    ConfigureStubs(in);
    {
        PatchSet patches;
        patches.add(kOrigGetTintColor, reinterpret_cast<const void*>(&GetTintColorStubRet));
        patches.add(kOrigSetTintColor, reinterpret_cast<const void*>(&SetTintColorStub));
        patches.add(kOrigGetCenter, reinterpret_cast<const void*>(&GetCenterStub));
        patches.add(kOrigGetFrameSize, reinterpret_cast<const void*>(&GetFrameSizeStub));
        patches.add(kOrigFXPrep, reinterpret_cast<const void*>(&FXPrepStub));
        patches.add(kOrigFXLock, reinterpret_cast<const void*>(&FXLockStub));
        patches.add(kOrigFXRender, reinterpret_cast<const void*>(&FXRenderStub));
        patches.add(kOrigFXUnlock, reinterpret_cast<const void*>(&FXUnlockStub));
        patches.add(kOrigGetGlobalLighting, reinterpret_cast<const void*>(&GetGlobalLightingStub));
        patches.add(kOrigFXBltFrom, reinterpret_cast<const void*>(&FXBltFromStub));

        using RenderFn = void(__fastcall*)(void* self, void* edx, void* pArea, void* pVidMode,
            int32_t nSurface);
        uint32_t vidModeDummy = 0;
        reinterpret_cast<RenderFn>(kStaticRender)(object, nullptr, area, &vidModeDummy, in.surface);
    }
    out.log = JoinLog(g_log);
    out.lightingStatic = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kStaticGlobalLighting), 0);
    return out;
}

StaticOutcome RunStaticOurs(const StaticInput& in)
{
    StaticOutcome out;
    uint8_t visMap[16];
    std::memcpy(visMap, in.visMap, sizeof(visMap));

    CBaldurChitin* savedBaldur = g_pBaldurChitin;
    CChitin* savedChitin = g_pChitin;
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    chitin->m_pObjectGame = game;
    game->m_worldTime.m_gameTime = in.gameTime;
    chitin->cVideo.m_bIs3dAccelerated = in.accel3d ? TRUE : FALSE;
    g_pBaldurChitin = chitin;
    g_pChitin = static_cast<CChitin*>(chitin);

    auto* areaStorage = new uint8_t[sizeof(CGameArea)]();
    auto* area = reinterpret_cast<CGameArea*>(areaStorage);
    PlantOurArea(area, in, visMap);
    auto* objectStorage = new uint8_t[sizeof(CGameStatic)]();
    PlantStaticObject(objectStorage, area, in.surface, in);

    CVidCell::dword_8BAC88 = 0;

    g_log.clear();
    g_expectedArea = area;
    g_expectedInfinity = &area->m_cInfinity;
    g_expectedCell = objectStorage + kStaticVidCell;
    ConfigureStubs(in);
    {
        PatchSet patches;
        patches.addOur(reinterpret_cast<const void*>(&ProbeGetTintColor),
            reinterpret_cast<const void*>(&GetTintColorStubRet), "GetTintColor");
        patches.addOur(reinterpret_cast<const void*>(&ProbeSetTintColor),
            reinterpret_cast<const void*>(&SetTintColorStub), "SetTintColor");
        patches.addOur(reinterpret_cast<const void*>(&ProbeGetCenter),
            reinterpret_cast<const void*>(&GetCenterStub), "GetCurrentCenterPoint");
        patches.addOur(reinterpret_cast<const void*>(&ProbeGetFrameSize),
            reinterpret_cast<const void*>(&GetFrameSizeStub), "GetCurrentFrameSize");
        patches.addOur(reinterpret_cast<const void*>(&ProbeFXPrep),
            reinterpret_cast<const void*>(&FXPrepStub), "FXPrep");
        patches.addOur(reinterpret_cast<const void*>(&ProbeFXLock),
            reinterpret_cast<const void*>(&FXLockStub), "FXLock");
        patches.addOur(reinterpret_cast<const void*>(&ProbeFXRender),
            reinterpret_cast<const void*>(&FXRenderStub), "FXRender");
        patches.addOur(reinterpret_cast<const void*>(&ProbeFXUnlock),
            reinterpret_cast<const void*>(&FXUnlockStub), "FXUnlock");
        patches.addOur(reinterpret_cast<const void*>(&ProbeGetGlobalLighting),
            reinterpret_cast<const void*>(&GetGlobalLightingStub), "GetGlobalLighting");
        patches.addOur(reinterpret_cast<const void*>(&ProbeFXBltFrom),
            reinterpret_cast<const void*>(&FXBltFromStub), "FXBltFrom");

        uint32_t vidModeDummy = 0;
        reinterpret_cast<CGameStatic*>(objectStorage)
            ->CGameStatic::Render(area, reinterpret_cast<CVidMode*>(&vidModeDummy), in.surface);
    }
    out.log = JoinLog(g_log);
    out.lightingStatic = CVidCell::dword_8BAC88;

    g_pBaldurChitin = savedBaldur;
    g_pChitin = savedChitin;
    delete[] objectStorage;
    delete[] areaStorage;
    delete[] reinterpret_cast<uint8_t*>(game);
    delete[] reinterpret_cast<uint8_t*>(chitin);
    return out;
}

int32_t HourToTime(int hour)
{
    return hour * 4500;
}

void StaticRenderCase(CaseContext& ctx)
{
    std::vector<StaticInput> inputs;

    auto base = [] {
        StaticInput in;
        in.visMap[0] = 0x80; // explored, not visible
        for (int i = 1; i < 16; i++) {
            in.visMap[i] = 0x80;
        }
        return in;
    }();

    {
        StaticInput in = base;
        in.name = "flags bit0 clear";
        in.headerFlags = 0;
        inputs.push_back(in);
    }
    {
        StaticInput in = base;
        in.name = "time of day bit mismatch";
        in.timeOfDayVisible = 0x1;
        in.gameTime = HourToTime(1);
        inputs.push_back(in);
    }
    for (int hour = 0; hour < 24; hour++) {
        StaticInput in = base;
        in.name = "hour " + std::to_string(hour);
        in.timeOfDayVisible = 1u << hour;
        in.gameTime = HourToTime(hour);
        inputs.push_back(in);
    }
    {
        StaticInput in = base;
        in.name = "day wrap game time";
        in.timeOfDayVisible = 1u << 0;
        in.gameTime = 86399999u; // last hour of day 0? 86399999 / 3600000 = 23
        inputs.push_back(in);
    }
    {
        StaticInput in = base;
        in.name = "explored false";
        in.visMap[0] = 0x00;
        inputs.push_back(in);
    }
    {
        StaticInput in = base;
        in.name = "explored bit only";
        in.visMap[0] = 0x80;
        inputs.push_back(in);
    }
    {
        StaticInput in = base;
        in.name = "visibility bit only";
        in.visMap[0] = 0x01;
        inputs.push_back(in);
    }
    // Tile index out of range / negative positions.
    for (int pos : { -64, -33, -32, -1, 0, 31, 32, 63, 64, 127, 128 }) {
        StaticInput in = base;
        in.name = "tile pos " + std::to_string(pos);
        in.posX = pos;
        in.posY = pos;
        inputs.push_back(in);
    }
    // Clip: frame vs viewport.
    for (int posX : { -200, 0, 100, 600, 640, 700 }) {
        for (int posY : { -200, 0, 100, 400, 480, 500 }) {
            StaticInput in = base;
            in.name = "clip pos " + std::to_string(posX) + "," + std::to_string(posY);
            in.posX = posX;
            in.posY = posY;
            in.posZ = 10;
            in.centerX = 32;
            in.centerY = 16;
            in.frameCx = 64;
            in.frameCy = 64;
            in.viewPort = CRect(0, 0, 640, 480);
            inputs.push_back(in);
        }
    }
    // Flags and arm combinations once the frame intersects.
    const uint32_t flagCases[] = { 0x1, 0x3, 0x5, 0x7 };
    for (uint32_t flags : flagCases) {
        for (bool accel : { false, true }) {
            for (uint16_t trans : { static_cast<uint16_t>(0), static_cast<uint16_t>(1),
                     static_cast<uint16_t>(255) }) {
                for (int lock : { 0, 1 }) {
                    StaticInput in = base;
                    in.name = "flags=" + std::to_string(flags) + " accel=" + std::to_string(accel)
                        + " trans=" + std::to_string(trans) + " lock=" + std::to_string(lock);
                    in.headerFlags = flags;
                    in.accel3d = accel;
                    in.translucency = trans;
                    in.lockResult = lock;
                    in.posX = 100;
                    in.posY = 100;
                    in.posZ = 20;
                    in.listType = 1;
                    in.tint = 0x00123456u;
                    in.lighting = 0x00654321u;
                    in.visMap[0] = 0x80; // explored
                    in.visMap[8] = 0x01; // visible tile for (100, 80) -> x/32=3, y/32=2 -> tile 11
                    // The tile is computed from (posX, posY - posZ) = (100, 80):
                    // tile = 100/32 + 4*(80/32) = 3 + 8 = 11.
                    in.visMap[11] = 0x01;
                    inputs.push_back(in);
                }
            }
        }
    }
    // Visible/not visible arms with non-accelerated and accelerated.
    for (bool accel : { false, true }) {
        for (uint8_t mapValue : { static_cast<uint8_t>(0x80), static_cast<uint8_t>(0x81),
                 static_cast<uint8_t>(0xBF), static_cast<uint8_t>(0x40) }) {
            StaticInput in = base;
            in.name = "accel=" + std::to_string(accel) + " vis=" + std::to_string(mapValue);
            in.headerFlags = 0x1;
            in.accel3d = accel;
            in.posX = 100;
            in.posY = 100;
            in.posZ = 0;
            for (int i = 0; i < 16; i++) {
                in.visMap[i] = mapValue;
            }
            inputs.push_back(in);
        }
    }

    for (const StaticInput& in : inputs) {
        ctx.SetInputs("Static::Render " + in.name);
        StaticOutcome original;
        ctx.CallOriginal([&] { original = RunStaticOriginal(in); });
        const StaticOutcome ours = RunStaticOurs(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.log, ours.log);
        oracle::Compare(ctx, original.lightingStatic, ours.lightingStatic);
    }
}

// ---------------------------------------------------------------------------
// CRainStorm::Render recording stubs

void __fastcall SingleLockCtorStub(void*, void*, void*, int) { }
void __fastcall SingleLockLockStub(void*, void*, DWORD) { }
void __fastcall SingleLockUnlockStub(void*, void*) { }

void* g_dropBase = nullptr;
uint32_t g_dropCount = 0;

int32_t __fastcall BKLockStub(CVidInf* self, void*, CRect* rect)
{
    char buffer[200];
    std::snprintf(buffer, sizeof(buffer), "bkLock self=%s rect=%s -> %d",
        self == reinterpret_cast<CVidInf*>(g_expectedVidInf) ? "ok" : "bad", RectText(rect).c_str(),
        static_cast<int>(g_lockResult));
    g_log.push_back(buffer);
    return g_lockResult;
}

int32_t __fastcall BKUnlockStub(CVidInf* self, void*)
{
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "bkUnlock self=%s",
        self == reinterpret_cast<CVidInf*>(g_expectedVidInf) ? "ok" : "bad");
    g_log.push_back(buffer);
    return 1;
}

int32_t __fastcall BKRenderStub(CVidInf* self, void*, CParticle* particle, const CRect* clip, uint32_t flag,
    uint32_t blobSize)
{
    int32_t index = -1;
    if (g_dropBase != nullptr) {
        const uintptr_t offset = reinterpret_cast<uintptr_t>(particle) - reinterpret_cast<uintptr_t>(g_dropBase);
        if (offset % kDropStride == 0) {
            const uintptr_t candidate = offset / kDropStride;
            if (candidate < g_dropCount) {
                index = static_cast<int32_t>(candidate);
            }
        }
    }
    uint32_t color = particle != nullptr ? Get<uint32_t>(reinterpret_cast<const uint8_t*>(particle), kDropColor) : 0;
    char buffer[256];
    std::snprintf(buffer, sizeof(buffer),
        "bkRender self=%s particle=%d clip=%s flag=%u blobSize=%u color=0x%08X",
        self == reinterpret_cast<CVidInf*>(g_expectedVidInf) ? "ok" : "bad", static_cast<int>(index),
        RectText(clip).c_str(), static_cast<unsigned>(flag), static_cast<unsigned>(blobSize),
        static_cast<unsigned>(color));
    g_log.push_back(buffer);
    return 1;
}

__declspec(noinline) void ProbeBKLock(CVidInf* self, CRect* rect)
{
    g_probeSink = self->BKLock(*rect);
}
__declspec(noinline) void ProbeBKUnlock(CVidInf* self)
{
    g_probeSink = self->BKUnlock();
}
__declspec(noinline) void ProbeBKRender(CVidInf* self, CParticle* particle, const CRect* clip, USHORT flag,
    USHORT blobSize)
{
    g_probeSink = self->BKRender(particle, *clip, flag, blobSize);
}

struct StormInput {
    std::string name;
    bool hasDrops = true;
    uint32_t density = 3;
    int32_t lockResult = 1;
    COLORREF rgbColor = 0x00AABBCC;
    CRect clip = CRect(0, 0, 320, 200);
    CRect viewPort = CRect(0, 0, 640, 480);
    int32_t a2 = 0;
};

struct StormOutcome {
    std::string log;
    std::string colors;
    uint32_t density = 0;
};

StormOutcome RunStormOriginal(const StormInput& in)
{
    StormOutcome out;

    OriginalGlobalsGuard guard;
    uint8_t* chitin = OriginalBlock(kChitinSize);
    uint8_t* game = OriginalBlock(kGameSize);
    Put<uint32_t>(chitin, kChitinObjectGame, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game)));
    Put<uint8_t>(game, kGameVisibleArea, 0);
    uint8_t* area = OriginalBlock(kAreaSize);
    Put<uint32_t>(game, kGameAreas, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(area)));
    // CInfinity rViewPort at area+0x4CC+0x48.
    Put<int32_t>(area, kAreaInfinity + kInfViewPort + 0, in.viewPort.left);
    Put<int32_t>(area, kAreaInfinity + kInfViewPort + 4, in.viewPort.top);
    Put<int32_t>(area, kAreaInfinity + kInfViewPort + 8, in.viewPort.right);
    Put<int32_t>(area, kAreaInfinity + kInfViewPort + 12, in.viewPort.bottom);
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0,
        static_cast<uint32_t>(reinterpret_cast<uintptr_t>(chitin)));
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
        static_cast<uint32_t>(reinterpret_cast<uintptr_t>(chitin)));

    uint8_t* storm = OriginalBlock(0x40);
    const uint32_t particleBytes = 8 * kDropStride;
    uint8_t* drops = OriginalBlock(particleBytes);
    Put<uint32_t>(storm, kStormDrops, in.hasDrops ? static_cast<uint32_t>(reinterpret_cast<uintptr_t>(drops)) : 0);
    Put<uint16_t>(storm, kStormDensity, static_cast<uint16_t>(in.density));

    int dummyVidInf = 0;
    g_dropBase = drops;
    g_dropCount = 8;
    g_expectedVidInf = &dummyVidInf;
    g_lockResult = in.lockResult;
    g_log.clear();
    {
        PatchSet patches;
        patches.add(kOrigSingleLockCtor, reinterpret_cast<const void*>(&SingleLockCtorStub));
        patches.add(kOrigSingleLockLock, reinterpret_cast<const void*>(&SingleLockLockStub));
        patches.add(kOrigSingleLockUnlock, reinterpret_cast<const void*>(&SingleLockUnlockStub));
        patches.add(kOrigBKLock, reinterpret_cast<const void*>(&BKLockStub));
        patches.add(kOrigBKUnlock, reinterpret_cast<const void*>(&BKUnlockStub));
        patches.add(kOrigBKRender, reinterpret_cast<const void*>(&BKRenderStub));

        using RenderFn = void(__fastcall*)(void* self, void* edx, void* pVidMode, int32_t a2,
            const CRect* rClip, uint32_t rgbColor);
        reinterpret_cast<RenderFn>(kRainStormRender)(storm, nullptr, &dummyVidInf, in.a2, &in.clip,
            in.rgbColor);
    }
    out.log = JoinLog(g_log);
    out.density = Get<uint16_t>(storm, kStormDensity);
    for (uint32_t i = 0; i < in.density && i < 8; i++) {
        char buffer[32];
        std::snprintf(buffer, sizeof(buffer), "%08X", static_cast<unsigned>(Get<uint32_t>(drops, i * kDropStride + kDropColor)));
        if (!out.colors.empty()) {
            out.colors += ' ';
        }
        out.colors += buffer;
    }
    return out;
}

StormOutcome RunStormOurs(const StormInput& in)
{
    StormOutcome out;

    CBaldurChitin* savedBaldur = g_pBaldurChitin;
    CChitin* savedChitin = g_pChitin;
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    chitin->m_pObjectGame = game;
    g_pBaldurChitin = chitin;
    g_pChitin = static_cast<CChitin*>(chitin);

    auto* areaStorage = new uint8_t[sizeof(CGameArea)]();
    auto* area = reinterpret_cast<CGameArea*>(areaStorage);
    area->m_cInfinity.rViewPort = in.viewPort;
    game->m_visibleArea = 0;
    game->m_gameAreas[0] = area;

    auto* stormStorage = new uint8_t[sizeof(CRainStorm)]();
    auto* storm = new (stormStorage) CRainStorm();
    const uint32_t particleBytes = 8 * kDropStride;
    // Use aligned raw storage for the drop array; Render only writes the
    // colour at +6 of each CRainDrop and the BKRender stub reads it back.
    auto* dropsStorage = new uint8_t[particleBytes]();
    storm->m_pRainDrops = in.hasDrops ? reinterpret_cast<CRainDrop*>(dropsStorage) : nullptr;
    storm->m_nCurrentDensity = static_cast<USHORT>(in.density);

    int dummyVidInf = 0;
    g_dropBase = dropsStorage;
    g_dropCount = 8;
    g_expectedVidInf = &dummyVidInf;
    g_lockResult = in.lockResult;
    g_log.clear();
    {
        PatchSet patches;
        patches.addOur(reinterpret_cast<const void*>(&ProbeBKLock),
            reinterpret_cast<const void*>(&BKLockStub), "BKLock");
        patches.addOur(reinterpret_cast<const void*>(&ProbeBKUnlock),
            reinterpret_cast<const void*>(&BKUnlockStub), "BKUnlock");
        patches.addOur(reinterpret_cast<const void*>(&ProbeBKRender),
            reinterpret_cast<const void*>(&BKRenderStub), "BKRender");

        storm->Render(reinterpret_cast<CVidMode*>(&dummyVidInf), in.a2, in.clip, in.rgbColor);
    }
    out.log = JoinLog(g_log);
    out.density = storm->m_nCurrentDensity;
    for (uint32_t i = 0; i < in.density && i < 8; i++) {
        char buffer[32];
        std::snprintf(buffer, sizeof(buffer), "%08X", static_cast<unsigned>(Get<uint32_t>(dropsStorage, i * kDropStride + kDropColor)));
        if (!out.colors.empty()) {
            out.colors += ' ';
        }
        out.colors += buffer;
    }

    storm->m_pRainDrops = nullptr;
    storm->~CRainStorm();
    delete[] stormStorage;
    delete[] dropsStorage;
    delete[] areaStorage;
    delete[] reinterpret_cast<uint8_t*>(game);
    delete[] reinterpret_cast<uint8_t*>(chitin);
    g_pBaldurChitin = savedBaldur;
    g_pChitin = savedChitin;
    return out;
}

void RainStormRenderCase(CaseContext& ctx)
{
    std::vector<StormInput> inputs;
    for (bool hasDrops : { false, true }) {
        for (uint32_t density : { 0u, 1u, 3u, 7u }) {
            for (int32_t lock : { 0, 1 }) {
                StormInput in;
                in.name = std::string("drops=") + (hasDrops ? "yes" : "null") + " density="
                    + std::to_string(density) + " lock=" + std::to_string(lock);
                in.hasDrops = hasDrops;
                in.density = density;
                in.lockResult = lock;
                inputs.push_back(in);
            }
        }
    }
    for (COLORREF color : { static_cast<COLORREF>(0x00000000), static_cast<COLORREF>(0x00FFFFFF),
             static_cast<COLORREF>(0x00123456), static_cast<COLORREF>(0x00AABBCC) }) {
        StormInput in;
        in.name = "color " + std::to_string(static_cast<unsigned>(color));
        in.rgbColor = color;
        in.density = 3;
        inputs.push_back(in);
    }
    for (int x : { -10, 0, 50 }) {
        StormInput in;
        in.name = "clip " + std::to_string(x);
        in.clip = CRect(x, x / 2, x + 200, x / 2 + 120);
        in.viewPort = CRect(x + 1, x + 2, x + 641, x + 482);
        in.density = 2;
        inputs.push_back(in);
    }

    for (const StormInput& in : inputs) {
        ctx.SetInputs("RainStorm::Render " + in.name);
        StormOutcome original;
        ctx.CallOriginal([&] { original = RunStormOriginal(in); });
        const StormOutcome ours = RunStormOurs(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.log, ours.log);
        oracle::Compare(ctx, original.colors, ours.colors);
        oracle::Compare(ctx, original.density, ours.density);
    }
}

} // namespace

ORACLE_CASE("world_renders/static_render", StaticRenderCase);
ORACLE_CASE("world_renders/rain_storm_render", RainStormRenderCase);
