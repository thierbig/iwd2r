// Issue #338 batch 10: the five larger world-object bodies of CGameContainer
// and CGameTrigger, the original's against ours:
//
//   0x47E040 CGameContainer::DebugDump
//   0x47FE70 CGameContainer::SetCursor
//   0x481160 CGameContainer::RefreshRenderPile
//   0x481350 CGameContainer::OpenContainer
//   0x4CE1C0 CGameTrigger::DebugDump
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through fixed addresses and CallOriginal.
// Fixtures follow world_objects_misc.cpp / world_remove_from_area.cpp:
// original objects are zeroed blocks from the original's operator new
// (0x7FC95B) with the exe's packed offsets; ours are zeroed storage of the
// real class sizes with the named members set. Every callee the bodies own is
// entry-patched to a recording stub on both sides; our addresses are resolved
// by ResolveProbeCall probes.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CAIObjectType.h"
#include "CAITrigger.h"
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDimm.h"
#include "CGameAIBase.h"
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CGameObject.h"
#include "CGameObjectArray.h"
#include "CGameSprite.h"
#include "CGameTrigger.h"
#include "CInfCursor.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CMessage.h"
#include "CRes.h"
#include "CResCell.h"
#include "CResCellHeader.h"
#include "CScreenWorld.h"
#include "CVidCell.h"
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
constexpr uintptr_t kOriginalAnyOne = 0x8C7748; // const CAIObjectType ANYONE

// Row addresses.
constexpr uintptr_t kContainerDebugDump = 0x47E040;
constexpr uintptr_t kContainerSetCursor = 0x47FE70;
constexpr uintptr_t kRefreshRenderPile = 0x481160;
constexpr uintptr_t kOpenContainer = 0x481350;
constexpr uintptr_t kTriggerDebugDump = 0x4CE1C0;

// Callee addresses on the original side.
constexpr uintptr_t kOriginalDisplayText = 0x692460;
constexpr uintptr_t kOriginalGetUsageCount = 0x4E84B0;
constexpr uintptr_t kOriginalCursorSetCursor = 0x5972E0;
constexpr uintptr_t kOriginalCursorSetGreyScale = 0x597610;
constexpr uintptr_t kOriginalBaseSetCursor = 0x4C7FB0;
constexpr uintptr_t kOriginalGetShare = 0x599A50;
constexpr uintptr_t kOriginalReleaseShare = 0x599E70;
constexpr uintptr_t kOriginalGetGroundIcon = 0x4E9D40;
constexpr uintptr_t kOriginalGetResObject = 0x786DF0;
constexpr uintptr_t kOriginalCResRequest = 0x77E610;
constexpr uintptr_t kOriginalCResCancelRequest = 0x77E370;
constexpr uintptr_t kOriginalAddMessage = 0x4F7500;
constexpr uintptr_t kOriginalSub46DAE0 = 0x46DAE0;

// Original offsets.
constexpr size_t kChitinSize = 0x5000;
constexpr size_t kChitinObjectGame = 0x1C54;
constexpr size_t kChitinObjectCursor = 0x1C50;
constexpr size_t kChitinEngineWorld = 0x1C88;
constexpr size_t kChitinDimm = 0x542;
constexpr size_t kGameSize = 0x5000;
constexpr size_t kGameState = 0x1B96;
constexpr size_t kGameIconIndex = 0x1B98;
constexpr size_t kGameObjectArray = 0x372C;
constexpr size_t kGameVisibleArea = 0x37E0;
constexpr size_t kGameAreas = 0x37E2;
constexpr size_t kGameCharPortraits = 0x382E;
constexpr size_t kGameNumCharacters = 0x3846;
constexpr size_t kGameGroup = 0x3884;
constexpr size_t kGroupMemberCount = 0x3896;

constexpr size_t kObjId = 0x5C;
constexpr size_t kObjArea = 0x12;
constexpr size_t kObjPos = 0x06;
constexpr size_t kTriggerType = 0x598;
constexpr size_t kTriggerFlags = 0x5D6;
constexpr size_t kTriggerDescription = 0x5DA;
constexpr size_t kTriggerNewArea = 0x5AE;
constexpr size_t kTriggerNewEntryPoint = 0x5B6;
constexpr size_t kTriggerScriptRes = 0x5E6;
constexpr size_t kTriggerTrapDetectDiff = 0x60E;
constexpr size_t kTriggerTrapDisarmDiff = 0x610;
constexpr size_t kTriggerTrapActivated = 0x612;
constexpr size_t kTriggerTrapDetected = 0x614;
constexpr size_t kTriggerTrapOrigin = 0x616;
constexpr size_t kTriggerKeyType = 0x61E;
constexpr size_t kTriggerPendingTriggers = 0x42E;

constexpr size_t kContainerList = 0x5AE;
constexpr size_t kContainerListHead = 0x5B2;
constexpr size_t kContainerListTail = 0x5B6;
constexpr size_t kContainerListCount = 0x5BA;
constexpr size_t kContainerType = 0x5CA;
constexpr size_t kContainerPileVidCell = 0x5D4;
constexpr size_t kContainerPileCount = 0x862;
constexpr size_t kContainerScriptRes = 0x864;
constexpr size_t kContainerLockDiff = 0x88C;
constexpr size_t kContainerFlags = 0x88E;
constexpr size_t kContainerTrapDetectDiff = 0x892;
constexpr size_t kContainerTrapRemovalDiff = 0x894;
constexpr size_t kContainerTrapActivated = 0x896;
constexpr size_t kContainerTrapDetected = 0x898;
constexpr size_t kContainerTrapOrigin = 0x89A;
constexpr size_t kContainerOwnedBy = 0x8A4;
constexpr size_t kContainerKeyType = 0x8C4;
constexpr size_t kAreaResRef = 0x1F0;

constexpr size_t kItemResRef = 0x0C;
constexpr size_t kItemFlags = 0x20;
constexpr size_t kListNodeNext = 0x0;
constexpr size_t kListNodePrev = 0x4;
constexpr size_t kListNodeData = 0x8;
constexpr size_t kNodeSize = 0x10;

// CVidCell (0xDA bytes) inside CGameContainer+0x5D4.
constexpr size_t kCellSize = 0xDA;
constexpr size_t kCellLoading = 0xA4;
constexpr size_t kCellPRes = 0xA8;
constexpr size_t kCellResRef = 0xAC;
constexpr size_t kCellHeaderLoading = 0xB4;
constexpr size_t kCellHeaderPRes = 0xB8;
constexpr size_t kCellHeaderResRef = 0xBC;
constexpr size_t kCellCurrentFrame = 0xC4;
constexpr size_t kCellCurrentSequence = 0xC6;
constexpr size_t kCellDoubleSize = 0xD6;
constexpr size_t kResCellCacheHeader = 0x7E;

// CMessageSetTrigger / CMessageContainerStatus fields.
constexpr size_t kMsgTarget = 0x04;
constexpr size_t kMsgSource = 0x08;
constexpr size_t kMsgPayload = 0x0C;
constexpr size_t kMsgTriggerSpecific = 0x0E;
constexpr size_t kMsgTriggerFlags = 0x4E;
constexpr size_t kMsgTriggerSpecific2 = 0x52;
constexpr size_t kMsgTriggerSpecific3 = 0x56;
constexpr size_t kMsgStatusFlags = 0x0C;
constexpr size_t kMsgStatusTrapDetected = 0x10;
constexpr size_t kMsgStatusTrapActivated = 0x12;
constexpr uint16_t kTriggerOpened = 0x52;

constexpr size_t kSpriteOpenLock = 0x7BE;
constexpr size_t kSpriteDisableDevice = 0x7B9;

volatile int g_probeSink = 0;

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

void NameBytes(uint8_t* at, const std::string& name)
{
    std::memset(at, 0, 8);
    const size_t n = name.size() < 8 ? name.size() : 8;
    for (size_t i = 0; i < n; ++i) {
        char c = name[i];
        if (c >= 'a' && c <= 'z') {
            c = static_cast<char>(c - 'a' + 'A');
        }
        at[i] = static_cast<unsigned char>(c);
    }
}

std::string HexBytes(const uint8_t* at, size_t n)
{
    std::string text;
    char part[4];
    for (size_t i = 0; i < n; ++i) {
        std::snprintf(part, sizeof(part), "%02X", static_cast<unsigned>(at[i]));
        text += part;
    }
    return text;
}

std::string ReadCString(const void* member)
{
    if (member == nullptr) {
        return "<null>";
    }
    const char* chars = *reinterpret_cast<const char* const*>(member);
    if (chars == nullptr) {
        return "";
    }
    return std::string(chars);
}

std::string Escape(const std::string& text)
{
    std::string out;
    for (char c : text) {
        if (c == '\n') {
            out += "\\n";
        } else if (c == '\r') {
            out += "\\r";
        } else if (c == '\t') {
            out += "\\t";
        } else {
            out += c;
        }
    }
    return out;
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

struct GlobalsRestore {
    CBaldurChitin* baldur = g_pBaldurChitin;
    CChitin* chitin = g_pChitin;
    ~GlobalsRestore()
    {
        g_pBaldurChitin = baldur;
        g_pChitin = chitin;
    }
};

struct OriginalGlobalsGuard {
    uint32_t chitin;
    uint32_t baldur;
    OriginalGlobalsGuard()
    {
        chitin = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalChitin), 0);
        baldur = Get<uint32_t>(reinterpret_cast<const uint8_t*>(kOriginalBaldurChitin), 0);
    }
    void Set(uint32_t chitinPtr, uint32_t baldurPtr)
    {
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, chitinPtr);
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, baldurPtr);
    }
    ~OriginalGlobalsGuard()
    {
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, chitin);
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, baldur);
    }
};

std::string SelfOk(const void* self, const void* expected)
{
    return self == expected ? "ok" : "bad";
}

// ---------------------------------------------------------------------------
// Probes for our compiled callee addresses.

__declspec(noinline) POSITION ProbeDisplayText4(CScreenWorld* self, const CString& name, const CString& text,
    LONG marker, BOOLEAN moveToTop)
{
    const POSITION result = self->DisplayText(name, text, marker, moveToTop);
    g_probeSink = 1;
    return result;
}

