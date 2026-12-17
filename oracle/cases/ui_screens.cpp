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
#include "CGameButtonList.h"
#include "CGameEffect.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CGameSpriteSpells.h"
#include "CInfCursor.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CMessage.h"
#include "CMultiplayerSettings.h"
#include "CNetwork.h"
#include "CRuleTables.h"
#include "CScreenChapter.h"
#include "CScreenConnection.h"
#include "CScreenInventory.h"
#include "CScreenSave.h"
#include "CScreenSinglePlayer.h"
#include "CSpell.h"
#include "CTlkTable.h"
#include "CUIControlEdit.h"
#include "CUIControlTextDisplay.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CVidFont.h"
#include "CVisibility.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>
#include <string>
#include <vector>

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

void __fastcall AssertShutDown(void*, void*, int line, const char*,
    const char*)
{
    g_assertLine = line;
    // The report names the fault's instruction address, so jump to one derived
    // from the line: 0x03000000 + the line number is never mapped.
    reinterpret_cast<void (*)()>(static_cast<uintptr_t>(0x03000000 + line))();
}

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(
        reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint8_t* OursBlock(size_t size) { return new uint8_t[size](); }

uint32_t Ptr32(const void* at)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(at));
}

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

uint8_t* MakeControl(uint32_t id, int32_t x, int32_t y, int32_t cx,
    int32_t cy)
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
    return Recipe { in.serviceProvider, in.localPlayer, in.remotePlayer,
        in.sessionOpen, in.sessionHosting, in.leaderPermission,
        in.spriteState, in.portraits };
}

// The exe's layout: writes the same members at the exe's offsets.
void OriginalViewableFixture(uint8_t* chitin, uint8_t* game, uint8_t* sprite,
    uint8_t* entries, const Recipe& r)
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
void OursViewableFixture(CBaldurChitin* chitin, CGameSprite* sprite,
    CGameObjectArrayEntry* entries, const Recipe& r)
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
    reinterpret_cast<void(__fastcall*)(void*, void*)>(
        kCheckMultiPlayerViewable)(self, nullptr);
    return *reinterpret_cast<uint32_t*>(screen + kScreenViewable);
}

uint32_t OursViewable(const ViewableInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(OursBlock(sizeof(CBaldurChitin)));
    auto* game = reinterpret_cast<CInfGame*>(OursBlock(sizeof(CInfGame)));
    auto* sprite = reinterpret_cast<CGameSprite*>(OursBlock(sizeof(CGameSprite)));
    auto* entries = reinterpret_cast<CGameObjectArrayEntry*>(
        OursBlock(sizeof(CGameObjectArrayEntry)));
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

void OriginalRangeFixture(uint8_t* chitin, uint8_t* game, uint8_t* src,
    uint8_t* dst, uint8_t* entries, const RangeInput& in,
    uint8_t* srcArea, uint8_t* dstArea)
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

void OursRangeFixture(CBaldurChitin* chitin, CGameObjectArrayEntry* entries,
    const RangeInput& in, CGameSprite* src, CGameSprite* dst,
    CGameArea* srcArea, CGameArea* dstArea)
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
    const int result = reinterpret_cast<int(__fastcall*)(void*, void*, int32_t)>(
        kIsCharacterInRange)(self, nullptr, in.ptPortrait);
    return static_cast<uint32_t>(result);
}

uint32_t OursRange(const RangeInput& in)
{
    auto* chitin = reinterpret_cast<CBaldurChitin*>(OursBlock(sizeof(CBaldurChitin)));
    auto* game = reinterpret_cast<CInfGame*>(OursBlock(sizeof(CInfGame)));
    auto* src = reinterpret_cast<CGameSprite*>(OursBlock(sizeof(CGameSprite)));
    auto* dst = reinterpret_cast<CGameSprite*>(OursBlock(sizeof(CGameSprite)));
    auto* entries = reinterpret_cast<CGameObjectArrayEntry*>(
        OursBlock(2 * sizeof(CGameObjectArrayEntry)));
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
    reinterpret_cast<void(__fastcall*)(void*, void*, uint32_t)>(
        kEnableMainPanel)(self, nullptr, in.enable);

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

// ---------------------------------------------------------------------------
// Wall-attack batch 2B: the CScreenInventory / CScreenChapter /
// CScreenConnection / map rows. Same method as #309's ui_character wall
// cases: run the body on both sides with its heavy callees patched to
// recording stubs and compare the decision log and the visible state.

using OriginalCStringFn = void(__fastcall*)(void* self, void* edx,
    const char* text);
constexpr uintptr_t kOrigCString = 0x7FCC88;

bool g_uiOurs = false;
volatile int g_uiProbeSink = 0;
std::vector<std::string> g_uiLog;

void UiLog(const std::string& event) { g_uiLog.push_back(event); }

std::string UiNum(long long value) { return std::to_string(value); }

struct PatchSet {
    std::vector<std::unique_ptr<oracle_test::EntryPatch>> patches;
    void add(uintptr_t address, const void* target)
    {
        patches.emplace_back(new oracle_test::EntryPatch(address, target));
    }
};

uintptr_t UiOurAddress(const void* probe)
{
    return oracle_test::ResolveProbeCall(probe);
}

std::string UiCStringText(const void* cstringObject)
{
    const char* data = *reinterpret_cast<const char* const*>(cstringObject);
    return data != nullptr ? std::string(data) : std::string("<null>");
}

void UiSetResRefBytes(CResRef& res, const char* text)
{
    BYTE* bytes = reinterpret_cast<BYTE*>(&res);
    std::memset(bytes, 0, 8);
    const size_t length = std::strlen(text);
    const size_t n = length < 8 ? length : 8;
    for (size_t i = 0; i < 8; i++) {
        bytes[i] = i < n ? static_cast<BYTE>(text[i]) : 0;
    }
}

std::string UiResRefText(const void* res)
{
    const BYTE* bytes = static_cast<const BYTE*>(res);
    std::string text;
    for (int i = 0; i < 8 && bytes[i] != 0; i++) {
        text.push_back(static_cast<char>(bytes[i]));
    }
    return text;
}

void UiWriteCStringResult(void* sret, const char* text)
{
    if (g_uiOurs) {
        new (sret) CString(text);
    } else {
        reinterpret_cast<OriginalCStringFn>(kOrigCString)(sret, nullptr, text);
    }
}

void UiCompareLog(CaseContext& ctx, const std::vector<std::string>& original,
    const std::vector<std::string>& ours)
{
    oracle::Compare(ctx, static_cast<int32_t>(original.size()),
        static_cast<int32_t>(ours.size()));
    const size_t shared = original.size() < ours.size() ? original.size() : ours.size();
    for (size_t i = 0; i < shared; i++) {
        oracle::Compare(ctx, original[i], ours[i]);
    }
}

// -- The two screen constructors (0x623EA0 / 0x659B10) ----------------------
//
// Both call CWarp::SetVideoMode(0) right before the key table; the #309
// CScreenCharacter constructor case measured the recipe: a fake chitin with
// cVideo.m_pVidModes[0] non-null and pActiveEngine NULL stores the mode and
// returns without touching the video layer. The ctor then writes its key
// table and constant member defaults, which are compared field by field.

constexpr uintptr_t kOrigInventoryCtor = 0x623EA0;
constexpr uintptr_t kOrigSaveCtor = 0x659B10;
constexpr size_t kUiChitinCVideo = 0x7EA;
constexpr size_t kUiVideoVidModes = 0x14E;
constexpr size_t kUiChitinActiveEngine = 0x3C4;

void CompareScalar(CaseContext& ctx, const uint8_t* originalObject,
    size_t exeOffset, const void* oursValue, int width)
{
    uint32_t originalValue = 0;
    if (width == 1) {
        originalValue = originalObject[exeOffset];
    } else if (width == 2) {
        uint16_t v = 0;
        std::memcpy(&v, originalObject + exeOffset, 2);
        originalValue = v;
    } else {
        std::memcpy(&originalValue, originalObject + exeOffset, 4);
    }
    uint32_t oursRead = 0;
    if (width == 1) {
        oursRead = *static_cast<const uint8_t*>(oursValue);
    } else if (width == 2) {
        uint16_t v = 0;
        std::memcpy(&v, oursValue, 2);
        oursRead = v;
    } else {
        std::memcpy(&oursRead, oursValue, 4);
    }
    oracle::Compare(ctx, originalValue, oursRead);
}

void InventoryCtorCase(CaseContext& ctx)
{
    ctx.SetInputs("ctor on poisoned storage");
    const uint8_t kPoison = 0xA5;
    uint8_t* original = nullptr;
    std::string originalKeys;
    ctx.CallOriginal([&] {
        uint8_t* chitin = OriginalBlock(0x2000);
        uint8_t* fakeVidMode = OriginalBlock(0x80);
        Write32(chitin, kUiChitinCVideo + kUiVideoVidModes, Ptr32(fakeVidMode));
        Write32(chitin, kUiChitinActiveEngine, 0);
        original = OriginalBlock(0x1600);
        std::memset(original, kPoison, 0x1600);
        Write32(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
            Ptr32(chitin));
        Write32(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitin));
        reinterpret_cast<void(__fastcall*)(void*, void*)>(kOrigInventoryCtor)(
            original, nullptr);
        for (int i = 0; i < 91; i++) {
            originalKeys.append(reinterpret_cast<char*>(original + 0x120 + i * 8),
                7);
        }
    });

    auto* oursChitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    oursChitin->cVideo.m_pVidModes[0] = reinterpret_cast<CVidMode*>(new uint8_t[0x80]());
    oursChitin->pActiveEngine = nullptr;
    g_pBaldurChitin = oursChitin;
    g_pChitin = reinterpret_cast<CChitin*>(oursChitin);
    uint8_t* oursStorage = new uint8_t[sizeof(CScreenInventory)];
    std::memset(oursStorage, kPoison, sizeof(CScreenInventory));
    auto* ours = new (oursStorage) CScreenInventory();
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;
    ctx.CountInputs(1);

    std::string oursKeys;
    for (int i = 0; i < 91; i++) {
        oursKeys.append(reinterpret_cast<char*>(ours->m_pVirtualKeys) + i * 8, 7);
    }
    oracle::Compare(ctx, originalKeys, oursKeys);
    // The constant member defaults, read at the exe's offsets and through the
    // named members on ours.
    CompareScalar(ctx, original, 0x110, &ours->m_pTempItem, 4);
    CompareScalar(ctx, original, 0x114, &ours->field_114, 4);
    CompareScalar(ctx, original, 0x118, &ours->field_118, 4);
    CompareScalar(ctx, original, 0x11C, &ours->field_11C, 1);
    CompareScalar(ctx, original, 0x11D, &ours->field_11D, 1);
    CompareScalar(ctx, original, 0x11E, &ours->field_11E, 1);
    CompareScalar(ctx, original, 0x11F, &ours->field_11F, 1);
    CompareScalar(ctx, original, 0x44A, &ours->m_bCtrlKeyDown, 1);
    CompareScalar(ctx, original, 0x454, &ours->m_nTopGroundItem, 4);
    CompareScalar(ctx, original, 0x488, &ours->m_nRequesterAmount, 4);
    CompareScalar(ctx, original, 0x48C, &ours->m_nRequesterButtonId, 4);
    CompareScalar(ctx, original, 0x4AC, &ours->m_nCurrentAbility, 4);
    CompareScalar(ctx, original, 0x4EC, &ours->m_pAbilities, 4);
    CompareScalar(ctx, original, 0x4F0, &ours->m_nErrorState, 4);
    CompareScalar(ctx, original, 0x4F8, &ours->m_nNumErrorButtons, 4);
    CompareScalar(ctx, original, 0x508, &ours->m_nAbilitiesButtonMode, 4);
    CompareScalar(ctx, original, 0x50C, &ours->m_nUseButtonMode, 4);
    CompareScalar(ctx, original, 0x510, &ours->field_510, 4);
    CompareScalar(ctx, original, 0x514, &ours->field_514, 4);
    CompareScalar(ctx, original, 0x518, &ours->m_bMultiPlayerViewable, 4);
    CompareScalar(ctx, original, 0x51C, &ours->field_51C, 4);
    CompareScalar(ctx, original, 0x520, &ours->field_520, 4);
    CompareScalar(ctx, original, 0x524, &ours->field_524, 4);
    CompareScalar(ctx, original, 0x528, &ours->field_528, 4);
    CompareScalar(ctx, original, 0x52C, &ours->m_bPauseWarningDisplayed, 1);
}

void SaveCtorCase(CaseContext& ctx)
{
    ctx.SetInputs("ctor on poisoned storage");
    const uint8_t kPoison = 0xA5;
    uint8_t* original = nullptr;
    std::string originalKeys;
    ctx.CallOriginal([&] {
        uint8_t* chitin = OriginalBlock(0x2000);
        uint8_t* fakeVidMode = OriginalBlock(0x80);
        Write32(chitin, kUiChitinCVideo + kUiVideoVidModes, Ptr32(fakeVidMode));
        Write32(chitin, kUiChitinActiveEngine, 0);
        original = OriginalBlock(0x1000);
        std::memset(original, kPoison, 0x1000);
        Write32(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
            Ptr32(chitin));
        Write32(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitin));
        reinterpret_cast<void(__fastcall*)(void*, void*)>(kOrigSaveCtor)(
            original, nullptr);
        for (int i = 0; i < 93; i++) {
            originalKeys.append(reinterpret_cast<char*>(original + 0x106 + i * 8),
                7);
        }
    });

    auto* oursChitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    oursChitin->cVideo.m_pVidModes[0] = reinterpret_cast<CVidMode*>(new uint8_t[0x80]());
    oursChitin->pActiveEngine = nullptr;
    g_pBaldurChitin = oursChitin;
    g_pChitin = reinterpret_cast<CChitin*>(oursChitin);
    uint8_t* oursStorage = new uint8_t[sizeof(CScreenSave)];
    std::memset(oursStorage, kPoison, sizeof(CScreenSave));
    auto* ours = new (oursStorage) CScreenSave();
    g_pBaldurChitin = nullptr;
    g_pChitin = nullptr;
    ctx.CountInputs(1);

    std::string oursKeys;
    for (int i = 0; i < 93; i++) {
        oursKeys.append(reinterpret_cast<char*>(ours->m_pVirtualKeys) + i * 8, 7);
    }
    oracle::Compare(ctx, originalKeys, oursKeys);
    CompareScalar(ctx, original, 0x44C, &ours->m_bShiftKeyDown, 4);
    CompareScalar(ctx, original, 0x450, &ours->m_bCapsLockKeyOn, 4);
    CompareScalar(ctx, original, 0x454, &ours->m_nTopGameSlot, 4);
    CompareScalar(ctx, original, 0x458, &ours->m_nNumGameSlots, 4);
    CompareScalar(ctx, original, 0x45C, &ours->m_nEngineState, 4);
    CompareScalar(ctx, original, 0x490, &ours->m_dwErrorTextId, 4);
    CompareScalar(ctx, original, 0x494, &ours->m_strErrorButtonText[0], 4);
    CompareScalar(ctx, original, 0x498, &ours->m_strErrorButtonText[1], 4);
    CompareScalar(ctx, original, 0x49C, &ours->m_strErrorButtonText[2], 4);
    CompareScalar(ctx, original, 0x4A0, &ours->m_nNumErrorButtons, 4);
    CompareScalar(ctx, original, 0x4A4, &ours->m_nCurrentGameSlot, 4);
    CompareScalar(ctx, original, 0x4A8, &ours->m_nMaxSlotNumber, 4);
    CompareScalar(ctx, original, 0x4AC, &ours->m_bCtrlKeyDown, 1);
}

// -- 0x626880 CScreenInventory::UpdateCursorShape ---------------------------

constexpr uintptr_t kOrigSetCursor = 0x5972E0;
constexpr uintptr_t kOrigSetCustomCursor = 0x597C50;
constexpr uintptr_t kOrigGetMaxStackable = 0x4E9EB0;
constexpr uintptr_t kOrigGetUsageCount = 0x4E84B0;
constexpr uintptr_t kOrigGetItemIcon = 0x4E9DF0;

uint32_t g_curTempCursor;
uint16_t g_curStackable;
uint16_t g_curUsage;
char g_curIcon[8];

void __fastcall UiSetCursorStub(void*, void*, int cursor, int force)
{
    UiLog("setCursor cursor=" + UiNum(cursor) + " force=" + UiNum(force));
}

int __fastcall UiSetCustomCursorStub(void*, void*, uint32_t resLo,
    uint32_t resHi, int anim, int pointer)
{
    char icon[9] = {};
    std::memcpy(icon, &resLo, 4);
    std::memcpy(icon + 4, &resHi, 4);
    UiLog(std::string("setCustom icon=") + icon + " anim=" + UiNum(anim) + " ptr=" + UiNum(pointer));
    return 0;
}

uint16_t __fastcall UiGetMaxStackableStub(void*, void*)
{
    UiLog("getMaxStackable");
    return g_curStackable;
}

uint16_t __fastcall UiGetUsageCountStub(void*, void*, int ability)
{
    UiLog("getUsageCount ability=" + UiNum(ability));
    return g_curUsage;
}

void* __fastcall UiGetItemIconStub(void*, void*, void* sret)
{
    std::memset(sret, 0, 8);
    std::memcpy(sret, g_curIcon, 8);
    UiLog(std::string("getItemIcon icon=") + std::string(g_curIcon, 8).c_str());
    return sret;
}

__declspec(noinline) void ProbeSetCursor(CInfCursor* self, int cursor,
    int force)
{
    self->SetCursor(cursor, static_cast<BOOLEAN>(force != 0));
    g_uiProbeSink = 100;
}

__declspec(noinline) int ProbeSetCustomCursor(CInfCursor* self, CResRef res,
    int anim, int pointer)
{
    const int result = self->SetCustomCursor(res, static_cast<BOOLEAN>(anim != 0), pointer);
    g_uiProbeSink = 101;
    return result;
}

