// The screen-layout family's ring-fenced queries, the original's against ours:
// CScreenInventory's party-state reads (CheckMultiPlayerViewable 0x62C970,
// GetPortraitByPosition 0x626140, IsCharacterInRange 0x62CD60) and its
// panel-enable pass (EnableMainPanel 0x626C70).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Every case builds one zeroed CBaldurChitin block per side with
// g_pBaldurChitin (0x8CF6DC) and g_pChitin (0x8CF6D8) pointing at it, its
// m_pObjectGame (+0x1C54) and a zeroed CInfGame. The screen block is zeroed
// storage of ours' size (the original's from its operator new, ours never
// freed); only the members each body reads are set.
//
// Two layouts, deliberately not one: the original's side is built at the
// exe's offsets (each cited at its constant below and confirmed against the
// listing in the evidence file), while ours' side is built through the named
// members, because our compiled layout drifts from the annotations wherever
// packing differs. The drift this file measured, and which a reader of the
// fixture must keep in mind (the values are this build's, read through
// `ui/debug_offsets` while the cases were written):
//   CInfGame       m_characterPortraits 0x3800 (exe 0x382E),
//                  m_nCharacters        0x3818 (exe 0x3846)
//   CGameSprite    m_remotePlayerID     0x0068 (exe 0x0062),
//                  m_derivedStats       0x092C (exe 0x0920)
//   CScreenInventory m_bMultiPlayerViewable 0x04E0 (exe 0x0518)
// and the ones that match: CChitin::cNetwork 0x952 and m_pObjectGame 0x1C54,
// CNetwork m_nServiceProvider 0x1C / m_bConnectionEstablished 0x6E0 /
// m_bIsHost 0x6E1 / m_idLocalPlayer 0x6FA, CBaldurEngine::m_cUIManager 0x30,
// CUIPanel m_nID 0x20 and m_ptOrigin 0x24, CUIControl m_nID 0xA / origin 0xE /
// size 0x16, CGameArea::m_resRef 0x1F0.
//
// The structures both sides agree on are built by the same helpers with the
// same offsets: a CUIPanel's m_lControls is an MFC CList at +0x4 (head +0x8,
// tail +0xC, count +0x10) and its m_nID is at +0x20 (the original's
// CUIPanel::GetControl at 0x4D2CA0 loads 0x8(%ecx) and compares 0xa(%eax); the
// original's CUIManager::GetPanel at 0x4D4000 loads the head from 0xb2(%ecx)
// and compares 0x20(%eax), which is a CList at manager+0xAE). A CList node is
// {next +0, prev +4, data +8} on both sides (compat's mfc_list.h keeps MFC's
// order). GetPortraitByPosition inlines IsOver on both sides (the original's
// rect compares at 0x626198..0x6261c9 read those control offsets), so a
// control needs no vtable.
//
// ASSERT REPORTER. The original's UtilAssert (0x780C00) ends in
// g_pChitin->ShutDown through the chitin's vtable+0x9C. A fixture chitin has no
// vtable, so an assertion would fault inside the reporter and the report would
// name that address instead of the assertion; the cases point the slot at a
// stub that faults at the line number it was handed (the report's fault
// address is then the assertion's line, e.g. 0x4b0 is the source line 1200).

#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameArea.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CScreenInventory.h"
#include "CScreenSave.h"
#include "CUIPanel.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <new>
#include <string>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

constexpr uintptr_t kOriginalChitin = 0x8CF6D8; // g_pChitin
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC; // g_pBaldurChitin

// The bodies (__thiscall: this in ecx; `ret` amounts from the listings).
constexpr uintptr_t kCheckMultiPlayerViewable = 0x62C970; // ret
constexpr uintptr_t kGetPortraitByPosition = 0x626140; // ret 8 (CPoint by value)
constexpr uintptr_t kIsCharacterInRange = 0x62CD60; // ret 4 (INT)
constexpr uintptr_t kEnableMainPanel = 0x626C70; // ret 4 (BOOL)
constexpr uintptr_t kGetPosVtableSlot = 0x1C; // CGameObject::GetPos, CPoint&
constexpr uintptr_t kChitinShutDownSlot = 0x9C; // CChitin::ShutDown

constexpr size_t kChitinSize = 0x2000;
constexpr size_t kGameSize = 0x4500;
constexpr size_t kSpriteSize = 0x5540;
constexpr size_t kAreaSize = 0x400;
constexpr size_t kScreenSize = 0x1600;
constexpr size_t kPanelSize = 0x130;
constexpr size_t kControlBlock = 0x40;
constexpr size_t kListNodeSize = 0xC;

// CBaldurChitin / CInfGame, the exe's offsets.
constexpr size_t kChitinGame = 0x1C54;
constexpr size_t kChitinField4A28 = 0x4A28;
constexpr size_t kGameArray = 0x372C;
constexpr size_t kGamePermissions = 0x1BAA;
constexpr size_t kPermissionLeader = 6;
constexpr size_t kArrayEntries = 0x20;
constexpr size_t kArrayMaxIndex = 0x28;
constexpr size_t kArrayNextId = 0x2A;
constexpr size_t kEntryStride = 0xC;
constexpr size_t kEntryId = 0x6;
constexpr size_t kEntryObject = 0x8;
constexpr size_t kGamePortraits = 0x382E;
constexpr size_t kGameCount = 0x3846;

// CChitin / CNetwork.
constexpr size_t kChitinNetwork = 0x952;
constexpr size_t kNetServiceProvider = 0x1C;
constexpr size_t kNetSessionOpen = 0x6E0;
constexpr size_t kNetSessionHosting = 0x6E1;
constexpr size_t kNetLocalPlayer = 0x6FA;