__declspec(noinline) WORD ProbeGetUsageCount(CItem* self, INT ability)
{
    const WORD value = self->GetUsageCount(ability);
    g_probeSink = value;
    return value;
}

__declspec(noinline) void ProbeCursorSetCursor(CInfCursor* self, INT cursorId, BOOLEAN force)
{
    self->SetCursor(cursorId, force);
    g_probeSink = 2;
}

__declspec(noinline) void ProbeCursorSetGreyScale(CInfCursor* self, BOOLEAN grey)
{
    self->SetGreyScale(grey);
    g_probeSink = 3;
}

__declspec(noinline) void ProbeBaseSetCursor(CGameObject* self, LONG toolTip)
{
    self->CGameObject::SetCursor(toolTip);
    g_probeSink = 4;
}

__declspec(noinline) BYTE ProbeGetShare(CGameObjectArray* self, LONG index, BYTE threadNum, CGameObject** ptr,
    DWORD timeout)
{
    const BYTE rc = self->GetShare(index, threadNum, ptr, timeout);
    g_probeSink = rc;
    return rc;
}

__declspec(noinline) BYTE ProbeReleaseShare(CGameObjectArray* self, LONG index, BYTE threadNum, DWORD timeout)
{
    const BYTE rc = self->ReleaseShare(index, threadNum, timeout);
    g_probeSink = rc;
    return rc;
}

__declspec(noinline) CResRef ProbeGetGroundIcon(CItem* self)
{
    return self->GetGroundIcon();
}

__declspec(noinline) CRes* ProbeGetResObject(CDimm* self, const CResRef& res, USHORT type, BOOL warn)
{
    CRes* const result = self->GetResObject(res, type, warn);
    g_probeSink = 5;
    return result;
}

__declspec(noinline) int ProbeCResRequest(CRes* self)
{
    const int rc = self->Request();
    g_probeSink = rc;
    return rc;
}

__declspec(noinline) int ProbeCResCancelRequest(CRes* self)
{
    const int rc = self->CancelRequest();
    g_probeSink = rc;
    return rc;
}

__declspec(noinline) SHORT ProbeAddMessage(CMessageHandler* self, CMessage* message, BOOL force)
{
    const SHORT rc = self->AddMessage(message, force);
    g_probeSink = rc;
    return rc;
}

__declspec(noinline) LONG ProbeSub46DAE0(CGameArea* self, INT x, INT y, const CAIObjectType& type, int a4,
    const BYTE* terrain, int a6, int a7, int a8, int a9)
{
    const LONG result = self->sub_46DAE0(x, y, type, a4, terrain, a6, a7, a8, a9);
    g_probeSink = result;
    return result;
}

struct OurAddresses {
    uintptr_t displayText4;
    uintptr_t getUsageCount;
    uintptr_t cursorSetCursor;
    uintptr_t cursorSetGreyScale;
    uintptr_t baseSetCursor;
    uintptr_t getShare;
    uintptr_t releaseShare;
    uintptr_t getGroundIcon;
    uintptr_t getResObject;
    uintptr_t cresRequest;
    uintptr_t cresCancelRequest;
    uintptr_t addMessage;
    uintptr_t sub46dae0;
};

const OurAddresses& GetOurAddresses()
{
    static const OurAddresses addresses = [] {
        OurAddresses a {};
        a.displayText4 = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeDisplayText4));
        a.getUsageCount = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeGetUsageCount));
        a.cursorSetCursor = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCursorSetCursor));
        a.cursorSetGreyScale = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCursorSetGreyScale));
        a.baseSetCursor = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeBaseSetCursor));
        a.getShare = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeGetShare));
        a.releaseShare = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeReleaseShare));
        a.getGroundIcon = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeGetGroundIcon));
        a.getResObject = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeGetResObject));
        a.cresRequest = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCResRequest));
        a.cresCancelRequest = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeCResCancelRequest));
        a.addMessage = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeAddMessage));
        a.sub46dae0 = oracle_test::ResolveProbeCall(reinterpret_cast<const void*>(&ProbeSub46DAE0));
        if (a.displayText4 == 0 || a.getUsageCount == 0 || a.cursorSetCursor == 0 || a.cursorSetGreyScale == 0
            || a.baseSetCursor == 0 || a.getShare == 0 || a.releaseShare == 0 || a.getGroundIcon == 0
            || a.getResObject == 0 || a.cresRequest == 0 || a.cresCancelRequest == 0 || a.addMessage == 0
            || a.sub46dae0 == 0) {
            throw std::runtime_error("world_object_big: could not resolve our hook addresses");
        }
        return a;
    }();
    return addresses;
}

// ---------------------------------------------------------------------------
// DebugDump (container 0x47E040 and trigger 0x4CE1C0).

const void* g_expectedWorld = nullptr;

void __fastcall DisplayTextStub(void* self, void* edx, const void* name, const void* text, int32_t marker,
    int moveToTop)
{
    (void)edx;
    char buffer[768];
    const std::string n = Escape(ReadCString(name));
    const std::string t = Escape(ReadCString(text));
    std::snprintf(buffer, sizeof(buffer), "display self=%s name=\"%s\" text=\"%s\" marker=%ld top=%d",
        SelfOk(self, g_expectedWorld).c_str(), n.c_str(), t.c_str(), static_cast<long>(marker), moveToTop);
    Log(buffer);
}

struct UsageEntry {
    const void* item;
    uint16_t usage[3];
};
std::vector<UsageEntry> g_usageEntries;

WORD __fastcall UsageStub(void* self, void* edx, INT ability)
{
    (void)edx;
    for (const UsageEntry& entry : g_usageEntries) {
        if (entry.item == self) {
            if (ability >= 0 && ability < 3) {
                return entry.usage[ability];
            }
        }
    }
    return 0;
}

struct DumpItemSpec {
    std::string res;
    uint32_t flags;
    uint16_t usage[3];
};

struct ContainerDumpInput {
    std::string name;
    uint16_t type;
    uint32_t flags;
    uint16_t trapActivated;
    uint16_t trapDetected;
    uint16_t lockDiff;
    uint16_t trapDetectDiff;
    uint16_t trapRemovalDiff;
    std::string areaRes;
    std::string keyType;
    std::string scriptRes;
    std::string message;
    int32_t posX;
    int32_t posY;
    int32_t trapX;
    int32_t trapY;
    bool echo;
    std::vector<DumpItemSpec> items;
};

struct TriggerDumpInput {
    std::string name;
    uint16_t type;
    uint32_t flags;
    uint16_t trapActivated;
    uint16_t trapDetected;
    uint16_t trapDetectDiff;
    uint16_t trapDisarmDiff;
    int32_t description;
    std::string areaRes;
    std::string keyType;
    std::string scriptRes;
    std::string newArea;
    std::string newEntryPoint;
    std::string message;
    int32_t posX;
    int32_t posY;
    int32_t trapX;
    int32_t trapY;
    bool echo;
};

std::vector<ContainerDumpInput> ContainerDumpInputs()
{
    std::vector<ContainerDumpInput> inputs;
    const char* types[] = { "", "BAG", "CHEST", "DRAWER", "PILE", "TABLE", "SHELF", "ALTAR", "NONVISIBLE",
        "SPELLBOOK", "BODY", "BARREL", "CRATE" };
    for (uint16_t type = 1; type <= 12; ++type) {
        ContainerDumpInput in;
        in.type = type;
        in.name = std::string("type ") + types[type];
        in.flags = (type & 1) ? 0x1u : 0x8u;
        in.trapActivated = (type % 3 == 0) ? 1 : 0;
        in.trapDetected = (type % 2 == 0) ? 1 : 0;
        in.lockDiff = static_cast<uint16_t>(10 + type);
        in.trapDetectDiff = static_cast<uint16_t>(20 + type);
        in.trapRemovalDiff = static_cast<uint16_t>(30 + type);
        in.areaRes = "AR1000";
        in.keyType = (type & 1) ? "KEY01" : "";
        in.scriptRes = "SCPT01";
        in.message = "container dump message";
        in.posX = 100 + type;
        in.posY = 200 + type;
        in.trapX = -5;
        in.trapY = 7;
        in.echo = true;
        inputs.push_back(in);
    }

    ContainerDumpInput items;
    items.name = "pile with identified and plain items";
    items.type = 4;
    items.flags = 0x9;
    items.trapActivated = 1;
    items.trapDetected = 1;
    items.lockDiff = 42;
    items.trapDetectDiff = 55;
    items.trapRemovalDiff = 66;
    items.areaRes = "AR2000";
    items.keyType = "KEYZZZ";
    items.scriptRes = "TRAPSCR";
    items.message = "items";
    items.posX = 640;
    items.posY = 480;
    items.trapX = 12;
    items.trapY = -34;
    items.echo = true;
    items.items.push_back(DumpItemSpec { "ITMONE", 0x1, { 1, 2, 3 } });
    items.items.push_back(DumpItemSpec { "ITMTWO", 0x0, { 4, 5, 6 } });
    items.items.push_back(DumpItemSpec { "ITMTHREE", 0x1, { 7, 8, 9 } });
    inputs.push_back(items);

    ContainerDumpInput nullEntry = items;
    nullEntry.name = "pile with a null list entry";
    nullEntry.items.clear();
    nullEntry.items.push_back(DumpItemSpec { "ITMONE", 0x0, { 10, 11, 12 } });
    nullEntry.items.push_back(DumpItemSpec { "", 0, { 0, 0, 0 } });
    nullEntry.items.push_back(DumpItemSpec { "ITMTWO", 0x1, { 13, 14, 15 } });
    inputs.push_back(nullEntry);

    ContainerDumpInput noEcho = items;
    noEcho.name = "bEchoToScreen false";
    noEcho.echo = false;
    inputs.push_back(noEcho);
    return inputs;
}

