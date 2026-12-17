// The area-map control's rows, the original's against ours. One decides today;
// the two that draw say why they cannot be decided by a fixture.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// 0x69CB40 CScreenWorldMap::sub_69CB40 (the survey charters it to ui_misc.cpp;
// it lives here because it is the world-map zoom's tint arithmetic and this
// file is the world map's). The body reads no `this`: it takes a COLORREF and
// reads g_pBaldurChitin (0x8CF6DC) + 0x190E (CChitin::nAUCounter, ours' member
// at the same offset), shifts `>> 1 & 7` into a zoom step 0..7, folds it
// (3 - v for v < 4, v - 4 above), and scales each channel by
// `v * (191 - c) / 3` with the 0x55555556 magic. Both sides are given the same
// nAUCounter on a zeroed chitin block and every channel of the result is
// compared. The case sweeps all sixteen counters the fold distinguishes and a
// channel matrix that crosses 191 (the fixed point: v * (191 - 191) / 3 = 0)
// and the negative side of `191 - c` for c > 191.
//
// 0x644390 CUIControlButtonAreaMapMap_RenderUndiscoveredFog and
// 0x643CC0 CUIControlButtonMapAreaMap::Render are pending: both are drawing
// passes. The fog pass cuts the pass into mode-13h tiles, calls
// CVidMode::ApplyBrightnessContrast(0x30103) for the fog colour and then
// CVidInf::FXPrep/FXLock/FXRender/FXUnlock/FXBltToBack on a locked surface it
// gets from the control's CVidMosaic (this+0x71A); none of those can run on a
// fixture — they dereference the engine's live video mode and surface, which a
// case has no way to construct (the original's CVidInf demands a DirectDraw
// surface and the resource manager for the mosaic's BAM). Render has the same
// wall after its early-outs: CVidMosaic::Render into CVIDINF_SURFACE_BACK plus
// BKLock/RenderCharacters/RenderViewRect on the locked back surface. The
// fixture-reachable part of Render is the three early-outs (inactive,
// field_71E clear, empty map resref) and the field_7BC notes clear; those pin
// the gate, not the rect-clamp math the row is about, so a case that only ran
// them would claim more than it measures. Deciding either row needs the
// renderer: a replay capture of the area map (scenario world_map's shots) or a
// rig case with a real display, which is the emu/rig lane's, not this file's.

#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameArea.h"
#include "CScreenMap.h"
#include "CScreenWorldMap.h"
#include "CUIControlButton.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidInf.h"
#include "CVidMosaic.h"
#include "CVisibility.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <memory>
#include <new>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr uintptr_t kSub69CB40 = 0x69CB40; // __thiscall, ret 4
constexpr size_t kChitinSize = 0x2000;
constexpr size_t kChitinAUCounter = 0x190E; // CChitin::nAUCounter

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(
        reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t OriginalTint(uint32_t counter, uint32_t rgb)
{
    uint8_t* chitin = OriginalBlock(kChitinSize);
    std::memcpy(chitin + kChitinAUCounter, &counter, 4);
    const uint32_t chitinPtr = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(chitin));
    std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinPtr, 4);
    // this is never read: the body's ecx is pushed and discarded (0x69cb40 is
    // `push %ecx` then only the global), so the case hands it 1 like
    // store_spell.cpp does for its `this`-less body.
    return reinterpret_cast<uint32_t(__fastcall*)(void*, void*, uint32_t)>(
        kSub69CB40)(reinterpret_cast<void*>(static_cast<uintptr_t>(1)), nullptr,
        rgb);
}

uint32_t OursTint(uint32_t counter, uint32_t rgb)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    chitin->nAUCounter = static_cast<LONG>(counter);
    g_pBaldurChitin = chitin;
    auto* screen = reinterpret_cast<CScreenWorldMap*>(static_cast<uintptr_t>(1));
    const COLORREF result = screen->sub_69CB40(rgb);
    g_pBaldurChitin = nullptr;
    return result;
}

struct Input {
    uint32_t counter;
    uint32_t rgb;
};

// The counters: every one the `>> 1 & 7` fold maps to 0..7 twice, plus the
// high bits the shift drops, and the negative counter the arithmetic shift
// takes to 0x7.. (the fold's upper arm).
constexpr uint32_t kCounters[] = {
    0x0000,
    0x0002,
    0x0004,
    0x0006,
    0x0008,
    0x000A,
    0x000C,
    0x000E,
    0x7FFF,
    0x8000,
    0xFFFF,
    0x4000,
    0x0001,
    0x0003,
};

// The channels: 0, 191 (the fixed point), its neighbours, 255 and a
// non-uniform colour, so every arm of `191 - c` and of the /3 are crossed.
constexpr uint32_t kColors[] = {
    0x000000,
    0xBFBFBF,
    0xBF0000,
    0x00BF00,
    0x0000BF,
    0xBEBEBE,
    0xC0C0C0,
    0xFFFFFF,
    0x123456,
    0x9B7F00,
    0x0102FD,
    0x808080,
    0x0000FF,
    0xFF0000,
    0x00FF00,
    0x7F7F7F,
};

void WorldMapTintCase(CaseContext& ctx)
{
    for (uint32_t counter : kCounters) {
        for (uint32_t color : kColors) {
            ctx.SetInputs("counter " + std::to_string(counter) + ", rgb " + std::to_string(color));
            uint32_t original = 0;
            ctx.CallOriginal([&] { original = OriginalTint(counter, color); });
            const uint32_t ours = OursTint(counter, color);
            ctx.CountInputs(1);
            oracle::Compare(ctx, original, ours);
        }
    }
}

// ---------------------------------------------------------------------------
// Wall-attack batch 2B: the area map's Render (0x643CC0) and fog pass
// (0x644390), both sides run with their video/FX/mosaic callees patched to
// recording stubs and every argument and state change compared.

volatile int g_mapProbeSink = 0;
std::vector<std::string> g_mapLog;

void MapLog(const std::string& event) { g_mapLog.push_back(event); }
std::string MapNum(long long value) { return std::to_string(value); }

void __fastcall MapNoopStub(void*, void*) { }

template <class T>
void MapPut(uint8_t* at, size_t offset, T value)
{
    std::memcpy(at + offset, &value, sizeof(T));
}

template <class T>
T MapGet(const uint8_t* at, size_t offset)
{
    T value;
    std::memcpy(&value, at + offset, sizeof(T));
    return value;
}

void MapPutResRef(CResRef& res, const char* text)
{
    BYTE* bytes = reinterpret_cast<BYTE*>(&res);
    std::memset(bytes, 0, 8);
    const size_t length = std::strlen(text);
    const size_t n = length < 8 ? length : 8;
    for (size_t i = 0; i < 8; i++) {
        bytes[i] = i < n ? static_cast<BYTE>(text[i]) : 0;
    }
}