// CGameObject / CGameSprite / CGameArea.
constexpr size_t kObjectArea = 0x12;
constexpr size_t kSpriteRemotePlayer = 0x62;
constexpr size_t kSpriteDerivedStats = 0x920;
constexpr size_t kAreaResRef = 0x1F0;

// The screen (CBaldurEngine base) and the UI structures.
constexpr size_t kScreenManager = 0x30;
constexpr size_t kScreenField510 = 0x510;
constexpr size_t kScreenViewable = 0x518;
constexpr size_t kManagerInitialized = 0x4;
constexpr size_t kManagerPanels = 0xAE;
constexpr size_t kPanelID = 0x20;
constexpr size_t kPanelOrigin = 0x24;
constexpr size_t kPanelActive = 0xF4;
constexpr size_t kPanelEnabled = 0x10E;
constexpr size_t kPanelControls = 0x4;
constexpr size_t kControlID = 0xA;
constexpr size_t kControlOrigin = 0xE;
constexpr size_t kControlSize = 0x16;
// A CList's dwords after its vptr: head, tail, count.
constexpr size_t kListHead = 0x4;
constexpr size_t kListCount = 0xC;
constexpr size_t kNodeNext = 0x0;
constexpr size_t kNodeData = 0x8;

// A fixture that trips one of the original's assertions faults here: the
// reporter's ShutDown is a case stub, and the case crashes at the line number
// it was handed instead of dying inside the reporter's thread walk.
int g_assertLine;

void __fastcall AssertShutDown(void*, void*, int line, const char*, const char*)
{
    g_assertLine = line;
    // The report names the fault's instruction address, so jump to one derived
    // from the line: 0x03000000 + the line number is never mapped.
    reinterpret_cast<void (*)()>(static_cast<uintptr_t>(0x03000000 + line))();
}

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint8_t* OursBlock(size_t size) { return new uint8_t[size](); }

uint32_t Ptr32(const void* at) { return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(at)); }

void Write32(uint8_t* at, size_t offset, uint32_t value)
{
    std::memcpy(at + offset, &value, 4);
}

void Write16(uint8_t* at, size_t offset, uint16_t value)
{
    std::memcpy(at + offset, &value, 2);
}

// The original's chitin block gets a vtable so a fired assertion lands in
// AssertShutDown instead of faulting in the reporter.
void** OriginalChitinVtable()
{
    static void* slots[0x40];
    if (slots[0] == nullptr) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&AssertShutDown);
        }
    }
    return slots;
}

// A CList at `list` holding `count` elements; the node blocks are leaked with
// the fixture.
void PutList(uint8_t* list, const uint8_t* const* elements, size_t count)
{
    uint8_t* previous = nullptr;
    uint8_t* head = nullptr;
    for (size_t i = 0; i < count; i++) {
        uint8_t* node = new uint8_t[kListNodeSize]();
        Write32(node, kNodeData, Ptr32(elements[i]));
        if (previous != nullptr) {
            Write32(previous, kNodeNext, Ptr32(node));
        } else {
            head = node;
        }
        previous = node;
    }
    Write32(list, kListHead, Ptr32(head));
    Write32(list, kListHead + 4, Ptr32(previous)); // tail
    Write32(list, kListCount, static_cast<uint32_t>(count));
}

uint8_t* MakePanel(uint32_t id, int32_t x, int32_t y)
{
    uint8_t* panel = new uint8_t[kPanelSize]();
    Write32(panel, kPanelID, id);
    Write32(panel, kPanelOrigin, static_cast<uint32_t>(x));
    Write32(panel, kPanelOrigin + 4, static_cast<uint32_t>(y));
    return panel;
}

uint8_t* MakeControl(uint32_t id, int32_t x, int32_t y, int32_t cx, int32_t cy)
{
    uint8_t* control = new uint8_t[kControlBlock]();
    Write32(control, kControlID, id);
    Write32(control, kControlOrigin, static_cast<uint32_t>(x));
    Write32(control, kControlOrigin + 4, static_cast<uint32_t>(y));
    Write32(control, kControlSize, static_cast<uint32_t>(cx));
    Write32(control, kControlSize + 4, static_cast<uint32_t>(cy));
    return control;
}

// A sprite's vtable: only GetPos (vtable+0x1C) is called, and each sprite gets
// its own so the call hands back that sprite's point.
constexpr size_t kVtableSlots = 0x40;
constexpr size_t kMaxFixtureSprites = 4;
CPoint g_positions[kMaxFixtureSprites];

template <int N>
void* __fastcall GetPosStub(void*, void*)
{
    return &g_positions[N];
}

void** SpriteVtable(int index)
{
    void* thunks[kMaxFixtureSprites] = {
        reinterpret_cast<void*>(&GetPosStub<0>),
        reinterpret_cast<void*>(&GetPosStub<1>),
        reinterpret_cast<void*>(&GetPosStub<2>),
        reinterpret_cast<void*>(&GetPosStub<3>),
    };
    auto** vtable = new void*[kVtableSlots];
    for (size_t i = 0; i < kVtableSlots; i++) {
        vtable[i] = thunks[index];
    }
    return vtable;
}