std::vector<TriggerDumpInput> TriggerDumpInputs()
{
    std::vector<TriggerDumpInput> inputs;
    for (uint16_t type = 0; type <= 3; ++type) {
        for (bool echo : { true, false }) {
            TriggerDumpInput in;
            in.type = type;
            in.echo = echo;
            char buf[64];
            std::snprintf(buf, sizeof(buf), "type %u echo %d", static_cast<unsigned>(type), echo ? 1 : 0);
            in.name = buf;
            in.flags = (type == 2) ? 0x4u : 0x2u;
            in.trapActivated = (type == 0) ? 1 : 0;
            in.trapDetected = (type == 0) ? 1 : 0;
            in.trapDetectDiff = static_cast<uint16_t>(70 + type);
            in.trapDisarmDiff = static_cast<uint16_t>(80 + type);
            in.description = (type == 1) ? -1 : 1234;
            in.areaRes = "AR3000";
            in.keyType = "TKEY";
            in.scriptRes = "TSCRPT";
            in.newArea = "AR4000";
            in.newEntryPoint = "START";
            in.message = "trigger msg";
            in.posX = 1000 + type;
            in.posY = 2000 + type;
            in.trapX = 8;
            in.trapY = 9;
            inputs.push_back(in);
        }
    }
    TriggerDumpInput other = inputs.front();
    other.name = "type 0 flags 0 various text";
    other.flags = 0;
    other.areaRes = "";
    other.keyType = "";
    other.scriptRes = "";
    other.description = -99;
    other.message = "";
    other.posX = -1;
    other.posY = -2;
    other.trapX = -3;
    other.trapY = -4;
    inputs.push_back(other);
    TriggerDumpInput type2 = inputs[4];
    type2.name = "type 2 party required false";
    type2.flags = 0;
    type2.newArea = "";
    type2.newEntryPoint = "";
    inputs.push_back(type2);
    return inputs;
}

void ContainerDebugDumpCase(CaseContext& ctx)
{
    const OurAddresses& addresses = GetOurAddresses();
    GlobalsRestore restore;
    OriginalGlobalsGuard originalGlobals;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalWorld = nullptr;
    uint8_t* ourChitinStorage = nullptr;
    CBaldurChitin* ourChitin = nullptr;
    uint8_t* ourWorldStorage = nullptr;

    ctx.SetInputs("allocate debug dump fixtures");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kChitinSize);
        originalWorld = OriginalBlock(0x100);
        Put<uint32_t>(originalChitin, kChitinEngineWorld, Ptr32(originalWorld));
    });
    originalGlobals.Set(Ptr32(originalChitin), Ptr32(originalChitin));
    ourChitinStorage = new uint8_t[sizeof(CBaldurChitin)]();
    ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage);
    ourWorldStorage = new uint8_t[0x100]();
    ourChitin->m_pEngineWorld = reinterpret_cast<CScreenWorld*>(ourWorldStorage);
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    const std::vector<ContainerDumpInput> inputs = ContainerDumpInputs();
    for (const ContainerDumpInput& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        g_usageEntries.clear();
        ctx.CallOriginal([&] {
            g_expectedWorld = originalWorld;
            g_usageEntries.clear();
            uint8_t* object = OriginalBlock(0x900);
            uint8_t* area = OriginalBlock(0x300);
            NameBytes(area + kAreaResRef, in.areaRes);
            Put<uint32_t>(object, kObjArea, Ptr32(area));
            Put<int32_t>(object, kObjPos, in.posX);
            Put<int32_t>(object, kObjPos + 4, in.posY);
            Put<uint16_t>(object, kContainerType, in.type);
            Put<uint32_t>(object, kContainerFlags, in.flags);
            Put<uint16_t>(object, kContainerTrapActivated, in.trapActivated);
            Put<uint16_t>(object, kContainerTrapDetected, in.trapDetected);
            Put<uint16_t>(object, kContainerLockDiff, in.lockDiff);
            Put<uint16_t>(object, kContainerTrapDetectDiff, in.trapDetectDiff);
            Put<uint16_t>(object, kContainerTrapRemovalDiff, in.trapRemovalDiff);
            NameBytes(object + kContainerKeyType, in.keyType);
            NameBytes(object + kContainerScriptRes, in.scriptRes);
            Put<int32_t>(object, kContainerTrapOrigin, in.trapX);
            Put<int32_t>(object, kContainerTrapOrigin + 4, in.trapY);
            uint8_t* previous = nullptr;
            for (const DumpItemSpec& spec : in.items) {
                uint8_t* node = OriginalBlock(kNodeSize);
                uint8_t* item = nullptr;
                if (!(spec.res.empty() && spec.flags == 0 && spec.usage[0] == 0 && spec.usage[1] == 0
                        && spec.usage[2] == 0)) {
                    item = OriginalBlock(0x100);
                    NameBytes(item + kItemResRef, spec.res);
                    Put<uint32_t>(item, kItemFlags, spec.flags);
                    UsageEntry entry;
                    entry.item = item;
                    entry.usage[0] = spec.usage[0];
                    entry.usage[1] = spec.usage[1];
                    entry.usage[2] = spec.usage[2];
                    g_usageEntries.push_back(entry);
                }
                Put<uint32_t>(node, kListNodeNext, 0);
                Put<uint32_t>(node, kListNodePrev, Ptr32(previous));
                Put<uint32_t>(node, kListNodeData, item != nullptr ? Ptr32(item) : 0u);
                if (previous != nullptr) {
                    Put<uint32_t>(previous, kListNodeNext, Ptr32(node));
                } else {
                    Put<uint32_t>(object, kContainerListHead, Ptr32(node));
                }
                previous = node;
            }
            if (previous != nullptr) {
                Put<uint32_t>(object, kContainerListTail, Ptr32(previous));
            }
            Put<uint32_t>(object, kContainerListCount, static_cast<uint32_t>(in.items.size()));

            uint8_t* messageStorage = OriginalBlock(4);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(messageStorage, nullptr, in.message.c_str());
            {
                oracle_test::EntryPatch displayPatch(kOriginalDisplayText,
                    reinterpret_cast<const void*>(&DisplayTextStub));
                oracle_test::EntryPatch usagePatch(kOriginalGetUsageCount,
                    reinterpret_cast<const void*>(&UsageStub));
                reinterpret_cast<void(__fastcall*)(void*, void*, const void*, uint8_t)>(kContainerDebugDump)(
                    object, nullptr, messageStorage, in.echo ? 1 : 0);
            }
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        g_expectedWorld = ourWorldStorage;
        g_usageEntries.clear();
        auto* storage = new uint8_t[sizeof(CGameContainer)]();
        auto* container = reinterpret_cast<CGameContainer*>(storage);
        auto* areaStorage = new uint8_t[sizeof(CGameArea)]();
        auto* area = reinterpret_cast<CGameArea*>(areaStorage);
        area->m_resRef = CResRef(in.areaRes.c_str());
        container->m_pArea = area;
        container->m_pos.x = in.posX;
        container->m_pos.y = in.posY;
        container->m_containerType = in.type;
        container->m_dwFlags = in.flags;
        container->m_trapActivated = in.trapActivated;
        container->m_trapDetected = in.trapDetected;
        container->m_lockDifficulty = in.lockDiff;
        container->m_trapDetectionDifficulty = in.trapDetectDiff;
        container->m_trapRemovalDifficulty = in.trapRemovalDiff;
        container->m_keyType = CResRef(in.keyType.c_str());
        NameBytes(container->m_scriptRes, in.scriptRes);
        container->m_posTrapOrigin.x = in.trapX;
        container->m_posTrapOrigin.y = in.trapY;
        std::vector<uint8_t*> ourItemStorage;
        for (const DumpItemSpec& spec : in.items) {
            CItem* item = nullptr;
            if (!(spec.res.empty() && spec.flags == 0 && spec.usage[0] == 0 && spec.usage[1] == 0
                    && spec.usage[2] == 0)) {
                auto* itemStorage = new uint8_t[sizeof(CItem)]();
                item = reinterpret_cast<CItem*>(itemStorage);
                item->cResRef = CResRef(spec.res.c_str());
                item->m_flags = spec.flags;
                UsageEntry entry;
                entry.item = item;
                entry.usage[0] = spec.usage[0];
                entry.usage[1] = spec.usage[1];
                entry.usage[2] = spec.usage[2];
                g_usageEntries.push_back(entry);
                ourItemStorage.push_back(itemStorage);
            }
            container->m_lstItems.AddTail(item);
        }
        {
            oracle_test::EntryPatch displayPatch(addresses.displayText4,
                reinterpret_cast<const void*>(&DisplayTextStub));
            oracle_test::EntryPatch usagePatch(addresses.getUsageCount, reinterpret_cast<const void*>(&UsageStub));
            CString message(in.message.c_str());
            container->CGameContainer::DebugDump(message, in.echo ? TRUE : FALSE);
        }
        const std::string ourLog = Join(g_log);
        container->m_lstItems.RemoveAll();
        for (uint8_t* itemStorage : ourItemStorage) {
            delete[] itemStorage;
        }
        delete[] areaStorage;
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
    }

    delete[] ourWorldStorage;
    delete[] ourChitinStorage;
}

void TriggerDebugDumpCase(CaseContext& ctx)
{
    const OurAddresses& addresses = GetOurAddresses();
    GlobalsRestore restore;
    OriginalGlobalsGuard originalGlobals;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalWorld = nullptr;
    uint8_t* ourChitinStorage = nullptr;
    CBaldurChitin* ourChitin = nullptr;
    uint8_t* ourWorldStorage = nullptr;

    ctx.SetInputs("allocate trigger debug dump fixtures");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kChitinSize);
        originalWorld = OriginalBlock(0x100);
        Put<uint32_t>(originalChitin, kChitinEngineWorld, Ptr32(originalWorld));
    });
    originalGlobals.Set(Ptr32(originalChitin), Ptr32(originalChitin));
    ourChitinStorage = new uint8_t[sizeof(CBaldurChitin)]();
    ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage);
    ourWorldStorage = new uint8_t[0x100]();
    ourChitin->m_pEngineWorld = reinterpret_cast<CScreenWorld*>(ourWorldStorage);
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    const std::vector<TriggerDumpInput> inputs = TriggerDumpInputs();
    for (const TriggerDumpInput& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        ctx.CallOriginal([&] {
            g_expectedWorld = originalWorld;
            uint8_t* object = OriginalBlock(0x700);
            uint8_t* area = OriginalBlock(0x300);
            NameBytes(area + kAreaResRef, in.areaRes);
            Put<uint32_t>(object, kObjArea, Ptr32(area));
            Put<int32_t>(object, kObjPos, in.posX);
            Put<int32_t>(object, kObjPos + 4, in.posY);
            Put<uint16_t>(object, kTriggerType, in.type);
            Put<uint32_t>(object, kTriggerFlags, in.flags);
            Put<int32_t>(object, kTriggerDescription, in.description);
            NameBytes(object + kTriggerNewArea, in.newArea);
            std::memset(object + kTriggerNewEntryPoint, 0, 32);
            std::memcpy(object + kTriggerNewEntryPoint, in.newEntryPoint.data(),
                in.newEntryPoint.size() < 32 ? in.newEntryPoint.size() : 32);
            NameBytes(object + kTriggerScriptRes, in.scriptRes);
            Put<uint16_t>(object, kTriggerTrapDetectDiff, in.trapDetectDiff);
            Put<uint16_t>(object, kTriggerTrapDisarmDiff, in.trapDisarmDiff);
            Put<uint16_t>(object, kTriggerTrapActivated, in.trapActivated);
            Put<uint16_t>(object, kTriggerTrapDetected, in.trapDetected);
            Put<int32_t>(object, kTriggerTrapOrigin, in.trapX);
            Put<int32_t>(object, kTriggerTrapOrigin + 4, in.trapY);
            NameBytes(object + kTriggerKeyType, in.keyType);

            uint8_t* messageStorage = OriginalBlock(4);
            reinterpret_cast<OriginalCStringFn>(kOriginalCString)(messageStorage, nullptr, in.message.c_str());
            {
                oracle_test::EntryPatch displayPatch(kOriginalDisplayText,
                    reinterpret_cast<const void*>(&DisplayTextStub));
                reinterpret_cast<void(__fastcall*)(void*, void*, const void*, uint8_t)>(kTriggerDebugDump)(
                    object, nullptr, messageStorage, in.echo ? 1 : 0);
            }
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        g_expectedWorld = ourWorldStorage;
        auto* storage = new uint8_t[sizeof(CGameTrigger)]();
        auto* trigger = reinterpret_cast<CGameTrigger*>(storage);
        auto* areaStorage = new uint8_t[sizeof(CGameArea)]();
        auto* area = reinterpret_cast<CGameArea*>(areaStorage);
        area->m_resRef = CResRef(in.areaRes.c_str());
        trigger->m_pArea = area;
        trigger->m_pos.x = in.posX;
        trigger->m_pos.y = in.posY;
        trigger->m_triggerType = in.type;
        trigger->m_dwFlags = in.flags;
        trigger->m_description = in.description;
        NameBytes(reinterpret_cast<uint8_t*>(&trigger->m_newArea), in.newArea);
        std::memset(&trigger->m_newEntryPoint, 0, sizeof(trigger->m_newEntryPoint));
        std::memcpy(&trigger->m_newEntryPoint, in.newEntryPoint.data(),
            in.newEntryPoint.size() < sizeof(trigger->m_newEntryPoint) ? in.newEntryPoint.size()
                                                                       : sizeof(trigger->m_newEntryPoint));
        NameBytes(reinterpret_cast<uint8_t*>(&trigger->m_scriptRes), in.scriptRes);
        trigger->m_trapDetectionDifficulty = in.trapDetectDiff;
        trigger->m_trapDisarmingDifficulty = in.trapDisarmDiff;
        trigger->m_trapActivated = in.trapActivated;
        trigger->m_trapDetected = in.trapDetected;
        trigger->m_posTrapOrigin.x = in.trapX;
        trigger->m_posTrapOrigin.y = in.trapY;
        trigger->m_keyType = CResRef(in.keyType.c_str());
        {
            oracle_test::EntryPatch displayPatch(addresses.displayText4,
                reinterpret_cast<const void*>(&DisplayTextStub));
            CString message(in.message.c_str());
            trigger->CGameTrigger::DebugDump(message, in.echo ? TRUE : FALSE);
        }
        const std::string ourLog = Join(g_log);
        delete[] areaStorage;
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
    }

    delete[] ourWorldStorage;
    delete[] ourChitinStorage;
}

// ---------------------------------------------------------------------------
// 0x47FE70 CGameContainer::SetCursor

const void* g_expectedCursor = nullptr;
const void* g_expectedBaseObject = nullptr;
const void* g_expectedArray = nullptr;
const void* g_expectedSprite = nullptr;
const void* g_expectedWorldObj = nullptr;
int g_selectedPortrait = 0;
std::vector<uint8_t> g_shareRcs;
size_t g_shareIndex = 0;

void __fastcall CursorSetCursorStub(void* self, void* edx, INT cursorId, BOOLEAN force)
{
    (void)edx;
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "cursorSet self=%s id=%d force=%d",
        SelfOk(self, g_expectedCursor).c_str(), static_cast<int>(cursorId), static_cast<int>(force));
    Log(buffer);
}