__declspec(noinline) uint16_t ProbeGetMaxStackable(CItem* self)
{
    const uint16_t result = self->GetMaxStackable();
    g_uiProbeSink = 102;
    return result;
}

__declspec(noinline) uint16_t ProbeGetUsageCount(CItem* self, int ability)
{
    const uint16_t result = self->GetUsageCount(ability);
    g_uiProbeSink = 103;
    return result;
}

__declspec(noinline) CResRef ProbeGetItemIcon(CItem* self)
{
    CResRef result = self->GetItemIcon();
    g_uiProbeSink = 104;
    return result;
}

struct CursorInput {
    const char* name;
    uint8_t tempCursor;
    bool hasItem;
    bool hasPopup;
    uint16_t stackable;
    uint16_t usage;
    const char* icon;
};

void CursorShapeCase(CaseContext& ctx)
{
    const CursorInput inputs[] = {
        { "temp cursor 0", 0, true, false, 5, 3, "ICON0001" },
        { "temp cursor 3", 3, false, false, 0, 0, "" },
        { "temp cursor 100", 100, true, true, 2, 1, "ICON0002" },
        { "temp cursor 255", 255, false, false, 0, 0, "" },
        { "temp cursor 4, no item", 4, false, false, 0, 0, "" },
        { "temp cursor 4, item, popup", 4, true, true, 5, 3, "ICON0003" },
        { "temp cursor 4, non-stackable 0", 4, true, false, 0, 0, "ICON0004" },
        { "temp cursor 4, non-stackable 1", 4, true, false, 1, 0, "ICON0004" },
        { "temp cursor 4, stackable 2, usage 0", 4, true, false, 2, 0, "ICON0005" },
        { "temp cursor 4, stackable 2, usage 1", 4, true, false, 2, 1, "ICON0005" },
        { "temp cursor 4, stackable 5, usage 3", 4, true, false, 5, 3, "ICON0006" },
        { "temp cursor 4, stackable 9, usage 65535", 4, true, false, 9, 65535,
            "ICON0007" },
    };
    for (const CursorInput& in : inputs) {
        ctx.SetInputs(in.name);
        std::memcpy(g_curIcon, "\0\0\0\0\0\0\0\0", 8);
        std::memcpy(g_curIcon, in.icon, std::strlen(in.icon));
        g_curStackable = in.stackable;
        g_curUsage = in.usage;
        std::vector<std::string> originalLog;
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* game = OriginalBlock(kGameSize);
            uint8_t* screen = OriginalBlock(kScreenSize);
            uint8_t* cursor = OriginalBlock(0x40);
            uint8_t* item = OriginalBlock(0x40);
            uint8_t* panel = MakePanel(4, 0, 0);
            Write32(chitin, 0x1C50, Ptr32(cursor));
            Write32(chitin, 0x1C54, Ptr32(game));
            game[0x1BA1] = in.tempCursor;
            Write32(screen, 0x110, in.hasItem ? Ptr32(item) : 0);
            if (in.hasPopup) {
                const uint8_t* panels[] = { panel };
                PutList(screen + 0x490, panels, 1);
            }
            Write32(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
                Ptr32(chitin));
            Write32(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitin));
            g_uiOurs = false;
            g_uiLog.clear();
            PatchSet patches;
            patches.add(kOrigSetCursor,
                reinterpret_cast<const void*>(&UiSetCursorStub));
            patches.add(kOrigSetCustomCursor,
                reinterpret_cast<const void*>(&UiSetCustomCursorStub));
            patches.add(kOrigGetMaxStackable,
                reinterpret_cast<const void*>(&UiGetMaxStackableStub));
            patches.add(kOrigGetUsageCount,
                reinterpret_cast<const void*>(&UiGetUsageCountStub));
            patches.add(kOrigGetItemIcon,
                reinterpret_cast<const void*>(&UiGetItemIconStub));
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x626880)(screen,
                nullptr);
            originalLog = g_uiLog;
        });

        auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
        auto* screen = reinterpret_cast<CScreenInventory*>(
            new uint8_t[sizeof(CScreenInventory)]());
        auto* cursor = reinterpret_cast<CInfCursor*>(new uint8_t[sizeof(CInfCursor)]());
        auto* item = reinterpret_cast<CItem*>(new uint8_t[sizeof(CItem)]());
        chitin->m_pObjectCursor = cursor;
        chitin->m_pObjectGame = game;
        game->m_tempCursor = in.tempCursor;
        screen->m_pTempItem = in.hasItem ? item : nullptr;
        new (&screen->m_lPopupStack) CTypedPtrList<CPtrList, CUIPanel*>();
        if (in.hasPopup) {
            screen->m_lPopupStack.AddTail(
                reinterpret_cast<CUIPanel*>(MakePanel(4, 0, 0)));
        }
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        g_uiOurs = true;
        g_uiLog.clear();
        PatchSet patches;
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeSetCursor)),
            reinterpret_cast<const void*>(&UiSetCursorStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeSetCustomCursor)),
            reinterpret_cast<const void*>(&UiSetCustomCursorStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeGetMaxStackable)),
            reinterpret_cast<const void*>(&UiGetMaxStackableStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeGetUsageCount)),
            reinterpret_cast<const void*>(&UiGetUsageCountStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetItemIcon)),
            reinterpret_cast<const void*>(&UiGetItemIconStub));
        screen->UpdateCursorShape();
        const std::vector<std::string> oursLog = g_uiLog;
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
        ctx.CountInputs(1);
        UiCompareLog(ctx, originalLog, oursLog);
    }
}

// -- 0x626AE0 CScreenInventory::FlushGroundPiles ----------------------------

constexpr uintptr_t kOrigAddMessage = 0x4F7500;

struct FlushInput {
    const char* name;
    int32_t pile[6];
    int queried[6];
};

void __fastcall UiAddMessageStub(void*, void*, CMessage* message, int force)
{
    const uint8_t* m = reinterpret_cast<const uint8_t*>(message);
    uint32_t target = 0, source = 0, abilities = 0, flags = 0, slot = 0;
    uint16_t use1 = 0, use2 = 0, use3 = 0, wear = 0;
    std::memcpy(&target, m + 4, 4);
    std::memcpy(&source, m + 8, 4);
    std::memcpy(&abilities, m + 0x20, 4);
    std::memcpy(&use1, m + 0x24, 2);
    std::memcpy(&use2, m + 0x26, 2);
    std::memcpy(&use3, m + 0x28, 2);
    std::memcpy(&wear, m + 0x2A, 2);
    std::memcpy(&flags, m + 0x2C, 4);
    std::memcpy(&slot, m + 0xFA, 2);
    const uint8_t compress = m[0xFC];
    UiLog("addMessage target=" + UiNum(target) + " source=" + UiNum(source) + " force=" + UiNum(force) + " abilities=" + UiNum(abilities) + " use=" + UiNum(use1) + "," + UiNum(use2) + "," + UiNum(use3) + " wear=" + UiNum(wear) + " flags=" + UiNum(flags) + " slot=" + UiNum(slot) + " compress=" + UiNum(compress) + " res=" + UiResRefText(m + 0x18));
}

__declspec(noinline) int ProbeAddMessage(CMessageHandler* self,
    CMessage* message, int force)
{
    const int result = self->AddMessage(message, force);
    g_uiProbeSink = 110;
    return result;
}

void FlushGroundPilesCase(CaseContext& ctx)
{
    FlushInput inputs[4];
    inputs[0].name = "nothing queried";
    for (int i = 0; i < 6; i++) {
        inputs[0].pile[i] = 100 + i;
        inputs[0].queried[i] = 0;
    }
    inputs[1].name = "one queried pile";
    for (int i = 0; i < 6; i++) {
        inputs[1].pile[i] = 100 + i;
        inputs[1].queried[i] = 0;
    }
    inputs[1].queried[2] = 1;
    inputs[2].name = "all queried, mixed invalid";
    for (int i = 0; i < 6; i++) {
        inputs[2].pile[i] = i == 1 ? -1 : 200 + i;
        inputs[2].queried[i] = 1;
    }
    inputs[3].name = "queried but invalid ids";
    for (int i = 0; i < 6; i++) {
        inputs[3].pile[i] = -1;
        inputs[3].queried[i] = i % 2;
    }

    for (const FlushInput& in : inputs) {
        ctx.SetInputs(in.name);
        std::vector<std::string> originalLog;
        int32_t originalQueried[6] = {};
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* game = OriginalBlock(kGameSize);
            uint8_t* screen = OriginalBlock(kScreenSize);
            Write32(chitin, 0x1C54, Ptr32(game));
            for (int i = 0; i < 6; i++) {
                Write32(screen, 0x458 + i * 4, static_cast<uint32_t>(in.pile[i]));
                Write32(screen, 0x470 + i * 4, static_cast<uint32_t>(in.queried[i]));
            }
            Write32(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
                Ptr32(chitin));
            Write32(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitin));
            g_uiLog.clear();
            PatchSet patches;
            patches.add(kOrigAddMessage,
                reinterpret_cast<const void*>(&UiAddMessageStub));
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x626AE0)(screen,
                nullptr);
            originalLog = g_uiLog;
            for (int i = 0; i < 6; i++) {
                std::memcpy(&originalQueried[i], screen + 0x470 + i * 4, 4);
            }
        });

        auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
        auto* screen = reinterpret_cast<CScreenInventory*>(
            new uint8_t[sizeof(CScreenInventory)]());
        chitin->m_pObjectGame = game;
        for (int i = 0; i < 6; i++) {
            screen->m_nGroundPile[i] = in.pile[i];
            screen->m_nGroundPileQueried[i] = in.queried[i];
        }
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        g_uiLog.clear();
        PatchSet patches;
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeAddMessage)),
            reinterpret_cast<const void*>(&UiAddMessageStub));
        screen->FlushGroundPiles();
        const std::vector<std::string> oursLog = g_uiLog;
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
        ctx.CountInputs(1);
        UiCompareLog(ctx, originalLog, oursLog);
        for (int i = 0; i < 6; i++) {
            oracle::Compare(ctx, originalQueried[i],
                static_cast<int32_t>(screen->m_nGroundPileQueried[i]));
        }
    }
}

// -- 0x631130 CScreenInventory::MapButtonIdToItemInfo -----------------------

constexpr uintptr_t kOrigInventoryInfoPersonal = 0x5BB600;
constexpr uintptr_t kOrigInventoryInfoGround = 0x5B8040;
constexpr uintptr_t kOrigFetchGroundPile = 0x626940;
constexpr uintptr_t kOrigGetPanel = 0x4D4000;
constexpr uintptr_t kOrigGetControl = 0x4D2CA0;
constexpr uintptr_t kOrigMapButtonIdToItemInfo = 0x631130;

struct ItemInfoConfig {
    bool hasItem;
    bool returnValue;
    uint32_t itemPtr;
    uint32_t description;
    const char* icon;
    const char* itemRes;
    uint16_t count;
};

ItemInfoConfig g_mapInfoCfg;
ItemInfoConfig g_invInfoCfg;
int32_t g_fetchPileResult;

void WriteItemInfo(ItemInfoConfig& cfg, CItem*& pItem, STRREF& description,
    CResRef& cResIcon, CResRef& cResItem, WORD& wCount)
{
    pItem = cfg.hasItem
        ? reinterpret_cast<CItem*>(static_cast<uintptr_t>(cfg.itemPtr))
        : nullptr;
    description = cfg.description;
    UiSetResRefBytes(cResIcon, cfg.icon);
    UiSetResRefBytes(cResItem, cfg.itemRes);
    wCount = cfg.count;
}

BOOL __fastcall UiMapButtonIdToItemInfoStub(void*, void*, int button,
    CItem*& pItem, STRREF& description,
    CResRef& cResIcon,
    CResRef& cResItem, WORD& wCount)
{
    UiLog("map button=" + UiNum(button));
    WriteItemInfo(g_mapInfoCfg, pItem, description, cResIcon, cResItem, wCount);
    return TRUE;
}

void __fastcall UiInventoryInfoPersonalStub(
    void*, void*, int portrait, int slot, CItem*& pItem, STRREF& description,
    CResRef& cResIcon, CResRef& cResItem, WORD& wCount, int a8)
{
    UiLog("personal portrait=" + UiNum(portrait) + " slot=" + UiNum(slot) + " a8=" + UiNum(a8));
    WriteItemInfo(g_invInfoCfg, pItem, description, cResIcon, cResItem, wCount);
}

void __fastcall UiInventoryInfoGroundStub(void*, void*, int container,
    int slot, CItem*& pItem,
    STRREF& description,
    CResRef& cResIcon, CResRef& cResItem,
    WORD& wCount)
{
    UiLog("ground container=" + UiNum(container) + " slot=" + UiNum(slot));
    WriteItemInfo(g_invInfoCfg, pItem, description, cResIcon, cResItem, wCount);
}

int32_t __fastcall UiFetchGroundPileStub(void*, void*, int portrait,
    int evenIfDead)
{
    UiLog("fetchGroundPile portrait=" + UiNum(portrait) + " evenIfDead=" + UiNum(evenIfDead));
    return g_fetchPileResult;
}

CItem* g_probeInvItem;
STRREF g_probeStrref;
CResRef g_probeRes1;
CResRef g_probeRes2;
WORD g_probeWord;
CGameObject* g_probeShareObject;

__declspec(noinline) BOOL ProbeMapButtonIdToItemInfo(
    CScreenInventory* self, int button, CItem*& item, STRREF& desc,
    CResRef& icon, CResRef& itemRes, WORD& count)
{
    const BOOL result = self->MapButtonIdToItemInfo(button, item, desc, icon, itemRes, count);
    g_uiProbeSink = 123;
    return result;
}

__declspec(noinline) void ProbeInventoryInfoPersonal(CInfGame* self,
    int portrait, int slot)
{
    self->InventoryInfoPersonal(
        static_cast<SHORT>(portrait), static_cast<SHORT>(slot), g_probeInvItem,
        g_probeStrref, g_probeRes1, g_probeRes2, g_probeWord, TRUE);
    g_uiProbeSink = 120;
}

__declspec(noinline) void ProbeInventoryInfoGround(CInfGame* self,
    int container, int slot)
{
    self->InventoryInfoGround(container, static_cast<SHORT>(slot), g_probeInvItem,
        g_probeStrref, g_probeRes1, g_probeRes2,
        g_probeWord);
    g_uiProbeSink = 121;
}

__declspec(noinline) void ProbeFetchGroundPile(CScreenInventory* self,
    int portrait, int evenIfDead)
{
    self->FetchGroundPile(static_cast<SHORT>(portrait), evenIfDead);
    g_uiProbeSink = 122;
}

struct ItemInfoResult {
    bool returned;
    uint32_t itemPtr;
    uint32_t description;
    std::string icon;
    std::string itemRes;
    uint16_t count;
};

void MapButtonIdToItemInfoCase(CaseContext& ctx)
{
    const int buttons[] = { 5, 6, 7, 11, 14, 17, 21, 25, 30, 35, 40,
        45, 68, 69, 70, 71, 72, 81, 73, 80, 101, 108,
        0, 1, 4, 8, 12, 20, 50, 82, 100 };
    for (int button : buttons) {
        for (int ground : { 0, 1 }) {
            if (ground == 0 && !(button >= 68 && button <= 81)) {
                // still run personal/default arms once
            }
            ctx.SetInputs("button " + UiNum(button) + ", ground " + UiNum(ground));
            g_invInfoCfg = { true,
                true,
                0x12340000u + static_cast<uint32_t>(button),
                static_cast<uint32_t>(700 + button),
                "ICON0001",
                "ITEM0001",
                static_cast<uint16_t>(3 + (button & 7)) };
            g_mapInfoCfg = g_invInfoCfg;
            g_fetchPileResult = ground != 0 ? 0x4242 : -1;
            ItemInfoResult original = {};
            std::vector<std::string> originalLog;
            ctx.CallOriginal([&] {
                uint8_t* chitin = OriginalBlock(0x2000);
                uint8_t* game = OriginalBlock(kGameSize);
                uint8_t* screen = OriginalBlock(kScreenSize);
                Write32(chitin, 0x1C54, Ptr32(game));
                Write16(screen, 0x28, 1);
                Write32(screen, 0x454, 2);
                Write32(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
                    Ptr32(chitin));
                Write32(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitin));
                g_uiLog.clear();
                CItem* pItem = nullptr;
                STRREF desc = 0;
                CResRef icon;
                CResRef itemRes;
                WORD count = 0;
                std::memset(&icon, 0, sizeof(icon));
                std::memset(&itemRes, 0, sizeof(itemRes));
                PatchSet patches;
                patches.add(
                    kOrigInventoryInfoPersonal,
                    reinterpret_cast<const void*>(&UiInventoryInfoPersonalStub));
                patches.add(kOrigInventoryInfoGround,
                    reinterpret_cast<const void*>(&UiInventoryInfoGroundStub));
                patches.add(kOrigFetchGroundPile,
                    reinterpret_cast<const void*>(&UiFetchGroundPileStub));
                const BOOL result = reinterpret_cast<BOOL(__fastcall*)(
                    void*, void*, int, CItem**, STRREF*, CResRef*, CResRef*,
                    WORD*)>(0x631130)(screen, nullptr, button, &pItem, &desc, &icon,
                    &itemRes, &count);
                original.returned = result != FALSE;
                original.itemPtr = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(pItem));
                original.description = desc;
                original.icon = UiResRefText(&icon);
                original.itemRes = UiResRefText(&itemRes);
                original.count = count;
                originalLog = g_uiLog;
            });

            auto* chitin = reinterpret_cast<CBaldurChitin*>(
                new uint8_t[sizeof(CBaldurChitin)]());
            auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
            auto* screen = reinterpret_cast<CScreenInventory*>(
                new uint8_t[sizeof(CScreenInventory)]());
            chitin->m_pObjectGame = game;
            screen->m_nSelectedCharacter = 1;
            screen->m_nTopGroundItem = 2;
            g_pBaldurChitin = chitin;
            g_pChitin = reinterpret_cast<CChitin*>(chitin);
            g_uiLog.clear();
            CItem* pItem = nullptr;
            STRREF desc = 0;
            CResRef icon;
            CResRef itemRes;
            WORD count = 0;
            PatchSet patches;
            patches.add(UiOurAddress(reinterpret_cast<const void*>(
                            &ProbeInventoryInfoPersonal)),
                reinterpret_cast<const void*>(&UiInventoryInfoPersonalStub));
            patches.add(UiOurAddress(reinterpret_cast<const void*>(
                            &ProbeInventoryInfoGround)),
                reinterpret_cast<const void*>(&UiInventoryInfoGroundStub));
            patches.add(
                UiOurAddress(reinterpret_cast<const void*>(&ProbeFetchGroundPile)),
                reinterpret_cast<const void*>(&UiFetchGroundPileStub));
            const BOOL result = screen->MapButtonIdToItemInfo(button, pItem, desc,
                icon, itemRes, count);
            const std::vector<std::string> oursLog = g_uiLog;
            g_pBaldurChitin = nullptr;
            g_pChitin = nullptr;
            ctx.CountInputs(1);
            oracle::Compare(ctx, original.returned ? 1 : 0, result != FALSE ? 1 : 0);
            oracle::Compare(
                ctx, original.itemPtr,
                static_cast<uint32_t>(reinterpret_cast<uintptr_t>(pItem)));
            oracle::Compare(ctx, original.description, desc);
            oracle::Compare(ctx, original.icon, UiResRefText(&icon));
            oracle::Compare(ctx, original.itemRes, UiResRefText(&itemRes));
            oracle::Compare(ctx, static_cast<int32_t>(original.count),
                static_cast<int32_t>(count));
            UiCompareLog(ctx, originalLog, oursLog);
        }
    }
}