// -- CheckMultiPlayerViewable (0x62C970) ------------------------------------
//
// The body reads CInfGame's selected portrait (this+0x28, a short), maps it
// through m_characterPortraits (+0x382E, count +0x3846), takes the sprite from
// the object array (THREAD_ASYNCH, so no lock: 0x62c9cf loads 0x851873),
// writes this+0x518, and decides on CGameSprite::Orderable(1) (0x728460),
// InControl (the service provider at cNetwork+0x1C and the sprite's
// m_remotePlayerID at +0x62 against cNetwork+0x6FA), then the session flags
// cNetwork+0x6E0/+0x6E1 and the game's leader permission at +0x1BB0.
//
// Not exercised: a sprite whose Orderable fails on something other than
// STATE_DEAD (the rest of Orderable's arms need engine state the fixture has
// no session for).

struct ViewableInput {
    const char* name;
    uint32_t serviceProvider;
    uint32_t localPlayer;
    uint32_t remotePlayer;
    bool sessionOpen;
    bool sessionHosting;
    bool leaderPermission;
    uint32_t spriteState; // m_derivedStats.m_generalState
    uint16_t portraits; // m_nCharacters; 0 makes GetCharacterId answer -1
};

const ViewableInput kViewableInputs[] = {
    // No service provider: InControl is TRUE regardless of the ids.
    { "no-service-provider", 0, 7, 9, false, false, false, 0, 1 },
    // A provider, the sprite is the local player.
    { "local-player", 2, 7, 7, false, false, false, 0, 1 },
    // A provider, another player, the session open and this machine the host.
    { "host", 2, 7, 9, true, true, false, 0, 1 },
    // A provider, another player, a client with the leader permission.
    { "client-leader", 2, 7, 9, true, false, true, 0, 1 },
    // The fix: a client without it is not viewable.
    { "client-no-leader", 2, 7, 9, true, false, false, 0, 1 },
    // And the session-closed arm, also the fix (the exe's no-session FALSE).
    { "no-session", 2, 7, 9, false, false, false, 0, 1 },
    // Orderable refuses a dead sprite.
    { "dead", 0, 7, 9, false, false, false, 0x800, 1 },
    // No party: GetCharacterId answers INVALID_INDEX and GetShare BAD_INDEX,
    // so the flag keeps the TRUE it was set to on entry.
    { "no-party", 2, 7, 9, true, false, false, 0, 0 },
};

struct Recipe {
    uint32_t serviceProvider;
    uint32_t localPlayer;
    uint32_t remotePlayer;
    bool sessionOpen;
    bool sessionHosting;
    bool leaderPermission;
    uint32_t spriteState;
    uint16_t portraits;
};

Recipe ToRecipe(const ViewableInput& in)
{
    return Recipe { in.serviceProvider, in.localPlayer, in.remotePlayer, in.sessionOpen,
        in.sessionHosting, in.leaderPermission, in.spriteState, in.portraits };
}

// The exe's layout: writes the same members at the exe's offsets.
void OriginalViewableFixture(uint8_t* chitin, uint8_t* game, uint8_t* sprite, uint8_t* entries,
    const Recipe& r)
{
    Write32(chitin, 0, Ptr32(OriginalChitinVtable()));
    Write32(chitin, kChitinGame, Ptr32(game));
    Write32(chitin, kChitinNetwork + kNetServiceProvider, r.serviceProvider);
    chitin[kChitinNetwork + kNetSessionOpen] = r.sessionOpen ? 1 : 0;
    chitin[kChitinNetwork + kNetSessionHosting] = r.sessionHosting ? 1 : 0;
    Write32(chitin, kChitinNetwork + kNetLocalPlayer, r.localPlayer);

    Write32(game, kGameArray + kArrayEntries, Ptr32(entries));
    Write32(game, kGameArray + kArrayMaxIndex, 0);
    Write32(game, kGameArray + kArrayNextId, 2);
    Write16(game, kGamePortraits, 1);
    Write16(game, kGameCount, r.portraits);
    game[kGamePermissions + kPermissionLeader] = r.leaderPermission ? 1 : 0;

    Write16(entries, kEntryId, 1);
    Write32(entries, kEntryObject, Ptr32(sprite));

    Write32(sprite, 0, Ptr32(SpriteVtable(0)));
    Write32(sprite, kSpriteRemotePlayer, r.remotePlayer);
    Write32(sprite, kSpriteDerivedStats, r.spriteState);
}

// Ours: the same members through their names.
void OursViewableFixture(CBaldurChitin* chitin, CGameSprite* sprite, CGameObjectArrayEntry* entries,
    const Recipe& r)
{
    chitin->cNetwork.m_nServiceProvider = static_cast<INT>(r.serviceProvider);
    chitin->cNetwork.m_bConnectionEstablished = r.sessionOpen ? TRUE : FALSE;
    chitin->cNetwork.m_bIsHost = r.sessionHosting ? TRUE : FALSE;
    chitin->cNetwork.m_idLocalPlayer = r.localPlayer;

    CInfGame* game = chitin->m_pObjectGame;
    CGameObjectArray* array = game->GetObjectArray();
    array->m_pArray = entries;
    array->m_nMaxArrayIndex = 0;
    array->m_nNextObjectId = 2;
    game->m_characterPortraits[0] = 1;
    game->m_nCharacters = static_cast<SHORT>(r.portraits);
    game->m_singlePlayerPermissions.m_bPermissions[CGamePermission::LEADER] = r.leaderPermission;

    entries[0].m_objectId = 1;
    entries[0].m_objectPtr = sprite;

    *reinterpret_cast<void**>(sprite) = SpriteVtable(0);
    sprite->m_remotePlayerID = r.remotePlayer;
    sprite->m_derivedStats.m_generalState = r.spriteState;
}

