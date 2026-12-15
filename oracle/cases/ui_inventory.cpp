// The inventory controls' pure rows, the original's against ours:
// CUIControlButtonInventorySlot::TimerAsynchronousUpdate (0x62D4B0),
// CUIControlButtonInventoryColor::CUIControlButtonInventoryColor (0x631E10),
// CUIControlButtonInventoryColorChoice::CUIControlButtonInventoryColorChoice
// (0x632530) and CUIControlButtonInventoryColorChoice::GetColorRange
// (0x632A70).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures:
// - TimerAsynchronousUpdate: zeroed CUIControlButtonInventorySlot and CUIPanel
//   blocks (the exe's packed offsets: control +6 m_pPanel, +0xA m_nID, +0xE
//   origin, +0x16 size, +0x1E active, +0x32 inactive render, +0x52 CVidCell
//   with +0x116 current frame; panel +0x20 id, +0x24 origin, +0xF4 active),
//   a CScreenInventory block with +0x110 m_pTempItem and +0x44C mouse point,
//   and a fake vtable whose +0x50 slot records InvalidateRect. The two helpers
//   UpdateHighlight (0x62D0B0) and UpdateWeaponHighlight (0x62D1F0) are
//   patched to record who was dispatched with which relative point; the pack
//   and ground arms run for real (only FrameSet + InvalidateRect).
// - The two constructors: zeroed control/panel/manager blocks with
//   CUIPanel::m_pManager (+0) -> m_bDoubleSize (+0xAA) = 0, a UI_CONTROL_BUTTON
//   with the tested id at offset 0, and entry patches on the heavy callees:
//   CUIControlButton::CUIControlButton (0x4D47D0), CVidCell::CVidCell
//   (0x7ACE50), CVidCell::SequenceSet (0x7AE290), CVidPalette::CVidPalette
//   (0x7BEEA0), and for the id 35 arm CTlkTable::Fetch (0x7941D0),
//   CUIControlButton::SetText (0x4D58A0) and CSound::CSound/~CSound
//   (0x7A8BB0/0x7A8E20). CResRef::CResRef (0x78A990) is pure and runs for
//   real. SetToolTipStrRef (0x4D26C0) runs for real and its stored strrefs
//   are compared at +0x3E/+0x42/+0x46.
// - GetColorRange: C2DArray tables parsed from synthesized 2DA text by our
//   LoadText and laid out by hand in the original's C2DArray at +0x1452 (skin)
//   and +0x142E (hair); the screen's field_11E at +0x11E.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "C2DArray.h"
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenInventory.h"
#include "CStrRes.h"
#include "CTlkTable.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidCell.h"
#include "CVidPalette.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/cases/oracle_hooks.h"
#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr uintptr_t kOriginalCString = 0x7FCC88;

constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr uintptr_t kChitin = 0x8CF6D8;
constexpr size_t kEngineInventoryOffset = 0x1C68;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Ptr32(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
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

void SetOriginalPointer(uintptr_t global, const void* value)
{
    Put<uint32_t>(reinterpret_cast<uint8_t*>(global), 0, Ptr32(value));
}

struct OurGlobalsReset {
    ~OurGlobalsReset()
    {
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
    }
};

std::string ReadOriginalCString(const void* member)
{
    const char* data = *reinterpret_cast<const char* const*>(member);
    if (data == nullptr) {
        return std::string();
    }
    int32_t length = 0;
    std::memcpy(&length, data - 8, 4);
    return length > 0 ? std::string(data, static_cast<size_t>(length)) : std::string();
}

// ---------------------------------------------------------------------------
// Shared probes to recover our compiled callee addresses.

volatile int g_probeSink;

__declspec(noinline) void* ProbeBaseCtor(void* storage, CUIPanel* panel, UI_CONTROL_BUTTON* info, BYTE buttons,
    unsigned char a5)
{
    void* result = new (storage) CUIControlButton(panel, info, buttons, a5);
    g_probeSink = 1;
    return result;
}

__declspec(noinline) void* ProbeVidCellCtor(void* storage, CResRef resRef, BOOL doubleSize)
{
    void* result = new (storage) CVidCell(resRef, doubleSize);
    g_probeSink = 2;
    return result;
}

__declspec(noinline) int32_t ProbeSequenceSet(CVidCell* self, int16_t sequence)
{
    const int32_t result = self->SequenceSet(sequence);
    g_probeSink = 3;
    return result;
}

__declspec(noinline) void* ProbePaletteCtor(void* storage, USHORT type)
{
    void* result = new (storage) CVidPalette(type);
    g_probeSink = 4;
    return result;
}

__declspec(noinline) int32_t ProbeFetch(CTlkTable* self, DWORD strId, STR_RES* strRes)
{
    const int32_t result = self->Fetch(strId, *strRes);
    g_probeSink = 7;
    return result;
}

__declspec(noinline) void ProbeSetText(CUIControlButton* self, const CString* text)
{
    self->CUIControlButton::SetText(*text);
    g_probeSink = 8;
}

__declspec(noinline) void ProbeUpdateHighlight(CUIControlButtonInventorySlot* self, int32_t x, int32_t y)
{
    self->UpdateHighlight(x, y);
    g_probeSink = 9;
}

__declspec(noinline) void ProbeUpdateWeaponHighlight(CUIControlButtonInventorySlot* self, int32_t x, int32_t y)
{
    self->UpdateWeaponHighlight(x, y);
    g_probeSink = 10;
}

uintptr_t ProbeAddress(const void* probe)
{
    return oracle_test::ResolveProbeCall(probe);
}

// ---------------------------------------------------------------------------
// 0x62D4B0 CUIControlButtonInventorySlot::TimerAsynchronousUpdate

constexpr uintptr_t kInventorySlotTimer = 0x62D4B0;
constexpr uintptr_t kOriginalUpdateHighlight = 0x62D0B0;
constexpr uintptr_t kOriginalUpdateWeaponHighlight = 0x62D1F0;
constexpr size_t kPanelOriginOffset = 0x24;
constexpr size_t kPanelActiveOffset = 0xF4;
constexpr size_t kControlPanelOffset = 0x06;
constexpr size_t kControlIdOffset = 0x0A;
constexpr size_t kControlOriginOffset = 0x0E;
constexpr size_t kControlSizeOffset = 0x16;
constexpr size_t kControlActiveOffset = 0x1E;
constexpr size_t kControlInactiveRenderOffset = 0x32;
constexpr size_t kControlCellOffset = 0x52;
constexpr size_t kCellCurrentFrameOffset = 0xC4;
constexpr size_t kPanelSize = 0x110;
constexpr size_t kSlotControlSize = 0x700;
constexpr size_t kInventoryScreenSize = 0x1500;
constexpr size_t kTempItemOffset = 0x110;
constexpr size_t kLastMouseOffset = 0x44C;

struct HelperCall {
    int32_t calls = 0;
    int32_t kind = 0; // 1 highlight, 2 weapon
    int32_t x = 0;
    int32_t y = 0;
};

HelperCall g_helperCall;

void __fastcall RecordUpdateHighlightHook(void*, void*, int32_t x, int32_t y)
{
    g_helperCall.calls++;
    g_helperCall.kind = 1;
    g_helperCall.x = x;
    g_helperCall.y = y;
}

void __fastcall RecordUpdateWeaponHighlightHook(void*, void*, int32_t x, int32_t y)
{
    g_helperCall.calls++;
    g_helperCall.kind = 2;
    g_helperCall.x = x;
    g_helperCall.y = y;
}

int32_t g_invalidateCount = 0;

void __fastcall RecordSlotInvalidate(void*, void*)
{
    g_invalidateCount++;
}

void* g_slotVtable[0x84 / 4];

void InitSlotVtable()
{
    if (g_slotVtable[0] != nullptr) {
        return;
    }
    for (void*& slot : g_slotVtable) {
        slot = reinterpret_cast<void*>(&RecordSlotInvalidate);
    }
}

const uint32_t kPersonalIds[] = { 5, 6, 7, 11, 12, 13, 14, 21, 22, 23, 24, 25 };
const uint32_t kWeaponIds[] = { 15, 16, 17, 101, 102, 103, 104, 105, 106, 107, 108 };
const uint32_t kPackIds[] = { 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 73, 74, 75, 76,
    77, 78, 79, 80 };
const uint32_t kGroundIds[] = { 68, 69, 70, 71, 72, 81 };

struct SlotResult {
    int32_t frame = 0;
    int32_t invalidates = 0;
    HelperCall helper;
};

void InventorySlotTimer(CaseContext& ctx)
{
    InitSlotVtable();
    OurGlobalsReset reset;

    std::vector<uint32_t> ids;
    for (uint32_t id : kPersonalIds) {
        ids.push_back(id);
    }
    for (uint32_t id : kWeaponIds) {
        ids.push_back(id);
    }
    for (uint32_t id : kPackIds) {
        ids.push_back(id);
    }
    for (uint32_t id : kGroundIds) {
        ids.push_back(id);
    }

    uint8_t* originalChitin = nullptr;
    uint8_t* originalScreen = nullptr;
    ctx.SetInputs("building the original's blocks");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(0x2000);
        originalScreen = OriginalBlock(kInventoryScreenSize);
        Put<uint32_t>(originalChitin, kEngineInventoryOffset, Ptr32(originalScreen));
        SetOriginalPointer(kBaldurChitin, originalChitin);
        SetOriginalPointer(kChitin, originalChitin);
    });
    std::vector<uint8_t> ourChitinStorage(sizeof(CBaldurChitin), 0);
    std::vector<uint8_t> ourScreenStorage(kInventoryScreenSize, 0);
    auto* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage.data());
    auto* ourInventory = reinterpret_cast<CScreenInventory*>(ourScreenStorage.data());
    ourChitin->m_pEngineInventory = ourInventory;
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    const int32_t initialFrames[] = { 0, 1, 2, 3 };
    for (uint32_t id : ids) {
        for (bool active : { false, true }) {
            for (bool inactiveRender : { false, true }) {
                for (bool panelActive : { false, true }) {
                    for (int32_t initialFrame : initialFrames) {
                        for (bool held : { false, true }) {
                            for (int mouseCase = 0; mouseCase < 2; mouseCase++) {
                                char label[160];
                                std::snprintf(label, sizeof(label),
                                    "id %u active %d inactive %d panel %d frame %d held %d mouse %d", id,
                                    active ? 1 : 0, inactiveRender ? 1 : 0, panelActive ? 1 : 0, initialFrame,
                                    held ? 1 : 0, mouseCase);
                                ctx.SetInputs(label);

                                uint8_t* panel = new uint8_t[kPanelSize]();
                                uint8_t* control = new uint8_t[kSlotControlSize]();
                                Put<uint32_t>(panel, kPanelOriginOffset, 100);
                                Put<uint32_t>(panel, kPanelOriginOffset + 4, 50);
                                Put<uint32_t>(panel, kPanelActiveOffset, panelActive ? 1u : 0u);
                                Put<uint32_t>(control, 0, Ptr32(g_slotVtable));
                                Put<uint32_t>(control, kControlPanelOffset, Ptr32(panel));
                                Put<uint32_t>(control, kControlIdOffset, id);
                                Put<int32_t>(control, kControlOriginOffset, 10);
                                Put<int32_t>(control, kControlOriginOffset + 4, 20);
                                Put<int32_t>(control, kControlSizeOffset, 30);
                                Put<int32_t>(control, kControlSizeOffset + 4, 40);
                                Put<uint8_t>(control, kControlActiveOffset, active ? 1 : 0);
                                Put<uint32_t>(control, kControlInactiveRenderOffset, inactiveRender ? 1u : 0u);
                                int16_t frame = static_cast<int16_t>(initialFrame);
                                std::memcpy(control + kControlCellOffset + kCellCurrentFrameOffset, &frame, 2);
                                int32_t mouseX = mouseCase == 0 ? 10 + 35 : 10 - 1;
                                int32_t mouseY = mouseCase == 0 ? 20 + 5 : 20 + 5;

                                SlotResult original;
                                ctx.CallOriginal([&] {
                                    Put<uint32_t>(originalScreen, kTempItemOffset, held ? 0x1234u : 0u);
                                    Put<int32_t>(originalScreen, kLastMouseOffset, mouseX);
                                    Put<int32_t>(originalScreen, kLastMouseOffset + 4, mouseY);
                                    g_invalidateCount = 0;
                                    g_helperCall = HelperCall {};
                                    oracle_test::EntryPatch highlightPatch(kOriginalUpdateHighlight,
                                        reinterpret_cast<const void*>(&RecordUpdateHighlightHook));
                                    oracle_test::EntryPatch weaponPatch(kOriginalUpdateWeaponHighlight,
                                        reinterpret_cast<const void*>(&RecordUpdateWeaponHighlightHook));
                                    reinterpret_cast<void(__fastcall*)(void*, void*, int32_t)>(kInventorySlotTimer)(
                                        control, nullptr, 0);
                                    original.frame = Get<int16_t>(control, kControlCellOffset + kCellCurrentFrameOffset);
                                    original.invalidates = g_invalidateCount;
                                    original.helper = g_helperCall;
                                });

                                auto* ourPanel = reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]());
                                auto* ourControl = reinterpret_cast<CUIControlButtonInventorySlot*>(
                                    new uint8_t[sizeof(CUIControlButtonInventorySlot)]());
                                *reinterpret_cast<void**>(ourControl) = g_slotVtable;
                                ourPanel->m_ptOrigin = CPoint(100, 50);
                                ourPanel->m_bActive = panelActive ? TRUE : FALSE;
                                ourControl->m_pPanel = ourPanel;
                                ourControl->m_nID = id;
                                ourControl->m_ptOrigin = CPoint(10, 20);
                                ourControl->m_size = CSize(30, 40);
                                ourControl->m_bActive = active ? TRUE : FALSE;
                                ourControl->m_bInactiveRender = inactiveRender ? TRUE : FALSE;
                                ourControl->m_cVidCell.m_nCurrentFrame = static_cast<SHORT>(initialFrame);
                                ourInventory->m_pTempItem = held ? reinterpret_cast<CItem*>(0x1234) : nullptr;
                                ourInventory->m_cLastMousePosition = CPoint(mouseX, mouseY);
                                g_invalidateCount = 0;
                                g_helperCall = HelperCall {};
                                SlotResult ours;
                                {
                                    oracle_test::EntryPatch highlightPatch(ProbeAddress(
                                                                               reinterpret_cast<const void*>(&ProbeUpdateHighlight)),
                                        reinterpret_cast<const void*>(&RecordUpdateHighlightHook));
                                    oracle_test::EntryPatch weaponPatch(ProbeAddress(
                                                                            reinterpret_cast<const void*>(&ProbeUpdateWeaponHighlight)),
                                        reinterpret_cast<const void*>(&RecordUpdateWeaponHighlightHook));
                                    ourControl->CUIControlButtonInventorySlot::TimerAsynchronousUpdate(FALSE);
                                    ours.frame = ourControl->m_cVidCell.m_nCurrentFrame;
                                    ours.invalidates = g_invalidateCount;
                                    ours.helper = g_helperCall;
                                }

                                ctx.CountInputs(1);
                                oracle::Compare(ctx, original.frame, ours.frame);
                                oracle::Compare(ctx, original.invalidates, ours.invalidates);
                                oracle::Compare(ctx, original.helper.calls, ours.helper.calls);
                                oracle::Compare(ctx, original.helper.kind, ours.helper.kind);
                                oracle::Compare(ctx, original.helper.x, ours.helper.x);
                                oracle::Compare(ctx, original.helper.y, ours.helper.y);
                                delete[] panel;
                                delete[] control;
                                delete[] reinterpret_cast<uint8_t*>(ourPanel);
                                delete[] reinterpret_cast<uint8_t*>(ourControl);
                            }
                        }
                    }
                }
            }
        }
    }
}