void __fastcall CursorSetGreyScaleStub(void* self, void* edx, BOOLEAN grey)
{
    (void)edx;
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "cursorGrey self=%s grey=%d",
        SelfOk(self, g_expectedCursor).c_str(), static_cast<int>(grey));
    Log(buffer);
}

void __fastcall BaseSetCursorStub(void* self, void* edx, LONG toolTip)
{
    (void)edx;
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "baseSetCursor self=%s tooltip=%ld",
        SelfOk(self, g_expectedBaseObject).c_str(), static_cast<long>(toolTip));
    Log(buffer);
}

int __fastcall SelectedCharacterStub(void* self, void* edx)
{
    (void)edx;
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "selected self=%s val=%d",
        SelfOk(self, g_expectedWorldObj).c_str(), g_selectedPortrait);
    Log(buffer);
    return g_selectedPortrait;
}

BYTE __fastcall GetShareStub(void* self, void* edx, LONG index, BYTE threadNum, CGameObject** ptr, DWORD timeout)
{
    (void)edx;
    uint8_t rc = 0;
    if (g_shareIndex < g_shareRcs.size()) {
        rc = g_shareRcs[g_shareIndex++];
    }
    if (rc == 0 && ptr != nullptr) {
        *ptr = reinterpret_cast<CGameObject*>(const_cast<void*>(g_expectedSprite));
    }
    char buffer[224];
    std::snprintf(buffer, sizeof(buffer), "getShare self=%s index=%ld thread=%u ptr=%s timeout=0x%08lX rc=%u",
        SelfOk(self, g_expectedArray).c_str(), static_cast<long>(index), static_cast<unsigned>(threadNum),
        ptr == nullptr ? "null" : "set", static_cast<unsigned long>(timeout), static_cast<unsigned>(rc));
    Log(buffer);
    return rc;
}

BYTE __fastcall ReleaseShareStub(void* self, void* edx, LONG index, BYTE threadNum, DWORD timeout)
{
    (void)edx;
    char buffer[200];
    std::snprintf(buffer, sizeof(buffer), "releaseShare self=%s index=%ld thread=%u timeout=0x%08lX",
        SelfOk(self, g_expectedArray).c_str(), static_cast<long>(index), static_cast<unsigned>(threadNum),
        static_cast<unsigned long>(timeout));
    Log(buffer);
    return 0;
}

struct SetCursorInput {
    std::string name;
    int16_t state;
    uint8_t iconIndex;
    uint8_t groupCount;
    int16_t numCharacters;
    int16_t selectedPortrait;
    int32_t characterId;
    uint32_t flags;
    uint16_t trapActivated;
    uint16_t trapDetected;
    int32_t tooltip;
    uint8_t skillOpenLock;
    uint8_t skillDisableDevice;
    std::vector<uint8_t> shareRcs;
};

std::vector<SetCursorInput> SetCursorInputs()
{
    std::vector<SetCursorInput> inputs;
    auto add = [&](const SetCursorInput& in) { inputs.push_back(in); };
    SetCursorInput base {};
    base.name = "state 0 empty group";
    base.state = 0;
    base.groupCount = 0;
    base.iconIndex = 0;
    base.numCharacters = 1;
    base.selectedPortrait = 0;
    base.characterId = 0x1234;
    base.flags = 0;
    base.trapActivated = 0;
    base.trapDetected = 0;
    base.tooltip = 7;
    base.skillOpenLock = 0;
    base.skillDisableDevice = 0;
    base.shareRcs = { 0 };
    add(base);
    SetCursorInput in = base;
    in.name = "state 0 one member";
    in.groupCount = 1;
    add(in);
    in = base;
    in.name = "state 0 three members";
    in.groupCount = 3;
    add(in);
    in = base;
    in.name = "state 1 base";
    in.state = 1;
    add(in);
    in = base;
    in.name = "state 3 base";
    in.state = 3;
    in.tooltip = -3;
    add(in);
    const uint8_t icons[] = { 12, 18, 20, 40, 255 };
    for (uint8_t icon : icons) {
        for (uint32_t flags : { 0u, 1u }) {
            in = base;
            char buf[64];
            std::snprintf(buf, sizeof(buf), "state 2 icon %u flags %u", static_cast<unsigned>(icon), flags);
            in.name = buf;
            in.state = 2;
            in.iconIndex = icon;
            in.flags = flags;
            add(in);
        }
    }
    struct Icon36 {
        const char* name;
        uint32_t flags;
        uint16_t trapActivated;
        uint16_t trapDetected;
        int16_t selectedPortrait;
        int16_t numCharacters;
        int32_t characterId;
        uint8_t openLock;
        uint8_t disableDevice;
        std::vector<uint8_t> rcs;
    };
    const Icon36 icon36[] = {
        { "icon36 unlocked untrapped base", 0, 0, 0, 0, 1, 0x1234, 0, 0, {} },
        { "icon36 locked openlock zero grey", 1, 0, 0, 0, 1, 0x1234, 0, 1, { 0 } },
        { "icon36 locked openlock nonzero", 1, 0, 0, 0, 1, 0x1234, 5, 0, { 0 } },
        { "icon36 trapped disarm zero grey", 1, 1, 1, 1, 2, 0x5678, 0, 0, { 0 } },
        { "icon36 trapped disarm nonzero", 1, 1, 1, 1, 2, 0x5678, 0, 9, { 0 } },
        { "icon36 trapped detected zero locked", 1, 1, 0, 0, 1, 0x1234, 0, 0, { 0 } },
        { "icon36 trapped active only locked", 1, 1, 0, 0, 1, 0x1234, 0, 0, { 0 } },
        { "icon36 trapped active only unlocked", 0, 1, 0, 0, 1, 0x1234, 0, 0, { 0 } },
        { "icon36 share retry shared then success", 1, 0, 0, 0, 1, 0x1234, 0, 1, { 4, 0 } },
        { "icon36 share retry denied shared success", 1, 0, 0, 0, 1, 0x1234, 5, 0, { 5, 4, 0 } },
        { "icon36 share failure deleted", 1, 0, 0, 0, 1, 0x1234, 0, 0, { 2 } },
        { "icon36 portrait out of range", 1, 0, 0, 5, 1, 0x1234, 0, 0, { 2 } },
    };
    for (const Icon36& row : icon36) {
        in = base;
        in.name = row.name;
        in.state = 2;
        in.iconIndex = 36;
        in.flags = row.flags;
        in.trapActivated = row.trapActivated;
        in.trapDetected = row.trapDetected;
        in.selectedPortrait = row.selectedPortrait;
        in.numCharacters = row.numCharacters;
        in.characterId = row.characterId;
        in.skillOpenLock = row.openLock;
        in.skillDisableDevice = row.disableDevice;
        in.shareRcs = row.rcs;
        add(in);
    }
    return inputs;
}