uint32_t OriginalViewable(const ViewableInput& in)
{
    uint8_t* chitin = OriginalBlock(kChitinSize);
    uint8_t* game = OriginalBlock(kGameSize);
    uint8_t* sprite = OriginalBlock(kSpriteSize);
    uint8_t* entries = OriginalBlock(kEntryStride);
    uint8_t* screen = OriginalBlock(kScreenSize);
    OriginalViewableFixture(chitin, game, sprite, entries, ToRecipe(in));
    Write32(screen, 0x28, 0); // m_nSelectedCharacter
    Write32(screen, kScreenViewable, 0);

    const uint32_t chitinPtr = Ptr32(chitin);
    std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinPtr, 4);
    std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinPtr, 4);
    auto* self = reinterpret_cast<void*>(screen);
    reinterpret_cast<void(__fastcall*)(void*, void*)>(kCheckMultiPlayerViewable)(self, nullptr);
    return *reinterpret_cast<uint32_t*>(screen + kScreenViewable);
}

uint32_t OursViewable(const ViewableInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(OursBlock(sizeof(CBaldurChitin)));
    auto* game = reinterpret_cast<CInfGame*>(OursBlock(sizeof(CInfGame)));
    auto* sprite = reinterpret_cast<CGameSprite*>(OursBlock(sizeof(CGameSprite)));
    auto* entries = reinterpret_cast<CGameObjectArrayEntry*>(OursBlock(sizeof(CGameObjectArrayEntry)));
    auto* screen = reinterpret_cast<CScreenInventory*>(OursBlock(sizeof(CScreenInventory)));
    chitin->m_pObjectGame = game;
    g_pBaldurChitin = chitin;
    g_pChitin = chitin;
    OursViewableFixture(chitin, sprite, entries, ToRecipe(in));
    screen->m_nSelectedCharacter = 0;
    screen->m_bMultiPlayerViewable = FALSE;
    screen->CheckMultiPlayerViewable();
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;
    return screen->m_bMultiPlayerViewable ? 1u : 0u;
}

void CheckMultiPlayerViewableCase(CaseContext& ctx)
{
    for (const ViewableInput& in : kViewableInputs) {
        ctx.SetInputs(in.name);
        uint32_t original = 0;
        ctx.CallOriginal([&] { original = OriginalViewable(in); });
        const uint32_t ours = OursViewable(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original, ours);
    }
}

// -- GetPortraitByPosition (0x626140) ---------------------------------------
//
// The panel origin comes from CUIManager::GetPanel(1) (+0x24/+0x28), the
// controls are walked in list order while the index is below m_nCharacters,
// and each control's rect is inclusive on both edges.

struct PortraitInput {
    const char* name;
    int32_t ptX, ptY;
    int32_t panelX, panelY;
};

const PortraitInput kPortraitInputs[] = {
    // The panel is at (100, 200); the portraits are 40x38 at rows 0, 40, 80.
    { "first", 105, 205, 100, 200 },
    { "second", 125, 265, 100, 200 },
    { "third", 139, 299, 100, 200 },
    // The point on the panel origin hits the first portrait.
    { "origin", 100, 200, 100, 200 },
    // One to the left of every portrait: -1.
    { "miss-x", 99, 205, 100, 200 },
    // The rects are inclusive: row 38 is the first portrait's last one.
    { "inclusive-edge", 120, 238, 100, 200 },
    // The gap between two portraits: -1.
    { "gap", 120, 239, 100, 200 },
    { "past-last", 120, 340, 100, 200 },
    // A negative panel origin and a negative point that lands inside after it.
    { "negative-origin", -95, -195, -100, -200 },
};

uint32_t OriginalPortrait(const PortraitInput& in)
{
    uint8_t* chitin = OriginalBlock(kChitinSize);
    uint8_t* game = OriginalBlock(kGameSize);
    uint8_t* screen = OriginalBlock(kScreenSize);
    uint8_t* panel = MakePanel(1, in.panelX, in.panelY);
    // GetControl takes an id, and the body passes the portrait index, so the
    // controls carry ids 0, 1, 2; the rects do not overlap (40x38 each, rows
    // 0/40/80) so every hit is unambiguous.
    uint8_t* control0 = MakeControl(0, 0, 0, 40, 38);
    uint8_t* control1 = MakeControl(1, 0, 40, 40, 38);
    uint8_t* control2 = MakeControl(2, 0, 80, 40, 38);
    const uint8_t* controls[] = { control0, control1, control2 };
    PutList(panel + kPanelControls, controls, 3);
    uint8_t* list = screen + kScreenManager + kManagerPanels;
    PutList(list, &panel, 1);
    Write32(screen, kScreenManager + kManagerInitialized, 1);
    Write32(chitin, 0, Ptr32(OriginalChitinVtable()));
    Write32(chitin, kChitinGame, Ptr32(game));
    Write16(game, kGameCount, 3);

    const uint32_t chitinPtr = Ptr32(chitin);
    std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinPtr, 4);
    std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinPtr, 4);
    auto* self = reinterpret_cast<void*>(screen);
    const int result = reinterpret_cast<int(__fastcall*)(void*, void*, int32_t, int32_t)>(
        kGetPortraitByPosition)(self, nullptr, in.ptX, in.ptY);
    return static_cast<uint32_t>(result);
}