// -- 0x631640 CScreenInventory::UpdateRequesterPanel ------------------------

CUIPanel* g_reqPanel;
CUIControlBase* g_reqButton;
CUIControlBase* g_reqEdit;

void __fastcall UiNoopStub(void*, void*) { }

CUIPanel* __fastcall UiGetPanelStubFixed(void*, void*, DWORD id)
{
    UiLog("getPanel id=" + UiNum(static_cast<int>(id)));
    return g_reqPanel;
}

CUIControlBase* __fastcall UiGetControlStubFixed(void*, void*, DWORD id)
{
    UiLog("getControl id=" + UiNum(static_cast<int>(id)));
    if (id == 0) {
        return g_reqButton;
    }
    if (id == 6) {
        return g_reqEdit;
    }
    return nullptr;
}

void __fastcall UiControlInvalidateStub(void* self, void*)
{
    UiLog(std::string("invalidate self=") + (self == g_reqButton ? "button" : (self == g_reqEdit ? "edit" : "other")));
}

void __fastcall UiEditSetTextStub(void* self, void*, const char* text)
{
    UiLog(std::string("setText self=") + (self == g_reqEdit ? "edit" : "other") + " text=" + (text != nullptr ? text : "<null>"));
}

constexpr size_t kUiControlVtableSlots = 0x90 / 4;
void* g_reqControlVtable[kUiControlVtableSlots];

void** UiRequesterVtable()
{
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : g_reqControlVtable) {
            slot = reinterpret_cast<void*>(&UiNoopStub);
        }
        g_reqControlVtable[0x50 / 4] = reinterpret_cast<void*>(&UiControlInvalidateStub);
        g_reqControlVtable[0x70 / 4] = reinterpret_cast<void*>(&UiEditSetTextStub);
        initialized = true;
    }
    return g_reqControlVtable;
}

__declspec(noinline) CUIPanel* ProbeGetPanel(CUIManager* self, DWORD id)
{
    CUIPanel* result = self->GetPanel(id);
    g_uiProbeSink = 130;
    return result;
}

__declspec(noinline) CUIControlBase* ProbeGetControl(CUIPanel* self, DWORD id)
{
    CUIControlBase* result = self->GetControl(id);
    g_uiProbeSink = 131;
    return result;
}

void UpdateRequesterPanelCase(CaseContext& ctx)
{
    struct Arm {
        const char* name;
        bool hasItem;
        uint32_t amount;
        uint16_t count;
        const char* icon;
    };
    const Arm arms[] = {
        { "no item", false, 5, 3, "ICON0001" },
        { "amount below stack", true, 1, 5, "ICON0001" },
        { "amount equals stack", true, 5, 5, "ICON0002" },
        { "amount above stack", true, 9, 5, "ICON0003" },
        { "amount 0 stack 0", true, 0, 0, "ICON0004" },
        { "amount 65535 stack 65535", true, 65535, 65535, "ICON0005" },
        { "signed negative amount", true, 0xFFFFFFFFu, 5, "ICON0006" },
        { "signed min amount", true, 0x80000000u, 5, "ICON0007" },
        { "stack zero, amount one", true, 1, 0, "ICON0008" },
        { "long icon", true, 3, 10, "ICONLONG" },
    };
    for (const Arm& arm : arms) {
        ctx.SetInputs(arm.name);
        g_mapInfoCfg = { arm.hasItem, true, 0x12345678u, 4444,
            arm.icon, "ITEM0001", arm.count };
        std::vector<std::string> originalLog;
        uint32_t originalAmount = 0;
        std::string originalRes;
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* game = OriginalBlock(kGameSize);
            uint8_t* screen = OriginalBlock(kScreenSize);
            uint8_t* panel = MakePanel(4, 0, 0);
            uint8_t* button = new uint8_t[0x700]();
            uint8_t* edit = new uint8_t[0x700]();
            Write32(button, 0, Ptr32(UiRequesterVtable()));
            Write32(edit, 0, Ptr32(UiRequesterVtable()));
            Write32(chitin, 0x1C54, Ptr32(game));
            Write32(screen, 0x488, arm.amount);
            Write32(screen, 0x48C, 5);
            Write32(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
                Ptr32(chitin));
            Write32(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitin));
            g_reqPanel = reinterpret_cast<CUIPanel*>(panel);
            g_reqButton = reinterpret_cast<CUIControlBase*>(button);
            g_reqEdit = reinterpret_cast<CUIControlBase*>(edit);
            g_uiLog.clear();
            PatchSet patches;
            patches.add(kOrigGetPanel,
                reinterpret_cast<const void*>(&UiGetPanelStubFixed));
            patches.add(kOrigGetControl,
                reinterpret_cast<const void*>(&UiGetControlStubFixed));
            patches.add(kOrigMapButtonIdToItemInfo,
                reinterpret_cast<const void*>(&UiMapButtonIdToItemInfoStub));
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x631640)(screen,
                nullptr);
            originalLog = g_uiLog;
            std::memcpy(&originalAmount, screen + 0x488, 4);
            originalRes = UiResRefText(button + 0x666);
        });

        auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
        auto* screen = reinterpret_cast<CScreenInventory*>(
            new uint8_t[sizeof(CScreenInventory)]());
        auto* panel = reinterpret_cast<CUIPanel*>(new uint8_t[sizeof(CUIPanel)]());
        auto* button = reinterpret_cast<CUIControlButtonInventoryRequesterItem*>(
            new uint8_t[sizeof(CUIControlButtonInventoryRequesterItem)]());
        auto* edit = reinterpret_cast<CUIControlEdit*>(
            new uint8_t[sizeof(CUIControlEdit)]());
        *reinterpret_cast<void***>(button) = UiRequesterVtable();
        *reinterpret_cast<void***>(edit) = UiRequesterVtable();
        chitin->m_pObjectGame = game;
        screen->m_nRequesterAmount = arm.amount;
        screen->m_nRequesterButtonId = 5;
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        g_reqPanel = panel;
        g_reqButton = reinterpret_cast<CUIControlBase*>(button);
        g_reqEdit = reinterpret_cast<CUIControlBase*>(edit);
        g_uiLog.clear();
        PatchSet patches;
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetPanel)),
            reinterpret_cast<const void*>(&UiGetPanelStubFixed));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetControl)),
            reinterpret_cast<const void*>(&UiGetControlStubFixed));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(
                        &ProbeMapButtonIdToItemInfo)),
            reinterpret_cast<const void*>(&UiMapButtonIdToItemInfoStub));
        screen->UpdateRequesterPanel();
        const std::vector<std::string> oursLog = g_uiLog;
        const uint32_t oursAmount = screen->m_nRequesterAmount;
        const std::string oursRes = UiResRefText(&button->m_resRef);
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalAmount, oursAmount);
        oracle::Compare(ctx, originalRes, oursRes);
        UiCompareLog(ctx, originalLog, oursLog);
    }
}

// -- Shared fixture for the three inventory button predicates --------------

constexpr uintptr_t kOrigGetItemType = 0x4E97E0;
constexpr uintptr_t kOrigGetAbilityEffect = 0x4E9680;
constexpr uintptr_t kOrigGetAbility = 0x4E9610;
constexpr uintptr_t kOrigItemDemand = 0x4E82B0;
constexpr uintptr_t kOrigItemRelease = 0x4E82F0;
constexpr uintptr_t kOrigGetItemUsages = 0x717850;
constexpr uintptr_t kOrigFindItemPersonal = 0x71D310;
constexpr uintptr_t kOrigSub725330 = 0x725330;
constexpr uintptr_t kOrigSub725840 = 0x725840;
constexpr uintptr_t kOrigGetShare = 0x599A50;
constexpr uintptr_t kOrigReleaseShare = 0x599E70;
constexpr uintptr_t kOrigCheckIfCanUse = 0x5B9C60;
constexpr uintptr_t kOrigCheckItemUsable = 0x5BA080;
constexpr uintptr_t kOrigGetSpellLevel = 0x5CAC30;
constexpr uintptr_t kOrigGetIntMod = 0x5456C0;
constexpr uintptr_t kOrigSpellRefFind = 0x5CA160;
constexpr uintptr_t kOrigSpriteSpellFind = 0x725E70;
constexpr uintptr_t kOrigSpellDemand = 0x54A380;
constexpr uintptr_t kOrigSpellRelease = 0x54A3C0;
constexpr uintptr_t kOrigSpellCheckUsable = 0x54AA40;
constexpr uintptr_t kOrigSpellSetResRef = 0x4699F0;
constexpr uintptr_t kOrigObListRemoveAll = 0x7FB278;

struct PredicateCfg {
    uint16_t itemType = 0;
    bool hasAbility = false;
    uint16_t abilityType = 0;
    bool hasEffect = false;
    uint32_t effectId = 0;
    const char* effectRes = "";
    int buttonListCount = 0;
    BYTE shareResult = 0;
    SHORT findSlot = -1;
    bool has330 = false;
    bool has840 = false;
    bool canUse = false;
    INT checkUsable = 0;
    INT spellLevel = 0;
    INT maxAllowed = 9;
    bool masterFind = true;
    bool spriteHasSpell = false;
    bool spellDemandOk = true;
    bool spellUsable = false;
    uint16_t flags = 0;
    bool hasItem = true;
    bool hasScroll = true;
    bool hasSpriteClassMaskBit = true;
};

PredicateCfg g_pred;
CItem* g_predItem;
CGameSprite* g_predSprite;
void* g_predAbility;
void* g_predEffect;
void* g_predButtonList;
void* g_predScroll;

void** UiPredicateControlVtable()
{
    static void* slots[0x20];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&UiNoopStub);
        }
        initialized = true;
    }
    return slots;
}

void __fastcall UiFakeListDtor(void*, void*, int) { UiLog("listDtor"); }

void** UiFakeListVtable()
{
    static void* slots[8];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&UiNoopStub);
        }
        slots[1] = reinterpret_cast<void*>(&UiFakeListDtor);
        initialized = true;
    }
    return slots;
}

uint16_t __fastcall UiGetItemTypeStub(void*, void*)
{
    UiLog("getItemType");
    return g_pred.itemType;
}

CGameEffect* __fastcall UiGetAbilityEffectStub(void* self, void*,
    LONG abilityNum, LONG effectNum,
    CGameObject* pObject)
{
    UiLog(std::string("getAbilityEffect self=") + (self == g_predItem ? "item" : "other") + " ability=" + UiNum(abilityNum) + " effect=" + UiNum(effectNum) + " object=" + (pObject == nullptr ? "null" : "set"));
    return g_pred.hasEffect ? reinterpret_cast<CGameEffect*>(g_predEffect)
                            : nullptr;
}

ITEM_ABILITY* __fastcall UiGetAbilityStub(void* self, void*, INT ability)
{
    UiLog(std::string("getAbility self=") + (self == g_predItem ? "item" : "other") + " ability=" + UiNum(ability));
    return g_pred.hasAbility ? reinterpret_cast<ITEM_ABILITY*>(g_predAbility)
                             : nullptr;
}

BOOL __fastcall UiItemDemandStub(void* self, void*)
{
    UiLog(std::string("itemDemand self=") + (self == g_predItem ? "item" : "other"));
    return TRUE;
}

BOOL __fastcall UiItemReleaseStub(void* self, void*)
{
    UiLog(std::string("itemRelease self=") + (self == g_predItem ? "item" : "other"));
    return TRUE;
}

CGameButtonList* __fastcall UiGetItemUsagesStub(void* self, void*, SHORT slot,
    WORD buttonType,
    SHORT abilityNum)
{
    UiLog(std::string("getItemUsages self=") + (self == g_predSprite ? "sprite" : "other") + " slot=" + UiNum(slot) + " buttonType=" + UiNum(buttonType) + " ability=" + UiNum(abilityNum));
    if (g_uiOurs) {
        auto* list = new CGameButtonList();
        for (int i = 0; i < g_pred.buttonListCount; i++) {
            list->AddTail(static_cast<CButtonData*>(nullptr));
        }
        return list;
    }
    uint8_t* list = static_cast<uint8_t*>(g_predButtonList);
    std::memset(list, 0, 0x20);
    Write32(list, 0, Ptr32(UiFakeListVtable()));
    Write32(list, 0xC, static_cast<uint32_t>(g_pred.buttonListCount));
    return reinterpret_cast<CGameButtonList*>(list);
}

SHORT __fastcall UiFindItemPersonalStub(void* self, void*,
    const CString& sName, int number,
    BOOL restrictToEquiped)
{
    UiLog(std::string("findItemPersonal self=") + (self == g_predSprite ? "sprite" : "other") + " name=" + UiCStringText(&sName) + " number=" + UiNum(number) + " restrict=" + UiNum(restrictToEquiped));
    return g_pred.findSlot;
}

BOOLEAN __fastcall UiSub725330Stub(void* self, void*, const CResRef& resRef,
    const DWORD& classMask, UINT level,
    BOOLEAN a4)
{
    UiLog(std::string("hasSpell330 self=") + (self == g_predSprite ? "sprite" : "other") + " res=" + UiResRefText(&resRef) + " mask=" + UiNum(classMask) + " level=" + UiNum(level) + " a4=" + UiNum(a4));
    return g_pred.has330 ? TRUE : FALSE;
}

BOOLEAN __fastcall UiSub725840Stub(void* self, void*, const CResRef& resRef,
    BOOLEAN a2)
{
    UiLog(std::string("hasSpell840 self=") + (self == g_predSprite ? "sprite" : "other") + " res=" + UiResRefText(&resRef) + " a2=" + UiNum(a2));
    return g_pred.has840 ? TRUE : FALSE;
}

BYTE __fastcall UiGetShareStub(void*, void*, LONG index, BYTE threadNum,
    CGameObject** out, DWORD timeout)
{
    UiLog("getShare index=" + UiNum(index) + " thread=" + UiNum(threadNum) + " timeout=" + UiNum(timeout));
    if (out != nullptr && g_pred.shareResult == CGameObjectArray::SUCCESS) {
        *out = reinterpret_cast<CGameObject*>(g_predSprite);
    }
    return g_pred.shareResult;
}

BYTE __fastcall UiReleaseShareStub(void*, void*, LONG index, BYTE threadNum,
    DWORD timeout)
{
    UiLog("releaseShare index=" + UiNum(index) + " thread=" + UiNum(threadNum) + " timeout=" + UiNum(timeout));
    return CGameObjectArray::SUCCESS;
}

BOOL __fastcall UiCheckIfCanUseStub(void* self, void*, SHORT portrait,
    CItem* item, STRREF* error, BOOL asynch)
{
    UiLog(std::string("canUse self=") + (self != nullptr ? "game" : "null") + " portrait=" + UiNum(portrait) + " item=" + (item == g_predItem ? "item" : "other") + " error=" + (error != nullptr ? "set" : "null") + " asynch=" + UiNum(asynch));
    return g_pred.canUse ? TRUE : FALSE;
}

INT __fastcall UiCheckItemUsableStub(void* self, void*, CGameSprite* sprite,
    CItem* item)
{
    UiLog(std::string("checkUsable self=") + (self != nullptr ? "game" : "null") + " sprite=" + (sprite == g_predSprite ? "sprite" : "other") + " item=" + (item == g_predScroll ? "scroll" : "other"));
    return g_pred.checkUsable;
}

INT __fastcall UiGetSpellLevelStub(void* self, void*, const CResRef& res,
    BYTE nClass, DWORD spec)
{
    UiLog(std::string("getSpellLevel self=") + (self != nullptr ? "game" : "null") + " res=" + UiResRefText(&res) + " class=" + UiNum(nClass) + " spec=" + UiNum(spec));
    return g_pred.spellLevel;
}

INT __fastcall UiGetIntModStub(void* self, void*, const CDerivedStats&)
{
    UiLog(std::string("getIntMod self=") + (self != nullptr ? "game" : "null"));
    return g_pred.maxAllowed;
}

bool __fastcall UiSpellRefFindStub(void* self, void*, const CResRef& res,
    UINT& nID)
{
    UiLog(std::string("masterFind self=") + (self != nullptr ? "game" : "null") + " res=" + UiResRefText(&res));
    nID = 0;
    return g_pred.masterFind;
}