// ---------------------------------------------------------------------------
// 0x631E10 and 0x632530: the two color-button constructors.

constexpr uintptr_t kOriginalCUIControlButtonCtor = 0x4D47D0;
constexpr uintptr_t kOriginalVidCellCtor = 0x7ACE50;
constexpr uintptr_t kOriginalSequenceSet = 0x7AE290;
constexpr uintptr_t kOriginalPaletteCtor = 0x7BEEA0;
constexpr uintptr_t kOriginalFetch = 0x7941D0;
constexpr uintptr_t kOriginalSetText = 0x4D58A0;
constexpr uintptr_t kOriginalCStringAssign = 0x7FCD57;
constexpr uintptr_t kOriginalColorCtor = 0x631E10;
constexpr uintptr_t kOriginalColorChoiceCtor = 0x632530;

constexpr size_t kCtorPanelSize = 0x140;
constexpr size_t kCtorManagerSize = 0x100;
constexpr size_t kCtorControlInfoSize = 0x40;
constexpr size_t kCtorControlSize = 0x700;
constexpr size_t kManagerDoubleSizeOffset = 0xAA;
constexpr size_t kControlTooltipOffset = 0x3E;
constexpr size_t kControlDecalOffset = 0x666;
constexpr size_t kControlPaletteOffset = 0x66A;