uint32_t OursPortrait(const PortraitInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(OursBlock(sizeof(CBaldurChitin)));
    auto* game = reinterpret_cast<CInfGame*>(OursBlock(sizeof(CInfGame)));
    auto* screen = reinterpret_cast<CScreenInventory*>(OursBlock(sizeof(CScreenInventory)));
    uint8_t* panel = MakePanel(1, in.panelX, in.panelY);
    uint8_t* control0 = MakeControl(0, 0, 0, 40, 38);
    uint8_t* control1 = MakeControl(1, 0, 40, 40, 38);
    uint8_t* control2 = MakeControl(2, 0, 80, 40, 38);
    const uint8_t* controls[] = { control0, control1, control2 };
    PutList(panel + kPanelControls, controls, 3);
    auto* manager = &screen->m_cUIManager;
    PutList(reinterpret_cast<uint8_t*>(manager) + kManagerPanels, &panel, 1);
    manager->m_bInitialized = TRUE;
    chitin->m_pObjectGame = game;
    game->m_nCharacters = 3;
    g_pBaldurChitin = chitin;
    g_pChitin = chitin;
    const INT result = screen->GetPortraitByPosition(CPoint(in.ptX, in.ptY));
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;
    return static_cast<uint32_t>(result);
}

void GetPortraitByPositionCase(CaseContext& ctx)
{
    for (const PortraitInput& in : kPortraitInputs) {
        ctx.SetInputs(in.name);
        uint32_t original = 0;
        ctx.CallOriginal([&] { original = OriginalPortrait(in); });
        const uint32_t ours = OursPortrait(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original, ours);
    }
}

// -- IsCharacterInRange (0x62CD60) ------------------------------------------
//
// Two shares (the selected portrait at this+0x510, then the argument), each
// sprite's area (+0x12) and position (the virtual at vtable+0x1C), the target's
// STATE_DEAD at +0x920, the areas' 8-byte m_resRef at +0x1F0 and the ellipse
// test dx*dx + 16*dy*dy/9 <= 0x40000. A negative field_510 is TRUE before any
// share.
//
// Not exercised: a failed share for the *selected* portrait (the fixture's
// first sprite always shares successfully); the original then reads
// uninitialised locals.

struct RangeInput {
    const char* name;
    int32_t field510;
    int32_t ptPortrait;
    bool otherArea;
    int32_t srcX, srcY, dstX, dstY;
    uint32_t dstState;
};

const RangeInput kRangeInputs[] = {
    { "same-spot", 0, 1, false, 100, 100, 100, 100, 0 },
    { "inside", 0, 1, false, 100, 100, 102, 101, 0 },
    // dy 384 is the vertical edge (16*384*384/9 = 0x40000).
    { "vertical-edge", 0, 1, false, 100, 100, 100, 384, 0 },
    { "vertical-outside", 0, 1, false, 100, 100, 100, 385, 0 },
    // dx 512 is the horizontal edge.
    { "horizontal-edge", 0, 1, false, 100, 100, 612, 100, 0 },
    { "horizontal-outside", 0, 1, false, 100, 100, 613, 100, 0 },
    { "other-area", 0, 1, true, 100, 100, 100, 100, 0 },
    { "dead", 0, 1, false, 100, 100, 100, 100, 0x800 },
    { "negative-field", -1, 1, false, 0, 0, 9000, 9000, 0 },
    // A portrait past the party: the second share fails and the target's
    // locals stay uninitialised, so this arm is ours' own answer only.
    { "no-sprite", 0, 4, false, 100, 100, 100, 100, 0 },
};

void OriginalRangeFixture(uint8_t* chitin, uint8_t* game, uint8_t* src, uint8_t* dst, uint8_t* entries,
    const RangeInput& in, uint8_t* srcArea, uint8_t* dstArea)
{
    Write32(chitin, 0, Ptr32(OriginalChitinVtable()));
    Write32(chitin, kChitinGame, Ptr32(game));
    Write32(game, kGameArray + kArrayEntries, Ptr32(entries));
    Write32(game, kGameArray + kArrayMaxIndex, 1);
    Write32(game, kGameArray + kArrayNextId, 3);
    Write16(game, kGamePortraits, 1);
    Write16(game, kGamePortraits + 2, 2);
    Write16(game, kGameCount, 2);

    Write16(entries, kEntryId, 1);
    Write32(entries, kEntryObject, Ptr32(src));
    Write16(entries + kEntryStride, kEntryId, 2);
    Write32(entries + kEntryStride, kEntryObject, Ptr32(dst));

    Write32(src, 0, Ptr32(SpriteVtable(0)));
    Write32(src, kObjectArea, Ptr32(srcArea));
    Write32(dst, 0, Ptr32(SpriteVtable(1)));
    Write32(dst, kObjectArea, Ptr32(dstArea));
    Write32(dst, kSpriteDerivedStats, in.dstState);
}

void OursRangeFixture(CBaldurChitin* chitin, CGameObjectArrayEntry* entries, const RangeInput& in,
    CGameSprite* src, CGameSprite* dst, CGameArea* srcArea, CGameArea* dstArea)
{
    CInfGame* game = chitin->m_pObjectGame;
    CGameObjectArray* array = game->GetObjectArray();
    array->m_pArray = entries;
    array->m_nMaxArrayIndex = 1;
    array->m_nNextObjectId = 3;
    game->m_characterPortraits[0] = 1;
    game->m_characterPortraits[1] = 2;
    game->m_nCharacters = 2;

    entries[0].m_objectId = 1;
    entries[0].m_objectPtr = src;
    entries[1].m_objectId = 2;
    entries[1].m_objectPtr = dst;

    *reinterpret_cast<void**>(src) = SpriteVtable(0);
    src->m_pArea = srcArea;
    *reinterpret_cast<void**>(dst) = SpriteVtable(1);
    dst->m_pArea = dstArea;
    dst->m_derivedStats.m_generalState = in.dstState;
}