BOOLEAN __fastcall UiSpriteSpellFindStub(void* self, void*, const UINT& nID,
    UINT& nIndex)
{
    uint32_t id = 0;
    std::memcpy(&id, &nID, 4);
    UiLog(std::string("spriteSpellFind self=") + (self != nullptr ? "sprite" : "null") + " id=" + UiNum(id));
    nIndex = 0;
    return g_pred.spriteHasSpell ? TRUE : FALSE;
}

BOOL __fastcall UiSpellDemandStub(void* self, void*)
{
    *reinterpret_cast<uint32_t*>(static_cast<uint8_t*>(self) + 4) = g_pred.spellDemandOk ? 1u : 0u;
    UiLog("spellDemand");
    return TRUE;
}

BOOL __fastcall UiSpellReleaseStub(void* self, void*)
{
    *reinterpret_cast<uint32_t*>(static_cast<uint8_t*>(self) + 4) = 0;
    UiLog("spellRelease");
    return TRUE;
}

BOOL __fastcall UiSpellCheckUsableStub(void* self, void*,
    CGameSprite* sprite)
{
    UiLog(std::string("spellCheckUsable self=") + (self != nullptr ? "spell" : "null") + " sprite=" + (sprite == g_predSprite ? "sprite" : "other"));
    return g_pred.spellUsable ? TRUE : FALSE;
}

void __fastcall UiSpellSetResRefStub(void*, void*, const CResRef&, int,
    int)
{
    // Ours inlines CResHelper::SetResRef and skips the empty-to-empty store;
    // the original calls the out-of-line stub, so it must not log.
}

void __fastcall UiEffectDtorStub(void*, void*, int) { UiLog("effectDtor"); }

void** UiFakeEffectVtable()
{
    static void* slots[4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&UiNoopStub);
        }
        slots[0] = reinterpret_cast<void*>(&UiEffectDtorStub);
        initialized = true;
    }
    return slots;
}

__declspec(noinline) void ProbeGetItemType(CItem* self)
{
    self->GetItemType();
    g_uiProbeSink = 200;
}

__declspec(noinline) CGameEffect* ProbeGetAbilityEffect(CItem* self,
    long ability,
    long effect,
    CGameObject* object)
{
    CGameEffect* result = self->GetAbilityEffect(ability, effect, object);
    g_uiProbeSink = 201;
    return result;
}

__declspec(noinline) ITEM_ABILITY* ProbeGetAbility(CItem* self, int n)
{
    ITEM_ABILITY* result = self->GetAbility(n);
    g_uiProbeSink = 202;
    return result;
}

__declspec(noinline) void ProbeItemDemand(CItem* self)
{
    self->Demand();
    g_uiProbeSink = 203;
}

__declspec(noinline) void ProbeItemRelease(CItem* self)
{
    self->Release();
    g_uiProbeSink = 204;
}

__declspec(noinline) CGameButtonList* ProbeGetItemUsages(CGameSprite* self,
    SHORT slot,
    WORD buttonType,
    SHORT ability)
{
    CGameButtonList* result = self->GetItemUsages(slot, buttonType, ability);
    g_uiProbeSink = 205;
    return result;
}

CString g_probeString("SPWI110Z");

__declspec(noinline) SHORT ProbeFindItemPersonal(CGameSprite* self,
    const CString& name,
    int number, BOOL restrict)
{
    const SHORT result = self->FindItemPersonal(name, number, restrict);
    g_uiProbeSink = 206;
    return result;
}

DWORD g_probeMask = 0xFFF;

__declspec(noinline) BOOLEAN ProbeSub725330(CGameSprite* self,
    const CResRef& res,
    const DWORD& mask, UINT level,
    BOOLEAN a4)
{
    const BOOLEAN result = self->sub_725330(res, mask, level, a4);
    g_uiProbeSink = 207;
    return result;
}

__declspec(noinline) BOOLEAN ProbeSub725840(CGameSprite* self,
    const CResRef& res, BOOLEAN a2)
{
    const BOOLEAN result = self->sub_725840(res, a2);
    g_uiProbeSink = 208;
    return result;
}

__declspec(noinline) BYTE ProbeGetShare(CGameObjectArray* self, LONG index,
    BYTE threadNum, CGameObject** out,
    DWORD timeout)
{
    const BYTE result = self->GetShare(index, threadNum, out, timeout);
    g_uiProbeSink = 209;
    return result;
}

__declspec(noinline) BYTE ProbeReleaseShare(CGameObjectArray* self, LONG index,
    BYTE threadNum, DWORD timeout)
{
    const BYTE result = self->ReleaseShare(index, threadNum, timeout);
    g_uiProbeSink = 210;
    return result;
}

STRREF g_probeErrorStr;

__declspec(noinline) BOOL ProbeCheckIfCanUse(CInfGame* self, SHORT portrait,
    CItem* item, STRREF* error,
    BOOL asynch)
{
    const BOOL result = self->CheckIfPlayerInPortraitSlotCanUseItem(
        portrait, item, error, asynch);
    g_uiProbeSink = 211;
    return result;
}

__declspec(noinline) INT ProbeCheckItemUsable(CInfGame* self,
    CGameSprite* sprite,
    CItem* item)
{
    const INT result = self->CheckItemUsable(sprite, item);
    g_uiProbeSink = 212;
    return result;
}

__declspec(noinline) INT ProbeGetSpellLevel(CInfGame* self, const CResRef& res,
    BYTE nClass, DWORD spec)
{
    const INT result = self->GetSpellLevel(res, nClass, spec);
    g_uiProbeSink = 213;
    return result;
}

CDerivedStats g_probeDerivedStats;

__declspec(noinline) INT ProbeGetIntMod(CRuleTables* self,
    const CDerivedStats& stats)
{
    const INT result = self->GetIntModMaxAllowedSpellLevel(stats);
    g_uiProbeSink = 214;
    return result;
}

__declspec(noinline) bool ProbeSpellRefFind(CSpellResRefList* self,
    const CResRef& res, UINT& nID)
{
    const bool result = self->Find(res, nID);
    g_uiProbeSink = 215;
    return result;
}

__declspec(noinline) BOOLEAN ProbeSpriteSpellFind(CGameSpriteSpellList* self,
    const UINT& nID,
    UINT& nIndex)
{
    const BOOLEAN result = self->Find(nID, nIndex);
    g_uiProbeSink = 216;
    return result;
}

__declspec(noinline) BOOL ProbeSpellDemand(CSpell* self)
{
    const BOOL result = self->Demand();
    g_uiProbeSink = 217;
    return result;
}

__declspec(noinline) BOOL ProbeSpellRelease(CSpell* self)
{
    const BOOL result = self->Release();
    g_uiProbeSink = 218;
    return result;
}

__declspec(noinline) BOOL ProbeSpellCheckUsable(CSpell* self,
    CGameSprite* sprite)
{
    const BOOL result = self->CheckUsableBy(sprite);
    g_uiProbeSink = 219;
    return result;
}

void UiPatchPredicateOriginal(PatchSet& patches, bool includeMode1)
{
    patches.add(kOrigGetItemType,
        reinterpret_cast<const void*>(&UiGetItemTypeStub));
    patches.add(kOrigItemDemand,
        reinterpret_cast<const void*>(&UiItemDemandStub));
    patches.add(kOrigItemRelease,
        reinterpret_cast<const void*>(&UiItemReleaseStub));
    patches.add(kOrigGetItemUsages,
        reinterpret_cast<const void*>(&UiGetItemUsagesStub));
    patches.add(kOrigGetShare, reinterpret_cast<const void*>(&UiGetShareStub));
    patches.add(kOrigReleaseShare,
        reinterpret_cast<const void*>(&UiReleaseShareStub));
    patches.add(kOrigObListRemoveAll,
        reinterpret_cast<const void*>(&UiNoopStub));
    if (includeMode1) {
        patches.add(kOrigGetAbilityEffect,
            reinterpret_cast<const void*>(&UiGetAbilityEffectStub));
        patches.add(kOrigSpellSetResRef,
            reinterpret_cast<const void*>(&UiSpellSetResRefStub));
        patches.add(kOrigSpellDemand,
            reinterpret_cast<const void*>(&UiSpellDemandStub));
        patches.add(kOrigSpellRelease,
            reinterpret_cast<const void*>(&UiSpellReleaseStub));
        patches.add(kOrigSpellCheckUsable,
            reinterpret_cast<const void*>(&UiSpellCheckUsableStub));
        patches.add(kOrigGetSpellLevel,
            reinterpret_cast<const void*>(&UiGetSpellLevelStub));
        patches.add(kOrigGetIntMod,
            reinterpret_cast<const void*>(&UiGetIntModStub));
        patches.add(kOrigSpellRefFind,
            reinterpret_cast<const void*>(&UiSpellRefFindStub));
        patches.add(kOrigSpriteSpellFind,
            reinterpret_cast<const void*>(&UiSpriteSpellFindStub));
    }
}

void UiPatchPredicateOurs(PatchSet& patches, bool includeMode1)
{
    patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetItemType)),
        reinterpret_cast<const void*>(&UiGetItemTypeStub));
    patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeItemDemand)),
        reinterpret_cast<const void*>(&UiItemDemandStub));
    patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeItemRelease)),
        reinterpret_cast<const void*>(&UiItemReleaseStub));
    patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetItemUsages)),
        reinterpret_cast<const void*>(&UiGetItemUsagesStub));
    patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetShare)),
        reinterpret_cast<const void*>(&UiGetShareStub));
    patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeReleaseShare)),
        reinterpret_cast<const void*>(&UiReleaseShareStub));
    if (includeMode1) {
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeGetAbilityEffect)),
            reinterpret_cast<const void*>(&UiGetAbilityEffectStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeSpellDemand)),
            reinterpret_cast<const void*>(&UiSpellDemandStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeSpellRelease)),
            reinterpret_cast<const void*>(&UiSpellReleaseStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeSpellCheckUsable)),
            reinterpret_cast<const void*>(&UiSpellCheckUsableStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeGetSpellLevel)),
            reinterpret_cast<const void*>(&UiGetSpellLevelStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetIntMod)),
            reinterpret_cast<const void*>(&UiGetIntModStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeSpellRefFind)),
            reinterpret_cast<const void*>(&UiSpellRefFindStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeSpriteSpellFind)),
            reinterpret_cast<const void*>(&UiSpriteSpellFindStub));
    }
}

struct PredicateSide {
    uint8_t* chitin = nullptr;
    uint8_t* game = nullptr;
    uint8_t* screen = nullptr;
    uint8_t* sprite = nullptr;
    uint8_t* item = nullptr;
    uint8_t* ability = nullptr;
    uint8_t* effect = nullptr;
    uint8_t* buttonList = nullptr;
    uint8_t* scroll = nullptr;
};

PredicateSide BuildOriginalPredicate(uint32_t requesterButton, int mode,
    int selected, int characters,
    int portraitId)
{
    PredicateSide s;
    s.chitin = OriginalBlock(0x2000);
    s.game = OriginalBlock(kGameSize);
    s.screen = OriginalBlock(kScreenSize);
    s.sprite = OriginalBlock(0x4000);
    s.item = OriginalBlock(0x100);
    s.ability = OriginalBlock(0x40);
    s.effect = OriginalBlock(0x60);
    s.buttonList = OriginalBlock(0x20);
    s.scroll = OriginalBlock(0x100);
    Write32(s.chitin, 0x1C54, Ptr32(s.game));
    Write16(s.game, 0x3846, static_cast<uint16_t>(characters));
    Write32(s.game, 0x382E, static_cast<uint32_t>(portraitId));
    Write16(s.screen, 0x28, static_cast<uint16_t>(selected));
    Write32(s.screen, 0x48C, requesterButton);
    Write32(s.screen, 0x508, mode);
    Write32(s.screen, 0x50C, mode);
    Write32(s.screen, 0x4F0, 0);
    Write32(s.screen, 0x4B8, 0);
    Write32(s.item, 0x20, 0);
    Write32(s.sprite, 0x3E12, g_pred.hasSpriteClassMaskBit ? 0x400 : 0);
    if (g_pred.hasAbility) {
        uint16_t type = g_pred.abilityType;
        std::memcpy(s.ability, &type, 2);
    }
    if (g_pred.hasEffect) {
        Write32(s.effect, 0, Ptr32(UiFakeEffectVtable()));
        Write32(s.effect, 0xC, g_pred.effectId);
        UiSetResRefBytes(*reinterpret_cast<CResRef*>(s.effect + 0x2C),
            g_pred.effectRes);
    }
    Write32(s.chitin, 0, 0);
    Write32(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
        Ptr32(s.chitin));
    Write32(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(s.chitin));
    return s;
}

PredicateSide BuildOursPredicate(uint32_t requesterButton, int mode,
    int selected, int characters, int portraitId)
{
    PredicateSide s;
    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    auto* screen = reinterpret_cast<CScreenInventory*>(
        new uint8_t[sizeof(CScreenInventory)]());
    auto* sprite = reinterpret_cast<CGameSprite*>(new uint8_t[sizeof(CGameSprite)]());
    auto* item = reinterpret_cast<CItem*>(new uint8_t[sizeof(CItem)]());
    auto* ability = new uint8_t[0x40]();
    auto* effect = new uint8_t[sizeof(CGameEffect)]();
    auto* buttonList = new uint8_t[0x20]();
    auto* scroll = reinterpret_cast<CItem*>(new uint8_t[sizeof(CItem)]());
    s.chitin = reinterpret_cast<uint8_t*>(chitin);
    s.game = reinterpret_cast<uint8_t*>(game);
    s.screen = reinterpret_cast<uint8_t*>(screen);
    s.sprite = reinterpret_cast<uint8_t*>(sprite);
    s.item = reinterpret_cast<uint8_t*>(item);
    s.ability = ability;
    s.effect = effect;
    s.buttonList = buttonList;
    s.scroll = reinterpret_cast<uint8_t*>(scroll);
    chitin->m_pObjectGame = game;
    game->m_nCharacters = static_cast<SHORT>(characters);
    game->m_characterPortraits[0] = portraitId;
    screen->m_nSelectedCharacter = selected;
    screen->m_nRequesterButtonId = requesterButton;
    screen->m_nAbilitiesButtonMode = mode;
    screen->m_nUseButtonMode = mode;
    screen->m_nErrorState = 0;
    item->m_flags = g_pred.flags;
    sprite->m_liveTypeAI.m_nClassMask = g_pred.hasSpriteClassMaskBit ? 0x400 : 0;
    if (g_pred.hasAbility) {
        uint16_t type = g_pred.abilityType;
        std::memcpy(ability, &type, 2);
    }
    if (g_pred.hasEffect) {
        *reinterpret_cast<void***>(effect) = UiFakeEffectVtable();
        reinterpret_cast<CGameEffect*>(effect)->m_effectID = g_pred.effectId;
        UiSetResRefBytes(reinterpret_cast<CGameEffect*>(effect)->m_res,
            g_pred.effectRes);
    }
    g_pBaldurChitin = chitin;
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    return s;
}

struct PredicateArm {
    std::string name;
    PredicateCfg cfg;
    uint32_t requesterButton = 5;
    int mode = 0;
    int selected = 0;
    int characters = 1;
    int portraitId = 1;
    int errorState = 0;
    int nButton = 0;
};

void RunAbilitiesCase(CaseContext& ctx, const std::vector<PredicateArm>& arms)
{
    for (const PredicateArm& arm : arms) {
        ctx.SetInputs(arm.name);
        g_pred = arm.cfg;
        std::vector<std::string> originalLog;
        int originalResult = 0;
        ctx.CallOriginal([&] {
            PredicateSide s = BuildOriginalPredicate(arm.requesterButton, arm.mode, arm.selected,
                arm.characters, arm.portraitId);
            g_predItem = reinterpret_cast<CItem*>(s.item);
            g_predSprite = reinterpret_cast<CGameSprite*>(s.sprite);
            g_predAbility = s.ability;
            g_predEffect = s.effect;
            g_predButtonList = s.buttonList;
            g_predScroll = reinterpret_cast<CItem*>(s.scroll);
            g_mapInfoCfg = { arm.cfg.hasItem, true, Ptr32(s.item), 111, "ICON0001",
                "ITEM0001", 3 };
            g_uiLog.clear();
            PatchSet patches;
            UiPatchPredicateOriginal(patches, false);
            patches.add(kOrigMapButtonIdToItemInfo,
                reinterpret_cast<const void*>(&UiMapButtonIdToItemInfoStub));
            originalResult = reinterpret_cast<int(__fastcall*)(void*, void*)>(
                                 0x629230)(s.screen, nullptr)
                ? 1
                : 0;
            originalLog = g_uiLog;
        });
        g_pred = arm.cfg;
        PredicateSide s = BuildOursPredicate(arm.requesterButton, arm.mode, arm.selected,
            arm.characters, arm.portraitId);
        g_predItem = reinterpret_cast<CItem*>(s.item);
        g_predSprite = reinterpret_cast<CGameSprite*>(s.sprite);
        g_predAbility = s.ability;
        g_predEffect = s.effect;
        g_predButtonList = s.buttonList;
        g_predScroll = reinterpret_cast<CItem*>(s.scroll);
        g_mapInfoCfg = { arm.cfg.hasItem, true, Ptr32(s.item), 111, "ICON0001",
            "ITEM0001", 3 };
        g_uiLog.clear();
        PatchSet patches;
        UiPatchPredicateOurs(patches, false);
        patches.add(UiOurAddress(reinterpret_cast<const void*>(
                        &ProbeMapButtonIdToItemInfo)),
            reinterpret_cast<const void*>(&UiMapButtonIdToItemInfoStub));
        const int oursResult = reinterpret_cast<CScreenInventory*>(s.screen)
                                   ->IsAbilitiesButtonActive()
            ? 1
            : 0;
        const std::vector<std::string> oursLog = g_uiLog;
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
        ctx.SetInputs(arm.name);
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
        UiCompareLog(ctx, originalLog, oursLog);
    }
}

