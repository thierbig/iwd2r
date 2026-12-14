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
#include "CScreenWorldMap.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr uintptr_t kSub69CB40 = 0x69CB40; // __thiscall, ret 4
constexpr size_t kChitinSize = 0x2000;
constexpr size_t kChitinAUCounter = 0x190E; // CChitin::nAUCounter

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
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
    return reinterpret_cast<uint32_t(__fastcall*)(void*, void*, uint32_t)>(kSub69CB40)(
        reinterpret_cast<void*>(static_cast<uintptr_t>(1)), nullptr, rgb);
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

} // namespace

ORACLE_CASE("ui/world_map_zoom_tint", WorldMapTintCase);
ORACLE_CASE_PENDING("ui/map_area_fog", nullptr,
    "needs the engine's live video mode and a locked CVidInf FX surface plus the map mosaic's resource "
    "(CUIControlButtonAreaMapMap_RenderUndiscoveredFog 0x644390 reads this+0x71A's CVidMosaic and calls "
    "ApplyBrightnessContrast/FXPrep/FXLock/FXRender/FXUnlock/FXBltToBack); a fixture cannot construct one, "
    "so the row needs a replay capture of the area map (scenario world_map's shots) or a rig case");
ORACLE_CASE_PENDING("ui/map_area_render", nullptr,
    "needs CVIDINF_SURFACE_BACK via CVidMosaic::Render plus BKLock/RenderCharacters/RenderViewRect on the "
    "locked surface (CUIControlButtonMapAreaMap::Render 0x643CC0); the fixture-reachable arms are only the "
    "inactive/field_71E/empty-resref early-outs and the field_7BC clear, which do not reach the rect-clamp "
    "math the row is about, so the row needs a replay capture or a rig case");
