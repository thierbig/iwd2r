// The thirteen small world-object bodies of issue #338 batch 5: the
// CGameContainer/CGameDoor/CGameStatic/CGameText/CGameTiledObject/
// CGameTrigger helpers that are neither RemoveFromArea nor a constructor.
//
// Rows:
//   0x45FE90 CGameContainer::SetScriptRes
//   0x47D820 CGameContainer::AIUpdate
//   0x481780 CGameContainer::SetDrawPoly
//   0x4817F0 CGameContainer::FindItemSlot
//   0x481830 CGameContainer::CountItem
//   0x487460 CGameDoor::AIUpdate
//   0x48B350 CGameDoor::SetDrawPoly
//   0x4CA840 CGameStatic::DoAIUpdate
//   0x4CA8D0 CGameStatic::AIUpdate
//   0x4CB720 CGameText::AIUpdate
//   0x4CC890 CGameTiledObject::ToggleState
//   0x4CD630 CGameTrigger::AIUpdate
//   0x4D0230 CGameTrigger::SetDrawPoly
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses. The
// fixtures follow world_remove_from_area.cpp: original objects are zeroed
// blocks from the original's operator new (0x7FC95B) with their vtable
// pointer (when the body dispatches virtually) pointed at a fake table, and
// our objects are zeroed storage of the real class size with the same named
// members set. Every original and ours-side callee the bodies own is
// entry-patched to a recording stub; the surviving state is compared as
// named fields/log lines.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CGameDoor.h"
#include "CGameObject.h"
#include "CGameStatic.h"
#include "CGameText.h"
#include "CGameTiledObject.h"
#include "CGameTrigger.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CMessage.h"
#include "CNetwork.h"
#include "CResCell.h"
#include "CSearchBitmap.h"
#include "CTimerWorld.h"
#include "CVidCell.h"
#include "CVidFont.h"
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
#include <type_traits>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);

constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kOriginalCString = 0x7FCC88;

constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;

// CBaldurChitin / CChitin / CInfGame exe offsets.
constexpr size_t kChitinSize = 0x5000;
constexpr size_t kChitinObjectGame = 0x1C54;
constexpr size_t kChitinNetwork = 0x952;
constexpr size_t kNetServiceProvider = 0x1C;
constexpr size_t kNetIsHost = 0x6E1;
constexpr size_t kBaldurMessage = 0x4888;
constexpr size_t kBaldurMessageInSetDrawPoly = 0xF6;
constexpr size_t kMessageHandler = 0x4980;
constexpr size_t kGameSize = 0x5000;
constexpr size_t kGameWorldTime = 0x1B78;
constexpr size_t kGameTimeStop = 0x4B40;
constexpr size_t kGameTimeStopCaster = 0x4B44;

// Row addresses.
constexpr uintptr_t kSetScriptRes = 0x45FE90;
constexpr uintptr_t kContainerAIUpdate = 0x47D820;
constexpr uintptr_t kContainerSetDrawPoly = 0x481780;
constexpr uintptr_t kFindItemSlot = 0x4817F0;
constexpr uintptr_t kCountItem = 0x481830;
constexpr uintptr_t kDoorAIUpdate = 0x487460;
constexpr uintptr_t kDoorSetDrawPoly = 0x48B350;
constexpr uintptr_t kStaticDoAIUpdate = 0x4CA840;
constexpr uintptr_t kStaticAIUpdate = 0x4CA8D0;
constexpr uintptr_t kTextAIUpdate = 0x4CB720;
constexpr uintptr_t kToggleState = 0x4CC890;
constexpr uintptr_t kTriggerAIUpdate = 0x4CD630;
constexpr uintptr_t kTriggerSetDrawPoly = 0x4D0230;

// Callee addresses on the original side.
constexpr uintptr_t kOriginalAddMessage = 0x4F7500;
constexpr uintptr_t kOriginalSetColor = 0x7930F0;
constexpr uintptr_t kOriginalGetMaxStackable = 0x4E9EB0;
constexpr uintptr_t kOriginalGetUsageCount = 0x4E84B0;
constexpr uintptr_t kOriginalRemoveDoor = 0x548F30;
constexpr uintptr_t kOriginalAddDoor = 0x548EE0;

// Original object member offsets.
constexpr size_t kObjId = 0x5C;
constexpr size_t kObjAISpeed = 0x6A;
constexpr size_t kObjArea = 0x12;
constexpr size_t kContainerScriptRes = 0x864;
constexpr size_t kContainerDeleteMe = 0x863;
constexpr size_t kContainerDrawPoly = 0x8D0;
constexpr size_t kContainerListHead = 0x5B2; // m_lstItems (0x5AE) + head (4)
constexpr size_t kListNodeNext = 0x0;
constexpr size_t kListNodePrev = 0x4;
constexpr size_t kListNodeData = 0x8;
constexpr size_t kNodeSize = 0x10;
constexpr size_t kItemResRef = 0xC;
constexpr size_t kDoorDrawPoly = 0x664;
constexpr size_t kDoorFlags = 0x5C4;
constexpr size_t kDoorTrapActivated = 0x64C;
constexpr size_t kDoorTrapDetected = 0x64E;
constexpr size_t kDoorAICounter = 0x70A;
constexpr size_t kTriggerDrawPoly = 0x626;
constexpr size_t kStaticTimeOfDay = 0x92;
constexpr size_t kStaticFlags = 0xA2;
constexpr size_t kStaticVidCell = 0xBA;
constexpr size_t kTextDuration = 0x648;
constexpr size_t kTextBeginFade = 0x64C;
constexpr size_t kTextVidCell = 0x6E;
constexpr size_t kTextViewRes = 0x116; // m_vidCell.pRes
constexpr size_t kTextFont = 0x148;
constexpr size_t kTiledFlags = 0x5A0;
constexpr size_t kTiledPrimary = 0x5A4;
constexpr size_t kTiledPrimaryN = 0x5A8;
constexpr size_t kTiledSecondary = 0x5AA;
constexpr size_t kTiledSecondaryN = 0x5AE;
constexpr size_t kTiledAIState = 0x5B8;
constexpr size_t kAreaSearch = 0x76C;

// Fake vtable layout: up to CGameAIBase slot 0x8C (ProcessAI).
constexpr size_t kVtableSlots = 0x90 / 4;
constexpr size_t kSlotRemoveFromArea = 0x48 / 4;
constexpr size_t kSlotProcessAI = 0x8C / 4;

void* g_originalVtable[kVtableSlots];
void* g_ourVtable[kVtableSlots];
void* g_frameVtable[1];

std::vector<std::string> g_log;
const void* g_expectedObject = nullptr;
const void* g_expectedHandler = nullptr;
const void* g_expectedVidCell = nullptr;
const void* g_expectedFont = nullptr;
const void* g_expectedSearch = nullptr;
const void* g_primaryPtr = nullptr;
const void* g_secondaryPtr = nullptr;
int g_messageMode = 0; // 0 SetDrawPoly, 1 DoorStatus
volatile int g_probeSink = 0;

struct StackEntry {
    const void* item;
    uint16_t maxStack;
    uint16_t usage;
    int index;
};
std::vector<StackEntry> g_stackEntries;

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

template <class T>
void AddField(std::string& text, const char* name, T value)
{
    char buffer[160];
    if constexpr (std::is_signed_v<T>) {
        std::snprintf(buffer, sizeof(buffer), "%s=%lld", name, static_cast<long long>(value));
    } else {
        std::snprintf(buffer, sizeof(buffer), "%s=%llu (0x%llX)", name, static_cast<unsigned long long>(value),
            static_cast<unsigned long long>(value));
    }
    if (!text.empty()) {
        text += " ";
    }
    text += buffer;
}

std::string HexName(const uint8_t* bytes, size_t size)
{
    std::string text;
    char part[4];
    for (size_t i = 0; i < size; ++i) {
        std::snprintf(part, sizeof(part), "%02X", static_cast<unsigned>(bytes[i]));
        text += part;
    }
    return text;
}