void MapPutResRefRaw(void* at, const char* text)
{
    BYTE* bytes = static_cast<BYTE*>(at);
    std::memset(bytes, 0, 8);
    const size_t length = std::strlen(text);
    const size_t n = length < 8 ? length : 8;
    for (size_t i = 0; i < 8; i++) {
        bytes[i] = i < n ? static_cast<BYTE>(text[i]) : 0;
    }
}

struct MapPatchSet {
    std::vector<std::unique_ptr<oracle_test::EntryPatch>> patches;
    void add(uintptr_t address, const void* target)
    {
        patches.emplace_back(new oracle_test::EntryPatch(address, target));
    }
};

uintptr_t MapOurAddress(const void* probe)
{
    return oracle_test::ResolveProbeCall(probe);
}

void MapCompareLog(CaseContext& ctx, const std::vector<std::string>& original,
    const std::vector<std::string>& ours)
{
    oracle::Compare(ctx, static_cast<int32_t>(original.size()),
        static_cast<int32_t>(ours.size()));
    const size_t shared = original.size() < ours.size() ? original.size() : ours.size();
    for (size_t i = 0; i < shared; i++) {
        oracle::Compare(ctx, original[i], ours[i]);
    }
}

struct RectValue {
    int32_t left;
    int32_t top;
    int32_t right;
    int32_t bottom;
    bool operator==(const RectValue& o) const
    {
        return left == o.left && top == o.top && right == o.right && bottom == o.bottom;
    }
};

std::string MapRect(const RectValue& r)
{
    return "[" + MapNum(r.left) + "," + MapNum(r.top) + "," + MapNum(r.right) + "," + MapNum(r.bottom) + "]";
}

RectValue MapRectFrom(const CRect* r)
{
    if (r == nullptr) {
        return RectValue { 0x7FFFFFFF, 0x7FFFFFFF, 0x7FFFFFFF, 0x7FFFFFFF };
    }
    return RectValue { r->left, r->top, r->right, r->bottom };
}

RectValue MapRectFromRaw(const uint8_t* at, size_t offset)
{
    return RectValue { MapGet<int32_t>(at, offset), MapGet<int32_t>(at, offset + 4),
        MapGet<int32_t>(at, offset + 8),
        MapGet<int32_t>(at, offset + 12) };
}

// -- Render (0x643CC0) ------------------------------------------------------

constexpr uintptr_t kOrigRender = 0x643CC0;
constexpr uintptr_t kOrigSingleLockCtor = 0x7E6CBB;
constexpr uintptr_t kOrigSingleLockLock = 0x7E6CE2;
constexpr uintptr_t kOrigSingleLockUnlock = 0x7E6CF7;
constexpr uintptr_t kOrigMosaicGetSize = 0x7B0BF0;
constexpr uintptr_t kOrigMosaicRender = 0x7B0C80;
constexpr uintptr_t kOrigSetActiveNotes = 0x645350;
constexpr uintptr_t kOrigRenderCharactersOnly = 0x644190;
constexpr uintptr_t kOrigRenderCharacters = 0x6442F0;
constexpr uintptr_t kOrigRenderFog = 0x644390;
constexpr uintptr_t kOrigRenderViewRect = 0x644B00;
constexpr uintptr_t kOrigInvalidateNotes = 0x644A80;
constexpr uintptr_t kOrigBKLock = 0x79DD50;
constexpr uintptr_t kOrigBKUnlock = 0x79DDE0;
constexpr uintptr_t kOrigMapGetPanel = 0x4D4000;
constexpr uintptr_t kOrigMapInvalidateRect = 0x4D3810;

void __fastcall MapSingleLockCtorStub(void*, void*, void*, int) { }
void __fastcall MapSingleLockLockStub(void*, void*, DWORD) { }
void __fastcall MapSingleLockUnlockStub(void*, void*) { }

void* g_mapManager;
void* g_mapPanel5;
void* g_mapMapScreen;
void* g_mapControl;
void* g_mapVidInf;
CSize g_mapSize;
int32_t g_mapMosaicRenderResult = 1;
int32_t g_mapCharsOnlyResult = 1;
int32_t g_mapBKLockResult = 1;
int32_t g_mapPanelActive = 1;

void __fastcall MapGetSizeStub(void* self, void*, CSize* size, int demanded)
{
    MapLog(std::string("mosaicGetSize self=") + (self == reinterpret_cast<void*>(reinterpret_cast<uint8_t*>(g_mapControl) + 0x666) ? "map" : "other") + " demanded=" + MapNum(demanded));
    if (size != nullptr) {
        size->cx = g_mapSize.cx;
        size->cy = g_mapSize.cy;
    }
}

int __fastcall MapMosaicRenderStub(void* self, void*, int surface, int x,
    int y, const CRect* rMosaic,
    const CRect* rClip, uint32_t flags,
    int demanded)
{
    (void)self;
    MapLog("mosaicRender surface=" + MapNum(surface) + " x=" + MapNum(x) + " y=" + MapNum(y) + " mosaic=" + MapRect(MapRectFrom(rMosaic)) + " clip=" + MapRect(MapRectFrom(rClip)) + " flags=" + MapNum(flags) + " demanded=" + MapNum(demanded));
    return g_mapMosaicRenderResult;
}

void __fastcall MapSetActiveNotesStub(void* self, void*, int active)
{
    MapLog(std::string("setActiveNotes self=") + (self == g_mapControl ? "1" : "0") + " active=" + MapNum(active));
}

int __fastcall MapCharsOnlyStub(void* self, void*, CPoint* pt)
{
    MapLog(std::string("renderCharsOnly self=") + (self == g_mapControl ? "1" : "0") + " pt=" + MapNum(pt != nullptr ? pt->x : 0) + "," + MapNum(pt != nullptr ? pt->y : 0));
    return g_mapCharsOnlyResult;
}

int __fastcall MapFogStub(void* self, void*, CVidInf* vid, CPoint* pt,
    CRect* clip)
{
    MapLog(
        std::string("renderFog self=") + (self == g_mapControl ? "1" : "0") + " vid=" + (vid == reinterpret_cast<CVidInf*>(g_mapVidInf) ? "1" : "0") + " pt=" + MapNum(pt != nullptr ? pt->x : 0) + "," + MapNum(pt != nullptr ? pt->y : 0) + " clip=" + MapRect(MapRectFrom(clip)));
    return 1;
}