void ContainerSetCursorCase(CaseContext& ctx)
{
    const OurAddresses& addresses = GetOurAddresses();
    GlobalsRestore restore;
    OriginalGlobalsGuard originalGlobals;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    uint8_t* originalCursor = nullptr;
    uint8_t* originalWorld = nullptr;
    uint8_t* originalSprite = nullptr;
    void* worldVtable[0xE0 / 4] = {};

    ctx.SetInputs("allocate setcursor fixtures");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kChitinSize);
        originalGame = OriginalBlock(kGameSize);
        originalCursor = OriginalBlock(0x100);
        originalWorld = OriginalBlock(0x40);
        originalSprite = OriginalBlock(0x900);
        Put<uint32_t>(originalChitin, kChitinObjectGame, Ptr32(originalGame));
        Put<uint32_t>(originalChitin, kChitinObjectCursor, Ptr32(originalCursor));
        Put<uint32_t>(originalChitin, kChitinEngineWorld, Ptr32(originalWorld));
    });
    originalGlobals.Set(Ptr32(originalChitin), Ptr32(originalChitin));
    for (void*& slot : worldVtable) {
        slot = reinterpret_cast<void*>(&SelectedCharacterStub);
    }
    Put<uint32_t>(originalWorld, 0, Ptr32(worldVtable));

    uint8_t* ourChitinStorage = new uint8_t[sizeof(CBaldurChitin)]();
    CBaldurChitin* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage);
    uint8_t* ourCursorStorage = new uint8_t[sizeof(CInfCursor)]();
    CInfCursor* ourCursor = reinterpret_cast<CInfCursor*>(ourCursorStorage);
    uint8_t* ourWorldStorage = new uint8_t[0x40]();
    uint8_t* ourSpriteStorage = new uint8_t[0x900]();
    Put<uint32_t>(ourWorldStorage, 0, Ptr32(worldVtable));
    ourChitin->m_pObjectCursor = ourCursor;
    ourChitin->m_pEngineWorld = reinterpret_cast<CScreenWorld*>(ourWorldStorage);
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    const std::vector<SetCursorInput> inputs = SetCursorInputs();
    for (const SetCursorInput& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        ctx.CallOriginal([&] {
            std::memset(originalGame, 0, kGameSize);
            std::memset(originalSprite, 0, 0x900);
            Put<int16_t>(originalGame, kGameState, in.state);
            Put<uint8_t>(originalGame, kGameIconIndex, in.iconIndex);
            Put<int32_t>(originalGame, kGroupMemberCount, in.groupCount);
            Put<int16_t>(originalGame, kGameNumCharacters, in.numCharacters);
            Put<int32_t>(originalGame, kGameCharPortraits, in.characterId);
            Put<uint32_t>(originalSprite, 0, 0);
            originalSprite[kSpriteOpenLock] = in.skillOpenLock;
            originalSprite[kSpriteDisableDevice] = in.skillDisableDevice;
            uint8_t* object = OriginalBlock(0x900);
            Put<uint32_t>(object, kContainerFlags, in.flags);
            Put<uint16_t>(object, kContainerTrapActivated, in.trapActivated);
            Put<uint16_t>(object, kContainerTrapDetected, in.trapDetected);
            g_expectedCursor = originalCursor;
            g_expectedBaseObject = object;
            g_expectedArray = originalGame + kGameObjectArray;
            g_expectedSprite = originalSprite;
            g_expectedWorldObj = originalWorld;
            g_selectedPortrait = in.selectedPortrait;
            g_shareRcs = in.shareRcs;
            g_shareIndex = 0;
            {
                oracle_test::EntryPatch cursorPatch(kOriginalCursorSetCursor,
                    reinterpret_cast<const void*>(&CursorSetCursorStub));
                oracle_test::EntryPatch greyPatch(kOriginalCursorSetGreyScale,
                    reinterpret_cast<const void*>(&CursorSetGreyScaleStub));
                oracle_test::EntryPatch basePatch(kOriginalBaseSetCursor,
                    reinterpret_cast<const void*>(&BaseSetCursorStub));
                oracle_test::EntryPatch sharePatch(kOriginalGetShare,
                    reinterpret_cast<const void*>(&GetShareStub));
                oracle_test::EntryPatch releasePatch(kOriginalReleaseShare,
                    reinterpret_cast<const void*>(&ReleaseShareStub));
                reinterpret_cast<void(__fastcall*)(void*, void*, LONG)>(kContainerSetCursor)(
                    object, nullptr, in.tooltip);
            }
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        auto* gameStorage = new uint8_t[sizeof(CInfGame)]();
        auto* game = reinterpret_cast<CInfGame*>(gameStorage);
        ourChitin->m_pObjectGame = game;
        game->m_nState = in.state;
        game->m_iconIndex = in.iconIndex;
        for (uint8_t i = 0; i < in.groupCount; ++i) {
            game->m_group.m_memberList.AddTail(reinterpret_cast<LONG*>(static_cast<uintptr_t>(0x100 + i)));
        }
        game->m_nCharacters = in.numCharacters;
        for (int i = 0; i < 6; ++i) {
            game->m_characterPortraits[i] = i == 0 ? in.characterId : 0;
        }
        std::memset(ourSpriteStorage, 0, 0x900);
        ourSpriteStorage[kSpriteOpenLock] = in.skillOpenLock;
        ourSpriteStorage[kSpriteDisableDevice] = in.skillDisableDevice;
        auto* storage = new uint8_t[sizeof(CGameContainer)]();
        auto* container = reinterpret_cast<CGameContainer*>(storage);
        container->m_dwFlags = in.flags;
        container->m_trapActivated = in.trapActivated;
        container->m_trapDetected = in.trapDetected;
        g_expectedCursor = ourCursor;
        g_expectedBaseObject = container;
        g_expectedArray = &game->m_cObjectArray;
        g_expectedSprite = ourSpriteStorage;
        g_expectedWorldObj = ourWorldStorage;
        g_selectedPortrait = in.selectedPortrait;
        g_shareRcs = in.shareRcs;
        g_shareIndex = 0;
        {
            oracle_test::EntryPatch cursorPatch(addresses.cursorSetCursor,
                reinterpret_cast<const void*>(&CursorSetCursorStub));
            oracle_test::EntryPatch greyPatch(addresses.cursorSetGreyScale,
                reinterpret_cast<const void*>(&CursorSetGreyScaleStub));
            oracle_test::EntryPatch basePatch(addresses.baseSetCursor,
                reinterpret_cast<const void*>(&BaseSetCursorStub));
            oracle_test::EntryPatch sharePatch(addresses.getShare,
                reinterpret_cast<const void*>(&GetShareStub));
            oracle_test::EntryPatch releasePatch(addresses.releaseShare,
                reinterpret_cast<const void*>(&ReleaseShareStub));
            container->CGameContainer::SetCursor(in.tooltip);
        }
        const std::string ourLog = Join(g_log);
        game->m_group.m_memberList.RemoveAll();
        delete[] storage;
        delete[] gameStorage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
    }

    delete[] ourSpriteStorage;
    delete[] ourWorldStorage;
    delete[] ourCursorStorage;
    delete[] ourChitinStorage;
}

// ---------------------------------------------------------------------------
// 0x481160 CGameContainer::RefreshRenderPile

const void* g_expectedDimm = nullptr;
const void* g_fakeCellRes = nullptr;
const void* g_fakeHeaderRes = nullptr;
bool g_cellResFound = false;
bool g_headerResFound = false;

struct GroundIconEntry {
    const void* item;
    uint8_t icon[8];
};
std::vector<GroundIconEntry> g_groundIcons;

void* __fastcall GroundIconStub(void* self, void* edx, void* sret)
{
    (void)edx;
    const uint8_t* icon = nullptr;
    bool found = false;
    for (const GroundIconEntry& entry : g_groundIcons) {
        if (entry.item == self) {
            icon = entry.icon;
            found = true;
            break;
        }
    }
    uint8_t zero[8] = {};
    if (icon == nullptr) {
        icon = zero;
    }
    std::memcpy(sret, icon, 8);
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "groundIcon self=%s icon=%s", found ? "ok" : "bad",
        HexBytes(icon, 8).c_str());
    Log(buffer);
    return sret;
}