struct BaseCtorResult {
    int32_t calls = 0;
    uint32_t controlId = 0;
    uint32_t mouseButtons = 0;
    uint32_t a5 = 0;
    uint32_t panelManagerDoubleSize = 0;
};

struct VidCellCtorResult {
    int32_t calls = 0;
    uint32_t res0 = 0;
    uint32_t res1 = 0;
    uint32_t doubleSize = 0;
    int32_t storedMatches = 0;
};

struct SequenceResult {
    int32_t calls = 0;
    int32_t onDecal = 0;
    int32_t sequence = 0;
};

struct PaletteCtorResult {
    int32_t calls = 0;
    uint32_t type = 0;
    int32_t storedMatches = 0;
};

struct FetchResult {
    int32_t calls = 0;
    uint32_t strId = 0;
};

struct SetTextResult {
    int32_t calls = 0;
    std::string text;
};

BaseCtorResult g_baseCtor;
VidCellCtorResult g_vidCellCtor;
SequenceResult g_sequenceCall;
PaletteCtorResult g_paletteCtor;
FetchResult g_fetchResult;
SetTextResult g_setTextResult;
void* g_lastDecal = nullptr;
void* g_lastPalette = nullptr;

void* __fastcall RecordBaseCtor(void* self, void*, void* panel, void* controlInfo, uint32_t mouseButtons,
    uint32_t a5)
{
    g_baseCtor.calls++;
    g_baseCtor.controlId = *reinterpret_cast<uint32_t*>(controlInfo);
    g_baseCtor.mouseButtons = mouseButtons;
    g_baseCtor.a5 = a5;
    void* manager = *reinterpret_cast<void* const*>(panel);
    g_baseCtor.panelManagerDoubleSize = *reinterpret_cast<uint32_t*>(static_cast<uint8_t*>(manager)
        + kManagerDoubleSizeOffset);
    Put<uint32_t>(static_cast<uint8_t*>(self), kControlPanelOffset, Ptr32(panel));
    Put<uint32_t>(static_cast<uint8_t*>(self), kControlIdOffset, g_baseCtor.controlId);
    return self;
}

void* __fastcall RecordVidCellCtor(void* self, void*, uint32_t res0, uint32_t res1, uint32_t doubleSize)
{
    g_vidCellCtor.calls++;
    g_vidCellCtor.res0 = res0;
    g_vidCellCtor.res1 = res1;
    g_vidCellCtor.doubleSize = doubleSize;
    g_lastDecal = self;
    return self;
}

int32_t __fastcall RecordSequenceSet(void* self, void*, uint32_t sequence)
{
    g_sequenceCall.calls++;
    g_sequenceCall.onDecal = self == g_lastDecal ? 1 : 0;
    g_sequenceCall.sequence = static_cast<int32_t>(sequence);
    return 1;
}

void* __fastcall RecordPaletteCtor(void* self, void*, uint32_t type)
{
    g_paletteCtor.calls++;
    g_paletteCtor.type = type;
    g_lastPalette = self;
    return self;
}

int32_t __fastcall RecordFetch(void*, void*, uint32_t strId, void* strRes)
{
    g_fetchResult.calls++;
    g_fetchResult.strId = strId;
    using AssignFn = void*(__fastcall*)(void* self, void* edx, const char* text);
    reinterpret_cast<AssignFn>(kOriginalCStringAssign)(strRes, nullptr, "Default");
    return 1;
}

int32_t __fastcall RecordFetchOurs(void*, void*, uint32_t strId, void* strRes)
{
    g_fetchResult.calls++;
    g_fetchResult.strId = strId;
    static_cast<STR_RES*>(strRes)->szText = "Default";
    return 1;
}

void __fastcall RecordSetTextOriginal(void*, void*, const void* text)
{
    g_setTextResult.calls++;
    g_setTextResult.text = ReadOriginalCString(text);
}

void __fastcall RecordSetTextOurs(void*, void*, const void* text)
{
    g_setTextResult.calls++;
    g_setTextResult.text = std::string(static_cast<const char*>(*reinterpret_cast<const CString*>(text)));
}

void PrepareOurTlk(CBaldurChitin* chitin)
{
    new (&chitin->m_cTlkTable) CTlkTable();
}

struct CtorResult {
    BaseCtorResult base;
    VidCellCtorResult decal;
    SequenceResult sequence;
    PaletteCtorResult palette;
    FetchResult fetch;
    SetTextResult setText;
    uint32_t tooltip = 0;
    uint32_t secondary = 0;
    uint32_t tertiary = 0;
    int32_t decalStored = 0;
    int32_t paletteStored = 0;
    int32_t decalNonNull = 0;
    int32_t paletteNonNull = 0;
};