int __fastcall MapBKLockStub(CVidInf* self, void*, CRect* rect)
{
    (void)self;
    MapLog("bkLock rect=" + MapRect(MapRectFrom(rect)));
    return g_mapBKLockResult;
}

void __fastcall MapRenderCharsStub(void* self, void*, CRect* clip)
{
    MapLog(std::string("renderCharacters self=") + (self == g_mapControl ? "1" : "0") + " clip=" + MapRect(MapRectFrom(clip)));
}

void __fastcall MapRenderViewRectStub(void* self, void*, CVidInf* vid,
    CRect* r1, CRect* r2)
{
    MapLog(
        std::string("renderViewRect self=") + (self == g_mapControl ? "1" : "0") + " vid=" + (vid == reinterpret_cast<CVidInf*>(g_mapVidInf) ? "1" : "0") + " r1=" + MapRect(MapRectFrom(r1)) + " r2=" + MapRect(MapRectFrom(r2)));
}

int __fastcall MapBKUnlockStub(CVidInf* self, void*)
{
    (void)self;
    MapLog("bkUnlock");
    return 1;
}

void __fastcall MapInvalidateNotesStub(void* self, void*)
{
    MapLog(std::string("invalidateNotes self=") + (self == g_mapControl ? "1" : "0"));
}

CUIPanel* __fastcall MapGetPanelStub(void*, void*, DWORD id)
{
    MapLog("getPanel id=" + MapNum(static_cast<int>(id)));
    return reinterpret_cast<CUIPanel*>(g_mapPanel5);
}

void __fastcall MapInvalidateRectStub(CUIPanel* self, void*,
    const CRect* rect)
{
    MapLog(std::string("invalidateRect self=") + (self == reinterpret_cast<CUIPanel*>(g_mapPanel5) ? "1" : "0") + " rect=" + (rect == nullptr ? std::string("null") : MapRect(MapRectFrom(rect))));
}

void* __fastcall MapGetManagerStub(void*, void*) { return g_mapManager; }

CRect g_mapProbeRect;
CRect g_mapProbeRect2;
CPoint g_mapProbePoint;
CPoint g_mapProbePoint2;
CSize g_mapProbeSize;
CVidInf* g_mapProbeVid;
CVidMode* g_mapProbeVidMode;
std::vector<CPoint> g_mapProbePoints(2);

__declspec(noinline) void ProbeMosaicGetSize(CVidMosaic* self)
{
    self->GetSize(g_mapProbeSize, FALSE);
    g_mapProbeSink = 500;
}

__declspec(noinline) void ProbeMosaicRender(CVidMosaic* self)
{
    self->Render(0, 0, 0, g_mapProbeRect, g_mapProbeRect, 0, FALSE);
    g_mapProbeSink = 501;
}

__declspec(noinline) void
ProbeSetActiveNotes(CUIControlButtonMapAreaMap* self)
{
    self->SetActiveNotes(TRUE);
    g_mapProbeSink = 502;
}

__declspec(noinline) void
ProbeRenderCharsOnly(CUIControlButtonMapAreaMap* self)
{
    self->RenderCharactersOnly(g_mapProbePoint);
    g_mapProbeSink = 503;
}

__declspec(noinline) void
ProbeRenderCharacters(CUIControlButtonMapAreaMap* self)
{
    self->RenderCharacters(g_mapProbeRect);
    g_mapProbeSink = 504;
}

__declspec(noinline) void ProbeRenderFog(CUIControlButtonMapAreaMap* self)
{
    self->RenderFogOfWar(g_mapProbeVid, g_mapProbePoint, g_mapProbeRect);
    g_mapProbeSink = 505;
}

__declspec(noinline) void
ProbeRenderViewRect(CUIControlButtonMapAreaMap* self)
{
    self->RenderViewRect(g_mapProbeVid, g_mapProbeRect, g_mapProbeRect2);
    g_mapProbeSink = 506;
}

__declspec(noinline) void
ProbeInvalidateNotes(CUIControlButtonMapAreaMap* self)
{
    self->InvalidateNotes();
    g_mapProbeSink = 507;
}

__declspec(noinline) void ProbeMapBKLock(CVidInf* self)
{
    self->BKLock(g_mapProbeRect);
    g_mapProbeSink = 508;
}

__declspec(noinline) void ProbeMapBKUnlock(CVidInf* self)
{
    self->BKUnlock();
    g_mapProbeSink = 509;
}

__declspec(noinline) void ProbeMapGetPanel(CUIManager* self, DWORD id)
{
    self->GetPanel(id);
    g_mapProbeSink = 510;
}

__declspec(noinline) void ProbeMapInvalidateRect(CUIPanel* self)
{
    self->InvalidateRect(nullptr);
    g_mapProbeSink = 511;
}

void** MapScreenVtable()
{
    static void* slots[0x140 / 4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&MapNoopStub);
        }
        slots[0xCC / 4] = reinterpret_cast<void*>(&MapGetManagerStub);
        initialized = true;
    }
    return slots;
}

struct RenderInput {
    std::string name;
    int32_t active;
    int32_t inactiveRender;
    int32_t field71E;
    const char* mapResRef;
    int32_t field7BC;
    int32_t controlX;
    int32_t controlY;
    int32_t panelX;
    int32_t panelY;
    int32_t sizeCx;
    int32_t sizeCy;
    int32_t mapCx;
    int32_t mapCy;
    int32_t dirtyLeft;
    int32_t dirtyTop;
    int32_t dirtyRight;
    int32_t dirtyBottom;
    int32_t renderCount;
    int32_t field75A;
    int32_t frameLeft;
    int32_t frameTop;
    int32_t frameRight;
    int32_t frameBottom;
    int32_t force;
    int32_t bkLock;
    int32_t panel5Active;
    int32_t panel5Present;
};

struct RenderResult {
    int32_t returned;
    int32_t dirtyLeft;
    int32_t dirtyTop;
    int32_t dirtyRight;
    int32_t dirtyBottom;
    int32_t field71E;
    int32_t field7BC;
    int32_t renderCount;
    int32_t field75A;
};

RenderResult ReadRenderResultOriginal(const uint8_t* control)
{
    RenderResult r = {};
    r.dirtyLeft = MapGet<int32_t>(control, 0x22);
    r.dirtyTop = MapGet<int32_t>(control, 0x26);
    r.dirtyRight = MapGet<int32_t>(control, 0x2A);
    r.dirtyBottom = MapGet<int32_t>(control, 0x2E);
    r.field71E = control[0x71E];
    r.field7BC = control[0x7BC];
    r.renderCount = MapGet<int16_t>(control, 0x132);
    r.field75A = control[0x75A];
    return r;
}