std::string UpperName(const std::string& text)
{
    std::string out = text;
    for (char& c : out) {
        if (c >= 'a' && c <= 'z') {
            c = static_cast<char>(c - 'a' + 'A');
        }
    }
    return out;
}

void NameBytes(uint8_t* at, const std::string& name)
{
    std::memset(at, 0, 8);
    const std::string upper = UpperName(name);
    const size_t n = upper.size() < 8 ? upper.size() : 8;
    std::memcpy(at, upper.data(), n);
}

std::string KindName(const void* p)
{
    if (p == nullptr) {
        return "null";
    }
    if (p == g_primaryPtr) {
        return "primary";
    }
    if (p == g_secondaryPtr) {
        return "secondary";
    }
    return "other";
}

std::string SelfOk(const void* self, const void* expected)
{
    return self == expected ? "ok" : "bad";
}

// ---------------------------------------------------------------------------
// Stubs

void __fastcall TrapStub(void* self, void* edx)
{
    (void)self;
    (void)edx;
    Log("unexpected virtual");
}

void __fastcall RemoveFromAreaStub(void* self, void* edx)
{
    (void)edx;
    Log(std::string("remove self=") + SelfOk(self, g_expectedObject));
}

void __fastcall ProcessAIStub(void* self, void* edx)
{
    (void)edx;
    Log(std::string("process self=") + SelfOk(self, g_expectedObject));
}

BOOL __fastcall FrameAdvanceStub(void* self, void* edx)
{
    (void)edx;
    Log(std::string("advance self=") + SelfOk(self, g_expectedVidCell));
    return TRUE;
}

SHORT __fastcall AddMessageStub(void* self, void* edx, CMessage* message, BOOL force)
{
    (void)edx;
    const uint8_t* at = reinterpret_cast<const uint8_t*>(message);
    char buffer[320];
    if (g_messageMode == 0) {
        std::snprintf(buffer, sizeof(buffer),
            "addmsg self=%s msg=%s source=%ld target=%ld time=%d force=%d",
            SelfOk(self, g_expectedHandler).c_str(), message != nullptr ? "set" : "null",
            static_cast<long>(Get<int32_t>(at, 0x8)), static_cast<long>(Get<int32_t>(at, 0x4)),
            static_cast<int>(Get<int16_t>(at, 0xC)), static_cast<int>(force));
    } else {
        std::snprintf(buffer, sizeof(buffer),
            "addmsg self=%s msg=%s source=%ld target=%ld flags=0x%08lX trapDetected=%u trapActivated=%u "
            "open=%u force=%d",
            SelfOk(self, g_expectedHandler).c_str(), message != nullptr ? "set" : "null",
            static_cast<long>(Get<int32_t>(at, 0x8)), static_cast<long>(Get<int32_t>(at, 0x4)),
            static_cast<unsigned long>(Get<uint32_t>(at, 0xC)), static_cast<unsigned>(Get<uint16_t>(at, 0x10)),
            static_cast<unsigned>(Get<uint16_t>(at, 0x12)), static_cast<unsigned>(at[0x14]),
            static_cast<int>(force));
    }
    Log(buffer);
    return 0;
}

void __fastcall SetColorStub(void* self, void* edx, uint32_t foreground, uint32_t background, BOOL force)
{
    (void)edx;
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "setcolor self=%s fg=0x%06lX bg=0x%06lX force=%d",
        SelfOk(self, g_expectedFont).c_str(), static_cast<unsigned long>(foreground),
        static_cast<unsigned long>(background), static_cast<int>(force));
    Log(buffer);
}

const StackEntry* FindStackEntry(const void* item)
{
    for (const StackEntry& entry : g_stackEntries) {
        if (entry.item == item) {
            return &entry;
        }
    }
    return nullptr;
}

WORD __fastcall MaxStackStub(void* self, void* edx)
{
    (void)edx;
    const StackEntry* entry = FindStackEntry(self);
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "maxstack item=%d val=%u", entry != nullptr ? entry->index : -1,
        entry != nullptr ? static_cast<unsigned>(entry->maxStack) : 0u);
    Log(buffer);
    return entry != nullptr ? entry->maxStack : 0;
}

WORD __fastcall UsageStub(void* self, void* edx, INT ability)
{
    (void)edx;
    const StackEntry* entry = FindStackEntry(self);
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "usage item=%d ability=%d val=%u", entry != nullptr ? entry->index : -1,
        static_cast<int>(ability), entry != nullptr ? static_cast<unsigned>(entry->usage) : 0u);
    Log(buffer);
    return entry != nullptr ? entry->usage : 0;
}

void __fastcall RemoveDoorStub(void* self, void* edx, CPoint* points, USHORT count)
{
    (void)edx;
    char buffer[200];
    std::snprintf(buffer, sizeof(buffer), "removedoor self=%s points=%s n=%u",
        SelfOk(self, g_expectedSearch).c_str(), KindName(points).c_str(), static_cast<unsigned>(count));
    Log(buffer);
}

void __fastcall AddDoorStub(void* self, void* edx, CPoint* points, USHORT count, BOOL opaque)
{
    (void)edx;
    char buffer[224];
    std::snprintf(buffer, sizeof(buffer), "adddoor self=%s points=%s n=%u opaque=%d",
        SelfOk(self, g_expectedSearch).c_str(), KindName(points).c_str(), static_cast<unsigned>(count),
        static_cast<int>(opaque));
    Log(buffer);
}

// Probes: a never-called free function whose first E8 names our callee.
__declspec(noinline) SHORT ProbeAddMessage(CMessageHandler* self, CMessage* message, BOOL force)
{
    const SHORT rc = self->AddMessage(message, force);
    g_probeSink = rc;
    return rc;
}

__declspec(noinline) void ProbeSetColor(CVidFont* self, COLORREF foreground, COLORREF background, BOOL force)
{
    self->SetColor(foreground, background, force);
    g_probeSink = 1;
}

__declspec(noinline) WORD ProbeGetMaxStackable(CItem* self)
{
    const WORD value = self->GetMaxStackable();
    g_probeSink = value;
    return value;
}

__declspec(noinline) WORD ProbeGetUsageCount(CItem* self, INT ability)
{
    const WORD value = self->GetUsageCount(ability);
    g_probeSink = value;
    return value;
}

__declspec(noinline) void ProbeRemoveDoor(CSearchBitmap* self, CPoint* points, USHORT count)
{
    self->RemoveDoor(points, count);
    g_probeSink = 1;
}

__declspec(noinline) void ProbeAddDoor(CSearchBitmap* self, CPoint* points, USHORT count, BOOL opaque)
{
    self->AddDoor(points, count, opaque);
    g_probeSink = 1;
}

struct OurAddresses {
    uintptr_t addMessage;
    uintptr_t setColor;
    uintptr_t getMaxStackable;
    uintptr_t getUsageCount;
    uintptr_t removeDoor;
    uintptr_t addDoor;
};

const OurAddresses& GetOurAddresses()
{
    static const OurAddresses addresses = [] {
        OurAddresses a {};
        a.addMessage = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeAddMessage));
        a.setColor = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeSetColor));
        a.getMaxStackable = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeGetMaxStackable));
        a.getUsageCount = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeGetUsageCount));
        a.removeDoor = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeRemoveDoor));
        a.addDoor = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeAddDoor));
        if (a.addMessage == 0 || a.setColor == 0 || a.getMaxStackable == 0 || a.getUsageCount == 0
            || a.removeDoor == 0 || a.addDoor == 0) {
            throw std::runtime_error("world_objects_misc: could not resolve our hook addresses");
        }
        return a;
    }();
    return addresses;
}

struct GlobalsRestore {
    CBaldurChitin* baldur = g_pBaldurChitin;
    CChitin* chitin = g_pChitin;
    ~GlobalsRestore()
    {
        g_pBaldurChitin = baldur;
        g_pChitin = chitin;
    }
};

struct OriginalGlobals {
    uint32_t chitin = 0;
    uint32_t baldur = 0;
    bool installed = false;