void AbilitiesButtonCase(CaseContext& ctx)
{
    std::vector<PredicateArm> arms;
    {
        PredicateArm a;
        a.name = "no item";
        a.cfg.hasItem = false;
        arms.push_back(a);
    }
    for (int mode : { 0, 1, 2, -1 }) {
        PredicateArm a;
        a.name = "mode " + UiNum(mode) + ", item present";
        a.mode = mode;
        a.cfg.itemType = 5;
        arms.push_back(a);
    }
    {
        PredicateArm a;
        a.name = "mode 0, scroll type 11";
        a.cfg.itemType = 11;
        arms.push_back(a);
    }
    {
        PredicateArm a;
        a.name = "mode 0, share failure";
        a.cfg.shareResult = 1;
        arms.push_back(a);
    }
    {
        PredicateArm a;
        a.name = "mode 0, no party member";
        a.selected = 1;
        a.characters = 1;
        arms.push_back(a);
    }
    for (uint32_t requester : { 5u, 6u, 7u }) {
        for (int count : { 0, 1, 2, 3 }) {
            PredicateArm a;
            a.name = "weapon button " + UiNum(requester) + ", usages " + UiNum(count);
            a.requesterButton = requester;
            a.cfg.buttonListCount = count;
            arms.push_back(a);
        }
    }
    for (uint32_t requester : { 101u, 104u, 108u }) {
        for (int hasAbility : { 0, 1 }) {
            for (int abilityType : { 0, 4, 5 }) {
                for (int count : { 0, 2 }) {
                    PredicateArm a;
                    a.name = "pack button " + UiNum(requester) + ", ability " + UiNum(hasAbility) + " type " + UiNum(abilityType) + ", usages " + UiNum(count);
                    a.requesterButton = requester;
                    a.cfg.hasAbility = hasAbility != 0;
                    a.cfg.abilityType = static_cast<uint16_t>(abilityType);
                    a.cfg.buttonListCount = count;
                    arms.push_back(a);
                }
            }
        }
    }
    {
        PredicateArm a;
        a.name = "unknown button id";
        a.requesterButton = 11;
        a.cfg.buttonListCount = 3;
        arms.push_back(a);
    }
    RunAbilitiesCase(ctx, arms);
}

// -- 0x62A060 CScreenInventory::IsErrorButtonClickable ----------------------

void RunErrorClickableCase(CaseContext& ctx,
    const std::vector<PredicateArm>& arms)
{
    for (const PredicateArm& arm : arms) {
        ctx.SetInputs(arm.name);
        g_pred = arm.cfg;
        std::vector<std::string> originalLog;
        int originalResult = 0;
        ctx.CallOriginal([&] {
            PredicateSide s = BuildOriginalPredicate(arm.requesterButton, arm.mode, arm.selected,
                arm.characters, arm.portraitId);
            g_predItem = reinterpret_cast<CItem*>(s.item);
            g_predSprite = reinterpret_cast<CGameSprite*>(s.sprite);
            g_predAbility = s.ability;
            g_predEffect = s.effect;
            g_predButtonList = s.buttonList;
            g_predScroll = reinterpret_cast<CItem*>(s.scroll);
            Write32(s.screen, 0x4F0, arm.errorState);
            Write32(s.item, 0x20, arm.cfg.flags);
            g_mapInfoCfg = { arm.cfg.hasItem, true, Ptr32(s.item), 111, "ICON0001",
                "ITEM0001", 3 };
            g_invInfoCfg = { arm.cfg.hasScroll, true, Ptr32(s.scroll), 222, "ICON0002",
                "ITEM0002", 1 };
            g_uiLog.clear();
            PatchSet patches;
            UiPatchPredicateOriginal(patches, false);
            patches.add(kOrigMapButtonIdToItemInfo,
                reinterpret_cast<const void*>(&UiMapButtonIdToItemInfoStub));
            patches.add(kOrigInventoryInfoPersonal,
                reinterpret_cast<const void*>(&UiInventoryInfoPersonalStub));
            patches.add(kOrigCheckItemUsable,
                reinterpret_cast<const void*>(&UiCheckItemUsableStub));
            patches.add(kOrigSub725330,
                reinterpret_cast<const void*>(&UiSub725330Stub));
            patches.add(kOrigSub725840,
                reinterpret_cast<const void*>(&UiSub725840Stub));
            patches.add(kOrigFindItemPersonal,
                reinterpret_cast<const void*>(&UiFindItemPersonalStub));
            originalResult = reinterpret_cast<int(__fastcall*)(void*, void*, int)>(
                                 0x62A060)(s.screen, nullptr, arm.nButton)
                ? 1
                : 0;
            originalLog = g_uiLog;
        });
        g_pred = arm.cfg;
        PredicateSide s = BuildOursPredicate(arm.requesterButton, arm.mode, arm.selected,
            arm.characters, arm.portraitId);
        g_predItem = reinterpret_cast<CItem*>(s.item);
        g_predSprite = reinterpret_cast<CGameSprite*>(s.sprite);
        g_predAbility = s.ability;
        g_predEffect = s.effect;
        g_predButtonList = s.buttonList;
        g_predScroll = reinterpret_cast<CItem*>(s.scroll);
        reinterpret_cast<CScreenInventory*>(s.screen)->m_nErrorState = arm.errorState;
        g_mapInfoCfg = { arm.cfg.hasItem, true, Ptr32(s.item), 111, "ICON0001",
            "ITEM0001", 3 };
        g_invInfoCfg = { arm.cfg.hasScroll, true, Ptr32(s.scroll), 222, "ICON0002",
            "ITEM0002", 1 };
        g_uiLog.clear();
        PatchSet patches;
        UiPatchPredicateOurs(patches, false);
        patches.add(UiOurAddress(reinterpret_cast<const void*>(
                        &ProbeMapButtonIdToItemInfo)),
            reinterpret_cast<const void*>(&UiMapButtonIdToItemInfoStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(
                        &ProbeInventoryInfoPersonal)),
            reinterpret_cast<const void*>(&UiInventoryInfoPersonalStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeCheckItemUsable)),
            reinterpret_cast<const void*>(&UiCheckItemUsableStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeSub725330)),
            reinterpret_cast<const void*>(&UiSub725330Stub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeSub725840)),
            reinterpret_cast<const void*>(&UiSub725840Stub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeFindItemPersonal)),
            reinterpret_cast<const void*>(&UiFindItemPersonalStub));
        const int oursResult = reinterpret_cast<CScreenInventory*>(s.screen)->IsErrorButtonClickable(
                                   arm.nButton)
            ? 1
            : 0;
        const std::vector<std::string> oursLog = g_uiLog;
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
        UiCompareLog(ctx, originalLog, oursLog);
    }
}

void ErrorButtonCase(CaseContext& ctx)
{
    std::vector<PredicateArm> arms;
    for (int state : { 0, 1, 2, 4, 5 }) {
        for (int button : { -1, 0, 1, 2, 3 }) {
            PredicateArm a;
            a.name = "state " + UiNum(state) + " button " + UiNum(button);
            a.errorState = state;
            a.nButton = button;
            arms.push_back(a);
        }
    }
    {
        PredicateArm a;
        a.name = "share failure";
        a.errorState = 0;
        a.nButton = 0;
        a.cfg.shareResult = 1;
        arms.push_back(a);
    }
    for (int hasItem : { 0, 1 }) {
        for (int flagsInt : { 0, 1 }) {
            for (int has330 : { 0, 1 }) {
                for (int has840 : { 0, 1 }) {
                    PredicateArm a;
                    a.name = "state 3 button 0 item " + UiNum(hasItem) + " flags " + UiNum(flagsInt) + " has330 " + UiNum(has330) + " has840 " + UiNum(has840);
                    a.errorState = 3;
                    a.nButton = 0;
                    a.cfg.hasItem = hasItem != 0;
                    a.cfg.flags = static_cast<uint16_t>(flagsInt);
                    a.cfg.has330 = has330 != 0;
                    a.cfg.has840 = has840 != 0;
                    arms.push_back(a);
                }
            }
        }
    }
    for (int hasItem : { 0, 1 }) {
        for (int flagsInt : { 0, 1 }) {
            for (int findSlot : { -1, 5 }) {
                for (int scrollItem : { 0, 1 }) {
                    for (int usable : { 0, 1 }) {
                        PredicateArm a;
                        a.name = "state 3 button 1 item " + UiNum(hasItem) + " flags " + UiNum(flagsInt) + " findSlot " + UiNum(findSlot) + " scroll " + UiNum(scrollItem) + " usable " + UiNum(usable);
                        a.errorState = 3;
                        a.nButton = 1;
                        a.cfg.hasItem = hasItem != 0;
                        a.cfg.flags = static_cast<uint16_t>(flagsInt);
                        a.cfg.findSlot = static_cast<SHORT>(findSlot);
                        a.cfg.checkUsable = usable;
                        a.cfg.hasScroll = scrollItem != 0;
                        arms.push_back(a);
                    }
                }
            }
        }
    }
    {
        PredicateArm a;
        a.name = "state 3 button 2";
        a.errorState = 3;
        a.nButton = 2;
        arms.push_back(a);
    }
    {
        PredicateArm a;
        a.name = "unknown state 6";
        a.errorState = 6;
        a.nButton = 0;
        arms.push_back(a);
    }
    RunErrorClickableCase(ctx, arms);
}

// -- 0x629740 CScreenInventory::IsUseButtonActive ---------------------------

void RunUseButtonCase(CaseContext& ctx, const std::vector<PredicateArm>& arms)
{
    for (const PredicateArm& arm : arms) {
        ctx.SetInputs(arm.name);
        g_pred = arm.cfg;
        std::vector<std::string> originalLog;
        int originalResult = 0;
        ctx.CallOriginal([&] {
            PredicateSide s = BuildOriginalPredicate(arm.requesterButton, arm.mode, arm.selected,
                arm.characters, arm.portraitId);
            g_predItem = reinterpret_cast<CItem*>(s.item);
            g_predSprite = reinterpret_cast<CGameSprite*>(s.sprite);
            g_predAbility = s.ability;
            g_predEffect = s.effect;
            g_predButtonList = s.buttonList;
            g_predScroll = reinterpret_cast<CItem*>(s.scroll);
            g_mapInfoCfg = { arm.cfg.hasItem, true, Ptr32(s.item), 111, "ICON0001",
                "ITEM0001", 3 };
            g_uiLog.clear();
            PatchSet patches;
            UiPatchPredicateOriginal(patches, true);
            patches.add(kOrigMapButtonIdToItemInfo,
                reinterpret_cast<const void*>(&UiMapButtonIdToItemInfoStub));
            patches.add(kOrigCheckIfCanUse,
                reinterpret_cast<const void*>(&UiCheckIfCanUseStub));
            originalResult = reinterpret_cast<int(__fastcall*)(void*, void*)>(
                                 0x629740)(s.screen, nullptr)
                ? 1
                : 0;
            originalLog = g_uiLog;
        });
        g_pred = arm.cfg;
        PredicateSide s = BuildOursPredicate(arm.requesterButton, arm.mode, arm.selected,
            arm.characters, arm.portraitId);
        g_predItem = reinterpret_cast<CItem*>(s.item);
        g_predSprite = reinterpret_cast<CGameSprite*>(s.sprite);
        g_predAbility = s.ability;
        g_predEffect = s.effect;
        g_predButtonList = s.buttonList;
        g_predScroll = reinterpret_cast<CItem*>(s.scroll);
        g_mapInfoCfg = { arm.cfg.hasItem, true, Ptr32(s.item), 111, "ICON0001",
            "ITEM0001", 3 };
        g_uiLog.clear();
        PatchSet patches;
        UiPatchPredicateOurs(patches, true);
        patches.add(UiOurAddress(reinterpret_cast<const void*>(
                        &ProbeMapButtonIdToItemInfo)),
            reinterpret_cast<const void*>(&UiMapButtonIdToItemInfoStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeCheckIfCanUse)),
            reinterpret_cast<const void*>(&UiCheckIfCanUseStub));
        const int oursResult = reinterpret_cast<CScreenInventory*>(s.screen)->IsUseButtonActive() ? 1
                                                                                                  : 0;
        const std::vector<std::string> oursLog = g_uiLog;
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
        UiCompareLog(ctx, originalLog, oursLog);
    }
}

void UseButtonCase(CaseContext& ctx)
{
    std::vector<PredicateArm> arms;
    {
        PredicateArm a;
        a.name = "no item";
        a.cfg.hasItem = false;
        arms.push_back(a);
    }
    for (int mode : { 0, 2, 3, 4 }) {
        for (int typeInt : { 9, 58, 71, 11, 0 }) {
            for (int canUse : { 0, 1 }) {
                PredicateArm a;
                a.name = "mode " + UiNum(mode) + " type " + UiNum(typeInt) + " canUse " + UiNum(canUse);
                a.mode = mode;
                a.cfg.itemType = static_cast<uint16_t>(typeInt);
                a.cfg.canUse = canUse != 0;
                arms.push_back(a);
            }
        }
    }
    for (int mode : { -1, 5 }) {
        PredicateArm a;
        a.name = "mode " + UiNum(mode) + " type 9 canUse 1";
        a.mode = mode;
        a.cfg.itemType = 9;
        a.cfg.canUse = true;
        arms.push_back(a);
    }
    {
        PredicateArm a;
        a.name = "mode 1, non-scroll type";
        a.mode = 1;
        a.cfg.itemType = 9;
        arms.push_back(a);
    }
    {
        PredicateArm a;
        a.name = "mode 1, scroll, no effect";
        a.mode = 1;
        a.cfg.itemType = 11;
        a.cfg.hasEffect = false;
        arms.push_back(a);
    }
    for (uint32_t effectId : { 0u, 0x92u, 0x94u }) {
        PredicateArm a;
        a.name = "mode 1, scroll, effect " + UiNum(effectId);
        a.mode = 1;
        a.cfg.itemType = 11;
        a.cfg.hasEffect = true;
        a.cfg.effectId = effectId;
        arms.push_back(a);
    }
    {
        PredicateArm a;
        a.name = "mode 1, learn effect, share failure";
        a.mode = 1;
        a.cfg.itemType = 11;
        a.cfg.hasEffect = true;
        a.cfg.effectId = 0x93;
        a.cfg.shareResult = 1;
        arms.push_back(a);
    }
    {
        PredicateArm a;
        a.name = "mode 1, learn effect, non-wizard";
        a.mode = 1;
        a.cfg.itemType = 11;
        a.cfg.hasEffect = true;
        a.cfg.effectId = 0x93;
        a.cfg.hasSpriteClassMaskBit = false;
        arms.push_back(a);
    }
    {
        PredicateArm a;
        a.name = "mode 1, learn effect, demand fails";
        a.mode = 1;
        a.cfg.itemType = 11;
        a.cfg.hasEffect = true;
        a.cfg.effectId = 0x93;
        a.cfg.spellDemandOk = false;
        arms.push_back(a);
    }
    for (int usable : { 0, 1 }) {
        for (int level : { 0, 8, 9, 10 }) {
            for (int maxAllowed : { 0, 9 }) {
                for (int spriteHas : { 0, 1 }) {
                    PredicateArm a;
                    a.name = "mode 1, learn effect, usable " + UiNum(usable) + " level " + UiNum(level) + " max " + UiNum(maxAllowed) + " spriteHas " + UiNum(spriteHas);
                    a.mode = 1;
                    a.cfg.itemType = 11;
                    a.cfg.hasEffect = true;
                    a.cfg.effectId = 0x93;
                    a.cfg.spellUsable = usable != 0;
                    a.cfg.spellLevel = level;
                    a.cfg.maxAllowed = maxAllowed;
                    a.cfg.spriteHasSpell = spriteHas != 0;
                    arms.push_back(a);
                }
            }
        }
    }
    RunUseButtonCase(ctx, arms);
}

// -- 0x5D3A80 CScreenChapter::ResetMainPanel --------------------------------

constexpr uintptr_t kOrigUpdateLabel = 0x427FE0;
constexpr uintptr_t kOrigUpdateText = 0x427C20;
constexpr uintptr_t kOrigGetControlPanel = 0x4D2CA0;
constexpr uintptr_t kOrigRemoveAll = 0x4E2B50;
constexpr uintptr_t kOrigSetTopString = 0x4E3CA0;
constexpr uintptr_t kOrigDisplayString = 0x4E20F0;
constexpr uintptr_t kOrigTlkFetch = 0x7941D0;
constexpr uintptr_t kOrigGetFrameSize = 0x7ADD80;
constexpr uintptr_t kOrigGetFontHeight = 0x793050;
constexpr uintptr_t kOrigCSoundCtor = 0x7A8BB0;
constexpr uintptr_t kOrigCSoundDtor = 0x7A8E20;
constexpr uintptr_t kOrigSoundGetPlayTime = 0x7A9A20;

void* g_chPanel;
void* g_chTextControl;
void* g_chListHead;
uint32_t g_chPlayTime;
int16_t g_chFontHeight;
int32_t g_chFrameCy;
std::vector<std::pair<uint32_t, std::string>> g_tlkTexts;

const std::string& UiTlkText(uint32_t id)
{
    static const std::string missing = "";
    for (const auto& entry : g_tlkTexts) {
        if (entry.first == id) {
            return entry.second;
        }
    }
    return missing;
}

void __cdecl UiChapterUpdateLabelOriginal(void* self, CUIPanel* panel, DWORD id,
    const char* format, ...)
{
    (void)self;
    char buffer[1024];
    buffer[0] = '\0';
    if (format != nullptr) {
        va_list args;
        va_start(args, format);
        std::vsnprintf(buffer, sizeof(buffer), format, args);
        va_end(args);
    }
    UiLog(std::string("label panel=") + (panel == g_chPanel ? "main" : "other") + " id=" + UiNum(id) + " text=" + buffer);
}

void __cdecl UiChapterUpdateLabelOurs(CUIPanel* panel, DWORD id,
    const char* format, ...)
{
    char buffer[1024];
    buffer[0] = '\0';
    if (format != nullptr) {
        va_list args;
        va_start(args, format);
        std::vsnprintf(buffer, sizeof(buffer), format, args);
        va_end(args);
    }
    UiLog(std::string("label panel=") + (panel == g_chPanel ? "main" : "other") + " id=" + UiNum(id) + " text=" + buffer);
}