CRes* __fastcall GetResObjectStub(void* self, void* edx, const void* resRef, uint16_t type, BOOL warn)
{
    (void)edx;
    const uint8_t* bytes = static_cast<const uint8_t*>(resRef);
    CRes* result = nullptr;
    if (type == 1000 && g_cellResFound) {
        result = reinterpret_cast<CRes*>(const_cast<void*>(g_fakeCellRes));
    } else if (type == 1100 && g_headerResFound) {
        result = reinterpret_cast<CRes*>(const_cast<void*>(g_fakeHeaderRes));
    }
    char buffer[224];
    std::snprintf(buffer, sizeof(buffer), "getRes self=%s type=%u warn=%d res=%s result=%s",
        SelfOk(self, g_expectedDimm).c_str(), static_cast<unsigned>(type), static_cast<int>(warn),
        HexBytes(bytes, 8).c_str(), result == nullptr ? "null" : (type == 1000 ? "cell" : "header"));
    Log(buffer);
    return result;
}

const char* ResKind(const void* res)
{
    if (res == nullptr) {
        return "null";
    }
    if (res == g_fakeCellRes) {
        return "cell";
    }
    if (res == g_fakeHeaderRes) {
        return "header";
    }
    return "other";
}

const char* ResKind(uint32_t raw)
{
    return ResKind(reinterpret_cast<const void*>(static_cast<uintptr_t>(raw)));
}

int __fastcall CResRequestStub(void* self, void* edx)
{
    (void)edx;
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "request self=%s kind=%s", SelfOk(self, nullptr).c_str(),
        ResKind(self));
    Log(buffer);
    return 0;
}

int __fastcall CResCancelRequestStub(void* self, void* edx)
{
    (void)edx;
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "cancel self=%s kind=%s", SelfOk(self, nullptr).c_str(),
        ResKind(self));
    Log(buffer);
    return 0;
}

struct RefreshItem {
    bool present;
    std::string icon;
};

struct RefreshInput {
    std::string name;
    uint16_t type;
    std::vector<RefreshItem> items;
    bool cellResFound;
    bool headerResFound;
    bool initialPRes;
    uint8_t initialLoading;
    std::string initialRes;
    std::string initialHeaderRes;
    bool initialHeaderPRes;
    uint8_t initialHeaderLoading;
    int16_t initialFrame;
    int16_t initialSequence;
    int32_t initialDoubleSize;
    uint8_t cacheHeader;
    uint8_t pileCount;
};

std::vector<RefreshInput> RefreshInputs()
{
    std::vector<RefreshInput> inputs;
    auto add = [&](const RefreshInput& in) { inputs.push_back(in); };
    RefreshInput base {};
    base.type = 4;
    base.cellResFound = true;
    base.headerResFound = true;
    base.initialLoading = 0;
    base.initialHeaderLoading = 0;
    base.initialFrame = 0x1111;
    base.initialSequence = 0x2222;
    base.initialDoubleSize = 0x33333333;
    base.cacheHeader = 0xAA;
    base.pileCount = 2;
    base.items = { RefreshItem { true, "GSACK01" } };
    RefreshInput in = base;
    in.name = "type 1 no-op";
    in.type = 1;
    add(in);
    in = base;
    in.name = "type 4 empty list";
    in.items.clear();
    add(in);
    in = base;
    in.name = "one item both resources found";
    add(in);
    in = base;
    in.name = "one item cell resource missing";
    in.cellResFound = false;
    add(in);
    in = base;
    in.name = "one item header resource missing";
    in.headerResFound = false;
    add(in);
    in = base;
    in.name = "one item both resources missing";
    in.cellResFound = false;
    in.headerResFound = false;
    add(in);
    in = base;
    in.name = "empty ground icon leaves cell empty";
    in.items = { RefreshItem { true, "" } };
    add(in);
    in = base;
    in.name = "empty icon then real icon";
    in.items = { RefreshItem { true, "" }, RefreshItem { true, "ICON02" } };
    add(in);
    in = base;
    in.name = "three items";
    in.items = { RefreshItem { true, "ICON01" }, RefreshItem { true, "ICON02" }, RefreshItem { true, "ICON03" } };
    add(in);
    in = base;
    in.name = "four items capped at three";
    in.items = { RefreshItem { true, "ICON01" }, RefreshItem { true, "ICON02" }, RefreshItem { true, "ICON03" },
        RefreshItem { true, "ICON04" } };
    add(in);
    in = base;
    in.name = "null entries between items";
    in.items = { RefreshItem { true, "ICON01" }, RefreshItem { false, "" }, RefreshItem { true, "ICON02" },
        RefreshItem { false, "" }, RefreshItem { true, "ICON03" } };
    add(in);
    in = base;
    in.name = "existing cell same resref skips set";
    in.initialPRes = true;
    in.initialLoading = 1;
    in.initialRes = "GSACK01";
    in.initialHeaderRes = "GSACK01";
    in.initialHeaderPRes = true;
    in.initialHeaderLoading = 1;
    add(in);
    in = base;
    in.name = "existing cell different resref cancels request";
    in.initialPRes = true;
    in.initialLoading = 1;
    in.initialRes = "OLDICON";
    in.initialHeaderRes = "OLDHDR";
    in.initialHeaderPRes = true;
    in.initialHeaderLoading = 1;
    add(in);
    in = base;
    in.name = "existing cell different resref not loading";
    in.initialPRes = true;
    in.initialLoading = 0;
    in.initialRes = "OLDICON";
    in.initialHeaderRes = "OLDHDR";
    add(in);
    return inputs;
}

void DescribeOriginalCells(const uint8_t* container, std::string& text)
{
    char buf[256];
    std::snprintf(buf, sizeof(buf), "pile=%u cache=0x%02X",
        static_cast<unsigned>(container[kContainerPileCount]),
        static_cast<unsigned>(Get<uint8_t>(static_cast<const uint8_t*>(g_fakeCellRes), kResCellCacheHeader)));
    text += buf;
    for (int i = 0; i < 3; ++i) {
        const uint8_t* cell = container + kContainerPileVidCell + static_cast<size_t>(i) * kCellSize;
        std::snprintf(buf, sizeof(buf),
            " c%d[res=%s pRes=%s load=%u hRes=%s hpRes=%s hload=%u frame=%d seq=%d double=%ld]",
            i, HexBytes(cell + kCellResRef, 8).c_str(), ResKind(Get<uint32_t>(cell, kCellPRes)),
            static_cast<unsigned>(cell[kCellLoading]), HexBytes(cell + kCellHeaderResRef, 8).c_str(),
            ResKind(Get<uint32_t>(cell, kCellHeaderPRes)),
            static_cast<unsigned>(cell[kCellHeaderLoading]), static_cast<int>(Get<int16_t>(cell, kCellCurrentFrame)),
            static_cast<int>(Get<int16_t>(cell, kCellCurrentSequence)),
            static_cast<long>(Get<int32_t>(cell, kCellDoubleSize)));
        text += buf;
    }
}

void DescribeOurCells(const CGameContainer* container, std::string& text)
{
    char buf[256];
    std::snprintf(buf, sizeof(buf), "pile=%u cache=0x%02X", static_cast<unsigned>(container->m_nPileVidCell),
        static_cast<unsigned>(Get<uint8_t>(static_cast<const uint8_t*>(g_fakeCellRes), kResCellCacheHeader)));
    text += buf;
    for (int i = 0; i < 3; ++i) {
        const CVidCell& cell = container->m_pileVidCell[i];
        std::snprintf(buf, sizeof(buf),
            " c%d[res=%s pRes=%s load=%u hRes=%s hpRes=%s hload=%u frame=%d seq=%d double=%ld]",
            i, HexBytes(reinterpret_cast<const uint8_t*>(&cell.cResRef), 8).c_str(),
            ResKind(cell.pRes), static_cast<unsigned>(cell.bLoading),
            HexBytes(reinterpret_cast<const uint8_t*>(&cell.m_header.cResRef), 8).c_str(),
            ResKind(cell.m_header.pRes), static_cast<unsigned>(cell.m_header.bLoading),
            static_cast<int>(cell.m_nCurrentFrame), static_cast<int>(cell.m_nCurrentSequence),
            static_cast<long>(cell.m_bDoubleSize));
        text += buf;
    }
}