    void Install(uint8_t* chitinBlock)
    {
        chitin = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalChitin), 0);
        baldur = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalBaldurChitin), 0);
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitinBlock));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, Ptr32(chitinBlock));
        installed = true;
    }
    void Restore()
    {
        if (!installed) {
            return;
        }
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, chitin);
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, baldur);
        installed = false;
    }
    ~OriginalGlobals() { Restore(); }
};

// g_pBaldurChitin block on our side. Zeroed storage with no constructor (the
// functions read plain fields only).
uint8_t* NewOurChitin(CBaldurChitin*& out)
{
    auto* storage = new uint8_t[sizeof(CBaldurChitin)]();
    out = reinterpret_cast<CBaldurChitin*>(storage);
    g_pBaldurChitin = out;
    g_pChitin = reinterpret_cast<CChitin*>(out);
    return storage;
}

std::string JoinOutcome(const std::vector<std::string>& log, const std::string& fields)
{
    return "[" + Join(log) + "] " + fields;
}

// ---------------------------------------------------------------------------
// 0x45FE90 CGameContainer::SetScriptRes

using SetScriptResFn = void(__fastcall*)(void* self, void* edx, uint32_t cstringData);

void SetScriptResCase(CaseContext& ctx)
{
    struct Input {
        std::string name;
        std::string text;
    };
    std::vector<Input> inputs;
    const char* texts[] = { "", "A", "ABCDEFG", "ABCDEFGH", "ABCDEFGHI", "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "lower cas", "AB\\CD/EF" };
    for (const char* text : texts) {
        Input in;
        in.text = text;
        in.name = "text \"" + in.text + "\"";
        inputs.push_back(in);
    }

    for (const Input& in : inputs) {
        ctx.SetInputs(in.name);
        std::string originalState;
        ctx.CallOriginal([&] {
            uint8_t* object = OriginalBlock(0x1000);
            std::memset(object + kContainerScriptRes, 0xAA, 8);
            uint8_t* cs = OriginalBlock(4);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(cs, nullptr, in.text.c_str());
            const uint32_t data = Get<uint32_t>(cs, 0);
            reinterpret_cast<SetScriptResFn>(kSetScriptRes)(object, nullptr, data);
            originalState = "scriptRes=" + HexName(object + kContainerScriptRes, 8);
        });

        auto* storage = new uint8_t[sizeof(CGameContainer)]();
        auto* container = reinterpret_cast<CGameContainer*>(storage);
        std::memset(&container->m_scriptRes, 0xAA, 8);
        container->SetScriptRes(CString(in.text.c_str()));
        const std::string oursState = "scriptRes=" + HexName(container->m_scriptRes, 8);
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalState, oursState);
    }
}

// ---------------------------------------------------------------------------
// Fake vtable setup (shared by the AIUpdate / text rows).

void EnsureVtables()
{
    static bool initialized = false;
    if (initialized) {
        return;
    }
    for (size_t i = 0; i < kVtableSlots; ++i) {
        g_originalVtable[i] = reinterpret_cast<void*>(&TrapStub);
        g_ourVtable[i] = reinterpret_cast<void*>(&TrapStub);
    }
    g_originalVtable[kSlotRemoveFromArea] = reinterpret_cast<void*>(&RemoveFromAreaStub);
    g_ourVtable[kSlotRemoveFromArea] = reinterpret_cast<void*>(&RemoveFromAreaStub);
    g_originalVtable[kSlotProcessAI] = reinterpret_cast<void*>(&ProcessAIStub);
    g_ourVtable[kSlotProcessAI] = reinterpret_cast<void*>(&ProcessAIStub);
    g_frameVtable[0] = reinterpret_cast<void*>(&FrameAdvanceStub);
    initialized = true;
}

// ---------------------------------------------------------------------------
// 0x47D820 CGameContainer::AIUpdate

using AIUpdateFn = void(__fastcall*)(void* self, void* edx);

void ContainerAIUpdateCase(CaseContext& ctx)
{
    EnsureVtables();
    struct Input {
        uint8_t deleteMe;
        int16_t drawPoly;
        std::string name;
    };
    std::vector<Input> inputs;
    const int16_t draws[] = { 0, 1, 5, -1, -32768, 32767 };
    for (const uint8_t deleteMe : { uint8_t { 0 }, uint8_t { 1 }, uint8_t { 0xFF } }) {
        for (const int16_t draw : draws) {
            Input in;
            in.deleteMe = deleteMe;
            in.drawPoly = draw;
            char buf[80];
            std::snprintf(buf, sizeof(buf), "deleteMe=%u drawPoly=%d", static_cast<unsigned>(deleteMe),
                static_cast<int>(draw));
            in.name = buf;
            inputs.push_back(in);
        }
    }

    for (const Input& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        std::string originalState;
        ctx.CallOriginal([&] {
            uint8_t* object = OriginalBlock(0x1000);
            Put<uint32_t>(object, 0, Ptr32(g_originalVtable));
            object[kContainerDeleteMe] = in.deleteMe;
            Put<int16_t>(object, kContainerDrawPoly, in.drawPoly);
            g_expectedObject = object;
            reinterpret_cast<AIUpdateFn>(kContainerAIUpdate)(object, nullptr);
            originalState = " deleteMe=" + std::to_string(static_cast<unsigned>(object[kContainerDeleteMe]))
                + " drawPoly=" + std::to_string(static_cast<int>(Get<int16_t>(object, kContainerDrawPoly)));
        });
        const std::string originalLog = Join(g_log);

        EnsureVtables();
        g_log.clear();
        auto* storage = new uint8_t[sizeof(CGameContainer)]();
        auto* container = reinterpret_cast<CGameContainer*>(storage);
        Put<uint32_t>(storage, 0, Ptr32(g_ourVtable));
        container->m_bDeleteMe = in.deleteMe;
        container->m_drawPoly = in.drawPoly;
        g_expectedObject = container;
        container->CGameContainer::AIUpdate();
        const std::string ourLog = Join(g_log);
        const std::string oursState = " deleteMe=" + std::to_string(static_cast<unsigned>(container->m_bDeleteMe))
            + " drawPoly=" + std::to_string(static_cast<int>(container->m_drawPoly));
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalState, oursState);
    }
}

// ---------------------------------------------------------------------------
// SetDrawPoly: 0x481780 CGameContainer, 0x48B350 CGameDoor, 0x4D0230
// CGameTrigger share one body shape.

enum class DrawPolyRow { Container,
    Door,
    Trigger };

struct DrawPolyInput {
    std::string name;
    int32_t id;
    int16_t drawPoly;
    int16_t time;
    bool guard;
};

std::vector<DrawPolyInput> DrawPolyInputs()
{
    std::vector<DrawPolyInput> inputs;
    struct Spec {
        int32_t id;
        int16_t draw;
        int16_t time;
        bool guard;
    };
    const Spec specs[] = {
        { 0, 0, 0, false },
        { 0x1234, 0, 400, false },
        { -7, 400, 400, false },
        { 0x12345678, 50, 400, true },
        { 0x12345678, 50, 400, false },
        { 1, 0, -1, false },
        { 1, -1, 0, false },
        { 1, 32767, -32768, false },
        { 1, -32768, 32767, true },
        { -1, 12345, 12345, false },
        { 2, 12345, 12344, false },
    };
    for (const Spec& spec : specs) {
        DrawPolyInput in;
        in.id = spec.id;
        in.drawPoly = spec.draw;
        in.time = spec.time;
        in.guard = spec.guard;
        char buf[128];
        std::snprintf(buf, sizeof(buf), "id=%ld draw=%d time=%d guard=%d", static_cast<long>(in.id),
            static_cast<int>(in.drawPoly), static_cast<int>(in.time), in.guard ? 1 : 0);
        in.name = buf;
        inputs.push_back(in);
    }
    return inputs;
}