void __cdecl UiChapterUpdateTextOriginal(void* self, void* pText,
    const char* format, ...)
{
    (void)self;
    char buffer[1024];
    buffer[0] = '\0';
    if (format != nullptr) {
        va_list args;
        va_start(args, format);
        std::vsnprintf(buffer, sizeof(buffer), format, args);
        va_end(args);
    }
    UiLog(std::string("text pText=") + (pText == g_chTextControl ? "1" : "0") + " s=" + buffer);
}

void __cdecl UiChapterUpdateTextOurs(void* pText, const char* format, ...)
{
    char buffer[1024];
    buffer[0] = '\0';
    if (format != nullptr) {
        va_list args;
        va_start(args, format);
        std::vsnprintf(buffer, sizeof(buffer), format, args);
        va_end(args);
    }
    UiLog(std::string("text pText=") + (pText == g_chTextControl ? "1" : "0") + " s=" + buffer);
}

CUIControlBase* __fastcall UiChapterGetControlStub(void*, void*, DWORD id)
{
    UiLog("getControl id=" + UiNum(static_cast<int>(id)));
    return reinterpret_cast<CUIControlBase*>(g_chTextControl);
}

void __fastcall UiChapterRemoveAllStub(void* self, void*)
{
    UiLog(std::string("removeAll self=") + (self == g_chTextControl ? "1" : "0"));
}

void __fastcall UiChapterSetTopStringStub(void* self, void*, void* position)
{
    UiLog(std::string("setTop self=") + (self == g_chTextControl ? "1" : "0") + " head=" + (position == g_chListHead ? "1" : "0") + " null=" + (position == nullptr ? "1" : "0"));
}

void* __fastcall UiChapterDisplayStringStub(void* self, void*,
    const CString& sLabel,
    const CString& sString,
    uint32_t labelColor,
    uint32_t textColor, int32_t marker,
    int a6, int bTrim)
{
    UiLog(std::string("display self=") + (self == g_chTextControl ? "1" : "0") + " label=" + UiCStringText(&sLabel) + " string=" + UiCStringText(&sString) + " lc=" + UiNum(labelColor) + " tc=" + UiNum(textColor) + " marker=" + UiNum(marker) + " a6=" + UiNum(a6) + " trim=" + UiNum(bTrim));
    return nullptr;
}

BOOLEAN __fastcall UiChapterTlkFetchStub(void*, void*, DWORD id,
    STR_RES* strRes)
{
    const std::string& text = UiTlkText(id);
    UiLog("fetch id=" + UiNum(id));
    if (g_uiOurs) {
        strRes->szText = CString(text.c_str());
    } else {
        uint32_t holder = 0;
        reinterpret_cast<OriginalCStringFn>(kOrigCString)(&holder, nullptr,
            text.c_str());
        std::memcpy(strRes, &holder, 4);
    }
    return TRUE;
}

void __fastcall UiChapterGetFrameSizeStub(void*, void*, SHORT, SHORT,
    CSize* frameSize, int)
{
    if (frameSize != nullptr) {
        frameSize->cx = 16;
        frameSize->cy = g_chFrameCy;
    }
    UiLog("getFrameSize");
}

int16_t __fastcall UiChapterGetFontHeightStub(void*, void*, int demanded)
{
    UiLog("getFontHeight demanded=" + UiNum(demanded));
    return g_chFontHeight;
}

void __fastcall UiChapterCSoundCtorStub(void*, void*) { UiLog("soundCtor"); }
void __fastcall UiChapterCSoundDtorStub(void*, void*) { UiLog("soundDtor"); }
DWORD __fastcall UiChapterGetPlayTimeStub(void*, void*)
{
    UiLog("getPlayTime");
    return g_chPlayTime;
}

__declspec(noinline) void ProbeChapterUpdateLabel(CUIPanel* panel, DWORD id)
{
    CBaldurEngine::UpdateLabel(panel, id, "%s", "x");
    g_uiProbeSink = 300;
}

__declspec(noinline) void ProbeChapterUpdateText(CUIControlTextDisplay* pText)
{
    CBaldurEngine::UpdateText(pText, "%s", "");
    g_uiProbeSink = 301;
}

CString g_probeLabelString;
CString g_probeBodyString;

__declspec(noinline) void*
ProbeChapterDisplayString(CUIControlTextDisplay* self)
{
    void* result = reinterpret_cast<void*>(self->DisplayString(
        g_probeLabelString, g_probeBodyString, 0, 0, 0, FALSE, TRUE));
    g_uiProbeSink = 302;
    return result;
}

__declspec(noinline) void ProbeChapterRemoveAll(CUIControlTextDisplay* self)
{
    self->RemoveAll();
    g_uiProbeSink = 303;
}

__declspec(noinline) void ProbeChapterSetTopString(CUIControlTextDisplay* self,
    POSITION position)
{
    self->SetTopString(position);
    g_uiProbeSink = 304;
}

STR_RES* g_probeStrRes;

__declspec(noinline) BOOLEAN ProbeChapterTlkFetch(CTlkTable* self, DWORD id)
{
    const BOOLEAN result = self->Fetch(id, *g_probeStrRes);
    g_uiProbeSink = 305;
    return result;
}

CSize g_probeCsize;

__declspec(noinline) BOOL ProbeChapterGetFrameSize(CVidCell* self, SHORT seq,
    SHORT frame,
    BOOLEAN demanded)
{
    const BOOL result = self->GetFrameSize(seq, frame, g_probeCsize, demanded);
    g_uiProbeSink = 306;
    return result;
}

__declspec(noinline) SHORT ProbeChapterGetFontHeight(CVidFont* self,
    BOOLEAN demanded)
{
    const SHORT result = self->GetFontHeight(demanded);
    g_uiProbeSink = 307;
    return result;
}

alignas(CSound) uint8_t g_probeSoundStorage[sizeof(CSound)];

__declspec(noinline) void ProbeChapterSoundCtor()
{
    new (g_probeSoundStorage) CSound();
    g_uiProbeSink = 308;
}

__declspec(noinline) void ProbeChapterSoundDtor(CSound* self)
{
    self->CSound::~CSound();
    g_uiProbeSink = 309;
}

__declspec(noinline) DWORD ProbeChapterSoundGetPlayTime(CSound* self)
{
    const DWORD result = self->GetPlayTime();
    g_uiProbeSink = 310;
    return result;
}

uint8_t* UiMakeIntList(const std::vector<int32_t>& values,
    uint8_t** outHead = nullptr)
{
    uint8_t* list = new uint8_t[0x1C]();
    uint8_t* previous = nullptr;
    uint8_t* head = nullptr;
    for (size_t i = 0; i < values.size(); i++) {
        uint8_t* node = new uint8_t[0xC]();
        int32_t value = values[i];
        std::memcpy(node + 8, &value, 4);
        if (previous != nullptr) {
            Write32(previous, 0, Ptr32(node));
            Write32(node, 4, Ptr32(previous));
        } else {
            head = node;
        }
        previous = node;
    }
    Write32(list, 4, Ptr32(head));
    Write32(list, 8, Ptr32(previous));
    Write32(list, 0xC, static_cast<uint32_t>(values.size()));
    if (outHead != nullptr) {
        *outHead = head;
    }
    return list;
}

uint8_t* UiMakePointerList(size_t count, uint8_t** outHead = nullptr)
{
    uint8_t* list = new uint8_t[0x1C]();
    uint8_t* previous = nullptr;
    uint8_t* head = nullptr;
    for (size_t i = 0; i < count; i++) {
        uint8_t* node = new uint8_t[0xC]();
        Write32(node, 8, static_cast<uint32_t>(0x1000 + i));
        if (previous != nullptr) {
            Write32(previous, 0, Ptr32(node));
            Write32(node, 4, Ptr32(previous));
        } else {
            head = node;
        }
        previous = node;
    }
    Write32(list, 4, Ptr32(head));
    Write32(list, 8, Ptr32(previous));
    Write32(list, 0xC, static_cast<uint32_t>(count));
    if (outHead != nullptr) {
        *outHead = head;
    }
    return list;
}

struct ChapterInput {
    std::string name;
    int engineState;
    std::vector<uint32_t> strrefs;
    std::vector<std::string> texts;
    int visibleLines;
    int16_t fontHeight;
    int frameCy;
    uint32_t playTime;
    size_t displayListCount;
};

struct ChapterResult {
    uint32_t totalPlayTime;
    int32_t lineDelay;
    int32_t paragraph;
    int32_t line;
    int32_t fieldAB4;
};

void RunChapterCase(CaseContext& ctx, const std::vector<ChapterInput>& arms)
{
    for (const ChapterInput& arm : arms) {
        ctx.SetInputs(arm.name);
        g_tlkTexts.clear();
        for (size_t i = 0; i < arm.strrefs.size(); i++) {
            g_tlkTexts.push_back({ arm.strrefs[i], arm.texts[i] });
        }
        g_chPlayTime = arm.playTime;
        g_chFontHeight = arm.fontHeight;
        g_chFrameCy = arm.frameCy;
        std::vector<std::string> originalLog;
        ChapterResult original = {};
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* screen = OriginalBlock(0x1000);
            uint8_t* panel = OriginalBlock(0x40);
            uint8_t* textControl = OriginalBlock(0xB00);
            std::vector<int32_t> ids(arm.strrefs.begin(), arm.strrefs.end());
            uint8_t* listHead = nullptr;
            uint8_t* textList = UiMakeIntList(ids, &listHead);
            uint8_t* displayHead = nullptr;
            uint8_t* displayList = UiMakePointerList(arm.displayListCount, &displayHead);
            Write32(screen, 0x134, Ptr32(panel));
            Write32(screen, 0x144, Ptr32(textList));
            Write32(screen, 0x1D0, static_cast<uint32_t>(arm.engineState));
            Write32(screen, 0x1C4, Ptr32(textControl));
            Write32(screen, 0x148, 0);
            Write32(screen, 0x14C, 0);
            Write32(textControl, 0x52, Ptr32(displayList));
            Write32(textControl, 0xA6A, 0);
            Write16(textControl, 0xA6A,
                static_cast<uint16_t>(static_cast<int16_t>(arm.visibleLines)));
            Write32(textControl, 0xA72, 0x00112233u);
            Write32(textControl, 0xA7A, 0x00445566u);
            Write16(textControl, 0xAB4, 0);
            uint32_t emptyPtr = 0;
            std::memcpy(&emptyPtr, reinterpret_cast<void*>(0x8C1758), 4);
            Write32(textControl, 0xAB0, emptyPtr);
            Write32(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
                Ptr32(chitin));
            Write32(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitin));
            g_chPanel = panel;
            g_chTextControl = textControl;
            g_chListHead = displayHead;
            g_uiOurs = false;
            g_uiLog.clear();
            PatchSet patches;
            patches.add(kOrigUpdateLabel, reinterpret_cast<const void*>(&UiChapterUpdateLabelOriginal));
            patches.add(kOrigUpdateText,
                reinterpret_cast<const void*>(&UiChapterUpdateTextOriginal));
            patches.add(kOrigGetControlPanel,
                reinterpret_cast<const void*>(&UiChapterGetControlStub));
            patches.add(kOrigRemoveAll,
                reinterpret_cast<const void*>(&UiChapterRemoveAllStub));
            patches.add(kOrigSetTopString,
                reinterpret_cast<const void*>(&UiChapterSetTopStringStub));
            patches.add(kOrigDisplayString,
                reinterpret_cast<const void*>(&UiChapterDisplayStringStub));
            patches.add(kOrigTlkFetch,
                reinterpret_cast<const void*>(&UiChapterTlkFetchStub));
            patches.add(kOrigGetFrameSize,
                reinterpret_cast<const void*>(&UiChapterGetFrameSizeStub));
            patches.add(kOrigGetFontHeight,
                reinterpret_cast<const void*>(&UiChapterGetFontHeightStub));
            patches.add(kOrigCSoundCtor,
                reinterpret_cast<const void*>(&UiChapterCSoundCtorStub));
            patches.add(kOrigCSoundDtor,
                reinterpret_cast<const void*>(&UiChapterCSoundDtorStub));
            patches.add(kOrigSoundGetPlayTime,
                reinterpret_cast<const void*>(&UiChapterGetPlayTimeStub));
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x5D3A80)(screen,
                nullptr);
            originalLog = g_uiLog;
            std::memcpy(&original.totalPlayTime, screen + 0x1BC, 4);
            std::memcpy(&original.lineDelay, screen + 0x1C0, 4);
            std::memcpy(&original.paragraph, screen + 0x148, 4);
            std::memcpy(&original.line, screen + 0x14C, 4);
            int16_t ab4 = 0;
            std::memcpy(&ab4, textControl + 0xAB4, 2);
            original.fieldAB4 = ab4;
        });

        auto* screen = reinterpret_cast<CScreenChapter*>(
            new uint8_t[sizeof(CScreenChapter)]());
        uint8_t* panel = new uint8_t[0x130]();
        auto* textControl = reinterpret_cast<CUIControlTextDisplay*>(
            new uint8_t[sizeof(CUIControlTextDisplay)]());
        std::vector<int32_t> ids(arm.strrefs.begin(), arm.strrefs.end());
        uint8_t* listHead = nullptr;
        uint8_t* textList = UiMakeIntList(ids, &listHead);
        uint8_t* displayHead = nullptr;
        uint8_t* displayList = UiMakePointerList(arm.displayListCount, &displayHead);
        screen->m_pMainPanel = reinterpret_cast<CUIPanel*>(panel);
        screen->m_pTextList = reinterpret_cast<CList<STRREF, STRREF>*>(textList);
        screen->m_nEngineState = arm.engineState;
        screen->m_pTextControl = textControl;
        screen->m_nParagraph = 0;
        screen->m_nLine = 0;
        textControl->m_plstStrings = reinterpret_cast<CTypedPtrList<CPtrList, CDisplayString*>*>(
            displayList);
        textControl->field_A6A = static_cast<short>(arm.visibleLines);
        textControl->m_rgbLabelColor = 0x00112233u;
        textControl->m_rgbTextColor = 0x00445566u;
        textControl->field_AB4 = 0;
        new (&textControl->m_sNameSeparator) CString();
        g_chPanel = panel;
        g_chTextControl = textControl;
        g_chListHead = displayHead;
        g_uiOurs = true;
        g_uiLog.clear();
        PatchSet patches;
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeChapterUpdateLabel)),
            reinterpret_cast<const void*>(&UiChapterUpdateLabelOurs));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeChapterUpdateText)),
            reinterpret_cast<const void*>(&UiChapterUpdateTextOurs));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetControl)),
            reinterpret_cast<const void*>(&UiChapterGetControlStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeChapterRemoveAll)),
            reinterpret_cast<const void*>(&UiChapterRemoveAllStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeChapterSetTopString)),
            reinterpret_cast<const void*>(&UiChapterSetTopStringStub));
        patches.add(UiOurAddress(
                        reinterpret_cast<const void*>(&ProbeChapterDisplayString)),
            reinterpret_cast<const void*>(&UiChapterDisplayStringStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeChapterTlkFetch)),
            reinterpret_cast<const void*>(&UiChapterTlkFetchStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeChapterGetFrameSize)),
            reinterpret_cast<const void*>(&UiChapterGetFrameSizeStub));
        patches.add(UiOurAddress(
                        reinterpret_cast<const void*>(&ProbeChapterGetFontHeight)),
            reinterpret_cast<const void*>(&UiChapterGetFontHeightStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeChapterSoundCtor)),
            reinterpret_cast<const void*>(&UiChapterCSoundCtorStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeChapterSoundDtor)),
            reinterpret_cast<const void*>(&UiChapterCSoundDtorStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(
                        &ProbeChapterSoundGetPlayTime)),
            reinterpret_cast<const void*>(&UiChapterGetPlayTimeStub));
        screen->ResetMainPanel();
        const std::vector<std::string> oursLog = g_uiLog;
        ChapterResult ours = {};
        ours.totalPlayTime = screen->m_nTotalPlayTime;
        ours.lineDelay = screen->m_nLineDelay;
        ours.paragraph = screen->m_nParagraph;
        ours.line = screen->m_nLine;
        ours.fieldAB4 = textControl->field_AB4;
        g_uiOurs = false;
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.totalPlayTime, ours.totalPlayTime);
        oracle::Compare(ctx, original.lineDelay, ours.lineDelay);
        oracle::Compare(ctx, original.paragraph, ours.paragraph);
        oracle::Compare(ctx, original.line, ours.line);
        oracle::Compare(ctx, original.fieldAB4, ours.fieldAB4);
        UiCompareLog(ctx, originalLog, oursLog);
    }
}