void RunRenderCase(CaseContext& ctx, const std::vector<RenderInput>& arms)
{
    for (const RenderInput& in : arms) {
        ctx.SetInputs(in.name);
        g_mapSize.cx = in.mapCx;
        g_mapSize.cy = in.mapCy;
        g_mapBKLockResult = in.bkLock;
        g_mapPanelActive = in.panel5Active;
        std::vector<std::string> originalLog;
        RenderResult original = {};
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* engine = OriginalBlock(0x40);
            uint8_t* vid = OriginalBlock(0x80);
            uint8_t* control = OriginalBlock(0x800);
            uint8_t* panel = OriginalBlock(0x200);
            uint8_t* manager = OriginalBlock(0x200);
            uint8_t* mapScreen = OriginalBlock(0x40);
            uint8_t* panel5 = in.panel5Present ? OriginalBlock(0x120) : nullptr;
            MapPut<uint32_t>(
                chitin, 0x3C4,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(engine)));
            MapPut<uint32_t>(engine, 4,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(vid)));
            MapPut<uint32_t>(
                chitin, 0x1C74,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(mapScreen)));
            MapPut<uint32_t>(mapScreen, 0,
                static_cast<uint32_t>(
                    reinterpret_cast<uintptr_t>(MapScreenVtable())));
            MapPut<uint32_t>(
                panel, 0,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(manager)));
            MapPut<int32_t>(panel, 0x24, in.panelX);
            MapPut<int32_t>(panel, 0x28, in.panelY);
            MapPut<uint32_t>(
                control, 6,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            MapPut<int32_t>(control, 0xE, in.controlX);
            MapPut<int32_t>(control, 0x12, in.controlY);
            MapPut<int32_t>(control, 0x16, in.sizeCx);
            MapPut<int32_t>(control, 0x1A, in.sizeCy);
            control[0x1E] = in.active ? 1 : 0;
            MapPut<int32_t>(control, 0x22, in.dirtyLeft);
            MapPut<int32_t>(control, 0x26, in.dirtyTop);
            MapPut<int32_t>(control, 0x2A, in.dirtyRight);
            MapPut<int32_t>(control, 0x2E, in.dirtyBottom);
            MapPut<int32_t>(control, 0x32, in.inactiveRender);
            MapPut<int16_t>(control, 0x132, static_cast<int16_t>(in.renderCount));
            control[0x71E] = in.field71E ? 1 : 0;
            MapPutResRefRaw(control + 0x70E, in.mapResRef);
            control[0x75A] = static_cast<uint8_t>(in.field75A);
            MapPut<int32_t>(control, 0x72A, in.frameLeft);
            MapPut<int32_t>(control, 0x72E, in.frameTop);
            MapPut<int32_t>(control, 0x732, in.frameRight);
            MapPut<int32_t>(control, 0x736, in.frameBottom);
            control[0x7BC] = in.field7BC ? 1 : 0;
            if (panel5 != nullptr) {
                MapPut<int32_t>(panel5, 0xF4, in.panel5Active);
            }
            MapPut<uint32_t>(
                reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(chitin)));
            MapPut<uint32_t>(
                reinterpret_cast<uint8_t*>(0x8CF6D8), 0,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(chitin)));
            g_mapControl = control;
            g_mapVidInf = vid;
            g_mapManager = manager;
            g_mapPanel5 = panel5;
            g_mapMapScreen = mapScreen;
            g_mapLog.clear();
            MapPatchSet patches;
            patches.add(kOrigSingleLockCtor,
                reinterpret_cast<const void*>(&MapSingleLockCtorStub));
            patches.add(kOrigSingleLockLock,
                reinterpret_cast<const void*>(&MapSingleLockLockStub));
            patches.add(kOrigSingleLockUnlock,
                reinterpret_cast<const void*>(&MapSingleLockUnlockStub));
            patches.add(kOrigMosaicGetSize,
                reinterpret_cast<const void*>(&MapGetSizeStub));
            patches.add(kOrigMosaicRender,
                reinterpret_cast<const void*>(&MapMosaicRenderStub));
            patches.add(kOrigSetActiveNotes,
                reinterpret_cast<const void*>(&MapSetActiveNotesStub));
            patches.add(kOrigRenderCharactersOnly,
                reinterpret_cast<const void*>(&MapCharsOnlyStub));
            patches.add(kOrigRenderFog, reinterpret_cast<const void*>(&MapFogStub));
            patches.add(kOrigBKLock, reinterpret_cast<const void*>(&MapBKLockStub));
            patches.add(kOrigRenderCharacters,
                reinterpret_cast<const void*>(&MapRenderCharsStub));
            patches.add(kOrigRenderViewRect,
                reinterpret_cast<const void*>(&MapRenderViewRectStub));
            patches.add(kOrigBKUnlock,
                reinterpret_cast<const void*>(&MapBKUnlockStub));
            patches.add(kOrigInvalidateNotes,
                reinterpret_cast<const void*>(&MapInvalidateNotesStub));
            patches.add(kOrigMapGetPanel,
                reinterpret_cast<const void*>(&MapGetPanelStub));
            patches.add(kOrigMapInvalidateRect,
                reinterpret_cast<const void*>(&MapInvalidateRectStub));
            original.returned = reinterpret_cast<int(__fastcall*)(void*, void*, int)>(kOrigRender)(
                                    control, nullptr, in.force)
                ? 1
                : 0;
            originalLog = g_mapLog;
            RenderResult state = ReadRenderResultOriginal(control);
            state.returned = original.returned;
            original = state;
        });

        auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        uint8_t* engine = new uint8_t[0x40]();
        uint8_t* vid = new uint8_t[0x100]();
        auto* control = reinterpret_cast<CUIControlButtonMapAreaMap*>(
            new uint8_t[sizeof(CUIControlButtonMapAreaMap)]());
        auto* panel = reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]());
        auto* manager = reinterpret_cast<CUIManager*>(new uint8_t[sizeof(CUIManager)]());
        uint8_t* mapScreen = new uint8_t[0x40]();
        auto* panel5 = in.panel5Present
            ? reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]())
            : nullptr;
        MapPut<uint32_t>(
            reinterpret_cast<uint8_t*>(chitin), 0x3C4,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(engine)));
        MapPut<uint32_t>(engine, 4,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(vid)));
        chitin->m_pEngineMap = reinterpret_cast<CScreenMap*>(mapScreen);
        MapPut<uint32_t>(
            mapScreen, 0,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(MapScreenVtable())));
        new (&control->m_critSect) CCriticalSection();
        new (&manager->field_56) CCriticalSection();
        panel->m_pManager = manager;
        panel->m_ptOrigin.x = in.panelX;
        panel->m_ptOrigin.y = in.panelY;
        control->m_pPanel = panel;
        control->m_ptOrigin.x = in.controlX;
        control->m_ptOrigin.y = in.controlY;
        control->m_size.cx = in.sizeCx;
        control->m_size.cy = in.sizeCy;
        control->m_bActive = in.active ? TRUE : FALSE;
        control->m_rDirty = CRect(in.dirtyLeft, in.dirtyTop, in.dirtyRight, in.dirtyBottom);
        control->m_bInactiveRender = in.inactiveRender;
        control->m_nRenderCount = static_cast<SHORT>(in.renderCount);
        control->field_71E = in.field71E ? 1 : 0;
        MapPutResRef(control->m_vmMap.cResRef, in.mapResRef);
        control->field_75A = static_cast<BYTE>(in.field75A);
        control->field_72A = CRect(in.frameLeft, in.frameTop, in.frameRight, in.frameBottom);
        control->field_7BC = in.field7BC ? 1 : 0;
        if (panel5 != nullptr) {
            panel5->m_bActive = in.panel5Active;
        }
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        g_mapControl = control;
        g_mapVidInf = vid;
        g_mapManager = manager;
        g_mapPanel5 = panel5;
        g_mapMapScreen = mapScreen;
        g_mapLog.clear();
        MapPatchSet patches;
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeMosaicGetSize)),
            reinterpret_cast<const void*>(&MapGetSizeStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeMosaicRender)),
            reinterpret_cast<const void*>(&MapMosaicRenderStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeSetActiveNotes)),
            reinterpret_cast<const void*>(&MapSetActiveNotesStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeRenderCharsOnly)),
            reinterpret_cast<const void*>(&MapCharsOnlyStub));
        patches.add(MapOurAddress(reinterpret_cast<const void*>(&ProbeRenderFog)),
            reinterpret_cast<const void*>(&MapFogStub));
        patches.add(MapOurAddress(reinterpret_cast<const void*>(&ProbeMapBKLock)),
            reinterpret_cast<const void*>(&MapBKLockStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeRenderCharacters)),
            reinterpret_cast<const void*>(&MapRenderCharsStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeRenderViewRect)),
            reinterpret_cast<const void*>(&MapRenderViewRectStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeMapBKUnlock)),
            reinterpret_cast<const void*>(&MapBKUnlockStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeInvalidateNotes)),
            reinterpret_cast<const void*>(&MapInvalidateNotesStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeMapGetPanel)),
            reinterpret_cast<const void*>(&MapGetPanelStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeMapInvalidateRect)),
            reinterpret_cast<const void*>(&MapInvalidateRectStub));
        const int oursReturned = control->CUIControlButtonMapAreaMap::Render(in.force ? TRUE : FALSE)
            ? 1
            : 0;
        const std::vector<std::string> oursLog = g_mapLog;
        RenderResult ours = {};
        ours.returned = oursReturned;
        ours.dirtyLeft = control->m_rDirty.left;
        ours.dirtyTop = control->m_rDirty.top;
        ours.dirtyRight = control->m_rDirty.right;
        ours.dirtyBottom = control->m_rDirty.bottom;
        ours.field71E = control->field_71E;
        ours.field7BC = control->field_7BC;
        ours.renderCount = control->m_nRenderCount;
        ours.field75A = control->field_75A;
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.returned, ours.returned);
        oracle::Compare(ctx, original.dirtyLeft, ours.dirtyLeft);
        oracle::Compare(ctx, original.dirtyTop, ours.dirtyTop);
        oracle::Compare(ctx, original.dirtyRight, ours.dirtyRight);
        oracle::Compare(ctx, original.dirtyBottom, ours.dirtyBottom);
        oracle::Compare(ctx, original.field71E, ours.field71E);
        oracle::Compare(ctx, original.field7BC, ours.field7BC);
        oracle::Compare(ctx, original.renderCount, ours.renderCount);
        oracle::Compare(ctx, original.field75A, ours.field75A);
        MapCompareLog(ctx, originalLog, oursLog);
    }
}