void RunSetDrawPoly(CaseContext& ctx, DrawPolyRow row)
{
    const OurAddresses& addresses = GetOurAddresses();
    const uintptr_t originalFn = row == DrawPolyRow::Container ? kContainerSetDrawPoly
        : row == DrawPolyRow::Door                             ? kDoorSetDrawPoly
                                                               : kTriggerSetDrawPoly;
    const size_t originalOffset = row == DrawPolyRow::Container ? kContainerDrawPoly
        : row == DrawPolyRow::Door                              ? kDoorDrawPoly
                                                                : kTriggerDrawPoly;
    const size_t ourSize = row == DrawPolyRow::Container ? sizeof(CGameContainer)
        : row == DrawPolyRow::Door                       ? sizeof(CGameDoor)
                                                         : sizeof(CGameTrigger);

    GlobalsRestore restore;
    EnsureVtables();
    OriginalGlobals originalGlobals;
    uint8_t* originalChitin = nullptr;
    uint8_t* ourChitinStorage = nullptr;
    CBaldurChitin* ourChitin = nullptr;

    ctx.SetInputs("allocate chitin fixtures");
    ctx.CallOriginal([&] { originalChitin = OriginalBlock(kChitinSize); });
    originalGlobals.Install(originalChitin);
    ourChitinStorage = NewOurChitin(ourChitin);
    const void* originalHandler = originalChitin + kMessageHandler;
    const void* ourHandler = &ourChitin->m_cMessageHandler;

    for (const DrawPolyInput& in : DrawPolyInputs()) {
        ctx.SetInputs(in.name);
        g_messageMode = 0;
        g_log.clear();
        std::string originalState;
        ctx.CallOriginal([&] {
            originalChitin[kBaldurMessage + kBaldurMessageInSetDrawPoly] = in.guard ? 1 : 0;
            uint8_t* object = OriginalBlock(0x1000);
            Put<int32_t>(object, kObjId, in.id);
            Put<int16_t>(object, originalOffset, in.drawPoly);
            g_expectedHandler = originalHandler;
            {
                oracle_test::EntryPatch patch(kOriginalAddMessage, reinterpret_cast<const void*>(&AddMessageStub));
                reinterpret_cast<void(__fastcall*)(void*, void*, int16_t)>(originalFn)(
                    object, nullptr, in.time);
            }
            originalState = std::string("guard=") + std::to_string(static_cast<unsigned>(originalChitin[kBaldurMessage + kBaldurMessageInSetDrawPoly]))
                + " stored=" + std::to_string(static_cast<int>(Get<int16_t>(object, originalOffset)));
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        ourChitin->m_cBaldurMessage.m_bInMessageSetDrawPoly = in.guard ? 1 : 0;
        g_expectedHandler = ourHandler;
        auto* storage = new uint8_t[ourSize]();
        Put<uint32_t>(storage, 0, Ptr32(g_ourVtable));
        int16_t stored = 0;
        {
            oracle_test::EntryPatch patch(addresses.addMessage,
                reinterpret_cast<const void*>(&AddMessageStub));
            if (row == DrawPolyRow::Container) {
                auto* object = reinterpret_cast<CGameContainer*>(storage);
                object->m_id = in.id;
                object->m_drawPoly = in.drawPoly;
                object->CGameContainer::SetDrawPoly(in.time);
                stored = object->m_drawPoly;
            } else if (row == DrawPolyRow::Door) {
                auto* object = reinterpret_cast<CGameDoor*>(storage);
                object->m_id = in.id;
                object->m_drawPoly = in.drawPoly;
                object->CGameDoor::SetDrawPoly(in.time);
                stored = object->m_drawPoly;
            } else {
                auto* object = reinterpret_cast<CGameTrigger*>(storage);
                object->m_id = in.id;
                object->m_drawPoly = in.drawPoly;
                object->CGameTrigger::SetDrawPoly(in.time);
                stored = object->m_drawPoly;
            }
        }
        const std::string ourLog = Join(g_log);
        const std::string oursState = std::string("guard=")
            + std::to_string(static_cast<unsigned>(ourChitin->m_cBaldurMessage.m_bInMessageSetDrawPoly))
            + " stored=" + std::to_string(static_cast<int>(stored));
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalState, oursState);
    }

    originalGlobals.Restore();
    delete[] ourChitinStorage;
    g_pBaldurChitin = restore.baldur;
    g_pChitin = restore.chitin;
}

void ContainerSetDrawPolyCase(CaseContext& ctx) { RunSetDrawPoly(ctx, DrawPolyRow::Container); }
void DoorSetDrawPolyCase(CaseContext& ctx) { RunSetDrawPoly(ctx, DrawPolyRow::Door); }
void TriggerSetDrawPolyCase(CaseContext& ctx) { RunSetDrawPoly(ctx, DrawPolyRow::Trigger); }

// ---------------------------------------------------------------------------
// FindItemSlot 0x4817F0 and CountItem 0x481830.

struct ItemSpec {
    std::string res;
    uint16_t maxStack = 1;
    uint16_t usage = 0;
};

struct ListFixture {
    uint8_t* originalContainer = nullptr;
    std::vector<uint8_t*> originalItems;
    uint8_t* ourContainer = nullptr;
    std::vector<CItem*> ourItems;
};

void BuildOriginalList(ListFixture& f, const std::vector<ItemSpec>& items)
{
    f.originalContainer = OriginalBlock(0x1000);
    uint8_t* list = f.originalContainer + 0x5AE;
    uint8_t* previous = nullptr;
    for (size_t i = 0; i < items.size(); ++i) {
        uint8_t* node = OriginalBlock(kNodeSize);
        uint8_t* item = OriginalBlock(0x100);
        NameBytes(item + kItemResRef, items[i].res);
        f.originalItems.push_back(item);
        Put<uint32_t>(node, kListNodeNext, 0);
        Put<uint32_t>(node, kListNodePrev, Ptr32(previous));
        Put<uint32_t>(node, kListNodeData, Ptr32(item));
        if (previous != nullptr) {
            Put<uint32_t>(previous, kListNodeNext, Ptr32(node));
        } else {
            Put<uint32_t>(list, 4, Ptr32(node));
        }
        previous = node;
    }
    if (previous != nullptr) {
        Put<uint32_t>(list, 8, Ptr32(previous));
    }
    Put<uint32_t>(list, 0xC, static_cast<uint32_t>(items.size()));
}

void BuildOurList(ListFixture& f, const std::vector<ItemSpec>& items)
{
    auto* storage = new uint8_t[sizeof(CGameContainer)]();
    auto* container = reinterpret_cast<CGameContainer*>(storage);
    f.ourContainer = storage;
    for (const ItemSpec& spec : items) {
        auto* itemStorage = new uint8_t[sizeof(CItem)]();
        auto* item = reinterpret_cast<CItem*>(itemStorage);
        item->cResRef = CResRef(spec.res.c_str());
        f.ourItems.push_back(item);
        container->m_lstItems.AddTail(item);
    }
}

void FreeListFixture(ListFixture& f)
{
    if (f.ourContainer != nullptr) {
        auto* container = reinterpret_cast<CGameContainer*>(f.ourContainer);
        // The nodes are linked; clear the list before freeing the storage so
        // the leaked nodes do not keep references (the storage is raw and
        // never destructed, so this is bookkeeping only).
        container->m_lstItems.RemoveAll();
        delete[] f.ourContainer;
        f.ourContainer = nullptr;
    }
    for (CItem* item : f.ourItems) {
        delete[] reinterpret_cast<uint8_t*>(item);
    }
    f.ourItems.clear();
}

struct FindInput {
    std::string name;
    std::vector<ItemSpec> items;
    std::string query;
};

uint8_t* MakeQueryBytes(const std::string& query, uint8_t out[8])
{
    NameBytes(out, query);
    return out;
}

void FindItemSlotCase(CaseContext& ctx)
{
    std::vector<FindInput> inputs;
    auto add = [&](const char* name, std::vector<std::string> resrefs, const char* query) {
        FindInput in;
        in.name = name;
        in.query = query;
        for (const std::string& res : resrefs) {
            ItemSpec spec;
            spec.res = res;
            in.items.push_back(spec);
        }
        inputs.push_back(in);
    };
    add("empty list", {}, "ABC");
    add("one match", { "ABC" }, "ABC");
    add("one miss", { "ABC" }, "XYZ");
    add("three hit first", { "ABC", "DEF", "GHI" }, "ABC");
    add("three hit middle", { "ABC", "DEF", "GHI" }, "DEF");
    add("three hit last", { "ABC", "DEF", "GHI" }, "GHI");
    add("three miss", { "ABC", "DEF", "GHI" }, "ZZZ");
    add("duplicate resrefs", { "ABC", "DEF", "ABC" }, "ABC");
    add("lowercase query", { "ABC", "DEF" }, "def");
    add("lowercase list", { "abc", "def" }, "DEF");
    add("empty resref match", { "", "ABC", "" }, "");
    add("empty query miss", { "ABC", "DEF" }, "");
    add("eight chars", { "12345678", "ABCDEFGH" }, "ABCDEFGH");
    add("overlong query", { "12345678", "ABCDEFGH" }, "ABCDEFGHIJKL");
    add("empty item list followed", { "", "ABC" }, "ABC");

    for (const FindInput& in : inputs) {
        ctx.SetInputs(in.name);
        ListFixture originalFixture;
        ListFixture ourFixture;
        BuildOriginalList(originalFixture, in.items);
        BuildOurList(ourFixture, in.items);

        SHORT originalResult = 0;
        ctx.CallOriginal([&] {
            uint8_t query[8];
            MakeQueryBytes(in.query, query);
            originalResult = reinterpret_cast<SHORT(__fastcall*)(void*, void*, const void*)>(kFindItemSlot)(
                originalFixture.originalContainer, nullptr, query);
        });

        uint8_t query[8];
        MakeQueryBytes(in.query, query);
        const CResRef queryRef(in.query.c_str());
        auto* container = reinterpret_cast<CGameContainer*>(ourFixture.ourContainer);
        const SHORT ourResult = container->CGameContainer::FindItemSlot(queryRef);

        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<int>(originalResult), static_cast<int>(ourResult));

        FreeListFixture(originalFixture);
        FreeListFixture(ourFixture);
    }
}