void ChapterResetMainPanelCase(CaseContext& ctx)
{
    std::vector<ChapterInput> arms;
    {
        ChapterInput a;
        a.name = "state 0, one string";
        a.engineState = 0;
        a.strrefs = { 1001 };
        a.texts = { "Chapter One" };
        a.visibleLines = 2;
        a.fontHeight = 12;
        a.frameCy = 20;
        a.playTime = 0;
        a.displayListCount = 8;
        arms.push_back(a);
    }
    {
        ChapterInput a;
        a.name = "state 1, three strings with trailing newline and spaces";
        a.engineState = 1;
        a.strrefs = { 1001, 1002, 1003, 1004 };
        a.texts = { "Head\n", "Second line\n\n  ", "Third line \t\n", "Fourth line" };
        a.visibleLines = 3;
        a.fontHeight = 10;
        a.frameCy = 15;
        a.playTime = 0;
        a.displayListCount = 12;
        arms.push_back(a);
    }
    {
        ChapterInput a;
        a.name = "state 0, four strings with play time";
        a.engineState = 0;
        a.strrefs = { 2001, 2002, 2003, 2004, 2005 };
        a.texts = { "Prologue", "A\nB", "C  \n\n", "D\n", "E" };
        a.visibleLines = 1;
        a.fontHeight = 7;
        a.frameCy = 1;
        a.playTime = 123;
        a.displayListCount = 9;
        arms.push_back(a);
    }
    {
        ChapterInput a;
        a.name = "state 0, zero visible lines and long strings";
        a.engineState = 0;
        a.strrefs = { 3001, 3002 };
        a.texts = { "Head", std::string(300, 'Z') };
        a.visibleLines = 0;
        a.fontHeight = 1;
        a.frameCy = 0;
        a.playTime = 0;
        a.displayListCount = 7;
        arms.push_back(a);
    }
    for (int visible : { 0, 1, 4 }) {
        for (int cy : { 0, 9, 24 }) {
            ChapterInput a;
            a.name = "state 1, visible " + UiNum(visible) + ", frame cy " + UiNum(cy);
            a.engineState = 1;
            a.strrefs = { 4001, 4002, 4003 };
            a.texts = { "Head", "Second", "Third" };
            a.visibleLines = visible;
            a.fontHeight = 8;
            a.frameCy = cy;
            a.playTime = 0;
            a.displayListCount = 10;
            arms.push_back(a);
        }
    }
    for (uint32_t playTime : { 0u, 1u, 5000u, 60000u }) {
        ChapterInput a;
        a.name = "state 1, play time " + UiNum(playTime);
        a.engineState = 1;
        a.strrefs = { 5001, 5002 };
        a.texts = { "Head", "Second" };
        a.visibleLines = 2;
        a.fontHeight = 10;
        a.frameCy = 5;
        a.playTime = playTime;
        a.displayListCount = 11;
        arms.push_back(a);
    }
    RunChapterCase(ctx, arms);
}

// -- 0x5FD0A0 CScreenConnection::OnNewGameButtonClick -----------------------

constexpr uintptr_t kOrigSingleLockCtor = 0x7E6CBB;
constexpr uintptr_t kOrigSingleLockLock = 0x7E6CE2;
constexpr uintptr_t kOrigSingleLockUnlock = 0x7E6CF7;
constexpr uintptr_t kOrigNetInit = 0x7A5600;
constexpr uintptr_t kOrigNetSetMaxPlayers = 0x7A6800;
constexpr uintptr_t kOrigNetSetApplication = 0x7A57D0;
constexpr uintptr_t kOrigNetGetProviderType = 0x7A5520;
constexpr uintptr_t kOrigNetHostNewSession = 0x7A6270;
constexpr uintptr_t kOrigNetCreatePlayer = 0x7A6960;
constexpr uintptr_t kOrigNetCloseSession = 0x7A5A20;
constexpr uintptr_t kOrigSettingsInit = 0x517610;
constexpr uintptr_t kOrigSettingsPlayerReady = 0x518390;
constexpr uintptr_t kOrigSettingsCharControlled = 0x518710;
constexpr uintptr_t kOrigSettingsArbitration = 0x519120;
constexpr uintptr_t kOrigSettingsCreationLocation = 0x5191B0;
constexpr uintptr_t kOrigGetStartArea = 0x5439B0;
constexpr uintptr_t kOrigGetStartPoint = 0x543A90;
constexpr uintptr_t kOrigNewGame = 0x5ABA20;
constexpr uintptr_t kOrigLoadPermissions = 0x5AAC30;
constexpr uintptr_t kOrigSummonPopupConn = 0x5FC6F0;
constexpr uintptr_t kOrigDismissPopupConn = 0x5FC850;
constexpr uintptr_t kOrigStartSinglePlayer = 0x663C90;

void* g_connPanel;
void* g_connManager;
void* g_connSettings;
void* g_connSinglePlayer;
uint32_t g_connEdits[5];
std::vector<std::pair<uint32_t, std::string>> g_connEditTexts;
BYTE g_connInitResult;
BYTE g_connHostResult;
BYTE g_connCreateResult;
int32_t g_connProviderType;
const char* g_connStartArea;
int32_t g_connStartAreaX;
int32_t g_connStartAreaY;
int32_t g_connStartX;
int32_t g_connStartY;

std::string UiEditText(uint32_t id)
{
    for (const auto& entry : g_connEditTexts) {
        if (entry.first == id) {
            return entry.second;
        }
    }
    return "";
}

std::string UiRawCStringText(const uint8_t* object)
{
    const char* data = *reinterpret_cast<const char* const*>(object);
    return data != nullptr ? std::string(data) : std::string("<null>");
}

void __fastcall UiConnSingleLockCtorStub(void*, void*, void*, int) { }
void __fastcall UiConnSingleLockLockStub(void*, void*, DWORD) { }
void __fastcall UiConnSingleLockUnlockStub(void*, void*) { }

CUIPanel* __fastcall UiConnGetPanelStub(void*, void*, DWORD id)
{
    UiLog("getPanel id=" + UiNum(static_cast<int>(id)));
    return reinterpret_cast<CUIPanel*>(g_connPanel);
}

CUIControlBase* __fastcall UiConnGetControlStub(void*, void*, DWORD id)
{
    UiLog("getControl id=" + UiNum(static_cast<int>(id)));
    if (id == 0 || id == 1 || id == 4) {
        for (uint32_t i = 0; i < 5; i++) {
            if (g_connEdits[i] != 0) {
                uint32_t storedId = 0;
                std::memcpy(&storedId,
                    reinterpret_cast<uint8_t*>(g_connEdits[i]) + 0xA, 4);
                if (storedId == id) {
                    return reinterpret_cast<CUIControlBase*>(g_connEdits[i]);
                }
            }
        }
    }
    return nullptr;
}

void* __fastcall UiConnGetTextStub(void* self, void*, void* sret)
{
    uint32_t id = 0;
    std::memcpy(&id, reinterpret_cast<uint8_t*>(self) + 0xA, 4);
    const std::string text = UiEditText(id);
    UiLog("getText id=" + UiNum(id) + " text=" + text);
    UiWriteCStringResult(sret, text.c_str());
    return sret;
}

void* __fastcall UiConnGetManagerStub(void*, void*) { return g_connManager; }

void __fastcall UiConnSelectEngineStub(void*, void*, void* engine)
{
    UiLog(std::string("selectEngine engine=") + (engine == g_connSinglePlayer ? "single" : "other"));
}

BOOLEAN __fastcall UiConnInitStub(CNetwork* self, void*, int hosting)
{
    UiLog("netInit hosting=" + UiNum(hosting));
    if (g_uiOurs) {
        self->m_bConnectionInitialized = g_connInitResult ? TRUE : FALSE;
    } else {
        reinterpret_cast<uint8_t*>(self)[0x9C] = g_connInitResult ? 1 : 0;
    }
    return TRUE;
}

BOOLEAN __fastcall UiConnGetProviderTypeStub(CNetwork* self, void*,
    int provider, int* outType)
{
    (void)self;
    UiLog("getProviderType provider=" + UiNum(provider));
    if (outType != nullptr) {
        *outType = g_connProviderType;
    }
    return TRUE;
}

void __fastcall UiConnSetMaxPlayersStub(CNetwork* self, void*, int count)
{
    UiLog(std::string("setMaxPlayers self=") + (self != nullptr ? "net" : "null") + " count=" + UiNum(count));
}

void __fastcall UiConnSetApplicationStub(CNetwork* self, void*, int keepAlive,
    int migrateHost)
{
    UiLog(std::string("setApplicationOptions self=") + (self != nullptr ? "net" : "null") + " keepAlive=" + UiNum(keepAlive) + " migrate=" + UiNum(migrateHost));
}

BOOLEAN __fastcall UiConnHostStub(CNetwork* self, void*)
{
    UiLog(std::string("hostNewSession self=") + (self != nullptr ? "net" : "null"));
    return g_connHostResult ? TRUE : FALSE;
}

BOOLEAN __fastcall UiConnCreatePlayerStub(CNetwork* self, void*,
    int* errorCode)
{
    UiLog(std::string("createPlayer self=") + (self != nullptr ? "net" : "null"));
    if (errorCode != nullptr) {
        *errorCode = 0;
    }
    return g_connCreateResult ? TRUE : FALSE;
}

void __fastcall UiConnCloseSessionStub(CNetwork* self, void*,
    int aiResponsible)
{
    UiLog(std::string("closeSession self=") + (self != nullptr ? "net" : "null") + " ai=" + UiNum(aiResponsible));
}

void __fastcall UiConnSettingsInitStub(void* self, void*)
{
    UiLog(std::string("settingsInit self=") + (self == g_connSettings ? "settings" : "other"));
}

void __fastcall UiConnCharControlledStub(void* self, void*, int characterSlot,
    int playerSlot, int flush,
    int update)
{
    UiLog(std::string("charControlled self=") + (self == g_connSettings ? "settings" : "other") + " char=" + UiNum(characterSlot) + " player=" + UiNum(playerSlot) + " flush=" + UiNum(flush) + " update=" + UiNum(update));
}

void __fastcall UiConnPlayerReadyStub(void* self, void*, uint32_t playerId,
    int value, int flush)
{
    UiLog(std::string("playerReady self=") + (self == g_connSettings ? "settings" : "other") + " player=" + UiNum(playerId) + " value=" + UiNum(value) + " flush=" + UiNum(flush));
}

void __fastcall UiConnCreationLocationStub(void* self, void*,
    const char* areaName, int x, int y)
{
    UiLog(std::string("creationLocation self=") + (self == g_connSettings ? "settings" : "other") + " area=" + (areaName != nullptr ? areaName : "<null>") + " x=" + UiNum(x) + " y=" + UiNum(y));
}

void __fastcall UiConnArbitrationStub(void* self, void*, int status, int a2)
{
    UiLog(std::string("arbitration self=") + (self == g_connSettings ? "settings" : "other") + " status=" + UiNum(status) + " a2=" + UiNum(a2));
}

void __fastcall UiConnGetStartAreaStub(void* self, void*, CResRef* area,
    CPoint* point)
{
    (void)self;
    UiLog("getStartArea");
    if (area != nullptr) {
        UiSetResRefBytes(*area, g_connStartArea);
    }
    if (point != nullptr) {
        point->x = g_connStartAreaX;
        point->y = g_connStartAreaY;
    }
}

CPoint* __fastcall UiConnGetStartPointStub(void* self, void*, CPoint* sret,
    int slot)
{
    (void)self;
    UiLog("getStartPoint slot=" + UiNum(slot));
    if (sret != nullptr) {
        sret->x = g_connStartX;
        sret->y = g_connStartY;
    }
    return sret;
}

void __fastcall UiConnNewGameStub(CInfGame* self, void*, int progressBar,
    int inPlace)
{
    UiLog(std::string("newGame self=") + (self != nullptr ? "game" : "null") + " progress=" + UiNum(progressBar) + " inPlace=" + UiNum(inPlace));
}

void __fastcall UiConnLoadPermissionsStub(CInfGame* self, void*)
{
    UiLog(std::string("loadPermissions self=") + (self != nullptr ? "game" : "null"));
}

void __fastcall UiConnSummonPopupStub(void* self, void*, uint32_t popup)
{
    UiLog(std::string("summonPopup self=") + (self != nullptr ? "screen" : "null") + " popup=" + UiNum(popup));
}

void __fastcall UiConnDismissPopupStub(void* self, void*)
{
    UiLog(std::string("dismissPopup self=") + (self != nullptr ? "screen" : "null"));
}

void __fastcall UiConnStartSinglePlayerStub(void* self, void*, int state)
{
    UiLog(std::string("startSinglePlayer self=") + (self == g_connSinglePlayer ? "single" : "other") + " state=" + UiNum(state));
}

void** UiConnScreenVtable()
{
    static void* slots[0x140 / 4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&UiNoopStub);
        }
        slots[0x2C / 4] = reinterpret_cast<void*>(&UiConnSelectEngineStub);
        slots[0xCC / 4] = reinterpret_cast<void*>(&UiConnGetManagerStub);
        initialized = true;
    }
    return slots;
}

void** UiConnEditVtable()
{
    static void* slots[0x90 / 4];
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : slots) {
            slot = reinterpret_cast<void*>(&UiNoopStub);
        }
        slots[0x6C / 4] = reinterpret_cast<void*>(&UiConnGetTextStub);
        initialized = true;
    }
    return slots;
}

__declspec(noinline) void ProbeConnInit(CNetwork* self, BOOLEAN hosting)
{
    self->InitializeConnectionToServiceProvider(hosting);
    g_uiProbeSink = 400;
}

__declspec(noinline) void ProbeConnGetProviderType(CNetwork* self, INT provider,
    INT& out)
{
    self->GetServiceProviderType(provider, out);
    g_uiProbeSink = 401;
}

__declspec(noinline) void ProbeConnSetMaxPlayers(CNetwork* self, INT count)
{
    self->SetMaxPlayers(count);
    g_uiProbeSink = 402;
}

__declspec(noinline) void
ProbeConnSetApplication(CNetwork* self, BOOLEAN keepAlive, BOOLEAN migrate)
{
    self->SetApplicationOptions(keepAlive, migrate);
    g_uiProbeSink = 403;
}

__declspec(noinline) void ProbeConnHost(CNetwork* self)
{
    self->HostNewSession();
    g_uiProbeSink = 404;
}

__declspec(noinline) void ProbeConnCreate(CNetwork* self, INT& error)
{
    self->CreatePlayer(error);
    g_uiProbeSink = 405;
}

__declspec(noinline) void ProbeConnClose(CNetwork* self,
    BOOLEAN aiResponsible)
{
    self->CloseSession(aiResponsible);
    g_uiProbeSink = 406;
}

__declspec(noinline) void ProbeConnSettingsInit(CMultiplayerSettings* self)
{
    self->InitializeSettings();
    g_uiProbeSink = 407;
}

__declspec(noinline) void ProbeConnCharControlled(CMultiplayerSettings* self,
    int c, int p, int f, int u)
{
    self->SetCharacterControlledByPlayer(c, p, static_cast<BOOLEAN>(f != 0),
        static_cast<BOOLEAN>(u != 0));
    g_uiProbeSink = 408;
}

__declspec(noinline) void ProbeConnPlayerReady(CMultiplayerSettings* self,
    PLAYER_ID id, int value,
    int flush)
{
    self->SetPlayerReady(id, static_cast<BOOLEAN>(value != 0),
        static_cast<BOOLEAN>(flush != 0));
    g_uiProbeSink = 409;
}

__declspec(noinline) void ProbeConnCreationLocation(CMultiplayerSettings* self,
    const char* area,
    CPoint pt)
{
    self->SetCharacterCreationLocation(CString(area), pt);
    g_uiProbeSink = 410;
}

__declspec(noinline) void ProbeConnArbitration(CMultiplayerSettings* self,
    int status, int a2)
{
    self->SetArbitrationLockStatus(static_cast<BOOLEAN>(status != 0),
        static_cast<unsigned char>(a2));
    g_uiProbeSink = 411;
}

CResRef g_probeResRef;
CPoint g_probePoint;

__declspec(noinline) void ProbeConnGetStartArea(CRuleTables* self)
{
    self->GetStartArea(g_probeResRef, g_probePoint);
    g_uiProbeSink = 412;
}

__declspec(noinline) void ProbeConnGetStartPoint(CRuleTables* self, int slot)
{
    CPoint pt = self->GetStartPoint(slot);
    (void)pt;
    g_uiProbeSink = 413;
}

__declspec(noinline) void ProbeConnNewGame(CInfGame* self, BOOLEAN a,
    BOOLEAN b)
{
    self->NewGame(a, b);
    g_uiProbeSink = 414;
}

__declspec(noinline) void ProbeConnLoadPermissions(CInfGame* self)
{
    self->LoadMultiPlayerPermissions();
    g_uiProbeSink = 415;
}

__declspec(noinline) void ProbeConnSummonPopup(CScreenConnection* self,
    DWORD id)
{
    self->SummonPopup(id);
    g_uiProbeSink = 416;
}

__declspec(noinline) void ProbeConnDismissPopup(CScreenConnection* self)
{
    self->DismissPopup();
    g_uiProbeSink = 417;
}

__declspec(noinline) void ProbeConnStartSinglePlayer(CScreenSinglePlayer* self,
    int state)
{
    self->StartSinglePlayer(state);
    g_uiProbeSink = 418;
}

uintptr_t UiMemberFnAddress(void (CMultiplayerSettings::*fn)(CString, CPoint))
{
    uintptr_t raw = 0;
    static_assert(sizeof(fn) == sizeof(raw),
        "MSVC x86 member function pointer is 4 bytes");
    std::memcpy(&raw, &fn, sizeof(raw));
    return raw;
}

struct ConnInput {
    std::string name;
    const char* sessionName;
    const char* sessionPassword;
    const char* playerName;
    bool alreadyInitialized;
    BYTE initResult;
    int32_t providerType;
    BYTE hostResult;
    BYTE createResult;
    int32_t editSwap;
};

struct ConnResult {
    int32_t emSwapped;
    int32_t emValue;
    int32_t emWaiting;
    int32_t emEvent;
    int32_t emEventStage;
    int32_t errorState;
    uint32_t errorText;
    uint32_t errorButton0;
    int32_t eliminate;
    int32_t singleState;
    int32_t netInitialized;
    int32_t sessionNameToMake;
    int32_t passwordEnabled;
    int32_t playerNameToMake;
    std::string sessionName;
    std::string password;
    std::string playerName;
};

ConnResult ReadConnResultOriginal(const uint8_t* screen, const uint8_t* chitin,
    const uint8_t* single)
{
    ConnResult r = {};
    r.emSwapped = screen[0x498];
    r.emValue = screen[0x499];
    r.emWaiting = screen[0x49A];
    r.emEvent = screen[0x49B];
    r.emEventStage = screen[0x49C];
    r.errorState = 0;
    std::memcpy(&r.errorState, screen + 0x49E, 4);
    std::memcpy(&r.errorText, screen + 0x4A2, 4);
    std::memcpy(&r.errorButton0, screen + 0x4AA, 4);
    r.eliminate = screen[0x497];
    r.singleState = 0;
    std::memcpy(&r.singleState, single + 0x45C, 4);
    const uint8_t* net = chitin + 0x952;
    r.netInitialized = net[0x9C];
    r.sessionNameToMake = net[0x67A];
    r.sessionName = UiRawCStringText(net + 0x67C);
    r.passwordEnabled = net[0x680];
    r.password = UiRawCStringText(net + 0x682);
    r.playerNameToMake = net[0x6F8];
    r.playerName = UiRawCStringText(net + 0x6FE);
    return r;
}