void MapAreaRenderCase(CaseContext& ctx)
{
    RenderInput base = {};
    base.name = "base";
    base.active = 1;
    base.inactiveRender = 0;
    base.field71E = 1;
    base.mapResRef = "MAP1";
    base.field7BC = 0;
    base.controlX = 5;
    base.controlY = 7;
    base.panelX = 100;
    base.panelY = 200;
    base.sizeCx = 64;
    base.sizeCy = 48;
    base.mapCx = 80;
    base.mapCy = 60;
    base.dirtyLeft = 0;
    base.dirtyTop = 0;
    base.dirtyRight = 200;
    base.dirtyBottom = 200;
    base.renderCount = 1;
    base.field75A = 2;
    base.frameLeft = 10;
    base.frameTop = 20;
    base.frameRight = 30;
    base.frameBottom = 40;
    base.force = 1;
    base.bkLock = 1;
    base.panel5Active = 1;
    base.panel5Present = 1;

    std::vector<RenderInput> arms;
    {
        RenderInput a = base;
        a.name = "inactive and no inactiveRender";
        a.active = 0;
        a.inactiveRender = 0;
        arms.push_back(a);
    }
    {
        RenderInput a = base;
        a.name = "inactive but inactiveRender";
        a.active = 0;
        a.inactiveRender = 1;
        arms.push_back(a);
    }
    {
        RenderInput a = base;
        a.name = "field_71E clear";
        a.field71E = 0;
        arms.push_back(a);
    }
    {
        RenderInput a = base;
        a.name = "empty map resref";
        a.mapResRef = "";
        arms.push_back(a);
    }
    {
        RenderInput a = base;
        a.name = "field_7BC notes clear";
        a.field7BC = 1;
        arms.push_back(a);
    }
    for (int dirty : { -1, 0 }) {
        RenderInput a = base;
        a.name = "dirty rect empty after intersect case " + MapNum(dirty);
        if (dirty == 0) {
            a.dirtyLeft = 5000;
            a.dirtyTop = 5000;
            a.dirtyRight = 5010;
            a.dirtyBottom = 5010;
        } else {
            a.dirtyLeft = 0;
            a.dirtyTop = 0;
            a.dirtyRight = 1;
            a.dirtyBottom = 1;
            a.mapCx = 0;
            a.mapCy = 0;
        }
        arms.push_back(a);
    }
    for (int force : { 0, 1 }) {
        for (int renderCount : { 0, 1, 3 }) {
            for (int field75A : { 0, 1, 4 }) {
                RenderInput a = base;
                a.name = "force " + MapNum(force) + " renderCount " + MapNum(renderCount) + " field75A " + MapNum(field75A);
                a.force = force;
                a.renderCount = renderCount;
                a.field75A = field75A;
                arms.push_back(a);
            }
        }
    }
    for (int bkLock : { 0, 1 }) {
        for (int active : { 0, 1 }) {
            for (int panelPresent : { 0, 1 }) {
                for (int panelActive : { 0, 1 }) {
                    RenderInput a = base;
                    a.name = "bkLock " + MapNum(bkLock) + " active " + MapNum(active) + " panel5 " + MapNum(panelPresent) + " active " + MapNum(panelActive);
                    a.bkLock = bkLock;
                    a.active = active;
                    a.panel5Present = panelPresent;
                    a.panel5Active = panelActive;
                    arms.push_back(a);
                }
            }
        }
    }
    for (int controlX : { -7, 0, 5, 37 }) {
        for (int panelX : { 100, 120 }) {
            for (int sizeCx : { 20, 64, 90 }) {
                for (int sizeCy : { 10, 48, 70 }) {
                    for (int mapCx : { 0, 30, 80 }) {
                        RenderInput a = base;
                        a.name = "clamp controlX " + MapNum(controlX) + " panelX " + MapNum(panelX) + " size " + MapNum(sizeCx) + "x" + MapNum(sizeCy) + " map " + MapNum(mapCx);
                        a.controlX = controlX;
                        a.panelX = panelX;
                        a.sizeCx = sizeCx;
                        a.sizeCy = sizeCy;
                        a.mapCx = mapCx;
                        a.mapCy = mapCx / 2 + 1;
                        arms.push_back(a);
                    }
                }
            }
        }
    }
    RunRenderCase(ctx, arms);
}