struct CountInput {
    std::string name;
    std::vector<ItemSpec> items;
    std::string query;
};

void CountItemCase(CaseContext& ctx)
{
    const OurAddresses& addresses = GetOurAddresses();
    std::vector<CountInput> inputs;
    auto add = [&](const char* name, std::vector<ItemSpec> items, const char* query) {
        CountInput in;
        in.name = name;
        in.items = std::move(items);
        in.query = query;
        inputs.push_back(in);
    };
    auto item = [](const char* res, uint16_t maxStack, uint16_t usage) {
        ItemSpec s;
        s.res = res;
        s.maxStack = maxStack;
        s.usage = usage;
        return s;
    };
    add("empty list", {}, "ABC");
    add("single stack", { item("ABC", 5, 3) }, "ABC");
    add("single nonstack", { item("ABC", 1, 99) }, "ABC");
    add("maxstack zero", { item("ABC", 0, 99) }, "ABC");
    add("stack and nonstack", { item("ABC", 10, 4), item("ABC", 1, 9), item("ABC", 2, 7) }, "ABC");
    add("others ignored", { item("DEF", 10, 4), item("ABC", 3, 2), item("XYZ", 2, 1), item("ABC", 1, 8) }, "ABC");
    add("two stacks", { item("ABC", 2, 7), item("ABC", 0xFFFF, 2) }, "ABC");
    add("miss", { item("ABC", 2, 7), item("DEF", 2, 2) }, "ZZZ");
    add("overflow short", { item("ABC", 2, 40000), item("ABC", 2, 40000) }, "ABC");
    add("many", { item("ABC", 2, 1), item("ABC", 2, 2), item("ABC", 2, 3), item("ABC", 2, 4), item("ABC", 2, 5) },
        "ABC");
    add("empty resref", { item("", 2, 5), item("ABC", 2, 1) }, "");

    for (const CountInput& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        ListFixture originalFixture;
        ListFixture ourFixture;
        BuildOriginalList(originalFixture, in.items);
        BuildOurList(ourFixture, in.items);

        g_stackEntries.clear();
        for (size_t i = 0; i < originalFixture.originalItems.size(); ++i) {
            g_stackEntries.push_back(StackEntry { originalFixture.originalItems[i], in.items[i].maxStack,
                in.items[i].usage, static_cast<int>(i) });
        }
        SHORT originalResult = 0;
        ctx.CallOriginal([&] {
            uint8_t query[8];
            MakeQueryBytes(in.query, query);
            oracle_test::EntryPatch maxPatch(kOriginalGetMaxStackable, reinterpret_cast<const void*>(&MaxStackStub));
            oracle_test::EntryPatch usagePatch(kOriginalGetUsageCount, reinterpret_cast<const void*>(&UsageStub));
            originalResult = reinterpret_cast<SHORT(__fastcall*)(void*, void*, const void*)>(kCountItem)(
                originalFixture.originalContainer, nullptr, query);
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        g_stackEntries.clear();
        for (size_t i = 0; i < ourFixture.ourItems.size(); ++i) {
            g_stackEntries.push_back(StackEntry { ourFixture.ourItems[i], in.items[i].maxStack, in.items[i].usage,
                static_cast<int>(i) });
        }
        const CResRef queryRef(in.query.c_str());
        auto* container = reinterpret_cast<CGameContainer*>(ourFixture.ourContainer);
        SHORT ourResult = 0;
        {
            oracle_test::EntryPatch maxPatch(addresses.getMaxStackable,
                reinterpret_cast<const void*>(&MaxStackStub));
            oracle_test::EntryPatch usagePatch(addresses.getUsageCount, reinterpret_cast<const void*>(&UsageStub));
            ourResult = container->CGameContainer::CountItem(queryRef);
        }
        const std::string ourLog = Join(g_log);

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, static_cast<int>(static_cast<uint16_t>(originalResult)),
            static_cast<int>(static_cast<uint16_t>(ourResult)));

        FreeListFixture(originalFixture);
        FreeListFixture(ourFixture);
    }
}

// ---------------------------------------------------------------------------
// 0x487460 CGameDoor::AIUpdate

void DoorAIUpdateCase(CaseContext& ctx)
{
    EnsureVtables();
    const OurAddresses& addresses = GetOurAddresses();
    struct Input {
        std::string name;
        int32_t provider;
        uint8_t hosting;
        int32_t counter;
        int16_t drawPoly;
        int32_t id;
        uint32_t flags;
        uint16_t trapActivated;
        uint16_t trapDetected;
    };
    std::vector<Input> inputs;
    auto add = [&](const char* name, int32_t provider, uint8_t hosting, int32_t counter, int16_t drawPoly,
                   int32_t id, uint32_t flags, uint16_t trapActivated, uint16_t trapDetected) {
        Input in;
        in.name = name;
        in.provider = provider;
        in.hosting = hosting;
        in.counter = counter;
        in.drawPoly = drawPoly;
        in.id = id;
        in.flags = flags;
        in.trapActivated = trapActivated;
        in.trapDetected = trapDetected;
        inputs.push_back(in);
    };
    add("single provider null", 0, 1, 225, 5, 0x1234, 0x3, 1, 2);
    add("hosting zero provider", 1, 0, 225, 5, 0x1234, 0x3, 1, 2);
    add("hosting two provider", 1, 2, 225, 5, 0x1234, 0x3, 1, 2);
    add("provider minus one hosting", -1, 1, 225, 5, 0x1234, 0x3, 1, 2);
    add("counter 224", 1, 1, 224, 5, 0x1234, 0x3, 1, 2);
    add("counter 225", 1, 1, 225, 5, 0x1234, 0x3, 1, 2);
    add("counter 226", 1, 1, 226, 5, 0x1234, 0x3, 1, 2);
    add("counter zero", 1, 1, 0, 5, 0x1234, 0x3, 1, 2);
    add("counter minus one", 1, 1, -1, 5, 0x1234, 0x3, 1, 2);
    add("counter max", 1, 1, 0x7FFFFFFF, 5, 0x1234, 0x3, 1, 2);
    add("draw one", 1, 1, 224, 1, -5, 0xFFFFFFF0u, 0xFFFF, 0);
    add("draw zero", 1, 1, 224, 0, -5, 0xFFFFFFF0u, 0xFFFF, 0);
    add("draw minus one", 1, 1, 224, -1, -5, 0xFFFFFFF0u, 0xFFFF, 0);
    add("draw 32767", 1, 1, 225, 32767, 0, 0, 0, 0);

    GlobalsRestore restore;
    OriginalGlobals originalGlobals;
    uint8_t* originalChitin = nullptr;
    ctx.SetInputs("allocate chitin fixtures");
    ctx.CallOriginal([&] { originalChitin = OriginalBlock(kChitinSize); });
    originalGlobals.Install(originalChitin);
    CBaldurChitin* ourChitin = nullptr;
    uint8_t* ourChitinStorage = NewOurChitin(ourChitin);
    const void* originalHandler = originalChitin + kMessageHandler;
    const void* ourHandler = &ourChitin->m_cMessageHandler;

    for (const Input& in : inputs) {
        ctx.SetInputs(in.name);
        g_messageMode = 1;
        g_log.clear();
        std::string originalState;
        ctx.CallOriginal([&] {
            Put<int32_t>(originalChitin, kChitinNetwork + kNetServiceProvider, in.provider);
            originalChitin[kChitinNetwork + kNetIsHost] = in.hosting;
            uint8_t* object = OriginalBlock(0x1000);
            Put<uint32_t>(object, 0, Ptr32(g_originalVtable));
            Put<int32_t>(object, kObjId, in.id);
            Put<int16_t>(object, kDoorDrawPoly, in.drawPoly);
            Put<int32_t>(object, kDoorAICounter, in.counter);
            Put<uint32_t>(object, kDoorFlags, in.flags);
            Put<uint16_t>(object, kDoorTrapActivated, in.trapActivated);
            Put<uint16_t>(object, kDoorTrapDetected, in.trapDetected);
            g_expectedObject = object;
            g_expectedHandler = originalHandler;
            {
                oracle_test::EntryPatch patch(kOriginalAddMessage, reinterpret_cast<const void*>(&AddMessageStub));
                reinterpret_cast<AIUpdateFn>(kDoorAIUpdate)(object, nullptr);
            }
            char buf[160];
            std::snprintf(buf, sizeof(buf), "draw=%d counter=%d", static_cast<int>(Get<int16_t>(object, kDoorDrawPoly)),
                Get<int32_t>(object, kDoorAICounter));
            originalState = buf;
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        ourChitin->cNetwork.m_nServiceProvider = in.provider;
        ourChitin->cNetwork.m_bIsHost = in.hosting;
        g_expectedHandler = ourHandler;
        auto* storage = new uint8_t[sizeof(CGameDoor)]();
        Put<uint32_t>(storage, 0, Ptr32(g_ourVtable));
        auto* door = reinterpret_cast<CGameDoor*>(storage);
        door->m_id = in.id;
        door->m_drawPoly = in.drawPoly;
        door->m_nAICounter = in.counter;
        door->m_dwFlags = in.flags;
        door->m_trapActivated = in.trapActivated;
        door->m_trapDetected = in.trapDetected;
        g_expectedObject = door;
        {
            oracle_test::EntryPatch patch(addresses.addMessage, reinterpret_cast<const void*>(&AddMessageStub));
            door->CGameDoor::AIUpdate();
        }
        const std::string ourLog = Join(g_log);
        char buf[160];
        std::snprintf(buf, sizeof(buf), "draw=%d counter=%d", static_cast<int>(door->m_drawPoly), door->m_nAICounter);
        const std::string oursState = buf;
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalState, oursState);
    }

    originalGlobals.Restore();
    delete[] ourChitinStorage;
    g_pBaldurChitin = restore.baldur;
    g_pChitin = restore.chitin;
}

// ---------------------------------------------------------------------------
// 0x4CA840 CGameStatic::DoAIUpdate

void StaticDoAIUpdateCase(CaseContext& ctx)
{
    struct Input {
        std::string name;
        uint8_t active;
        uint32_t id;
        uint8_t aiSpeed;
        int32_t counter;
        uint32_t flags;
        uint32_t visible;
        uint32_t gameTime;
    };
    std::vector<Input> inputs;
    auto add = [&](const char* name, uint8_t active, uint32_t id, uint8_t aiSpeed, int32_t counter,
                   uint32_t flags, uint32_t visible, uint32_t gameTime) {
        Input in;
        in.name = name;
        in.active = active;
        in.id = id;
        in.aiSpeed = aiSpeed;
        in.counter = counter;
        in.flags = flags;
        in.visible = visible;
        in.gameTime = gameTime;
        inputs.push_back(in);
    };
    add("inactive", 0, 1, 3, 1, 1, 1, 0);
    add("active mask mismatch", 1, 1, 3, 0, 1, 1, 0);
    add("active mask match", 1, 1, 3, 1, 1, 1, 0);
    add("active mask match no day bit", 1, 1, 3, 1, 1, 2, 0);
    add("flags bit zero", 1, 1, 3, 1, 0, 1, 0);
    add("flags bit two", 1, 1, 3, 1, 2, 1, 0);
    add("flags all", 1, 1, 3, 1, 0xFFFFFFFF, 0xFFFFFFFF, 0);
    const uint8_t speeds[] = { 0, 1, 3, 0xFF };
    const uint32_t ids[] = { 0, 1, 2, 5, 0x80 };
    const int32_t counters[] = { 0, 1, 2, 4, 5, 0x55, -1 };
    const uint32_t gameTimes[] = { 0, 4499, 4500, 9000, 108000, 108000 + 4500 * 13 + 123, 108000 * 3 + 4500 * 23 + 4499 };
    int generated = 0;
    for (uint8_t active : { uint8_t { 0 }, uint8_t { 1 } }) {
        for (uint8_t speed : speeds) {
            for (uint32_t id : ids) {
                for (int32_t counter : counters) {
                    if (generated >= 220) {
                        continue;
                    }
                    uint32_t flags = (generated % 3 == 0) ? 1u : (generated % 3 == 1 ? 0u : 0xFFFFFFFFu);
                    uint32_t visible = (generated % 4 == 0) ? 0xFFFFFFFFu
                                                            : (generated % 4 == 1 ? 1u : (generated % 4 == 2 ? 1u << (generated % 24) : 0x800001u));
                    uint32_t gameTime = gameTimes[generated % 7];
                    char buf[128];
                    std::snprintf(buf, sizeof(buf), "gen active=%u id=%u speed=%u counter=%d flags=0x%X visible=0x%X time=%u",
                        static_cast<unsigned>(active), id, static_cast<unsigned>(speed), static_cast<int>(counter),
                        flags, visible, gameTime);
                    add(buf, active, id, speed, counter, flags, visible, gameTime);
                    generated++;
                }
            }
        }
    }

    GlobalsRestore restore;
    OriginalGlobals originalGlobals;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    ctx.SetInputs("allocate chitin fixtures");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kChitinSize);
        originalGame = OriginalBlock(kGameSize);
        Put<uint32_t>(originalChitin, kChitinObjectGame, Ptr32(originalGame));
    });
    originalGlobals.Install(originalChitin);
    CBaldurChitin* ourChitin = nullptr;
    uint8_t* ourChitinStorage = NewOurChitin(ourChitin);
    auto* ourGameStorage = new uint8_t[sizeof(CInfGame)]();
    auto* ourGame = reinterpret_cast<CInfGame*>(ourGameStorage);
    ourChitin->m_pObjectGame = ourGame;

    for (const Input& in : inputs) {
        ctx.SetInputs(in.name);
        uint8_t originalResult = 0;
        ctx.CallOriginal([&] {
            Put<uint32_t>(originalGame, kGameWorldTime, in.gameTime);
            uint8_t* object = OriginalBlock(0x200);
            Put<int32_t>(object, kObjId, static_cast<int32_t>(in.id));
            Put<uint8_t>(object, kObjAISpeed, in.aiSpeed);
            Put<uint32_t>(object, kStaticTimeOfDay, in.visible);
            Put<uint32_t>(object, kStaticFlags, in.flags);
            originalResult = reinterpret_cast<uint8_t(__fastcall*)(void*, void*, uint8_t, int32_t)>(
                kStaticDoAIUpdate)(object, nullptr, in.active, in.counter);
        });

        ourGame->m_worldTime.m_gameTime = in.gameTime;
        auto* storage = new uint8_t[sizeof(CGameStatic)]();
        auto* object = reinterpret_cast<CGameStatic*>(storage);
        object->m_id = static_cast<int32_t>(in.id);
        object->m_AISpeed = in.aiSpeed;
        object->m_header.m_timeOfDayVisible = in.visible;
        object->m_header.m_dwFlags = in.flags;
        const uint8_t ourResult = static_cast<uint8_t>(object->CGameStatic::DoAIUpdate(in.active, in.counter));
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, static_cast<unsigned>(originalResult), static_cast<unsigned>(ourResult));
    }

    originalGlobals.Restore();
    delete[] ourGameStorage;
    delete[] ourChitinStorage;
    g_pBaldurChitin = restore.baldur;
    g_pChitin = restore.chitin;
}