void ResetCtorGlobals()
{
    g_baseCtor = BaseCtorResult {};
    g_vidCellCtor = VidCellCtorResult {};
    g_sequenceCall = SequenceResult {};
    g_paletteCtor = PaletteCtorResult {};
    g_fetchResult = FetchResult {};
    g_setTextResult = SetTextResult {};
    g_lastDecal = nullptr;
    g_lastPalette = nullptr;
}

CtorResult ReadCtorResult(const uint8_t* control)
{
    CtorResult result;
    result.base = g_baseCtor;
    result.decal = g_vidCellCtor;
    result.sequence = g_sequenceCall;
    result.palette = g_paletteCtor;
    result.fetch = g_fetchResult;
    result.setText = g_setTextResult;
    result.tooltip = Get<uint32_t>(control, kControlTooltipOffset);
    result.secondary = Get<uint32_t>(control, kControlTooltipOffset + 4);
    result.tertiary = Get<uint32_t>(control, kControlTooltipOffset + 8);
    const uint32_t decal = Get<uint32_t>(control, kControlDecalOffset);
    const uint32_t palette = Get<uint32_t>(control, kControlPaletteOffset);
    result.decalNonNull = decal != 0 ? 1 : 0;
    result.paletteNonNull = palette != 0 ? 1 : 0;
    result.decalStored = (g_lastDecal != nullptr && decal == Ptr32(g_lastDecal)) ? 1 : 0;
    result.paletteStored = (g_lastPalette != nullptr && palette == Ptr32(g_lastPalette)) ? 1 : 0;
    return result;
}

void CompareCtorResult(CaseContext& ctx, const CtorResult& original, const CtorResult& ours)
{
    const std::string base = ctx.Inputs();
    auto cmp = [&](const char* field, const auto& a, const auto& b) {
        ctx.SetInputs(base + " [" + field + "]");
        oracle::Compare(ctx, a, b);
    };
    cmp("base.calls", original.base.calls, ours.base.calls);
    cmp("base.controlId", original.base.controlId, ours.base.controlId);
    cmp("base.mouseButtons", original.base.mouseButtons, ours.base.mouseButtons);
    cmp("base.a5", original.base.a5, ours.base.a5);
    cmp("base.panelManagerDoubleSize", original.base.panelManagerDoubleSize, ours.base.panelManagerDoubleSize);
    cmp("decal.calls", original.decal.calls, ours.decal.calls);
    cmp("decal.res0", original.decal.res0, ours.decal.res0);
    cmp("decal.res1", original.decal.res1, ours.decal.res1);
    cmp("decal.doubleSize", original.decal.doubleSize, ours.decal.doubleSize);
    cmp("decal.storedMatches", original.decal.storedMatches, ours.decal.storedMatches);
    cmp("sequence.calls", original.sequence.calls, ours.sequence.calls);
    cmp("sequence.onDecal", original.sequence.onDecal, ours.sequence.onDecal);
    cmp("sequence.sequence", original.sequence.sequence, ours.sequence.sequence);
    cmp("palette.calls", original.palette.calls, ours.palette.calls);
    cmp("palette.type", original.palette.type, ours.palette.type);
    cmp("palette.storedMatches", original.palette.storedMatches, ours.palette.storedMatches);
    cmp("fetch.calls", original.fetch.calls, ours.fetch.calls);
    cmp("fetch.strId", original.fetch.strId, ours.fetch.strId);
    cmp("setText.calls", original.setText.calls, ours.setText.calls);
    cmp("setText.text", original.setText.text, ours.setText.text);
    cmp("tooltip", original.tooltip, ours.tooltip);
    cmp("secondary", original.secondary, ours.secondary);
    cmp("tertiary", original.tertiary, ours.tertiary);
    cmp("decalNonNull", original.decalNonNull, ours.decalNonNull);
    cmp("paletteNonNull", original.paletteNonNull, ours.paletteNonNull);
    cmp("decalStored", original.decalStored, ours.decalStored);
    cmp("paletteStored", original.paletteStored, ours.paletteStored);
}