// -- Fog pass (0x644390) ----------------------------------------------------

constexpr uintptr_t kOrigApplyBrightnessContrast = 0x795E00;
constexpr uintptr_t kOrigFogGetSubTileCode = 0x5525C0;
constexpr uintptr_t kOrigFogIsTileExplored = 0x553BD0;
constexpr uintptr_t kOrigFXPrep = 0x79C770;
constexpr uintptr_t kOrigFXLock = 0x79D050;
constexpr uintptr_t kOrigFXRender = 0x79D450;
constexpr uintptr_t kOrigFXUnlock = 0x79DB10;
constexpr uintptr_t kOrigFXBltToBack = 0x79CC90;

uint32_t g_fogColor;
CSize g_fogFxSize;
int32_t g_fogLockResultsDefault = 1;
std::vector<int32_t> g_fogLockResults;
std::vector<uint32_t> g_fogSubTileCodes;
std::vector<int32_t> g_fogExplored;
int g_fogTileCall;
int g_fogLockCall;
int g_fogExploredCall;

uint32_t __fastcall FogBrightnessStub(void* self, void*, uint32_t rgb)
{
    (void)self;
    MapLog("brightness rgb=" + MapNum(rgb));
    return g_fogColor;
}

int __fastcall FogGetFXSizeStub(void* self, void*, CSize* size)
{
    (void)self;
    MapLog("getFXSize");
    if (size != nullptr) {
        size->cx = g_fogFxSize.cx;
        size->cy = g_fogFxSize.cy;
    }
    return 1;
}

uint8_t __fastcall FogGetSubTileCodeStub(void* self, void*, LONG tile)
{
    (void)self;
    uint32_t code = 0;
    if (!g_fogSubTileCodes.empty()) {
        code = g_fogSubTileCodes[static_cast<size_t>(g_fogTileCall) % g_fogSubTileCodes.size()];
    }
    MapLog("subTileCode tile=" + MapNum(tile) + " code=" + MapNum(code));
    g_fogTileCall++;
    return static_cast<uint8_t>(code);
}

uint8_t __fastcall FogIsTileExploredStub(void* self, void*, LONG tile)
{
    (void)self;
    int32_t explored = 0;
    if (!g_fogExplored.empty()) {
        explored = g_fogExplored[static_cast<size_t>(g_fogExploredCall) % g_fogExplored.size()];
    }
    MapLog("isTileExplored tile=" + MapNum(tile) + " explored=" + MapNum(explored));
    g_fogExploredCall++;
    return explored ? 1 : 0;
}

int __fastcall FogFXPrepStub(CVidInf* self, void*, CRect* rFXRect,
    uint32_t flags, CPoint* pos, CPoint* ref,
    CRect* clip)
{
    (void)self;
    (void)pos;
    (void)ref;
    (void)clip;
    MapLog("fxPrep rect=" + MapRect(MapRectFrom(rFXRect)) + " flags=" + MapNum(flags));
    return 1;
}

int __fastcall FogFXLockStub(CVidInf* self, void*, CRect* rFXRect,
    uint32_t flags)
{
    (void)self;
    int32_t result = g_fogLockResultsDefault;
    if (!g_fogLockResults.empty()) {
        result = g_fogLockResults[static_cast<size_t>(g_fogLockCall) % g_fogLockResults.size()];
    }
    MapLog("fxLock rect=" + MapRect(MapRectFrom(rFXRect)) + " flags=" + MapNum(flags));
    g_fogLockCall++;
    return result ? 1 : 0;
}

int __fastcall FogFXRenderStub(CVidInf* self, void*, CPoint* points,
    int nPoints, CRect* rSurface, uint32_t color,
    int clipped)
{
    (void)self;
    std::string text = "fxRender count=" + MapNum(nPoints) + " surface=" + MapRect(MapRectFrom(rSurface)) + " color=" + MapNum(color) + " clipped=" + MapNum(clipped) + " points=";
    for (int i = 0; i < nPoints; i++) {
        if (i != 0) {
            text += ";";
        }
        text += MapNum(points[i].x) + ":" + MapNum(points[i].y);
    }
    MapLog(text);
    return 1;
}

int __fastcall FogFXUnlockStub(CVidInf* self, void*, uint32_t flags,
    CRect* pFxRect, CPoint* ptRef)
{
    (void)self;
    MapLog("fxUnlock flags=" + MapNum(flags) + " rect=" + (pFxRect == nullptr ? std::string("null") : MapRect(MapRectFrom(pFxRect))) + " pt=" + MapNum(ptRef != nullptr ? ptRef->x : 0) + "," + MapNum(ptRef != nullptr ? ptRef->y : 0));
    return 1;
}

int __fastcall FogFXBltToBackStub(CVidInf* self, void*, CRect* rFXRect, int x,
    int y, int refX, int refY, CRect* rClip,
    uint32_t flags)
{
    (void)self;
    MapLog("fxBlt rect=" + MapRect(MapRectFrom(rFXRect)) + " x=" + MapNum(x) + " y=" + MapNum(y) + " ref=" + MapNum(refX) + "," + MapNum(refY) + " clip=" + MapRect(MapRectFrom(rClip)) + " flags=" + MapNum(flags));
    return 1;
}