ConnResult ReadConnResultOurs(CScreenConnection* screen, CBaldurChitin* chitin,
    CScreenSinglePlayer* single)
{
    ConnResult r = {};
    r.emSwapped = screen->m_bEMSwapped;
    r.emValue = screen->m_bEMValue;
    r.emWaiting = screen->m_bEMWaiting;
    r.emEvent = screen->m_nEMEvent;
    r.emEventStage = screen->m_nEMEventStage;
    r.errorState = screen->m_nErrorState;
    r.errorText = screen->m_strErrorText;
    r.errorButton0 = screen->m_strErrorButtonText[0];
    r.eliminate = screen->m_bEliminateInitialize;
    r.singleState = single->field_45C;
    CNetwork& net = chitin->cNetwork;
    r.netInitialized = net.m_bConnectionInitialized;
    r.sessionNameToMake = net.m_bSessionNameToMake;
    r.sessionName = UiRawCStringText(
        reinterpret_cast<const uint8_t*>(&net.m_sSessionNameToMake));
    r.passwordEnabled = net.m_bSessionPasswordEnabled;
    r.password = UiRawCStringText(
        reinterpret_cast<const uint8_t*>(&net.m_sSessionPassword));
    r.playerNameToMake = net.m_bPlayerNameToMake;
    r.playerName = UiRawCStringText(
        reinterpret_cast<const uint8_t*>(&net.m_sLocalPlayerName));
    return r;
}

void CompareConnResult(CaseContext& ctx, const ConnResult& a,
    const ConnResult& b)
{
    oracle::Compare(ctx, a.emSwapped, b.emSwapped);
    oracle::Compare(ctx, a.emValue, b.emValue);
    oracle::Compare(ctx, a.emWaiting, b.emWaiting);
    oracle::Compare(ctx, a.emEvent, b.emEvent);
    oracle::Compare(ctx, a.emEventStage, b.emEventStage);
    oracle::Compare(ctx, a.errorState, b.errorState);
    oracle::Compare(ctx, a.errorText, b.errorText);
    oracle::Compare(ctx, a.errorButton0, b.errorButton0);
    oracle::Compare(ctx, a.eliminate, b.eliminate);
    oracle::Compare(ctx, a.singleState, b.singleState);
    oracle::Compare(ctx, a.netInitialized, b.netInitialized);
    oracle::Compare(ctx, a.sessionNameToMake, b.sessionNameToMake);
    oracle::Compare(ctx, a.passwordEnabled, b.passwordEnabled);
    oracle::Compare(ctx, a.playerNameToMake, b.playerNameToMake);
    oracle::Compare(ctx, a.sessionName, b.sessionName);
    oracle::Compare(ctx, a.password, b.password);
    oracle::Compare(ctx, a.playerName, b.playerName);
}

void ConnectionNewGameCase(CaseContext& ctx)
{
    std::vector<ConnInput> arms = {
        { "singleplayer defaults, connects", "", "", "", false, 1,
            CNetwork::SERV_PROV_NULL, 1, 1, 0 },
        { "trimmed names and password", "  My Session  ", "  secret  ", "  Bort  ",
            false, 1, CNetwork::SERV_PROV_NULL, 1, 1, 0 },
        { "already connected", "Session A", "", "Player A", true, 1,
            CNetwork::SERV_PROV_NULL, 1, 1, 0 },
        { "init fails", "S", "P", "N", false, 0, CNetwork::SERV_PROV_NULL, 1, 1,
            0 },
        { "provider modem", "Modem S", "", "Modem P", false, 1,
            CNetwork::SERV_PROV_MODEM, 1, 1, 0 },
        { "provider tcpip", "TCP S", "", "TCP P", false, 1,
            CNetwork::SERV_PROV_TCP_IP, 1, 1, 0 },
        { "host fails", "S", "", "P", false, 1, CNetwork::SERV_PROV_NULL, 0, 1, 0 },
        { "create player fails", "S", "", "P", false, 1, CNetwork::SERV_PROV_NULL,
            1, 0, 0 },
        { "spaces only texts", "   ", "   ", "   ", false, 1,
            CNetwork::SERV_PROV_NULL, 1, 1, 0 },
        { "swapped edit texts", "Session B", "pass B", "Player B", false, 1,
            CNetwork::SERV_PROV_NULL, 1, 1, 1 },
    };
    for (const ConnInput& arm : arms) {
        ctx.SetInputs(arm.name);
        g_connEditTexts = {
            { 0, arm.editSwap ? arm.playerName : arm.sessionName },
            { 4, arm.sessionPassword },
            { 1, arm.editSwap ? arm.sessionName : arm.playerName },
        };
        g_connInitResult = arm.initResult;
        g_connProviderType = arm.providerType;
        g_connHostResult = arm.hostResult;
        g_connCreateResult = arm.createResult;
        g_connStartArea = "AR1000";
        g_connStartAreaX = 321;
        g_connStartAreaY = 654;
        g_connStartX = 111;
        g_connStartY = 222;
        std::vector<std::string> originalLog;
        ConnResult original = {};
        ctx.CallOriginal([&] {
            uint8_t* chitin = OriginalBlock(0x2000);
            uint8_t* game = OriginalBlock(kGameSize);
            uint8_t* screen = OriginalBlock(0x1000);
            uint8_t* panel = OriginalBlock(0x40);
            uint8_t* manager = OriginalBlock(0x200);
            uint8_t* single = OriginalBlock(0x500);
            uint8_t* edits[5] = {};
            for (int i = 0; i < 3; i++) {
                edits[i] = OriginalBlock(0x40);
                Write32(edits[i], 0, Ptr32(UiConnEditVtable()));
            }
            static const uint32_t editIds[3] = { 0, 4, 1 };
            for (int i = 0; i < 3; i++) {
                Write32(edits[i], 0xA, editIds[i]);
            }
            Write32(screen, 0, Ptr32(UiConnScreenVtable()));
            Write32(screen, 0x466, 0);
            Write32(screen, 0x49E, 0);
            Write32(screen, 0x4A2, 0);
            Write32(screen, 0x4AA, 0);
            screen[0x497] = 0;
            Write32(chitin, 0x1C54, Ptr32(game));
            Write32(chitin, 0x1C94, Ptr32(single));
            Write32(chitin, 0x952 + 0x1C, 0);
            chitin[0x952 + 0x9C] = arm.alreadyInitialized ? 1 : 0;
            Write32(chitin, 0x952 + 0x67A, 0);
            Write32(chitin, 0x952 + 0x680, 0);
            Write32(chitin, 0x952 + 0x6F8, 0);
            Write32(chitin, 0x952 + 0x104C - 0x952, 0x77);
            uint32_t emptyPtr = 0;
            std::memcpy(&emptyPtr, reinterpret_cast<void*>(0x8C1758), 4);
            Write32(chitin, 0x952 + 0x67C, emptyPtr);
            Write32(chitin, 0x952 + 0x682, emptyPtr);
            Write32(chitin, 0x952 + 0x6FE, emptyPtr);
            Write32(chitin, 0x104C, 0x77);
            Write32(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0,
                Ptr32(chitin));
            Write32(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitin));
            g_connPanel = panel;
            g_connManager = manager;
            g_connSettings = game + 0x1BB2;
            g_connSinglePlayer = single;
            for (int i = 0; i < 3; i++) {
                g_connEdits[i] = Ptr32(edits[i]);
            }
            g_uiOurs = false;
            g_uiLog.clear();
            PatchSet patches;
            patches.add(kOrigSingleLockCtor,
                reinterpret_cast<const void*>(&UiConnSingleLockCtorStub));
            patches.add(kOrigSingleLockLock,
                reinterpret_cast<const void*>(&UiConnSingleLockLockStub));
            patches.add(kOrigSingleLockUnlock,
                reinterpret_cast<const void*>(&UiConnSingleLockUnlockStub));
            patches.add(kOrigGetPanel,
                reinterpret_cast<const void*>(&UiConnGetPanelStub));
            patches.add(kOrigGetControl,
                reinterpret_cast<const void*>(&UiConnGetControlStub));
            patches.add(kOrigNetInit,
                reinterpret_cast<const void*>(&UiConnInitStub));
            patches.add(kOrigNetGetProviderType,
                reinterpret_cast<const void*>(&UiConnGetProviderTypeStub));
            patches.add(kOrigNetSetMaxPlayers,
                reinterpret_cast<const void*>(&UiConnSetMaxPlayersStub));
            patches.add(kOrigNetSetApplication,
                reinterpret_cast<const void*>(&UiConnSetApplicationStub));
            patches.add(kOrigNetHostNewSession,
                reinterpret_cast<const void*>(&UiConnHostStub));
            patches.add(kOrigNetCreatePlayer,
                reinterpret_cast<const void*>(&UiConnCreatePlayerStub));
            patches.add(kOrigNetCloseSession,
                reinterpret_cast<const void*>(&UiConnCloseSessionStub));
            patches.add(kOrigSettingsInit,
                reinterpret_cast<const void*>(&UiConnSettingsInitStub));
            patches.add(kOrigSettingsCharControlled,
                reinterpret_cast<const void*>(&UiConnCharControlledStub));
            patches.add(kOrigSettingsPlayerReady,
                reinterpret_cast<const void*>(&UiConnPlayerReadyStub));
            patches.add(kOrigSettingsCreationLocation,
                reinterpret_cast<const void*>(&UiConnCreationLocationStub));
            patches.add(kOrigSettingsArbitration,
                reinterpret_cast<const void*>(&UiConnArbitrationStub));
            patches.add(kOrigGetStartArea,
                reinterpret_cast<const void*>(&UiConnGetStartAreaStub));
            patches.add(kOrigGetStartPoint,
                reinterpret_cast<const void*>(&UiConnGetStartPointStub));
            patches.add(kOrigNewGame,
                reinterpret_cast<const void*>(&UiConnNewGameStub));
            patches.add(kOrigLoadPermissions,
                reinterpret_cast<const void*>(&UiConnLoadPermissionsStub));
            patches.add(kOrigSummonPopupConn,
                reinterpret_cast<const void*>(&UiConnSummonPopupStub));
            patches.add(kOrigDismissPopupConn,
                reinterpret_cast<const void*>(&UiConnDismissPopupStub));
            patches.add(kOrigStartSinglePlayer,
                reinterpret_cast<const void*>(&UiConnStartSinglePlayerStub));
            reinterpret_cast<void(__fastcall*)(void*, void*)>(0x5FD0A0)(screen,
                nullptr);
            original = ReadConnResultOriginal(screen, chitin, single);
            originalLog = g_uiLog;
        });

        auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
        auto* screen = reinterpret_cast<CScreenConnection*>(
            new uint8_t[sizeof(CScreenConnection)]());
        auto* single = reinterpret_cast<CScreenSinglePlayer*>(
            new uint8_t[sizeof(CScreenSinglePlayer)]());
        auto* panel = reinterpret_cast<uint8_t*>(new uint8_t[0x200]());
        uint8_t* edits[5] = {};
        for (int i = 0; i < 3; i++) {
            edits[i] = new uint8_t[0x40]();
            Write32(edits[i], 0, Ptr32(UiConnEditVtable()));
        }
        static const uint32_t editIds[3] = { 0, 4, 1 };
        for (int i = 0; i < 3; i++) {
            Write32(edits[i], 0xA, editIds[i]);
        }
        Write32(reinterpret_cast<uint8_t*>(screen), 0,
            Ptr32(UiConnScreenVtable()));
        new (&screen->m_cUIManager.field_36) CCriticalSection();
        screen->m_nProtocol = 0;
        screen->m_nErrorState = 0;
        screen->m_strErrorText = 0;
        screen->m_strErrorButtonText[0] = 0;
        screen->m_bEliminateInitialize = FALSE;
        screen->m_bEMSwapped = FALSE;
        screen->m_bEMValue = FALSE;
        screen->m_bEMWaiting = FALSE;
        screen->m_nEMEvent = 0;
        screen->m_nEMEventStage = 0;
        chitin->m_pObjectGame = game;
        chitin->m_pEngineSinglePlayer = single;
        single->field_45C = 0;
        CNetwork& net = chitin->cNetwork;
        net.m_nServiceProvider = 0;
        net.m_bConnectionInitialized = arm.alreadyInitialized ? TRUE : FALSE;
        net.m_bSessionNameToMake = FALSE;
        net.m_bSessionPasswordEnabled = FALSE;
        net.m_bPlayerNameToMake = FALSE;
        net.m_idLocalPlayer = 0x77;
        new (&net.m_sSessionNameToMake) CString();
        new (&net.m_sSessionPassword) CString();
        new (&net.m_sLocalPlayerName) CString();
        g_pBaldurChitin = chitin;
        g_pChitin = reinterpret_cast<CChitin*>(chitin);
        g_connPanel = panel;
        g_connManager = reinterpret_cast<uint8_t*>(&screen->m_cUIManager);
        g_connSettings = reinterpret_cast<uint8_t*>(&game->m_multiplayerSettings);
        g_connSinglePlayer = single;
        for (int i = 0; i < 3; i++) {
            g_connEdits[i] = Ptr32(edits[i]);
        }
        g_uiOurs = true;
        g_uiLog.clear();
        PatchSet patches;
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetPanel)),
            reinterpret_cast<const void*>(&UiConnGetPanelStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeGetControl)),
            reinterpret_cast<const void*>(&UiConnGetControlStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeConnInit)),
            reinterpret_cast<const void*>(&UiConnInitStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnGetProviderType)),
            reinterpret_cast<const void*>(&UiConnGetProviderTypeStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnSetMaxPlayers)),
            reinterpret_cast<const void*>(&UiConnSetMaxPlayersStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnSetApplication)),
            reinterpret_cast<const void*>(&UiConnSetApplicationStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeConnHost)),
            reinterpret_cast<const void*>(&UiConnHostStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeConnCreate)),
            reinterpret_cast<const void*>(&UiConnCreatePlayerStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeConnClose)),
            reinterpret_cast<const void*>(&UiConnCloseSessionStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnSettingsInit)),
            reinterpret_cast<const void*>(&UiConnSettingsInitStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnCharControlled)),
            reinterpret_cast<const void*>(&UiConnCharControlledStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnPlayerReady)),
            reinterpret_cast<const void*>(&UiConnPlayerReadyStub));
        const uintptr_t creationAddr = UiMemberFnAddress(&CMultiplayerSettings::SetCharacterCreationLocation);
        if (creationAddr != 0) {
            patches.add(creationAddr,
                reinterpret_cast<const void*>(&UiConnCreationLocationStub));
        }
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnArbitration)),
            reinterpret_cast<const void*>(&UiConnArbitrationStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnGetStartArea)),
            reinterpret_cast<const void*>(&UiConnGetStartAreaStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnGetStartPoint)),
            reinterpret_cast<const void*>(&UiConnGetStartPointStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(&ProbeConnNewGame)),
            reinterpret_cast<const void*>(&UiConnNewGameStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnLoadPermissions)),
            reinterpret_cast<const void*>(&UiConnLoadPermissionsStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnSummonPopup)),
            reinterpret_cast<const void*>(&UiConnSummonPopupStub));
        patches.add(
            UiOurAddress(reinterpret_cast<const void*>(&ProbeConnDismissPopup)),
            reinterpret_cast<const void*>(&UiConnDismissPopupStub));
        patches.add(UiOurAddress(reinterpret_cast<const void*>(
                        &ProbeConnStartSinglePlayer)),
            reinterpret_cast<const void*>(&UiConnStartSinglePlayerStub));
        screen->OnNewGameButtonClick();
        const ConnResult ours = ReadConnResultOurs(screen, chitin, single);
        const std::vector<std::string> oursLog = g_uiLog;
        g_pBaldurChitin = nullptr;
        g_pChitin = nullptr;
        g_uiOurs = false;
        ctx.CountInputs(1);
        CompareConnResult(ctx, original, ours);
        UiCompareLog(ctx, originalLog, oursLog);
    }
}

// -- The rows this file does not case --------------------------------------
//
// Each entry below is a row from the survey's batch 2 that a fixture cannot
// decide yet. The reasons are the ones the fixture work found; they are listed
// as pending cases so the report carries them next to the cases that do run.

} // namespace

ORACLE_CASE("ui/inventory_viewable", CheckMultiPlayerViewableCase);
ORACLE_CASE("ui/inventory_portrait_at", GetPortraitByPositionCase);
ORACLE_CASE("ui/inventory_char_range", IsCharacterInRangeCase);
ORACLE_CASE("ui/inventory_main_panel_enable", EnableMainPanelCase);
ORACLE_CASE("ui/inventory_ctor", InventoryCtorCase);
ORACLE_CASE("ui/save_ctor", SaveCtorCase);
ORACLE_CASE("ui/inventory_cursor_shape", CursorShapeCase);
ORACLE_CASE("ui/inventory_flush_piles", FlushGroundPilesCase);
ORACLE_CASE("ui/inventory_abilities_button", AbilitiesButtonCase);
ORACLE_CASE("ui/inventory_use_button", UseButtonCase);
ORACLE_CASE("ui/inventory_error_button", ErrorButtonCase);
ORACLE_CASE("ui/inventory_button_item_info", MapButtonIdToItemInfoCase);
ORACLE_CASE("ui/inventory_requester_panel", UpdateRequesterPanelCase);
ORACLE_CASE("ui/chapter_reset_main_panel", ChapterResetMainPanelCase);
ORACLE_CASE("ui/connection_new_game", ConnectionNewGameCase);