void RefreshRenderPileCase(CaseContext& ctx)
{
    const OurAddresses& addresses = GetOurAddresses();
    GlobalsRestore restore;
    OriginalGlobalsGuard originalGlobals;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalCellRes = nullptr;
    uint8_t* originalHeaderRes = nullptr;
    uint8_t* ourChitinStorage = nullptr;
    uint8_t* ourCellRes = nullptr;
    uint8_t* ourHeaderRes = nullptr;

    ctx.SetInputs("allocate refresh fixtures");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(0x1000);
        originalCellRes = OriginalBlock(0x100);
        originalHeaderRes = OriginalBlock(0x100);
    });
    originalGlobals.Set(Ptr32(originalChitin), Ptr32(originalChitin));
    ourChitinStorage = new uint8_t[sizeof(CChitin)]();
    auto* ourChitin = reinterpret_cast<CChitin*>(ourChitinStorage);
    ourCellRes = new uint8_t[0x100]();
    ourHeaderRes = new uint8_t[0x100]();
    g_pChitin = ourChitin;
    g_pBaldurChitin = restore.baldur;

    const std::vector<RefreshInput> inputs = RefreshInputs();
    for (const RefreshInput& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        std::string originalState;
        ctx.CallOriginal([&] {
            g_expectedDimm = originalChitin + kChitinDimm;
            g_fakeCellRes = originalCellRes;
            g_fakeHeaderRes = originalHeaderRes;
            g_cellResFound = in.cellResFound;
            g_headerResFound = in.headerResFound;
            originalCellRes[kResCellCacheHeader] = in.cacheHeader;
            uint8_t* object = OriginalBlock(0x900);
            Put<uint16_t>(object, kContainerType, in.type);
            Put<uint8_t>(object, kContainerPileCount, in.pileCount);
            uint8_t* cell0 = object + kContainerPileVidCell;
            NameBytes(cell0 + kCellResRef, in.initialRes);
            NameBytes(cell0 + kCellHeaderResRef, in.initialHeaderRes);
            Put<uint32_t>(cell0, kCellPRes, in.initialPRes ? Ptr32(originalCellRes) : 0u);
            cell0[kCellLoading] = in.initialLoading;
            cell0[kCellHeaderLoading] = in.initialHeaderLoading;
            Put<uint32_t>(cell0, kCellHeaderPRes, in.initialHeaderPRes ? Ptr32(originalHeaderRes) : 0u);
            Put<int16_t>(cell0, kCellCurrentFrame, in.initialFrame);
            Put<int16_t>(cell0, kCellCurrentSequence, in.initialSequence);
            Put<int32_t>(cell0, kCellDoubleSize, in.initialDoubleSize);
            for (int i = 1; i < 3; ++i) {
                uint8_t* cell = cell0 + static_cast<size_t>(i) * kCellSize;
                Put<int16_t>(cell, kCellCurrentFrame, static_cast<int16_t>(0x100 + i));
                Put<int16_t>(cell, kCellCurrentSequence, static_cast<int16_t>(0x200 + i));
                Put<int32_t>(cell, kCellDoubleSize, 0x11111111);
            }

            g_groundIcons.clear();
            uint8_t* previous = nullptr;
            for (const RefreshItem& spec : in.items) {
                uint8_t* node = OriginalBlock(kNodeSize);
                uint8_t* item = nullptr;
                if (spec.present) {
                    item = OriginalBlock(0x40);
                    GroundIconEntry entry;
                    entry.item = item;
                    NameBytes(entry.icon, spec.icon);
                    g_groundIcons.push_back(entry);
                }
                Put<uint32_t>(node, kListNodeNext, 0);
                Put<uint32_t>(node, kListNodePrev, Ptr32(previous));
                Put<uint32_t>(node, kListNodeData, item != nullptr ? Ptr32(item) : 0u);
                if (previous != nullptr) {
                    Put<uint32_t>(previous, kListNodeNext, Ptr32(node));
                } else {
                    Put<uint32_t>(object, kContainerListHead, Ptr32(node));
                }
                previous = node;
            }
            if (previous != nullptr) {
                Put<uint32_t>(object, kContainerListTail, Ptr32(previous));
            }
            Put<uint32_t>(object, kContainerListCount, static_cast<uint32_t>(in.items.size()));
            {
                oracle_test::EntryPatch groundPatch(kOriginalGetGroundIcon,
                    reinterpret_cast<const void*>(&GroundIconStub));
                oracle_test::EntryPatch resPatch(kOriginalGetResObject,
                    reinterpret_cast<const void*>(&GetResObjectStub));
                oracle_test::EntryPatch requestPatch(kOriginalCResRequest,
                    reinterpret_cast<const void*>(&CResRequestStub));
                oracle_test::EntryPatch cancelPatch(kOriginalCResCancelRequest,
                    reinterpret_cast<const void*>(&CResCancelRequestStub));
                reinterpret_cast<void(__fastcall*)(void*, void*)>(kRefreshRenderPile)(object, nullptr);
            }
            DescribeOriginalCells(object, originalState);
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        g_expectedDimm = &ourChitin->cDimm;
        g_fakeCellRes = ourCellRes;
        g_fakeHeaderRes = ourHeaderRes;
        g_cellResFound = in.cellResFound;
        g_headerResFound = in.headerResFound;
        ourCellRes[kResCellCacheHeader] = in.cacheHeader;
        auto* storage = new uint8_t[sizeof(CGameContainer)]();
        auto* container = reinterpret_cast<CGameContainer*>(storage);
        container->m_containerType = in.type;
        container->m_nPileVidCell = in.pileCount;
        CVidCell& cell0 = container->m_pileVidCell[0];
        cell0.bLoading = in.initialLoading;
        cell0.pRes = in.initialPRes ? reinterpret_cast<CResCell*>(ourCellRes) : nullptr;
        cell0.cResRef = CResRef(in.initialRes.c_str());
        cell0.m_header.bLoading = in.initialHeaderLoading;
        cell0.m_header.pRes = in.initialHeaderPRes ? reinterpret_cast<CResCellHeader*>(ourHeaderRes) : nullptr;
        cell0.m_header.cResRef = CResRef(in.initialHeaderRes.c_str());
        cell0.m_nCurrentFrame = in.initialFrame;
        cell0.m_nCurrentSequence = in.initialSequence;
        cell0.m_bDoubleSize = in.initialDoubleSize;
        for (int i = 1; i < 3; ++i) {
            CVidCell& cell = container->m_pileVidCell[i];
            cell.bLoading = 0;
            cell.pRes = nullptr;
            cell.cResRef = CResRef("");
            cell.m_header.bLoading = 0;
            cell.m_header.pRes = nullptr;
            cell.m_header.cResRef = CResRef("");
            cell.m_nCurrentFrame = static_cast<SHORT>(0x100 + i);
            cell.m_nCurrentSequence = static_cast<SHORT>(0x200 + i);
            cell.m_bDoubleSize = 0x11111111;
        }
        g_groundIcons.clear();
        std::vector<uint8_t*> ourItemStorage;
        for (const RefreshItem& spec : in.items) {
            CItem* item = nullptr;
            if (spec.present) {
                auto* itemStorage = new uint8_t[0x40]();
                item = reinterpret_cast<CItem*>(itemStorage);
                GroundIconEntry entry;
                entry.item = item;
                NameBytes(entry.icon, spec.icon);
                g_groundIcons.push_back(entry);
                ourItemStorage.push_back(itemStorage);
            }
            container->m_lstItems.AddTail(item);
        }
        {
            oracle_test::EntryPatch groundPatch(addresses.getGroundIcon,
                reinterpret_cast<const void*>(&GroundIconStub));
            oracle_test::EntryPatch resPatch(addresses.getResObject,
                reinterpret_cast<const void*>(&GetResObjectStub));
            oracle_test::EntryPatch requestPatch(addresses.cresRequest,
                reinterpret_cast<const void*>(&CResRequestStub));
            oracle_test::EntryPatch cancelPatch(addresses.cresCancelRequest,
                reinterpret_cast<const void*>(&CResCancelRequestStub));
            container->CGameContainer::RefreshRenderPile();
        }
        const std::string ourLog = Join(g_log);
        std::string ourState;
        DescribeOurCells(container, ourState);
        container->m_lstItems.RemoveAll();
        for (uint8_t* itemStorage : ourItemStorage) {
            delete[] itemStorage;
        }
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalState, ourState);
    }

    delete[] ourHeaderRes;
    delete[] ourCellRes;
    delete[] ourChitinStorage;
}

// ---------------------------------------------------------------------------
// 0x481350 CGameContainer::OpenContainer

const void* g_expectedHandler = nullptr;
const void* g_expectedOpenArea = nullptr;
int32_t g_subTarget = 0;

void LogMessage(const uint8_t* at, SHORT force, const char* selfStatus)
{
    char buffer[320];
    const uint16_t word = Get<uint16_t>(at, kMsgPayload);
    if (word == kTriggerOpened) {
        std::snprintf(buffer, sizeof(buffer),
            "addMsg handler=%s msg=trigger source=%ld target=%ld id=0x%04X specific=%ld flags=0x%08lX s2=%ld s3=%ld force=%d",
            selfStatus, static_cast<long>(Get<int32_t>(at, kMsgSource)),
            static_cast<long>(Get<int32_t>(at, kMsgTarget)), static_cast<unsigned>(word),
            static_cast<long>(Get<int32_t>(at, kMsgTriggerSpecific)),
            static_cast<unsigned long>(Get<uint32_t>(at, kMsgTriggerFlags)),
            static_cast<long>(Get<int32_t>(at, kMsgTriggerSpecific2)),
            static_cast<long>(Get<int32_t>(at, kMsgTriggerSpecific3)), static_cast<int>(force));
    } else {
        std::snprintf(buffer, sizeof(buffer),
            "addMsg handler=%s msg=status source=%ld target=%ld flags=0x%08lX trapDetected=%u trapActivated=%u force=%d",
            selfStatus, static_cast<long>(Get<int32_t>(at, kMsgSource)),
            static_cast<long>(Get<int32_t>(at, kMsgTarget)),
            static_cast<unsigned long>(Get<uint32_t>(at, kMsgStatusFlags)),
            static_cast<unsigned>(Get<uint16_t>(at, kMsgStatusTrapDetected)),
            static_cast<unsigned>(Get<uint16_t>(at, kMsgStatusTrapActivated)), static_cast<int>(force));
    }
    Log(buffer);
}

SHORT __fastcall AddMessageStub(void* self, void* edx, CMessage* message, BOOL force)
{
    (void)edx;
    if (message == nullptr) {
        Log(std::string("addMsg handler=") + SelfOk(self, g_expectedHandler) + " msg=null");
        return 0;
    }
    LogMessage(reinterpret_cast<const uint8_t*>(message), static_cast<SHORT>(force),
        SelfOk(self, g_expectedHandler).c_str());
    return 0;
}

LONG __fastcall Sub46DAE0Stub(void* self, void* edx, INT x, INT y, const CAIObjectType* type, int a4,
    const BYTE* terrain, int a6, int a7, int a8, int a9)
{
    (void)edx;
    char buffer[320];
    std::snprintf(buffer, sizeof(buffer),
        "sub46 self=%s x=%d y=%d name=\"%s\" ea=%u general=%u race=%u class=%u spec=%u gender=%u align=%u "
        "instance=%d av=%u mask=%d a4=%d terrain=%s a6=%d a7=%d a8=%d a9=%d",
        SelfOk(self, g_expectedOpenArea).c_str(), static_cast<int>(x), static_cast<int>(y),
        Escape(ReadCString(type)).c_str(), static_cast<unsigned>(type->m_nEnemyAlly),
        static_cast<unsigned>(type->m_nGeneral), static_cast<unsigned>(type->m_nRace),
        static_cast<unsigned>(type->m_nClass), static_cast<unsigned>(type->m_nSpecific),
        static_cast<unsigned>(type->m_nGender), static_cast<unsigned>(type->m_nAlignment),
        static_cast<int>(type->m_nInstance), static_cast<unsigned>(type->m_nAvClass),
        static_cast<int>(type->m_nClassMask), static_cast<int>(a4), terrain == nullptr ? "null" : "set",
        static_cast<int>(a6), static_cast<int>(a7), static_cast<int>(a8), static_cast<int>(a9));
    Log(buffer);
    return g_subTarget;
}