void** MapVidInfVtable()
{
    static void* slots[0x120 / 4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&MapNoopStub);
        }
        slots[0xD0 / 4] = reinterpret_cast<void*>(&FogGetFXSizeStub);
        initialized = true;
    }
    return slots;
}

__declspec(noinline) uint32_t ProbeFogBrightness(CVidMode* self, uint32_t rgb)
{
    const uint32_t result = self->ApplyBrightnessContrast(rgb);
    g_mapProbeSink = 520;
    return result;
}

__declspec(noinline) uint8_t ProbeFogSubTileCode(CVisibilityMap* self,
    LONG tile)
{
    const uint8_t result = self->GetSubTileCode(tile);
    g_mapProbeSink = 521;
    return result;
}

__declspec(noinline) BOOLEAN ProbeFogIsTileExplored(CVisibilityMap* self,
    LONG tile)
{
    const BOOLEAN result = self->IsTileExplored(tile);
    g_mapProbeSink = 522;
    return result;
}

__declspec(noinline) void ProbeFogFXPrep(CVidInf* self)
{
    self->FXPrep(g_mapProbeRect, 0x101, g_mapProbePoint, g_mapProbePoint2,
        g_mapProbeRect2);
    g_mapProbeSink = 523;
}

__declspec(noinline) void ProbeFogFXLock(CVidInf* self)
{
    self->FXLock(g_mapProbeRect, 0x101);
    g_mapProbeSink = 524;
}

__declspec(noinline) void ProbeFogFXRender(CVidInf* self)
{
    self->FXRender(&g_mapProbePoints[0], 1, g_mapProbeRect, 0, FALSE);
    g_mapProbeSink = 525;
}

__declspec(noinline) void ProbeFogFXUnlock(CVidInf* self)
{
    self->FXUnlock(0x101, nullptr, g_mapProbePoint);
    g_mapProbeSink = 526;
}

__declspec(noinline) void ProbeFogFXBltToBack(CVidInf* self)
{
    self->FXBltToBack(g_mapProbeRect, 1, 2, 0, 0, g_mapProbeRect2, 0x101);
    g_mapProbeSink = 527;
}

struct FogInput {
    std::string name;
    int32_t doubleSize;
    int32_t fxWidth;
    int32_t fxHeight;
    int32_t areaLeft;
    int32_t areaTop;
    int32_t areaRight;
    int32_t areaBottom;
    int32_t ptX;
    int32_t ptY;
    int32_t visWidth;
    int32_t visHeight;
    std::vector<uint32_t> codes;
    std::vector<int32_t> explored;
    int32_t lockDefault;
    std::vector<int32_t> locks;
};

void RunFogCase(CaseContext& ctx, const std::vector<FogInput>& arms)
{
    for (const FogInput& in : arms) {
        ctx.SetInputs(in.name);
        g_fogColor = 0x00102030u;
        g_fogFxSize.cx = in.fxWidth;
        g_fogFxSize.cy = in.fxHeight;
        g_fogSubTileCodes = in.codes;
        g_fogExplored = in.explored;
        g_fogLockResultsDefault = in.lockDefault;
        g_fogLockResults = in.locks;
        std::vector<std::string> originalLog;
        int originalResult = 0;
        ctx.CallOriginal([&] {
            uint8_t* control = OriginalBlock(0x800);
            uint8_t* panel = OriginalBlock(0x40);
            uint8_t* manager = OriginalBlock(0x100);
            uint8_t* area = OriginalBlock(0x900);
            uint8_t* vid = OriginalBlock(0x100);
            MapPut<uint32_t>(vid, 0,
                static_cast<uint32_t>(
                    reinterpret_cast<uintptr_t>(MapVidInfVtable())));
            MapPut<uint32_t>(
                panel, 0,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(manager)));
            MapPut<int32_t>(manager, 0xAA, in.doubleSize);
            MapPut<uint32_t>(
                control, 6,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(panel)));
            MapPut<uint32_t>(
                control, 0x71A,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(area)));
            MapPut<int16_t>(area, 0x860 + 6, static_cast<int16_t>(in.visWidth));
            MapPut<int16_t>(area, 0x860 + 8, static_cast<int16_t>(in.visHeight));
            g_mapControl = control;
            g_mapVidInf = vid;
            g_mapLog.clear();
            g_fogTileCall = 0;
            g_fogExploredCall = 0;
            g_fogLockCall = 0;
            MapPatchSet patches;
            patches.add(kOrigApplyBrightnessContrast,
                reinterpret_cast<const void*>(&FogBrightnessStub));
            patches.add(kOrigFogGetSubTileCode,
                reinterpret_cast<const void*>(&FogGetSubTileCodeStub));
            patches.add(kOrigFogIsTileExplored,
                reinterpret_cast<const void*>(&FogIsTileExploredStub));
            patches.add(kOrigFXPrep, reinterpret_cast<const void*>(&FogFXPrepStub));
            patches.add(kOrigFXLock, reinterpret_cast<const void*>(&FogFXLockStub));
            patches.add(kOrigFXRender,
                reinterpret_cast<const void*>(&FogFXRenderStub));
            patches.add(kOrigFXUnlock,
                reinterpret_cast<const void*>(&FogFXUnlockStub));
            patches.add(kOrigFXBltToBack,
                reinterpret_cast<const void*>(&FogFXBltToBackStub));
            CPoint pt = { in.ptX, in.ptY };
            CRect clip = { in.areaLeft, in.areaTop, in.areaRight, in.areaBottom };
            originalResult = reinterpret_cast<int(__fastcall*)(
                                 void*, void*, void*, CPoint*, CRect*)>(
                                 kOrigRenderFog)(control, nullptr, vid, &pt, &clip)
                ? 1
                : 0;
            originalLog = g_mapLog;
        });

        auto* control = reinterpret_cast<CUIControlButtonMapAreaMap*>(
            new uint8_t[sizeof(CUIControlButtonMapAreaMap)]());
        auto* panel = reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]());
        auto* manager = reinterpret_cast<CUIManager*>(new uint8_t[sizeof(CUIManager)]());
        auto* area = reinterpret_cast<CGameArea*>(new uint8_t[sizeof(CGameArea)]());
        uint8_t* vid = new uint8_t[0x100]();
        MapPut<uint32_t>(
            vid, 0,
            static_cast<uint32_t>(reinterpret_cast<uintptr_t>(MapVidInfVtable())));
        panel->m_pManager = manager;
        manager->m_bDoubleSize = in.doubleSize ? TRUE : FALSE;
        control->m_pPanel = panel;
        control->m_pArea = area;
        area->m_visibility.m_nWidth = static_cast<SHORT>(in.visWidth);
        area->m_visibility.m_nHeight = static_cast<SHORT>(in.visHeight);
        g_mapControl = control;
        g_mapVidInf = vid;
        g_mapLog.clear();
        g_fogTileCall = 0;
        g_fogExploredCall = 0;
        g_fogLockCall = 0;
        MapPatchSet patches;
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeFogBrightness)),
            reinterpret_cast<const void*>(&FogBrightnessStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeFogSubTileCode)),
            reinterpret_cast<const void*>(&FogGetSubTileCodeStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeFogIsTileExplored)),
            reinterpret_cast<const void*>(&FogIsTileExploredStub));
        patches.add(MapOurAddress(reinterpret_cast<const void*>(&ProbeFogFXPrep)),
            reinterpret_cast<const void*>(&FogFXPrepStub));
        patches.add(MapOurAddress(reinterpret_cast<const void*>(&ProbeFogFXLock)),
            reinterpret_cast<const void*>(&FogFXLockStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeFogFXRender)),
            reinterpret_cast<const void*>(&FogFXRenderStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeFogFXUnlock)),
            reinterpret_cast<const void*>(&FogFXUnlockStub));
        patches.add(
            MapOurAddress(reinterpret_cast<const void*>(&ProbeFogFXBltToBack)),
            reinterpret_cast<const void*>(&FogFXBltToBackStub));
        CPoint pt = { in.ptX, in.ptY };
        CRect clip = { in.areaLeft, in.areaTop, in.areaRight, in.areaBottom };
        const int oursResult = control->RenderFogOfWar(reinterpret_cast<CVidInf*>(vid), pt, clip) ? 1
                                                                                                  : 0;
        const std::vector<std::string> oursLog = g_mapLog;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
        MapCompareLog(ctx, originalLog, oursLog);
    }
}