void InventoryColorCtorCase(CaseContext& ctx)
{
    const uint32_t ids[] = { 62, 63, 82, 83 };
    for (uint32_t id : ids) {
        char label[64];
        std::snprintf(label, sizeof(label), "CUIControlButtonInventoryColor id %u", id);
        ctx.SetInputs(label);

        uint8_t* originalManager = nullptr;
        uint8_t* originalPanel = nullptr;
        uint8_t* originalControlInfo = nullptr;
        uint8_t* originalControl = nullptr;
        ctx.CallOriginal([&] {
            originalManager = OriginalBlock(kCtorManagerSize);
            originalPanel = OriginalBlock(kCtorPanelSize);
            originalControlInfo = OriginalBlock(kCtorControlInfoSize);
            originalControl = OriginalBlock(kCtorControlSize);
            uint8_t* originalChitin = OriginalBlock(0x2000);
            SetOriginalPointer(kBaldurChitin, originalChitin);
            SetOriginalPointer(kChitin, originalChitin);
            Put<uint32_t>(originalPanel, 0, Ptr32(originalManager));
            Put<uint32_t>(originalManager, kManagerDoubleSizeOffset, 0);
            Put<uint32_t>(originalControlInfo, 0, id);
            ResetCtorGlobals();
            oracle_test::EntryPatch basePatch(kOriginalCUIControlButtonCtor,
                reinterpret_cast<const void*>(&RecordBaseCtor));
            oracle_test::EntryPatch vidPatch(kOriginalVidCellCtor,
                reinterpret_cast<const void*>(&RecordVidCellCtor));
            oracle_test::EntryPatch seqPatch(kOriginalSequenceSet,
                reinterpret_cast<const void*>(&RecordSequenceSet));
            oracle_test::EntryPatch palPatch(kOriginalPaletteCtor,
                reinterpret_cast<const void*>(&RecordPaletteCtor));
            oracle_test::EntryPatch fetchPatch(kOriginalFetch,
                reinterpret_cast<const void*>(&RecordFetch));
            oracle_test::EntryPatch textPatch(kOriginalSetText,
                reinterpret_cast<const void*>(&RecordSetTextOriginal));
            reinterpret_cast<void*(__fastcall*)(void*, void*, void*, void*)>(kOriginalColorCtor)(
                originalControl, nullptr, originalPanel, originalControlInfo);
        });
        const CtorResult original = ReadCtorResult(originalControl);

        std::vector<uint8_t> managerStorage(kCtorManagerSize, 0);
        std::vector<uint8_t> panelStorage(kCtorPanelSize, 0);
        std::vector<uint8_t> infoStorage(kCtorControlInfoSize, 0);
        std::vector<uint8_t> controlStorage(kCtorControlSize, 0);
        std::vector<uint8_t> decalStorage(0xDA, 0);
        std::vector<uint8_t> paletteStorage(0x24, 0);
        std::vector<uint8_t> chitinStorage(sizeof(CBaldurChitin), 0);
        auto* ourChitin = reinterpret_cast<CBaldurChitin*>(chitinStorage.data());
        PrepareOurTlk(ourChitin);
        g_pBaldurChitin = ourChitin;
        g_pChitin = reinterpret_cast<CChitin*>(ourChitin);
        OurGlobalsReset reset;
        uint8_t* manager = managerStorage.data();
        uint8_t* panel = panelStorage.data();
        uint8_t* controlInfo = infoStorage.data();
        uint8_t* control = controlStorage.data();
        Put<uint32_t>(panel, 0, Ptr32(manager));
        Put<uint32_t>(manager, kManagerDoubleSizeOffset, 0);
        Put<uint32_t>(controlInfo, 0, id);
        ResetCtorGlobals();
        CtorResult ours;
        {
            oracle_test::EntryPatch basePatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeBaseCtor)),
                reinterpret_cast<const void*>(&RecordBaseCtor));
            oracle_test::EntryPatch vidPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeVidCellCtor)),
                reinterpret_cast<const void*>(&RecordVidCellCtor));
            oracle_test::EntryPatch seqPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeSequenceSet)),
                reinterpret_cast<const void*>(&RecordSequenceSet));
            oracle_test::EntryPatch palPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbePaletteCtor)),
                reinterpret_cast<const void*>(&RecordPaletteCtor));
            oracle_test::EntryPatch fetchPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeFetch)),
                reinterpret_cast<const void*>(&RecordFetchOurs));
            oracle_test::EntryPatch textPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeSetText)),
                reinterpret_cast<const void*>(&RecordSetTextOurs));
            new (control) CUIControlButtonInventoryColor(reinterpret_cast<CUIPanel*>(panel),
                reinterpret_cast<UI_CONTROL_BUTTON*>(controlInfo));
            ours = ReadCtorResult(control);
        }
        ctx.CountInputs(1);
        CompareCtorResult(ctx, original, ours);
    }
}