std::string DescribeTrigger(const uint8_t* data)
{
    if (data == nullptr) {
        return "null";
    }
    char buffer[200];
    std::snprintf(buffer, sizeof(buffer), "id=0x%04X spec=%ld flags=0x%08lX",
        static_cast<unsigned>(Get<uint16_t>(data, 0)), static_cast<long>(Get<int32_t>(data, 2)),
        static_cast<unsigned long>(Get<uint32_t>(data, 0x42)));
    return buffer;
}

std::string DescribeOriginalPending(const uint8_t* container)
{
    const uint8_t* list = container + kTriggerPendingTriggers;
    const uint32_t head = Get<uint32_t>(list, 4);
    const uint32_t tail = Get<uint32_t>(list, 8);
    const uint32_t count = Get<uint32_t>(list, 0xC);
    char buffer[260];
    std::snprintf(buffer, sizeof(buffer), "pending count=%u head=%s tail=%s", count, head != 0 ? "set" : "null",
        tail != 0 ? "set" : "null");
    std::string text = buffer;
    if (head != 0) {
        const uint8_t* node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(head));
        const uint32_t data = Get<uint32_t>(node, 8);
        text += " trigger=" + DescribeTrigger(reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(data)));
    }
    return text;
}

std::string DescribeOurPending(CGameContainer* container)
{
    char buffer[260];
    std::snprintf(buffer, sizeof(buffer), "pending count=%d head=%s tail=%s",
        container->m_pendingTriggers.GetCount(),
        container->m_pendingTriggers.GetHeadPosition() != nullptr ? "set" : "null",
        container->m_pendingTriggers.GetTailPosition() != nullptr ? "set" : "null");
    std::string text = buffer;
    POSITION pos = container->m_pendingTriggers.GetHeadPosition();
    if (pos != nullptr) {
        CAITrigger* trigger = container->m_pendingTriggers.GetNext(pos);
        text += " trigger=" + DescribeTrigger(reinterpret_cast<const uint8_t*>(trigger));
    }
    return text;
}

struct OpenInput {
    std::string name;
    uint16_t trapActivated;
    uint16_t trapDetected;
    uint32_t flags;
    int32_t id;
    int32_t posX;
    int32_t posY;
    std::string ownedBy;
    int32_t subTarget;
};

std::vector<OpenInput> OpenInputs()
{
    std::vector<OpenInput> inputs;
    auto add = [&](const OpenInput& in) { inputs.push_back(in); };
    OpenInput base {};
    base.name = "trap not active";
    base.trapActivated = 0;
    base.trapDetected = 0;
    base.flags = 0;
    base.id = 0x1234;
    base.posX = 100;
    base.posY = 200;
    base.ownedBy = "AR1000";
    base.subTarget = 0x5678;
    add(base);
    OpenInput in = base;
    in.name = "trap active reset clear";
    in.trapActivated = 1;
    in.trapDetected = 1;
    add(in);
    in = base;
    in.name = "trap active reset flag set";
    in.trapActivated = 1;
    in.trapDetected = 0;
    in.flags = 0x8;
    add(in);
    in = base;
    in.name = "trap active reset flag set other bits";
    in.trapActivated = 1;
    in.trapDetected = 1;
    in.flags = 0x108;
    in.subTarget = -1;
    add(in);
    in = base;
    in.name = "trap active all flags all ones";
    in.trapActivated = 0xFFFF;
    in.trapDetected = 0xFFFF;
    in.flags = 0xFFFFFFFFu;
    in.id = 0x7FFFFFFF;
    in.subTarget = 0x7FFFFFFF;
    in.ownedBy = "";
    in.posX = -1000;
    in.posY = -2000;
    add(in);
    in = base;
    in.name = "trap active long owner";
    in.trapActivated = 1;
    in.trapDetected = 0;
    in.flags = 1;
    in.id = -5;
    in.ownedBy = "OWNER1234567890ABCDEFGHIJKLMN";
    in.subTarget = 0x42;
    add(in);
    return inputs;
}

void OpenContainerCase(CaseContext& ctx)
{
    const OurAddresses& addresses = GetOurAddresses();
    GlobalsRestore restore;
    OriginalGlobalsGuard originalGlobals;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    uint8_t* originalArea = nullptr;
    uint8_t* ourChitinStorage = nullptr;

    ctx.SetInputs("allocate opencontainer fixtures");
    ctx.CallOriginal([&] {
        originalChitin = OriginalBlock(kChitinSize);
        originalGame = OriginalBlock(kGameSize);
        originalArea = OriginalBlock(0x200);
        Put<uint32_t>(originalChitin, kChitinObjectGame, Ptr32(originalGame));
        Put<uint8_t>(originalGame, kGameVisibleArea, 0);
        Put<uint32_t>(originalGame, kGameAreas, Ptr32(originalArea));
    });
    originalGlobals.Set(Ptr32(originalChitin), Ptr32(originalChitin));
    ourChitinStorage = new uint8_t[sizeof(CBaldurChitin)]();
    auto* ourChitin = reinterpret_cast<CBaldurChitin*>(ourChitinStorage);
    auto* ourGame = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    auto* ourArea = reinterpret_cast<CGameArea*>(new uint8_t[sizeof(CGameArea)]());
    ourChitin->m_pObjectGame = ourGame;
    ourGame->m_visibleArea = 0;
    ourGame->m_gameAreas[0] = ourArea;
    g_pBaldurChitin = ourChitin;
    g_pChitin = reinterpret_cast<CChitin*>(ourChitin);

    const std::vector<OpenInput> inputs = OpenInputs();
    for (const OpenInput& in : inputs) {
        ctx.SetInputs(in.name);
        g_log.clear();
        std::string originalPending;
        ctx.CallOriginal([&] {
            g_expectedHandler = originalChitin + 0x4980;
            g_expectedOpenArea = originalArea;
            g_subTarget = in.subTarget;
            uint8_t* object = OriginalBlock(0x900);
            Put<int32_t>(object, kObjId, in.id);
            Put<int32_t>(object, kObjPos, in.posX);
            Put<int32_t>(object, kObjPos + 4, in.posY);
            Put<uint16_t>(object, kContainerTrapActivated, in.trapActivated);
            Put<uint16_t>(object, kContainerTrapDetected, in.trapDetected);
            Put<uint32_t>(object, kContainerFlags, in.flags);
            std::memset(object + kContainerOwnedBy, 0, 32);
            std::memcpy(object + kContainerOwnedBy, in.ownedBy.data(),
                in.ownedBy.size() < 32 ? in.ownedBy.size() : 32);
            Put<uint32_t>(object, kTriggerPendingTriggers + 0x18, 10);
            {
                oracle_test::EntryPatch addPatch(kOriginalAddMessage,
                    reinterpret_cast<const void*>(&AddMessageStub));
                oracle_test::EntryPatch subPatch(kOriginalSub46DAE0,
                    reinterpret_cast<const void*>(&Sub46DAE0Stub));
                reinterpret_cast<void(__fastcall*)(void*, void*, const void*)>(kOpenContainer)(
                    object, nullptr, reinterpret_cast<const void*>(kOriginalAnyOne));
            }
            originalPending = DescribeOriginalPending(object);
            char buf[160];
            std::snprintf(buf, sizeof(buf), "trapActivated=%u flags=0x%08lX",
                static_cast<unsigned>(Get<uint16_t>(object, kContainerTrapActivated)),
                static_cast<unsigned long>(Get<uint32_t>(object, kContainerFlags)));
            originalPending += std::string(" ") + buf;
        });
        const std::string originalLog = Join(g_log);

        g_log.clear();
        g_expectedHandler = &ourChitin->m_cMessageHandler;
        g_expectedOpenArea = ourArea;
        g_subTarget = in.subTarget;
        auto* storage = new uint8_t[sizeof(CGameContainer)]();
        auto* container = reinterpret_cast<CGameContainer*>(storage);
        container->m_id = in.id;
        container->m_pos.x = in.posX;
        container->m_pos.y = in.posY;
        container->m_trapActivated = in.trapActivated;
        container->m_trapDetected = in.trapDetected;
        container->m_dwFlags = in.flags;
        std::memset(container->m_ownedBy, 0, sizeof(container->m_ownedBy));
        std::memcpy(container->m_ownedBy, in.ownedBy.data(),
            in.ownedBy.size() < sizeof(container->m_ownedBy) ? in.ownedBy.size() : sizeof(container->m_ownedBy));
        {
            oracle_test::EntryPatch addPatch(addresses.addMessage,
                reinterpret_cast<const void*>(&AddMessageStub));
            oracle_test::EntryPatch subPatch(addresses.sub46dae0,
                reinterpret_cast<const void*>(&Sub46DAE0Stub));
            CAIObjectType user;
            container->CGameContainer::OpenContainer(user);
        }
        const std::string ourLog = Join(g_log);
        std::string ourPending = DescribeOurPending(container);
        {
            char buf[160];
            std::snprintf(buf, sizeof(buf), "trapActivated=%u flags=0x%08lX",
                static_cast<unsigned>(container->m_trapActivated), static_cast<unsigned long>(container->m_dwFlags));
            ourPending += std::string(" ") + buf;
        }
        delete[] storage;

        ctx.CountInputs(1);
        oracle::Compare(ctx, originalLog, ourLog);
        oracle::Compare(ctx, originalPending, ourPending);
    }

    delete[] reinterpret_cast<uint8_t*>(ourArea);
    delete[] reinterpret_cast<uint8_t*>(ourGame);
    delete[] ourChitinStorage;
}

} // namespace

ORACLE_CASE("world_object_big/container_debug_dump", ContainerDebugDumpCase);
ORACLE_CASE("world_object_big/container_set_cursor", ContainerSetCursorCase);
ORACLE_CASE("world_object_big/refresh_render_pile", RefreshRenderPileCase);
ORACLE_CASE("world_object_big/open_container", OpenContainerCase);
ORACLE_CASE("world_object_big/trigger_debug_dump", TriggerDebugDumpCase);