void MapAreaFogCase(CaseContext& ctx)
{
    FogInput base = {};
    base.name = "base";
    base.doubleSize = 0;
    base.fxWidth = 8;
    base.fxHeight = 8;
    base.areaLeft = 0;
    base.areaTop = 0;
    base.areaRight = 8;
    base.areaBottom = 8;
    base.ptX = 3;
    base.ptY = 4;
    base.visWidth = 4;
    base.visHeight = 4;
    base.codes = { 7, 11, 13, 14, 15, 0 };
    base.explored = { 0, 1, 0, 1 };
    base.lockDefault = 1;

    std::vector<FogInput> arms;
    arms.push_back(base);
    {
        FogInput a = base;
        a.name = "double size scale 8";
        a.doubleSize = 1;
        a.fxWidth = 16;
        a.fxHeight = 16;
        a.areaRight = 16;
        a.areaBottom = 16;
        a.codes = { 7, 11, 13, 14, 15, 15 };
        arms.push_back(a);
    }
    {
        FogInput a = base;
        a.name = "unaligned clip 3,5 to 19,21";
        a.areaLeft = 3;
        a.areaTop = 5;
        a.areaRight = 19;
        a.areaBottom = 21;
        a.fxWidth = 8;
        a.fxHeight = 8;
        a.visWidth = 8;
        a.visHeight = 8;
        a.codes = { 7, 11, 13, 14, 15, 0, 15, 7, 11, 13, 14, 15 };
        arms.push_back(a);
    }
    {
        FogInput a = base;
        a.name = "visibility clamp small map";
        a.areaRight = 16;
        a.areaBottom = 16;
        a.fxWidth = 16;
        a.fxHeight = 16;
        a.visWidth = 1;
        a.visHeight = 1;
        a.codes = { 7, 11, 13, 14, 15, 0 };
        arms.push_back(a);
    }
    {
        FogInput a = base;
        a.name = "multiple fx tiles";
        a.areaRight = 24;
        a.areaBottom = 16;
        a.fxWidth = 8;
        a.fxHeight = 8;
        a.visWidth = 5;
        a.visHeight = 5;
        a.codes = { 7, 11, 13, 14, 15, 0, 7, 11, 13,
            14, 15, 15, 7, 11, 13, 14, 15, 0 };
        arms.push_back(a);
    }
    {
        FogInput a = base;
        a.name = "fxLock false";
        a.lockDefault = 0;
        a.areaRight = 16;
        a.areaBottom = 8;
        a.fxWidth = 8;
        a.fxHeight = 8;
        a.codes = { 7, 11, 13, 14, 15, 0 };
        arms.push_back(a);
    }
    {
        FogInput a = base;
        a.name = "fxLock second fails";
        a.locks = { 1, 0 };
        a.areaRight = 16;
        a.areaBottom = 8;
        a.fxWidth = 8;
        a.fxHeight = 8;
        a.codes = { 7, 11, 13, 14, 15, 0 };
        arms.push_back(a);
    }
    for (int code : { 0, 1, 6, 7, 8, 10, 11, 12, 13, 14, 15, 16, 23 }) {
        FogInput a = base;
        a.name = "single sub-tile code " + MapNum(code);
        a.areaRight = 8;
        a.areaBottom = 8;
        a.fxWidth = 8;
        a.fxHeight = 8;
        a.codes = { static_cast<uint32_t>(code) };
        arms.push_back(a);
    }
    {
        FogInput a = base;
        a.name = "double size unaligned clip 5,3 to 37,29";
        a.doubleSize = 1;
        a.areaLeft = 5;
        a.areaTop = 3;
        a.areaRight = 37;
        a.areaBottom = 29;
        a.fxWidth = 16;
        a.fxHeight = 16;
        a.visWidth = 4;
        a.visHeight = 3;
        a.codes = { 7, 11, 13, 14, 15, 0, 7, 11, 13,
            14, 15, 15, 7, 11, 13, 14, 15, 0 };
        arms.push_back(a);
    }
    {
        FogInput a = base;
        a.name = "negative top-left clip";
        a.areaLeft = -9;
        a.areaTop = -5;
        a.areaRight = 7;
        a.areaBottom = 11;
        a.fxWidth = 8;
        a.fxHeight = 8;
        a.visWidth = 4;
        a.visHeight = 4;
        a.codes = { 7, 11, 13, 14, 15, 0 };
        arms.push_back(a);
    }
    RunFogCase(ctx, arms);
}

} // namespace

ORACLE_CASE("ui/world_map_zoom_tint", WorldMapTintCase);
ORACLE_CASE("ui/map_area_fog", MapAreaFogCase);
ORACLE_CASE("ui/map_area_render", MapAreaRenderCase);