void PutAreaResRef(uint8_t* area, bool other)
{
    std::memcpy(area + kAreaResRef, other ? "AR2000" : "AR1000", 6);
}

uint32_t OriginalRange(const RangeInput& in)
{
    uint8_t* chitin = OriginalBlock(kChitinSize);
    uint8_t* game = OriginalBlock(kGameSize);
    uint8_t* src = OriginalBlock(kSpriteSize);
    uint8_t* dst = OriginalBlock(kSpriteSize);
    uint8_t* entries = OriginalBlock(2 * kEntryStride);
    uint8_t* srcArea = OriginalBlock(kAreaSize);
    uint8_t* dstArea = OriginalBlock(kAreaSize);
    uint8_t* screen = OriginalBlock(kScreenSize);
    PutAreaResRef(srcArea, false);
    PutAreaResRef(dstArea, in.otherArea);
    g_positions[0] = CPoint(in.srcX, in.srcY);
    g_positions[1] = CPoint(in.dstX, in.dstY);
    OriginalRangeFixture(chitin, game, src, dst, entries, in, srcArea, dstArea);
    Write32(screen, 0x28, static_cast<uint32_t>(in.field510));
    Write32(screen, kScreenField510, static_cast<uint32_t>(in.field510));

    const uint32_t chitinPtr = Ptr32(chitin);
    std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinPtr, 4);
    std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinPtr, 4);
    auto* self = reinterpret_cast<void*>(screen);
    const int result = reinterpret_cast<int(__fastcall*)(void*, void*, int32_t)>(kIsCharacterInRange)(
        self, nullptr, in.ptPortrait);
    return static_cast<uint32_t>(result);
}

uint32_t OursRange(const RangeInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(OursBlock(sizeof(CBaldurChitin)));
    auto* game = reinterpret_cast<CInfGame*>(OursBlock(sizeof(CInfGame)));
    auto* src = reinterpret_cast<CGameSprite*>(OursBlock(sizeof(CGameSprite)));
    auto* dst = reinterpret_cast<CGameSprite*>(OursBlock(sizeof(CGameSprite)));
    auto* entries = reinterpret_cast<CGameObjectArrayEntry*>(OursBlock(2 * sizeof(CGameObjectArrayEntry)));
    auto* srcArea = reinterpret_cast<CGameArea*>(OursBlock(kAreaSize));
    auto* dstArea = reinterpret_cast<CGameArea*>(OursBlock(kAreaSize));
    auto* screen = reinterpret_cast<CScreenInventory*>(OursBlock(sizeof(CScreenInventory)));
    PutAreaResRef(reinterpret_cast<uint8_t*>(srcArea), false);
    PutAreaResRef(reinterpret_cast<uint8_t*>(dstArea), in.otherArea);
    g_positions[0] = CPoint(in.srcX, in.srcY);
    g_positions[1] = CPoint(in.dstX, in.dstY);
    chitin->m_pObjectGame = game;
    g_pBaldurChitin = chitin;
    g_pChitin = chitin;
    OursRangeFixture(chitin, entries, in, src, dst, srcArea, dstArea);
    screen->field_510 = in.field510;
    const BOOL result = screen->IsCharacterInRange(in.ptPortrait);
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;
    return result ? 1u : 0u;
}

void IsCharacterInRangeCase(CaseContext& ctx)
{
    for (const RangeInput& in : kRangeInputs) {
        ctx.SetInputs(in.name);
        uint32_t original = 0;
        ctx.CallOriginal([&] { original = OriginalRange(in); });
        const uint32_t ours = OursRange(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original, ours);
    }
}

// -- EnableMainPanel (0x626C70) ---------------------------------------------
//
// The body takes panels 2, 0 and 1 (+0x30), calls SetEnabled on each (0x4D29D0
// writes the panel's +0x10E and +0xF4 and walks its control list), then the
// border panels -5..-2 *only when* SCREENWIDTH / (chitin+0x4A28 ? 2 : 1) is
// not the default width, and ends with CheckEnablePortaits(1) (+0xF8 through
// the vtable) and CheckEnableLeftPanel (+0xFC).
//
// Two arms are not exercised: the window-close sound (bEnable = 1 reaches
// PlayGUISound with the fixture's empty sound mixer) and the four border-panel
// guards, which need a non-default screen width (ours guards the panels it
// cannot build; the exe calls SetEnabled on whatever GetPanel gave it).

struct EnableInput {
    const char* name;
    uint32_t enable;
};

const EnableInput kEnableInputs[] = {
    { "disable", 0 },
};

struct EnableResult {
    uint32_t mainEnabled;
    uint32_t mainActive;
    uint32_t leftEnabled;
    uint32_t rightEnabled;
    uint32_t portraitsCalls;
    uint32_t portraitsArg;
    uint32_t leftPanelCalls;
    uint32_t assertLine;
};

uint32_t g_checkEnablePortaitsCalls;
uint32_t g_checkEnablePortaitsArg;
uint32_t g_checkEnableLeftPanelCalls;
constexpr size_t kEngineVtableSlots = 0x48;
void* g_engineVtable[kEngineVtableSlots];

void* __fastcall RecordCheckEnablePortaits(void*, void*, uint32_t panelId)
{
    g_checkEnablePortaitsCalls++;
    g_checkEnablePortaitsArg = panelId;
    return nullptr;
}