// ---------------------------------------------------------------------------
// 0x4CA8D0 CGameStatic::AIUpdate

void StaticAIUpdateCase(CaseContext& ctx)
{
    EnsureVtables();
    struct Input {
        std::string name;
        int32_t id;
        uint32_t flags;
        int32_t timeStop;
        int32_t timeStopCaster;
    };
    std::vector<Input> inputs;
    auto add = [&](const char* name, int32_t id, uint32_t flags, int32_t timeStop, int32_t timeStopCaster) {
        Input in;
        in.name = name;
        in.id = id;
        in.flags = flags;
        in.timeStop = timeStop;
        in.timeStopCaster = timeStopCaster;
        inputs.push_back(in);
    };
    const int32_t ids[] = { 0, 1, -5 };
    const uint32_t flags[] = { 0, 1, 8, 9, 0xFFFFFFFFu };
    for (int32_t id : ids) {
        for (uint32_t flag : flags) {
            add("timestop zero", id, flag, 0, 0);
            add("timestop caster same", id, flag, 1, id);
            add("timestop caster other", id, flag, 1, id + 1);
            add("timestop negative caster", id, flag, -1, -1);
        }
    }

    GlobalsRestore restore;
    OriginalGlobals originalGlobals;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    ctx.SetInputs("allocate chitin fixtures");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kChitinSize);
        originalGame = OriginalBlock(kGameSize);
        Put<uint32_t>(originalChitin, kChitinObjectGame, Ptr32(originalGame));
    });
    originalGlobals.Install(originalChitin);
    CBaldurChitin* ourChitin = nullptr;
    uint8_t* ourChitinStorage = NewOurChitin(ourChitin);
    auto* ourGameStorage = new uint8_t[sizeof(CInfGame)]();
    auto* ourGame = reinterpret_cast<CInfGame*>(ourGameStorage);
    ourChitin->m_pObjectGame = ourGame;

    for (const Input& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        ctx.CallOriginal([&] {
            Put<int32_t>(originalGame, kGameTimeStop, in.timeStop);
            Put<int32_t>(originalGame, kGameTimeStopCaster, in.timeStopCaster);
            uint8_t* object = OriginalBlock(0x300);
            Put<int32_t>(object, kObjId, in.id);
            Put<uint32_t>(object, kStaticFlags, in.flags);
            Put<uint32_t>(object, kStaticVidCell, Ptr32(g_frameVtable));
            g_expectedVidCell = object + kStaticVidCell;
            reinterpret_cast<AIUpdateFn>(kStaticAIUpdate)(object, nullptr);
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        ourGame->m_nTimeStop = in.timeStop;
        ourGame->m_nTimeStopCaster = in.timeStopCaster;
        auto* storage = new uint8_t[sizeof(CGameStatic)]();
        auto* object = reinterpret_cast<CGameStatic*>(storage);
        object->m_id = in.id;
        object->m_header.m_dwFlags = in.flags;
        void** vptr = reinterpret_cast<void**>(&object->m_vidCell);
        *vptr = g_frameVtable;
        g_expectedVidCell = &object->m_vidCell;
        object->CGameStatic::AIUpdate();
        const std::string ourLog = Join(g_log);
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
    }

    originalGlobals.Restore();
    delete[] ourGameStorage;
    delete[] ourChitinStorage;
    g_pBaldurChitin = restore.baldur;
    g_pChitin = restore.chitin;
}

// ---------------------------------------------------------------------------
// 0x4CB720 CGameText::AIUpdate

void TextAIUpdateCase(CaseContext& ctx)
{
    EnsureVtables();
    const OurAddresses& addresses = GetOurAddresses();
    struct Input {
        std::string name;
        int32_t duration;
        int32_t beginFade;
        bool hasRes;
    };
    std::vector<Input> inputs;
    auto add = [&](const char* name, int32_t duration, int32_t beginFade, bool hasRes) {
        Input in;
        in.name = name;
        in.duration = duration;
        in.beginFade = beginFade;
        in.hasRes = hasRes;
        inputs.push_back(in);
    };
    const int32_t durations[] = { 0, 1, 2, 5, 9, 10, 11, 100, -1, -5 };
    const int32_t fades[] = { 1, 5, 10, 20, 200 };
    for (int32_t duration : durations) {
        for (int32_t fade : fades) {
            for (bool hasRes : { false, true }) {
                if (duration < 0 && fade == 0) {
                    continue;
                }
                char buf[128];
                std::snprintf(buf, sizeof(buf), "duration=%d fade=%d res=%d", static_cast<int>(duration),
                    static_cast<int>(fade), hasRes ? 1 : 0);
                add(buf, duration, fade, hasRes);
            }
        }
    }
    add("duration one fade zero null", 1, 0, false);
    add("duration one fade zero res", 1, 0, true);

    for (const Input& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        int32_t originalDuration = 0;
        ctx.CallOriginal([&] {
            uint8_t* object = OriginalBlock(0x700);
            Put<uint32_t>(object, 0, Ptr32(g_originalVtable));
            Put<int32_t>(object, kTextDuration, in.duration);
            Put<int32_t>(object, kTextBeginFade, in.beginFade);
            Put<uint32_t>(object, kTextVidCell, Ptr32(g_frameVtable));
            Put<uint32_t>(object, kTextViewRes, in.hasRes ? 0x12345678u : 0u);
            g_expectedObject = object;
            g_expectedVidCell = object + kTextVidCell;
            g_expectedFont = object + kTextFont;
            {
                oracle_test::EntryPatch patch(kOriginalSetColor, reinterpret_cast<const void*>(&SetColorStub));
                reinterpret_cast<AIUpdateFn>(kTextAIUpdate)(object, nullptr);
            }
            originalDuration = Get<int32_t>(object, kTextDuration);
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        auto* storage = new uint8_t[sizeof(CGameText)]();
        Put<uint32_t>(storage, 0, Ptr32(g_ourVtable));
        auto* object = reinterpret_cast<CGameText*>(storage);
        object->m_nDuration = in.duration;
        object->m_nBeginFade = in.beginFade;
        *reinterpret_cast<void**>(&object->m_vidCell) = g_frameVtable;
        object->m_vidCell.pRes = in.hasRes ? reinterpret_cast<CResCell*>(static_cast<uintptr_t>(0x12345678u))
                                           : nullptr;
        g_expectedObject = object;
        g_expectedVidCell = &object->m_vidCell;
        g_expectedFont = &object->m_textFont;
        {
            oracle_test::EntryPatch patch(addresses.setColor, reinterpret_cast<const void*>(&SetColorStub));
            object->CGameText::AIUpdate();
        }
        const std::string ourLog = Join(g_log);
        const int32_t ourDuration = object->m_nDuration;
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalDuration, ourDuration);
    }
}

// ---------------------------------------------------------------------------
// 0x4CC890 CGameTiledObject::ToggleState

void ToggleStateCase(CaseContext& ctx)
{
    EnsureVtables();
    const OurAddresses& addresses = GetOurAddresses();
    struct Input {
        std::string name;
        uint32_t flags;
        bool primary;
        uint16_t primaryN;
        bool secondary;
        uint16_t secondaryN;
        uint16_t initialState;
    };
    std::vector<Input> inputs;
    auto add = [&](const char* name, uint32_t flags, bool primary, uint16_t primaryN, bool secondary,
                   uint16_t secondaryN, uint16_t initialState) {
        Input in;
        in.name = name;
        in.flags = flags;
        in.primary = primary;
        in.primaryN = primaryN;
        in.secondary = secondary;
        in.secondaryN = secondaryN;
        in.initialState = initialState;
        inputs.push_back(in);
    };
    const uint32_t flagValues[] = { 0, 1, 2, 3, 0xFFFFFFFF };
    for (uint32_t flags : flagValues) {
        for (int mask = 0; mask < 4; ++mask) {
            bool primary = (mask & 1) != 0;
            bool secondary = (mask & 2) != 0;
            add("toggle", flags, primary, static_cast<uint16_t>(0x100 + mask), secondary,
                static_cast<uint16_t>(0x200 + mask), 0xAAAA);
            add("toggle index", flags, primary, 0xFFFF, secondary, 0, 0);
        }
    }

    OriginalGlobals originalGlobals;
    uint8_t* originalArea = nullptr;
    uint8_t* originalObject = nullptr;
    ctx.SetInputs("allocate toggle fixture");
    ctx.CallOriginal([&] {
        originalArea = OriginalBlock(0x1000);
        originalObject = OriginalBlock(0x800);
    });
    g_expectedSearch = originalArea + kAreaSearch;

    for (const Input& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        if (in.primary) {
            g_primaryPtr = reinterpret_cast<const void*>(static_cast<uintptr_t>(0x11110000u));
        } else {
            g_primaryPtr = nullptr;
        }
        if (in.secondary) {
            g_secondaryPtr = reinterpret_cast<const void*>(static_cast<uintptr_t>(0x22220000u));
        } else {
            g_secondaryPtr = nullptr;
        }
        std::string originalState;
        ctx.CallOriginal([&] {
            g_expectedSearch = originalArea + kAreaSearch;
            std::memset(originalArea, 0, 0x1000);
            std::memset(originalObject, 0, 0x800);
            Put<uint32_t>(originalObject, kObjArea, Ptr32(originalArea));
            Put<uint32_t>(originalObject, kTiledFlags, in.flags);
            Put<uint32_t>(originalObject, kTiledPrimary, Ptr32(g_primaryPtr));
            Put<uint16_t>(originalObject, kTiledPrimaryN, in.primaryN);
            Put<uint32_t>(originalObject, kTiledSecondary, Ptr32(g_secondaryPtr));
            Put<uint16_t>(originalObject, kTiledSecondaryN, in.secondaryN);
            Put<uint16_t>(originalObject, kTiledAIState, in.initialState);
            {
                oracle_test::EntryPatch removePatch(kOriginalRemoveDoor,
                    reinterpret_cast<const void*>(&RemoveDoorStub));
                oracle_test::EntryPatch addPatch(kOriginalAddDoor, reinterpret_cast<const void*>(&AddDoorStub));
                reinterpret_cast<void(__fastcall*)(void*, void*)>(kToggleState)(originalObject, nullptr);
            }
            char buf[160];
            std::snprintf(buf, sizeof(buf), "flags=0x%08X aiState=%u",
                static_cast<unsigned>(Get<uint32_t>(originalObject, kTiledFlags)),
                static_cast<unsigned>(Get<uint16_t>(originalObject, kTiledAIState)));
            originalState = buf;
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        auto* areaStorage = new uint8_t[sizeof(CGameArea)]();
        auto* objectStorage = new uint8_t[sizeof(CGameTiledObject)]();
        auto* object = reinterpret_cast<CGameTiledObject*>(objectStorage);
        g_expectedSearch = areaStorage + offsetof(CGameArea, m_search);
        object->m_pArea = reinterpret_cast<CGameArea*>(areaStorage);
        object->m_dwFlags = in.flags;
        object->m_pPrimarySearch = reinterpret_cast<CPoint*>(const_cast<void*>(g_primaryPtr));
        object->m_nPrimarySearch = in.primaryN;
        object->m_pSecondarySearch = reinterpret_cast<CPoint*>(const_cast<void*>(g_secondaryPtr));
        object->m_nSecondarySearch = in.secondaryN;
        object->m_tiledObject.m_wAIState = in.initialState;
        {
            oracle_test::EntryPatch removePatch(addresses.removeDoor,
                reinterpret_cast<const void*>(&RemoveDoorStub));
            oracle_test::EntryPatch addPatch(addresses.addDoor, reinterpret_cast<const void*>(&AddDoorStub));
            object->CGameTiledObject::ToggleState();
        }
        const std::string ourLog = Join(g_log);
        char buf[160];
        std::snprintf(buf, sizeof(buf), "flags=0x%08X aiState=%u", static_cast<unsigned>(object->m_dwFlags),
            static_cast<unsigned>(object->m_tiledObject.m_wAIState));
        const std::string oursState = buf;
        delete[] objectStorage;
        delete[] areaStorage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalState, oursState);
    }

    g_expectedSearch = nullptr;
    g_primaryPtr = nullptr;
    g_secondaryPtr = nullptr;
}

// ---------------------------------------------------------------------------
// 0x4CD630 CGameTrigger::AIUpdate

void TriggerAIUpdateCase(CaseContext& ctx)
{
    EnsureVtables();
    const int16_t draws[] = { 0, 1, 5, -1, -32768, 32767 };
    for (int16_t draw : draws) {
        char buf[64];
        std::snprintf(buf, sizeof(buf), "drawPoly=%d", static_cast<int>(draw));
        ctx.SetInputs(buf);
        g_log.clear();
        std::string originalState;
        ctx.CallOriginal([&] {
            uint8_t* object = OriginalBlock(0x800);
            Put<uint32_t>(object, 0, Ptr32(g_originalVtable));
            Put<int16_t>(object, kTriggerDrawPoly, draw);
            g_expectedObject = object;
            reinterpret_cast<AIUpdateFn>(kTriggerAIUpdate)(object, nullptr);
            originalState = "drawPoly=" + std::to_string(static_cast<int>(Get<int16_t>(object, kTriggerDrawPoly)));
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        auto* storage = new uint8_t[sizeof(CGameTrigger)]();
        Put<uint32_t>(storage, 0, Ptr32(g_ourVtable));
        auto* object = reinterpret_cast<CGameTrigger*>(storage);
        object->m_drawPoly = draw;
        g_expectedObject = object;
        object->CGameTrigger::AIUpdate();
        const std::string ourLog = Join(g_log);
        const std::string oursState = "drawPoly=" + std::to_string(static_cast<int>(object->m_drawPoly));
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalState, oursState);
    }
}

} // namespace

ORACLE_CASE("world_objects_misc/set_script_res", SetScriptResCase);
ORACLE_CASE("world_objects_misc/container_ai_update", ContainerAIUpdateCase);
ORACLE_CASE("world_objects_misc/container_set_draw_poly", ContainerSetDrawPolyCase);
ORACLE_CASE("world_objects_misc/find_item_slot", FindItemSlotCase);
ORACLE_CASE("world_objects_misc/count_item", CountItemCase);
ORACLE_CASE("world_objects_misc/door_ai_update", DoorAIUpdateCase);
ORACLE_CASE("world_objects_misc/door_set_draw_poly", DoorSetDrawPolyCase);
ORACLE_CASE("world_objects_misc/static_do_ai_update", StaticDoAIUpdateCase);
ORACLE_CASE("world_objects_misc/static_ai_update", StaticAIUpdateCase);
ORACLE_CASE("world_objects_misc/text_ai_update", TextAIUpdateCase);
ORACLE_CASE("world_objects_misc/toggle_state", ToggleStateCase);
ORACLE_CASE("world_objects_misc/trigger_ai_update", TriggerAIUpdateCase);
ORACLE_CASE("world_objects_misc/trigger_set_draw_poly", TriggerSetDrawPolyCase);