void InventoryColorChoiceCtorCase(CaseContext& ctx)
{
    std::vector<uint32_t> ids;
    for (uint32_t id = 0; id <= 33; id++) {
        ids.push_back(id);
    }
    ids.push_back(35);
    for (uint32_t id : ids) {
        char label[64];
        std::snprintf(label, sizeof(label), "CUIControlButtonInventoryColorChoice id %u", id);
        ctx.SetInputs(label);
        uint8_t* originalControl = nullptr;
        ctx.CallOriginal([&] {
            uint8_t* originalManager = OriginalBlock(kCtorManagerSize);
            uint8_t* originalPanel = OriginalBlock(kCtorPanelSize);
            uint8_t* originalControlInfo = OriginalBlock(kCtorControlInfoSize);
            originalControl = OriginalBlock(kCtorControlSize);
            uint8_t* originalChitin = OriginalBlock(0x2000);
            SetOriginalPointer(kBaldurChitin, originalChitin);
            SetOriginalPointer(kChitin, originalChitin);
            Put<uint32_t>(originalPanel, 0, Ptr32(originalManager));
            Put<uint32_t>(originalManager, kManagerDoubleSizeOffset, 0);
            Put<uint32_t>(originalControlInfo, 0, id);
            ResetCtorGlobals();
            oracle_test::EntryPatch basePatch(kOriginalCUIControlButtonCtor,
                reinterpret_cast<const void*>(&RecordBaseCtor));
            oracle_test::EntryPatch vidPatch(kOriginalVidCellCtor,
                reinterpret_cast<const void*>(&RecordVidCellCtor));
            oracle_test::EntryPatch seqPatch(kOriginalSequenceSet,
                reinterpret_cast<const void*>(&RecordSequenceSet));
            oracle_test::EntryPatch palPatch(kOriginalPaletteCtor,
                reinterpret_cast<const void*>(&RecordPaletteCtor));
            oracle_test::EntryPatch fetchPatch(kOriginalFetch,
                reinterpret_cast<const void*>(&RecordFetch));
            oracle_test::EntryPatch textPatch(kOriginalSetText,
                reinterpret_cast<const void*>(&RecordSetTextOriginal));
            reinterpret_cast<void*(__fastcall*)(void*, void*, void*, void*)>(kOriginalColorChoiceCtor)(
                originalControl, nullptr, originalPanel, originalControlInfo);
        });
        const CtorResult original = ReadCtorResult(originalControl);

        std::vector<uint8_t> managerStorage(kCtorManagerSize, 0);
        std::vector<uint8_t> panelStorage(kCtorPanelSize, 0);
        std::vector<uint8_t> infoStorage(kCtorControlInfoSize, 0);
        std::vector<uint8_t> controlStorage(kCtorControlSize, 0);
        std::vector<uint8_t> chitinStorage(sizeof(CBaldurChitin), 0);
        auto* ourChitin = reinterpret_cast<CBaldurChitin*>(chitinStorage.data());
        PrepareOurTlk(ourChitin);
        g_pBaldurChitin = ourChitin;
        g_pChitin = reinterpret_cast<CChitin*>(ourChitin);
        OurGlobalsReset reset;
        uint8_t* manager = managerStorage.data();
        uint8_t* panel = panelStorage.data();
        uint8_t* controlInfo = infoStorage.data();
        uint8_t* control = controlStorage.data();
        Put<uint32_t>(panel, 0, Ptr32(manager));
        Put<uint32_t>(manager, kManagerDoubleSizeOffset, 0);
        Put<uint32_t>(controlInfo, 0, id);
        ResetCtorGlobals();
        CtorResult ours;
        {
            oracle_test::EntryPatch basePatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeBaseCtor)),
                reinterpret_cast<const void*>(&RecordBaseCtor));
            oracle_test::EntryPatch vidPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeVidCellCtor)),
                reinterpret_cast<const void*>(&RecordVidCellCtor));
            oracle_test::EntryPatch seqPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeSequenceSet)),
                reinterpret_cast<const void*>(&RecordSequenceSet));
            oracle_test::EntryPatch palPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbePaletteCtor)),
                reinterpret_cast<const void*>(&RecordPaletteCtor));
            oracle_test::EntryPatch fetchPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeFetch)),
                reinterpret_cast<const void*>(&RecordFetchOurs));
            oracle_test::EntryPatch textPatch(ProbeAddress(reinterpret_cast<const void*>(&ProbeSetText)),
                reinterpret_cast<const void*>(&RecordSetTextOurs));
            new (control) CUIControlButtonInventoryColorChoice(reinterpret_cast<CUIPanel*>(panel),
                reinterpret_cast<UI_CONTROL_BUTTON*>(controlInfo));
            ours = ReadCtorResult(control);
        }
        ctx.CountInputs(1);
        CompareCtorResult(ctx, original, ours);
    }
}

// ---------------------------------------------------------------------------
// 0x632A70 CUIControlButtonInventoryColorChoice::GetColorRange

constexpr uintptr_t kGetColorRange = 0x632A70;
constexpr size_t kScreenField11EOffset = 0x11E;
constexpr size_t kScreenHairTableOffset = 0x142E;
constexpr size_t kScreenSkinTableOffset = 0x1452;
constexpr size_t kScreenColorSize = 0x1500;

struct UiTableData {
    std::vector<std::string> namesX;
    std::vector<std::string> namesY;
    std::vector<std::string> cells;
    std::string defaultValue;
    int sizeX = 0;
    int sizeY = 0;
};

uint32_t OriginalStringArray(const std::vector<std::string>& texts)
{
    auto* block = static_cast<uint32_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(4 + 4 * texts.size()));
    block[0] = static_cast<uint32_t>(texts.size());
    for (size_t i = 0; i < texts.size(); i++) {
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(&block[1 + i], nullptr, texts[i].c_str());
    }
    return Ptr32(block + 1);
}

void FillOriginalTable(uint8_t* at, const UiTableData& data)
{
    const uint32_t namesX = OriginalStringArray(data.namesX);
    const uint32_t namesY = OriginalStringArray(data.namesY);
    const uint32_t cells = OriginalStringArray(data.cells);
    Put<uint32_t>(at, 0x10, namesX);
    Put<uint32_t>(at, 0x14, namesY);
    Put<uint32_t>(at, 0x18, cells);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at + 0x1C, nullptr, data.defaultValue.c_str());
    const int16_t sizeX = static_cast<int16_t>(data.sizeX);
    const int16_t sizeY = static_cast<int16_t>(data.sizeY);
    Put<int16_t>(at, 0x20, sizeX);
    Put<int16_t>(at, 0x22, sizeY);
}

UiTableData TableDataOf(const C2DArray& table)
{
    UiTableData data;
    data.sizeX = table.GetWidth();
    data.sizeY = table.GetHeight();
    const CString* namesX = table.GetRowNames();
    const CString* namesY = table.GetColumnNames();
    for (int x = 0; x < data.sizeX; x++) {
        data.namesX.push_back(static_cast<const char*>(namesX[x]));
    }
    for (int y = 0; y < data.sizeY; y++) {
        data.namesY.push_back(static_cast<const char*>(namesY[y]));
    }
    for (int y = 0; y < data.sizeY; y++) {
        for (int x = 0; x < data.sizeX; x++) {
            data.cells.push_back(static_cast<const char*>(table.GetAt(CPoint(x, y))));
        }
    }
    data.defaultValue = static_cast<const char*>(table.GetDefault());
    return data;
}

C2DArray* LoadOursTable(C2DArray* at, const std::string& text)
{
    auto* table = new (at) C2DArray();
    table->LoadText(CString(text.c_str()));
    return table;
}