void* __fastcall RecordCheckEnableLeftPanel(void*, void*)
{
    g_checkEnableLeftPanelCalls++;
    return nullptr;
}

void** EngineVtable()
{
    if (g_engineVtable[0] == nullptr) {
        for (void*& slot : g_engineVtable) {
            slot = reinterpret_cast<void*>(&AssertShutDown);
        }
        g_engineVtable[0xF8 / 4] = reinterpret_cast<void*>(&RecordCheckEnablePortaits);
        g_engineVtable[0xFC / 4] = reinterpret_cast<void*>(&RecordCheckEnableLeftPanel);
    }
    return g_engineVtable;
}

EnableResult OriginalEnable(const EnableInput& in)
{
    uint8_t* chitin = OriginalBlock(kChitinSize);
    uint8_t* game = OriginalBlock(kGameSize);
    uint8_t* screen = OriginalBlock(kScreenSize);
    uint8_t* mainPanel = MakePanel(2, 0, 0);
    uint8_t* leftPanel = MakePanel(0, 0, 0);
    uint8_t* rightPanel = MakePanel(1, 0, 0);
    const uint8_t* panels[] = { mainPanel, leftPanel, rightPanel };
    PutList(screen + kScreenManager + kManagerPanels, panels, 3);
    Write32(screen, kScreenManager + kManagerInitialized, 1);
    Write32(screen, 0, Ptr32(EngineVtable()));
    Write32(chitin, kChitinGame, Ptr32(game));
    Write32(chitin, kChitinField4A28, 0);

    const uint32_t chitinPtr = Ptr32(chitin);
    std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinPtr, 4);
    std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinPtr, 4);
    g_checkEnablePortaitsCalls = 0;
    g_checkEnablePortaitsArg = 0;
    g_checkEnableLeftPanelCalls = 0;
    auto* self = reinterpret_cast<void*>(screen);
    reinterpret_cast<void(__fastcall*)(void*, void*, uint32_t)>(kEnableMainPanel)(
        self, nullptr, in.enable);

    EnableResult result = {};
    std::memcpy(&result.mainEnabled, mainPanel + kPanelEnabled, 4);
    std::memcpy(&result.mainActive, mainPanel + kPanelActive, 4);
    std::memcpy(&result.leftEnabled, leftPanel + kPanelEnabled, 4);
    std::memcpy(&result.rightEnabled, rightPanel + kPanelEnabled, 4);
    result.portraitsCalls = g_checkEnablePortaitsCalls;
    result.portraitsArg = g_checkEnablePortaitsArg;
    result.leftPanelCalls = g_checkEnableLeftPanelCalls;
    result.assertLine = 0;
    return result;
}

EnableResult OursEnable(const EnableInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(OursBlock(sizeof(CBaldurChitin)));
    auto* game = reinterpret_cast<CInfGame*>(OursBlock(sizeof(CInfGame)));
    auto* screen = reinterpret_cast<CScreenInventory*>(OursBlock(sizeof(CScreenInventory)));
    uint8_t* mainPanel = MakePanel(2, 0, 0);
    uint8_t* leftPanel = MakePanel(0, 0, 0);
    uint8_t* rightPanel = MakePanel(1, 0, 0);
    const uint8_t* panels[] = { mainPanel, leftPanel, rightPanel };
    auto* manager = &screen->m_cUIManager;
    PutList(reinterpret_cast<uint8_t*>(manager) + kManagerPanels, panels, 3);
    manager->m_bInitialized = TRUE;
    *reinterpret_cast<void**>(screen) = EngineVtable();
    chitin->m_pObjectGame = game;
    chitin->field_4A28 = 0;
    g_pBaldurChitin = chitin;
    g_pChitin = chitin;
    g_checkEnablePortaitsCalls = 0;
    g_checkEnablePortaitsArg = 0;
    g_checkEnableLeftPanelCalls = 0;
    screen->EnableMainPanel(in.enable ? TRUE : FALSE);

    EnableResult result = {};
    std::memcpy(&result.mainEnabled, mainPanel + kPanelEnabled, 4);
    std::memcpy(&result.mainActive, mainPanel + kPanelActive, 4);
    std::memcpy(&result.leftEnabled, leftPanel + kPanelEnabled, 4);
    std::memcpy(&result.rightEnabled, rightPanel + kPanelEnabled, 4);
    result.portraitsCalls = g_checkEnablePortaitsCalls;
    result.portraitsArg = g_checkEnablePortaitsArg;
    result.leftPanelCalls = g_checkEnableLeftPanelCalls;
    result.assertLine = 0;
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;
    return result;
}

void EnableMainPanelCase(CaseContext& ctx)
{
    for (const EnableInput& in : kEnableInputs) {
        ctx.SetInputs(in.name);
        EnableResult original = {};
        ctx.CallOriginal([&] { original = OriginalEnable(in); });
        const EnableResult ours = OursEnable(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.mainEnabled, ours.mainEnabled);
        oracle::Compare(ctx, original.mainActive, ours.mainActive);
        oracle::Compare(ctx, original.leftEnabled, ours.leftEnabled);
        oracle::Compare(ctx, original.rightEnabled, ours.rightEnabled);
        oracle::Compare(ctx, original.portraitsCalls, ours.portraitsCalls);
        oracle::Compare(ctx, original.portraitsArg, ours.portraitsArg);
        oracle::Compare(ctx, original.leftPanelCalls, ours.leftPanelCalls);
        oracle::Compare(ctx, original.assertLine, ours.assertLine);
    }
}