std::string ColorTableText(int width, int height, const std::string& defaultValue, int seed)
{
    std::string text = "2DA V1.0\n" + defaultValue + "\n";
    for (int x = 0; x < width; x++) {
        text += (x == 0 ? "" : " ") + std::string("C") + std::to_string(x);
    }
    text += "\n";
    for (int y = 0; y < height; y++) {
        text += "R" + std::to_string(y);
        for (int x = 0; x < width; x++) {
            int value = (y * 17 + x * 5 + seed) % 300;
            if ((y + x + seed) % 5 == 0) {
                value = -((y * 3 + x + seed) % 50);
            }
            text += " " + std::to_string(value);
        }
        text += "\n";
    }
    return text;
}

struct ColorRangeResult {
    int32_t result = 0;
    uint8_t colorRange = 0;
};

void InventoryColorRange(CaseContext& ctx)
{
    OurGlobalsReset reset;
    const int tableShapes[][4] = {
        { 0, 0, 12, 0 },
        { 1, 0, -5, 1 },
        { 1, 1, 7, 2 },
        { 1, 4, 33, 3 },
        { 2, 4, -2, 4 },
        { 3, 5, 255, 5 },
    };
    const uint8_t fieldValues[] = { 1, 2, 3, 6 };
    const uint32_t ids[] = { 0, 1, 2, 3, 4, 5, 10, 29, 30, 31, 32, 33, 34, 35, 40, 299, 300,
        0x7FFFFFFFu, 0x80000000u, 0xFFFFFFFEu, 0xFFFFFFFFu };

    for (const auto& shape : tableShapes) {
        const int width = shape[0];
        const int height = shape[1];
        const int defaultValue = shape[2];
        const int seed = shape[3];
        const std::string skinText = ColorTableText(width, height, std::to_string(defaultValue), seed);
        const std::string hairText = ColorTableText(width, height, std::to_string(defaultValue + 1), seed + 7);

        std::vector<uint8_t> parseStorage(sizeof(C2DArray) * 2, 0);
        auto* parsedSkin = LoadOursTable(reinterpret_cast<C2DArray*>(parseStorage.data()), skinText);
        auto* parsedHair = LoadOursTable(reinterpret_cast<C2DArray*>(parseStorage.data() + sizeof(C2DArray)), hairText);
        const UiTableData skinData = TableDataOf(*parsedSkin);
        const UiTableData hairData = TableDataOf(*parsedHair);

        uint8_t* originalChitin = nullptr;
        ctx.SetInputs("building the original's color tables");
        ctx.CallOriginal([&] {
            originalChitin = OriginalBlock(0x2000);
            SetOriginalPointer(kBaldurChitin, originalChitin);
            SetOriginalPointer(kChitin, originalChitin);
        });

        for (uint8_t fieldValue : fieldValues) {
            for (uint32_t id : ids) {
                char label[128];
                std::snprintf(label, sizeof(label), "field_11E %u, width %d height %d default %d id 0x%X",
                    fieldValue, width, height, defaultValue, id);
                ctx.SetInputs(label);

                ColorRangeResult original;
                ctx.CallOriginal([&] {
                    uint8_t* screen = OriginalBlock(kScreenColorSize);
                    uint8_t* control = OriginalBlock(0x40);
                    Put<uint32_t>(originalChitin, kEngineInventoryOffset, Ptr32(screen));
                    screen[kScreenField11EOffset] = fieldValue;
                    FillOriginalTable(screen + kScreenSkinTableOffset, skinData);
                    FillOriginalTable(screen + kScreenHairTableOffset, hairData);
                    Put<uint32_t>(control, kControlIdOffset, id);
                    uint8_t colorRange = 0xAA;
                    original.result = reinterpret_cast<int32_t(__fastcall*)(void*, void*, uint8_t*)>(kGetColorRange)(
                        control, nullptr, &colorRange);
                    original.colorRange = colorRange;
                });

                std::vector<uint8_t> ourChitinStorage(sizeof(CBaldurChitin), 0);
                std::vector<uint8_t> screenStorage(sizeof(CScreenInventory), 0);
                std::vector<uint8_t> controlStorage(sizeof(CUIControlButtonInventoryColorChoice), 0);
                auto* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage.data());
                auto* ourScreen = reinterpret_cast<CScreenInventory*>(screenStorage.data());
                auto* ourControl = reinterpret_cast<CUIControlButtonInventoryColorChoice*>(controlStorage.data());
                ourChitin->m_pEngineInventory = ourScreen;
                g_pBaldurChitin = ourChitin;
                g_pChitin = reinterpret_cast<CChitin*>(ourChitin);
                ourScreen->field_11E = fieldValue;
                LoadOursTable(&ourScreen->m_tHairColor, hairText);
                LoadOursTable(&ourScreen->m_tSkinColor, skinText);
                ourControl->m_nID = id;
                uint8_t ourColorRange = 0xAA;
                const BOOL ourResult = ourControl->GetColorRange(ourColorRange);
                ctx.CountInputs(1);
                oracle::Compare(ctx, original.result, static_cast<int32_t>(ourResult));
                oracle::Compare(ctx, static_cast<int32_t>(original.colorRange), static_cast<int32_t>(ourColorRange));
            }
        }
    }
}

} // namespace

ORACLE_CASE("inventory/slot_timer", InventorySlotTimer);
ORACLE_CASE("inventory/color_ctor", InventoryColorCtorCase);
ORACLE_CASE("inventory/color_choice_ctor", InventoryColorChoiceCtorCase);
ORACLE_CASE("inventory/color_range", InventoryColorRange);