// -- The rows this file does not case --------------------------------------
//
// Each entry below is a row from the survey's batch 2 that a fixture cannot
// decide yet. The reasons are the ones the fixture work found; they are listed
// as pending cases so the report carries them next to the cases that do run.
//
// The two constructors' reason is measured rather than assumed. Calling
// 0x623EA0 / 0x659B10 on zeroed storage with a zeroed chitin leaves ours' table
// (read through GetVirtualKeys) and the exe's (read at +0x120 / +0x106 in
// 8-byte strides: 0x623ee9's `lea 0x120(%esi),%edi` and the save ctor's own
// store prove those offsets) disagreeing on every entry, and the exe's side is
// all zero at both offsets while its vtable store at +0 (0x85513C) did happen.
// So the body stops between `*this = vtable` and the key table, at the
// CWarp::SetVideoMode(0) both constructors make right there: a fixture chitin
// has no video mode to hand it.

} // namespace

ORACLE_CASE("ui/inventory_viewable", CheckMultiPlayerViewableCase);
ORACLE_CASE("ui/inventory_portrait_at", GetPortraitByPositionCase);
ORACLE_CASE("ui/inventory_char_range", IsCharacterInRangeCase);
ORACLE_CASE("ui/inventory_main_panel_enable", EnableMainPanelCase);
ORACLE_CASE_PENDING("ui/inventory_ctor", nullptr,
    "the exe's constructor returns between its vtable store at +0 and the key table at +0x120: the "
    "CWarp::SetVideoMode(0) both constructors call there needs a video mode a fixture chitin cannot "
    "supply, so the table is never written and the VK_ADD/VK_SUBTRACT delta cannot be compared; needs "
    "a replay capture pressing those keys on the inventory screen or a rig case");
ORACLE_CASE_PENDING("ui/save_ctor", nullptr,
    "same wall as ui/inventory_ctor: the body stops at CWarp::SetVideoMode(0) before the key table at "
    "+0x106, so the six NUMPAD repeat-delay deltas are not comparable in a fixture; needs a replay "
    "capture pressing the numpad keys on the save screen or a rig case");
ORACLE_CASE_PENDING("ui/inventory_cursor_shape", nullptr,
    "CInfCursor::SetCursor/SetCustomCursor (0x5972E0/0x597C50) go through the live video mode's pointer "
    "surface, and the held item's GetMaxStackable/GetUsageCount/GetItemIcon need a real ITM resource; "
    "a fixture has neither, so 0x626880 needs a replay capture of the held-item cursor or a rig case");
ORACLE_CASE_PENDING("ui/inventory_flush_piles", nullptr,
    "the body builds a CMessageContainerAddItem and hands it to CMessageHandler::AddMessage (0x4F7500), "
    "which dispatches by comm type into the network send path (Send/Broadcast on the chitin's session); "
    "a fixture chitin has no session, so 0x626AE0 needs a replay capture or a rig case");
ORACLE_CASE_PENDING("ui/inventory_abilities_button", nullptr,
    "IsAbilitiesButtonActive (0x629230) needs the sprite's GetItemUsages (a CGameButtonList built from "
    "the item's ability records) on a real ITM resource; the store_spell.cpp recipe can build the item "
    "but not the button list, so the row needs the sprite/ITM fixture that batch ui_inventory.cpp owns");
ORACLE_CASE_PENDING("ui/inventory_use_button", nullptr,
    "IsUseButtonActive (0x629740) mode 1 needs the scroll's CGAMEEFFECT_LEARNSPELL through "
    "CSpell::CheckUsableBy, which demands a real SPL resource (store_spell.cpp's synthetic buffer is "
    "the recipe, not yet folded in); the other modes need CheckIfPlayerInPortraitSlotCanUseItem on a "
    "live sprite");
ORACLE_CASE_PENDING("ui/inventory_error_button", nullptr,
    "IsErrorButtonClickable (0x62A060) gates on HasSpell(SPWI110)/HasInnateSpell(SPIN285) and on "
    "FindItemPersonal(\"SPWI110Z\") + CheckItemUsable, i.e. a real sprite spell list and a real scroll "
    "resource; no fixture in the tree carries either yet");
ORACLE_CASE_PENDING("ui/inventory_button_item_info", nullptr,
    "MapButtonIdToItemInfo (0x631130) ends in CInfGame::InventoryInfoPersonal / InventoryInfoGround, "
    "which marshal a live sprite's equipment and a live container; a fixture would need both plus the "
    "CItem resources, so the row belongs with the sprite/inventory fixture batch");
ORACLE_CASE_PENDING("ui/inventory_requester_panel", nullptr,
    "UpdateRequesterPanel (0x631640) needs the same InventoryInfoPersonal answer plus a real "
    "CUIControlEdit and the requester button control (SetText/InvalidateRect and the resref store); "
    "the controls are buildable, the item information is not");
ORACLE_CASE_PENDING("ui/chapter_reset_main_panel", nullptr,
    "ResetMainPanel (0x5D3A80) needs the chapter screen's CUIControlTextDisplay list and "
    "CBaldurEngine::FetchString against the game's dialog.tlk; the runner's --tables carries the case "
    "tables, not the TLK, so the line-count store cannot be reached in a fixture");
ORACLE_CASE_PENDING("ui/connection_new_game", nullptr,
    "OnNewGameButtonClick (0x5FD0A0) switches the active engine (CBaldurChitin::SelectEngine) and "
    "starts a session or a single-player game; a fixture has no engine list and no session, so the "
    "row needs a replay capture of the connection screen or a rig case");
