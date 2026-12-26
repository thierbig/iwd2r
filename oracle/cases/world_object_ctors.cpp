// The five remaining world-object constructors, the original's against
// ours: CGameContainer::CGameContainer(pArea, const CRect&) (0x47C890),
// CGameSpawning::CGameSpawning (0x4C9780), CGameStatic::CGameStatic (0x4CA530),
// CGameText::CGameText (0x4CB340) and CGameTiledObject::CGameTiledObject
// (0x4CC270).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Every object is zeroed storage of the exe's size from the original
// operator new (0x7FC95B) on the original side and zeroed storage of our
// class's sizeof on ours. The constructors run their real base/member
// constructors on both sides (CGameAIBase / CGameObject, CVidCell, CVidFont,
// CResRef, CArray) from the same srand seed where the base rolls rand. The
// engine seams are entry-patched to recording stubs on both sides:
// CGameObjectArray::Add (0x59A0F0), CGameObject::AddToArea (0x4C7BE0),
// CTiledObject::Initialize (0x54E830), CSearchBitmap::AddDoor (0x548EE0),
// CVidCell::GetSequenceLength (0x7ADAE0), CVidFont::SetResRef (0x793170) and
// CGameText::SetText (0x4CB4B0). The named-creatures hash at CGameArea+0xADA
// is a one-slot fake vtable whose AddKey logs the CVariable name (and the
// integer value for the tiled object row, the one that writes it); the
// values it receives are compared.
//
// Only the original is asked to run its real pair of CResHelper SetResRef
// helpers in CGameStatic::CGameStatic and CVidCell::SequenceSet/FrameSet in
// both CGameStatic and CGameText; the static row feeds an empty m_resRef so
// the helper takes its equal-empty early return and never reaches a resource
// manager. CGameText's INFOFONT CVidFont::SetResRef call is stubbed rather
// than resolved. The tiled object's area list is constructed on both sides
// (the original's CPtrList ctor 0x7FB239; our placement new) so AddTail and
// the returned POSITION are real; the list's count/head/tail and the node's
// data pointer are compared.
//
// Add failure arms: the Add stub returns a non-success code and replaces the
// object's vtable pointer with a fake vtable whose slot 0 is a deleting-dtor
// stub (recording `delete this` and its flags, without freeing), so the
// constructor's delete-this path runs on both sides and the fields written
// before Add remain comparable. Success arms write the chosen object id
// through the Add stub's index out-parameter.
//
// The original's g_pChitin/g_pBaldurChitin are zeroed blocks behind the
// original globals; ours are zeroed CBaldurChitin/CInfGame storage with
// m_pObjectGame and the object array member set by name. The state compared
// is a named scalar/array description of every field each constructor writes,
// the point arrays' contents, the tiled-object list state and the stub log.
//
// Calling conventions (objdump of the vanilla exe): __thiscall constructors
// ending in `ret 8` (CGameContainer, CGameSpawning, CGameStatic), `ret 0x10`
// (CGameTiledObject) and `ret 0x14` (CGameText).
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameArea.h"
#include "CGameContainer.h"
#include "CGameObject.h"
#include "CGameObjectArray.h"
#include "CGameSpawning.h"
#include "CGameStatic.h"
#include "CGameText.h"
#include "CGameTiledObject.h"
#include "CInfGame.h"
#include "CResWED.h"
#include "CSearchBitmap.h"
#include "CTiledObject.h"
#include "CVariableHash.h"
#include "CVidCell.h"
#include "CVidFont.h"
#include "msvc_rand.h"
#include "oracle/cases/oracle_hooks.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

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
using OriginalSrandFn = void(__cdecl*)(unsigned int);
using OriginalRandFn = int(__cdecl*)();
using CStringCtorFn = void*(__fastcall*)(void* self, void* edx, const char* text);
using PtrListCtorFn = void*(__fastcall*)(void* self, void* edx, uint32_t blockSize);

constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kCStringCtor = 0x7FCC88;
constexpr uintptr_t kPtrListCtor = 0x7FB239;

constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr size_t kChitinSize = 0x2000;
constexpr size_t kChitinObjectGame = 0x1C54;
constexpr size_t kGameSize = 0x4000;
constexpr size_t kGameObjectArray = 0x372C;
constexpr size_t kAreaSize = 0xB40;
constexpr size_t kAreaResWED = 0x1F8;
constexpr size_t kAreaSearch = 0x76C;
constexpr size_t kAreaTiledObjects = 0xA8E;
constexpr size_t kAreaNamedCreatures = 0xADA;
constexpr size_t kObjectId = 0x5C;
constexpr size_t kObjectType = 0x04;
constexpr size_t kObjectArea = 0x12;
constexpr size_t kObjectPosX = 0x06;
constexpr size_t kObjectPosY = 0x0A;
constexpr size_t kObjectPosZ = 0x0E;
constexpr size_t kObjectPosVertList = 0x16;
constexpr size_t kObjectListType = 0x1A;
constexpr size_t kObjectField1C = 0x1C;
constexpr size_t kObjectCanBeSeen = 0x60;
constexpr size_t kObjectRemotePlayer = 0x62;
constexpr size_t kObjectRemoteObject = 0x66;
constexpr size_t kObjectAISpeed = 0x6A;
constexpr size_t kObjectField6B = 0x6B;
constexpr size_t kObjectAIInhibitor = 0x6C;

// CGameContainer / CGameTiledObject layout offsets (the exe's headers).
constexpr size_t kContainerBounding = 0x598;
constexpr size_t kContainerPolygon = 0x5A8;
constexpr size_t kContainerPolygonCount = 0x5AC;
constexpr size_t kContainerType = 0x5CA;
constexpr size_t kContainerWalkTo = 0x5CC;
constexpr size_t kContainerPileVidCell = 0x5D4;
constexpr size_t kVidCellSize = 0xDA;
constexpr size_t kContainerPileCount = 0x862;
constexpr size_t kContainerDeleteMe = 0x863;
constexpr size_t kContainerScriptRes = 0x864;
constexpr size_t kContainerScriptName = 0x86C;
constexpr size_t kContainerLockDifficulty = 0x88C;
constexpr size_t kContainerFlags = 0x88E;
constexpr size_t kContainerTrapDetect = 0x892;
constexpr size_t kContainerTrapRemove = 0x894;
constexpr size_t kContainerTrapActivated = 0x896;
constexpr size_t kContainerTrapDetected = 0x898;
constexpr size_t kContainerTrapOrigin = 0x89A;
constexpr size_t kContainerTriggerRange = 0x8A2;
constexpr size_t kContainerOwnedBy = 0x8A4;
constexpr size_t kContainerKeyType = 0x8C4;
constexpr size_t kContainerBreakDifficulty = 0x8CC;
constexpr size_t kContainerDrawPoly = 0x8D0;
constexpr size_t kContainerField8D2 = 0x8D2;
constexpr size_t kContainerField8D6 = 0x8D6;
constexpr size_t kContainerField8EA = 0x8EA;

constexpr size_t kTiledResId = 0x598;
constexpr size_t kTiledFlags = 0x5A0;
constexpr size_t kTiledPrimary = 0x5A4;
constexpr size_t kTiledPrimaryCount = 0x5A8;
constexpr size_t kTiledSecondary = 0x5AA;
constexpr size_t kTiledSecondaryCount = 0x5AE;
constexpr size_t kTiledObject = 0x5B0;
constexpr size_t kTiledScriptRes = 0x5C8;

// CVidCell / CVidFont relative offsets.
constexpr size_t kCellResBLoading = 0xA4;
constexpr size_t kCellResPRes = 0xA8;
constexpr size_t kCellResRef = 0xAC;
constexpr size_t kCellHeaderBLoading = 0xB4;
constexpr size_t kCellHeaderPRes = 0xB8;
constexpr size_t kCellHeaderResRef = 0xBC;
constexpr size_t kCellCurrentFrame = 0xC4;
constexpr size_t kCellCurrentSequence = 0xC6;
constexpr size_t kCellFieldC8 = 0xC8;
constexpr size_t kCellPaletteChanged = 0xCC;
constexpr size_t kCellPFrame = 0xD0;
constexpr size_t kCellShadowOn = 0xD4;
constexpr size_t kCellDoubleSize = 0xD6;
constexpr size_t kFontHFont = 0x4DA;
constexpr size_t kFontBFontSet = 0x4DE;
constexpr size_t kFontField4E2 = 0x4E2;
constexpr size_t kFontField4E6 = 0x4E6;
constexpr size_t kFontBaseLine = 0x4E8;
constexpr size_t kFontFontHeight = 0x4EA;
constexpr size_t kFontForeground = 0x4EC;
constexpr size_t kFontBackground = 0x4F0;
constexpr size_t kFontRegistryList = 0x4F4;
constexpr size_t kFontPaletteForeground = 0x4F8;
constexpr size_t kFontPaletteBackground = 0x4FC;

constexpr size_t kStaticHeader = 0x6E;
constexpr size_t kStaticVidCell = 0xBA;
constexpr size_t kTextVidCell = 0x6E;
constexpr size_t kTextFont = 0x148;
constexpr size_t kTextDuration = 0x648;
constexpr size_t kTextBeginFade = 0x64C;
constexpr size_t kTextMaxLines = 0x650;
constexpr size_t kTextSzLine = 0x652;
constexpr size_t kTextLines = 0x656;

constexpr uintptr_t kOrigObjectArrayAdd = 0x59A0F0;
constexpr uintptr_t kOrigAddToArea = 0x4C7BE0;
constexpr uintptr_t kOrigTiledInitialize = 0x54E830;
constexpr uintptr_t kOrigSearchAddDoor = 0x548EE0;
constexpr uintptr_t kOrigGetSequenceLength = 0x7ADAE0;
constexpr uintptr_t kOrigFontSetResRef = 0x793170;
constexpr uintptr_t kOrigSetText = 0x4CB4B0;

constexpr uintptr_t kOrigContainerCtor = 0x47C890;
constexpr uintptr_t kOrigSpawningCtor = 0x4C9780;
constexpr uintptr_t kOrigStaticCtor = 0x4CA530;
constexpr uintptr_t kOrigTextCtor = 0x4CB340;
constexpr uintptr_t kOrigTiledCtor = 0x4CC270;

volatile int g_probeSink = 0;

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<OriginalSrandFn>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

int OriginalRand()
{
    return reinterpret_cast<OriginalRandFn>(static_cast<uintptr_t>(kVanillaRand))();
}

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

uint32_t Ptr32(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

std::string HexBytes(const uint8_t* at, size_t size)
{
    static const char kHex[] = "0123456789ABCDEF";
    std::string text;
    text.reserve(size * 2);
    for (size_t i = 0; i < size; i++) {
        text += kHex[at[i] >> 4];
        text += kHex[at[i] & 0xF];
    }
    return text;
}

void AddText(std::string& out, const char* name, const std::string& value)
{
    if (!out.empty()) {
        out += " | ";
    }
    out += name;
    out += '=';
    out += value;
}

void AddInt(std::string& out, const char* name, long long value)
{
    char buffer[64];
    std::snprintf(buffer, sizeof(buffer), "%lld", value);
    AddText(out, name, buffer);
}

void AddHex(std::string& out, const char* name, uint32_t value)
{
    char buffer[32];
    std::snprintf(buffer, sizeof(buffer), "0x%08X", static_cast<unsigned>(value));
    AddText(out, name, buffer);
}

void AddBytes(std::string& out, const char* name, const uint8_t* at, size_t size)
{
    AddText(out, name, HexBytes(at, size));
}

void AddPtrState(std::string& out, const char* name, uint32_t raw, uint32_t expected)
{
    AddText(out, name, raw == 0 ? "null" : raw == expected ? "ok"
                                                           : "other");
}

void AddPtrNullState(std::string& out, const char* name, uint32_t raw)
{
    AddText(out, name, raw == 0 ? "null" : "nonnull");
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

// ---------------------------------------------------------------------------
// Recording stubs

std::vector<std::string> g_log;
void* g_expectedObject = nullptr;
void* g_expectedArea = nullptr;
void* g_expectedArray = nullptr;
void* g_expectedNamed = nullptr;
void* g_expectedWed = nullptr;
void* g_expectedTiledObject = nullptr;
void* g_expectedVidCell = nullptr;
void* g_expectedFont = nullptr;
void* g_expectedSearch = nullptr;
void* g_currentFakeVtable = nullptr;
uint8_t g_addRc = 0;
int32_t g_addId = 0x12345678;
bool g_swapOnFailure = false;
bool g_deletedThis = false;
bool g_logVariableInt = false;
uint32_t g_seqLength = 1;

void* g_origFakeVtable[2] = {};
void* g_ourFakeVtable[2] = {};

void* __fastcall DeletingDtorOriginalStub(void* self, void*, uint32_t flags);
void* __fastcall DeletingDtorOursStub(void* self, void*, uint32_t flags);

void* __fastcall DeletingDtorStubBody(void* self, uint32_t flags)
{
    char buffer[128];
    std::snprintf(buffer, sizeof(buffer), "delete self=%s flags=%lu",
        self == g_expectedObject ? "ok" : "bad", static_cast<unsigned long>(flags));
    g_log.push_back(buffer);
    g_deletedThis = true;
    return self;
}

void* __fastcall DeletingDtorOriginalStub(void* self, void*, uint32_t flags)
{
    return DeletingDtorStubBody(self, flags);
}

void* __fastcall DeletingDtorOursStub(void* self, void*, uint32_t flags)
{
    return DeletingDtorStubBody(self, flags);
}

uint8_t __fastcall AddStub(void* self, void*, LONG* index, void* object, DWORD timeout)
{
    int32_t initial = index != nullptr ? *index : 0;
    char buffer[256];
    std::snprintf(buffer, sizeof(buffer),
        "arrayAdd self=%s index=%s obj=%s id_in=%ld timeout=0x%08lX rc=%u",
        self == g_expectedArray ? "ok" : "bad",
        index == reinterpret_cast<LONG*>(reinterpret_cast<uint8_t*>(g_expectedObject) + kObjectId) ? "ok" : "bad",
        object == g_expectedObject ? "ok" : "bad", static_cast<long>(initial),
        static_cast<unsigned long>(timeout), static_cast<unsigned>(g_addRc));
    g_log.push_back(buffer);
    if (g_addRc == 0) {
        if (index != nullptr) {
            *index = g_addId;
        }
    } else if (g_swapOnFailure && object != nullptr) {
        *reinterpret_cast<void**>(object) = g_currentFakeVtable;
    }
    return g_addRc;
}

void __fastcall AddToAreaStub(void* self, void*, void* area, const CPoint* pos, int32_t posZ,
    uint32_t listType)
{
    char buffer[256];
    std::snprintf(buffer, sizeof(buffer),
        "addToArea self=%s area=%s pos=(%ld,%ld) posZ=%ld listType=%u",
        self == g_expectedObject ? "ok" : "bad", area == g_expectedArea ? "ok" : "bad",
        static_cast<long>(pos != nullptr ? pos->x : 0), static_cast<long>(pos != nullptr ? pos->y : 0),
        static_cast<long>(posZ), static_cast<unsigned>(listType));
    g_log.push_back(buffer);
}

int32_t __fastcall AddKeyStub(void* self, void*, void* variable)
{
    const uint8_t* at = static_cast<const uint8_t*>(variable);
    std::string line = std::string("addKey self=") + (self == g_expectedNamed ? "ok" : "bad")
        + " name=" + HexBytes(at, 32);
    if (g_logVariableInt) {
        char buffer[48];
        std::snprintf(buffer, sizeof(buffer), " int=%ld", static_cast<long>(Get<int32_t>(at, 0x28)));
        line += buffer;
    }
    g_log.push_back(line);
    return 0;
}

void __fastcall TiledInitializeStub(void* self, void*, void* wed, uint32_t resLo, uint32_t resHi, void* pos,
    uint32_t state)
{
    uint8_t resBytes[8];
    std::memcpy(resBytes, &resLo, 4);
    std::memcpy(resBytes + 4, &resHi, 4);
    const uint32_t listHead = g_expectedArea != nullptr
        ? Get<uint32_t>(static_cast<const uint8_t*>(g_expectedArea), kAreaTiledObjects + 4)
        : 0;
    char buffer[256];
    std::snprintf(buffer, sizeof(buffer),
        "tiledInitialize self=%s wed=%s res=%s pos=%s state=%u",
        self == g_expectedTiledObject ? "ok" : "bad", wed == g_expectedWed ? "ok" : "bad",
        HexBytes(resBytes, 8).c_str(),
        pos == reinterpret_cast<void*>(static_cast<uintptr_t>(listHead)) ? "head" : (pos == nullptr ? "null" : "other"),
        static_cast<unsigned>(state));
    g_log.push_back(buffer);
}

void __fastcall AddDoorStub(void* self, void*, const CPoint* points, uint32_t count, int32_t opaque)
{
    char buffer[512];
    int used = std::snprintf(buffer, sizeof(buffer), "addDoor self=%s count=%u opaque=%ld pts=",
        self == g_expectedSearch ? "ok" : "bad", static_cast<unsigned>(count),
        static_cast<long>(opaque));
    std::string line(buffer);
    for (uint32_t i = 0; i < count && i < 8; i++) {
        char pt[48];
        std::snprintf(pt, sizeof(pt), "(%ld,%ld)", static_cast<long>(points[i].x),
            static_cast<long>(points[i].y));
        line += pt;
    }
    (void)used;
    g_log.push_back(line);
}

uint8_t __fastcall GetSequenceLengthStub(void* self, void*, uint32_t sequence, uint32_t demanded)
{
    char buffer[160];
    std::snprintf(buffer, sizeof(buffer), "getSeqLen self=%s seq=%u demanded=%u -> %u",
        self == g_expectedVidCell ? "ok" : "bad", static_cast<unsigned>(sequence),
        static_cast<unsigned>(demanded), static_cast<unsigned>(g_seqLength));
    g_log.push_back(buffer);
    return static_cast<uint8_t>(g_seqLength);
}

void __fastcall FontSetResRefStub(void* self, void*, const void* resRef, uint32_t doubleSize,
    uint32_t autoRequest)
{
    char buffer[200];
    std::snprintf(buffer, sizeof(buffer), "fontSetResRef self=%s res=%s doubleSize=%u autoRequest=%u",
        self == g_expectedFont ? "ok" : "bad",
        resRef != nullptr ? HexBytes(static_cast<const uint8_t*>(resRef), 8).c_str() : "null",
        static_cast<unsigned>(doubleSize), static_cast<unsigned>(autoRequest));
    g_log.push_back(buffer);
}

void __fastcall SetTextStub(void* self, void*, const CPoint* pt, uint32_t duration, uint32_t beginFade,
    const void* text)
{
    const char* chars = "null";
    if (text != nullptr) {
        const char* data = *reinterpret_cast<const char* const*>(text);
        if (data != nullptr) {
            chars = data;
        }
    }
    char buffer[320];
    std::snprintf(buffer, sizeof(buffer), "setText self=%s pt=(%ld,%ld) duration=%u beginFade=%u text=\"%.*s\"",
        self == g_expectedObject ? "ok" : "bad", static_cast<long>(pt != nullptr ? pt->x : 0),
        static_cast<long>(pt != nullptr ? pt->y : 0), static_cast<unsigned>(duration),
        static_cast<unsigned>(beginFade), 64, chars);
    g_log.push_back(buffer);
}

// Our addresses, resolved through never-called probes.
__declspec(noinline) void ProbeObjectArrayAdd(CGameObjectArray* self, LONG* index, CGameObject* object,
    DWORD timeout)
{
    g_probeSink = self->Add(index, object, timeout);
}
__declspec(noinline) void ProbeAddToArea(CGameObject* self, CGameArea* area, const CPoint* pos, LONG posZ,
    BYTE listType)
{
    self->CGameObject::AddToArea(area, *pos, posZ, listType);
    g_probeSink = 1;
}
__declspec(noinline) void ProbeTiledInitialize(CTiledObject* self, CResWED* wed, const CResRef* res,
    POSITION pos, WORD state)
{
    self->Initialize(wed, *res, pos, state);
    g_probeSink = 1;
}
__declspec(noinline) void ProbeAddDoor(CSearchBitmap* self, CPoint* points, USHORT count, BOOL opaque)
{
    self->AddDoor(points, count, opaque);
    g_probeSink = 1;
}
__declspec(noinline) void ProbeGetSequenceLength(CVidCell* self, WORD sequence, BOOLEAN demanded)
{
    g_probeSink = self->GetSequenceLength(sequence, demanded);
}
__declspec(noinline) void ProbeFontSetResRef(CVidFont* self, const CResRef* res, BOOL doubleSize,
    BOOL autoRequest)
{
    self->SetResRef(*res, doubleSize, autoRequest);
    g_probeSink = 1;
}
__declspec(noinline) void ProbeSetText(CGameText* self, const CPoint* pt, BYTE duration, BYTE beginFade,
    const CString* text)
{
    self->SetText(*pt, duration, beginFade, *text);
    g_probeSink = 1;
}

struct PatchSet {
    std::vector<std::unique_ptr<oracle_test::EntryPatch>> patches;
    void add(uintptr_t address, const void* target)
    {
        patches.emplace_back(new oracle_test::EntryPatch(address, target));
    }
    void addOur(const void* probe, const void* target, const char* name)
    {
        const uintptr_t address = oracle_test::ResolveProbeCall(probe);
        if (address == 0) {
            throw std::runtime_error(std::string("world_object_ctors: cannot resolve ") + name);
        }
        add(address, target);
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
    ~OriginalGlobalsGuard()
    {
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, chitin);
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, baldur);
    }
};

enum class Row {
    Container,
    Spawning,
    Static,
    Text,
    Tiled,
};

void EnsureFakeVtables()
{
    static bool initialized = false;
    if (initialized) {
        return;
    }
    g_origFakeVtable[0] = reinterpret_cast<void*>(&DeletingDtorOriginalStub);
    g_ourFakeVtable[0] = reinterpret_cast<void*>(&DeletingDtorOursStub);
    initialized = true;
}

void* g_origNamedVtable[2] = {};
void* g_ourNamedVtable[2] = {};
void EnsureNamedVtables();

struct Fixture {
    OriginalGlobalsGuard guard;
    uint8_t* origChitin = nullptr;
    uint8_t* origGame = nullptr;
    uint8_t* origArea = nullptr;
    uint8_t* origWed = nullptr;
    CBaldurChitin* ourChitin = nullptr;
    CInfGame* ourGame = nullptr;
    CGameArea* ourArea = nullptr;
    void* ourWed = nullptr;
    CBaldurChitin* savedBaldur = nullptr;
    CChitin* savedChitin = nullptr;

    explicit Fixture(Row row)
    {
        EnsureFakeVtables();
        EnsureNamedVtables();
        origChitin = OriginalBlock(kChitinSize);
        origGame = OriginalBlock(kGameSize);
        origArea = OriginalBlock(kAreaSize);
        Put<uint32_t>(origChitin, kChitinObjectGame, Ptr32(origGame));
        Put<uint32_t>(origArea, kAreaNamedCreatures, Ptr32(g_origNamedVtable));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(origChitin));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, Ptr32(origChitin));
        if (row == Row::Tiled) {
            origWed = OriginalBlock(0x100);
            Put<uint32_t>(origArea, kAreaResWED, Ptr32(origWed));
            reinterpret_cast<PtrListCtorFn>(kPtrListCtor)(origArea + kAreaTiledObjects, nullptr, 10);
        }

        ourChitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
        ourGame = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
        ourChitin->m_pObjectGame = ourGame;
        savedBaldur = g_pBaldurChitin;
        savedChitin = g_pChitin;
        g_pBaldurChitin = ourChitin;
        g_pChitin = static_cast<CChitin*>(ourChitin);

        auto* areaStorage = new uint8_t[sizeof(CGameArea)]();
        ourArea = reinterpret_cast<CGameArea*>(areaStorage);
        Put<uint32_t>(reinterpret_cast<uint8_t*>(ourArea), offsetof(CGameArea, m_namedCreatures),
            Ptr32(g_ourNamedVtable));
        if (row == Row::Tiled) {
            ourWed = new uint8_t[0x100]();
            ourArea->m_pResWED = reinterpret_cast<CResWED*>(ourWed);
            new (&ourArea->m_lTiledObjects) CTypedPtrList<CPtrList, CTiledObject*>(10);
        }
    }

    ~Fixture()
    {
        g_pBaldurChitin = savedBaldur;
        g_pChitin = savedChitin;
        delete[] reinterpret_cast<uint8_t*>(ourChitin);
        delete[] reinterpret_cast<uint8_t*>(ourGame);
        delete[] reinterpret_cast<uint8_t*>(ourArea);
        delete[] static_cast<uint8_t*>(ourWed);
    }
};

void EnsureNamedVtables()
{
    static bool initialized = false;
    if (initialized) {
        return;
    }
    g_origNamedVtable[0] = reinterpret_cast<void*>(&AddKeyStub);
    g_ourNamedVtable[0] = reinterpret_cast<void*>(&AddKeyStub);
    initialized = true;
}

// ---------------------------------------------------------------------------
// Shared state descriptions

void DescribeBase(std::string& out, const uint8_t* o, const void* areaArg)
{
    AddInt(out, "type", Get<uint8_t>(o, kObjectType));
    AddInt(out, "posx", Get<int32_t>(o, kObjectPosX));
    AddInt(out, "posy", Get<int32_t>(o, kObjectPosY));
    AddInt(out, "posz", Get<int32_t>(o, kObjectPosZ));
    AddPtrState(out, "pArea", Get<uint32_t>(o, kObjectArea), Ptr32(areaArg));
    AddPtrNullState(out, "posVertList", Get<uint32_t>(o, kObjectPosVertList));
    AddInt(out, "listType", Get<uint8_t>(o, kObjectListType));
    AddInt(out, "field1C", Get<int32_t>(o, kObjectField1C));
    AddInt(out, "id", Get<int32_t>(o, kObjectId));
    AddInt(out, "canBeSeen", Get<int16_t>(o, kObjectCanBeSeen));
    AddHex(out, "remotePlayer", Get<uint32_t>(o, kObjectRemotePlayer));
    AddInt(out, "remoteObject", Get<int32_t>(o, kObjectRemoteObject));
    AddInt(out, "aiSpeed", Get<uint8_t>(o, kObjectAISpeed));
    AddInt(out, "field6B", Get<uint8_t>(o, kObjectField6B));
    AddInt(out, "aiInhibitor", Get<uint8_t>(o, kObjectAIInhibitor));
}

void DescribeAIBaseScalars(std::string& out, const uint8_t* o)
{
    AddInt(out, "curResponseNum", Get<int16_t>(o, offsetof(CGameAIBase, m_curResponseNum)));
    AddInt(out, "curResponseSetNum", Get<int16_t>(o, offsetof(CGameAIBase, m_curResponseSetNum)));
    AddInt(out, "curScriptNum", Get<int16_t>(o, offsetof(CGameAIBase, m_curScriptNum)));
    AddInt(out, "interrupt", Get<int32_t>(o, offsetof(CGameAIBase, m_interrupt)));
    AddInt(out, "actionCount", Get<int16_t>(o, offsetof(CGameAIBase, m_actionCount)));
    AddInt(out, "field54C", Get<int32_t>(o, offsetof(CGameAIBase, field_54C)));
    AddInt(out, "field550", Get<int16_t>(o, offsetof(CGameAIBase, field_550)));
    AddInt(out, "field552", Get<int16_t>(o, offsetof(CGameAIBase, field_552)));
    AddInt(out, "inCutScene", Get<int32_t>(o, offsetof(CGameAIBase, m_inCutScene)));
    AddInt(out, "firstCall", Get<int32_t>(o, offsetof(CGameAIBase, m_firstCall)));
    AddInt(out, "forceActionPick", Get<int32_t>(o, offsetof(CGameAIBase, m_forceActionPick)));
    AddInt(out, "field580", Get<int32_t>(o, offsetof(CGameAIBase, field_580)));
    AddInt(out, "randValue", Get<int32_t>(o, offsetof(CGameAIBase, m_randValue)));
    AddInt(out, "field588", Get<int32_t>(o, offsetof(CGameAIBase, field_588)));
    AddInt(out, "field58C", Get<int32_t>(o, offsetof(CGameAIBase, field_58C)));
    AddInt(out, "reactionRoll", Get<uint8_t>(o, offsetof(CGameAIBase, m_reactionRoll)));
    AddInt(out, "lastActionReturn", Get<int16_t>(o, offsetof(CGameAIBase, m_nLastActionReturn)));
    AddInt(out, "field594", Get<uint8_t>(o, offsetof(CGameAIBase, field_594)));
    AddInt(out, "field595", Get<uint8_t>(o, offsetof(CGameAIBase, field_595)));
    AddInt(out, "field596", Get<uint8_t>(o, offsetof(CGameAIBase, field_596)));
}

void DescribeVidCell(std::string& out, const char* prefix, const uint8_t* cell)
{
    char label[64];
    auto add = [&](const char* name, long long value) {
        std::snprintf(label, sizeof(label), "%s.%s", prefix, name);
        AddInt(out, label, value);
    };
    auto addBytes = [&](const char* name, size_t off, size_t n) {
        std::snprintf(label, sizeof(label), "%s.%s", prefix, name);
        AddBytes(out, label, cell + off, n);
    };
    add("bLoading", Get<uint8_t>(cell, kCellResBLoading));
    AddPtrNullState(out, (std::string(prefix) + ".pRes").c_str(), Get<uint32_t>(cell, kCellResPRes));
    addBytes("resRef", kCellResRef, 8);
    add("hdrBLoading", Get<uint8_t>(cell, kCellHeaderBLoading));
    AddPtrNullState(out, (std::string(prefix) + ".hdrPRes").c_str(), Get<uint32_t>(cell, kCellHeaderPRes));
    addBytes("hdrResRef", kCellHeaderResRef, 8);
    add("frame", Get<int16_t>(cell, kCellCurrentFrame));
    add("sequence", Get<int16_t>(cell, kCellCurrentSequence));
    add("fieldC8", Get<int32_t>(cell, kCellFieldC8));
    add("paletteChanged", Get<int32_t>(cell, kCellPaletteChanged));
    AddPtrNullState(out, (std::string(prefix) + ".pFrame").c_str(), Get<uint32_t>(cell, kCellPFrame));
    add("shadowOn", Get<uint8_t>(cell, kCellShadowOn));
    add("doubleSize", Get<int32_t>(cell, kCellDoubleSize));
}

void DescribeContainer(std::string& out, const uint8_t* o, const void* area)
{
    DescribeBase(out, o, area);
    DescribeAIBaseScalars(out, o);
    for (int i = 0; i < 4; i++) {
        AddInt(out, (std::string("rBound") + std::to_string(i)).c_str(),
            Get<int32_t>(o, kContainerBounding + i * 4));
    }
    AddPtrNullState(out, "pPolygon", Get<uint32_t>(o, kContainerPolygon));
    AddInt(out, "nPolygon", Get<uint16_t>(o, kContainerPolygonCount));
    AddInt(out, "containerType", Get<uint16_t>(o, kContainerType));
    AddInt(out, "walkX", Get<int32_t>(o, kContainerWalkTo));
    AddInt(out, "walkY", Get<int32_t>(o, kContainerWalkTo + 4));
    for (int i = 0; i < 3; i++) {
        std::string p = "cell" + std::to_string(i);
        DescribeVidCell(out, p.c_str(), o + kContainerPileVidCell + i * kVidCellSize);
    }
    AddInt(out, "pileVidCell", Get<uint8_t>(o, kContainerPileCount));
    AddInt(out, "deleteMe", Get<uint8_t>(o, kContainerDeleteMe));
    AddBytes(out, "scriptRes", o + kContainerScriptRes, 8);
    AddBytes(out, "scriptName", o + kContainerScriptName, 32);
    AddInt(out, "lockDifficulty", Get<uint16_t>(o, kContainerLockDifficulty));
    AddHex(out, "flags", Get<uint32_t>(o, kContainerFlags));
    AddInt(out, "trapDetect", Get<uint16_t>(o, kContainerTrapDetect));
    AddInt(out, "trapRemove", Get<uint16_t>(o, kContainerTrapRemove));
    AddInt(out, "trapActivated", Get<uint16_t>(o, kContainerTrapActivated));
    AddInt(out, "trapDetected", Get<uint16_t>(o, kContainerTrapDetected));
    AddInt(out, "trapOriginX", Get<int32_t>(o, kContainerTrapOrigin));
    AddInt(out, "trapOriginY", Get<int32_t>(o, kContainerTrapOrigin + 4));
    AddInt(out, "triggerRange", Get<uint16_t>(o, kContainerTriggerRange));
    AddBytes(out, "ownedBy", o + kContainerOwnedBy, 32);
    AddBytes(out, "keyType", o + kContainerKeyType, 8);
    AddInt(out, "breakDifficulty", Get<int32_t>(o, kContainerBreakDifficulty));
    AddInt(out, "drawPoly", Get<int16_t>(o, kContainerDrawPoly));
    AddInt(out, "field8D2", Get<int32_t>(o, kContainerField8D2));
    AddPtrNullState(out, "array8D6.data", Get<uint32_t>(o, kContainerField8D6 + 4));
    AddInt(out, "array8D6.size", Get<int32_t>(o, kContainerField8D6 + 8));
    AddInt(out, "array8D6.max", Get<int32_t>(o, kContainerField8D6 + 12));
    AddInt(out, "array8D6.grow", Get<int32_t>(o, kContainerField8D6 + 16));
    AddPtrNullState(out, "field8EA", Get<uint32_t>(o, kContainerField8EA));
}

void DescribeSpawning(std::string& out, const uint8_t* o, const void* area)
{
    DescribeBase(out, o, area);
    AddBytes(out, "spawnRecord", o + 0x6E, sizeof(CAreaFileRandomMonsterSpawningPoint));
    AddInt(out, "field136", Get<uint8_t>(o, 0x136));
    AddBytes(out, "terrainTable", o + 0x137, 16);
    AddBytes(out, "visibleTerrainTable", o + 0x147, 16);
}

void DescribeStatic(std::string& out, const uint8_t* o, const void* area)
{
    DescribeBase(out, o, area);
    AddBytes(out, "header", o + kStaticHeader, 0x4C);
    DescribeVidCell(out, "vidCell", o + kStaticVidCell);
}

void DescribeText(std::string& out, const uint8_t* o, const void* area)
{
    DescribeBase(out, o, area);
    DescribeVidCell(out, "vidCell", o + kTextVidCell);
    DescribeVidCell(out, "fontCell", o + kTextFont);
    const uint8_t* font = o + kTextFont;
    AddPtrNullState(out, "font.hFont", Get<uint32_t>(font, kFontHFont));
    AddInt(out, "font.bFontSet", Get<int32_t>(font, kFontBFontSet));
    AddInt(out, "font.field4E2", Get<int32_t>(font, kFontField4E2));
    AddInt(out, "font.field4E6", Get<int16_t>(font, kFontField4E6));
    AddInt(out, "font.baseLine", Get<int16_t>(font, kFontBaseLine));
    AddInt(out, "font.fontHeight", Get<int16_t>(font, kFontFontHeight));
    AddHex(out, "font.foreground", Get<uint32_t>(font, kFontForeground));
    AddHex(out, "font.background", Get<uint32_t>(font, kFontBackground));
    AddPtrNullState(out, "font.registryList", Get<uint32_t>(font, kFontRegistryList));
    AddHex(out, "font.paletteFg", Get<uint32_t>(font, kFontPaletteForeground));
    AddHex(out, "font.paletteBg", Get<uint32_t>(font, kFontPaletteBackground));
    AddInt(out, "duration", Get<int32_t>(o, kTextDuration));
    AddInt(out, "beginFade", Get<int32_t>(o, kTextBeginFade));
    AddInt(out, "maxLines", Get<uint8_t>(o, kTextMaxLines));
    AddPtrNullState(out, "szLine", Get<uint32_t>(o, kTextSzLine));
    AddInt(out, "lines", Get<uint8_t>(o, kTextLines));
    AddInt(out, "field1C", Get<int32_t>(o, kObjectField1C));
}

std::string DescribeList(const uint8_t* area, size_t listOffset, const void* expectedData)
{
    const uint8_t* list = area + listOffset;
    const uint32_t head = Get<uint32_t>(list, 4);
    const uint32_t tail = Get<uint32_t>(list, 8);
    const int32_t count = Get<int32_t>(list, 12);
    std::string out;
    AddInt(out, "count", count);
    AddPtrNullState(out, "head", head);
    AddPtrNullState(out, "tail", tail);
    if (head != 0) {
        const uint8_t* node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(head));
        AddPtrState(out, "head.data", Get<uint32_t>(node, 8), Ptr32(expectedData));
        AddPtrNullState(out, "head.next", Get<uint32_t>(node, 0));
        AddPtrNullState(out, "head.prev", Get<uint32_t>(node, 4));
    }
    return out;
}

std::string DescribePoints(const uint8_t* o)
{
    std::string out;
    for (int which = 0; which < 2; which++) {
        const uint32_t pointer = Get<uint32_t>(o, which == 0 ? kTiledPrimary : kTiledSecondary);
        const uint16_t count = Get<uint16_t>(o, which == 0 ? kTiledPrimaryCount : kTiledSecondaryCount);
        const char* label = which == 0 ? "primary" : "secondary";
        AddPtrNullState(out, (std::string(label) + ".ptr").c_str(), pointer);
        AddInt(out, (std::string(label) + ".count").c_str(), count);
        if (pointer != 0) {
            const uint8_t* pts = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(pointer));
            for (uint16_t i = 0; i < count && i < 16; i++) {
                char buffer[96];
                std::snprintf(buffer, sizeof(buffer), "%s[%u]=(%ld,%ld)", label,
                    static_cast<unsigned>(i), static_cast<long>(Get<int32_t>(pts, i * 8)),
                    static_cast<long>(Get<int32_t>(pts, i * 8 + 4)));
                AddText(out, "pt", buffer);
            }
        }
    }
    return out;
}

void DescribeTiled(std::string& out, const uint8_t* o, const void* area)
{
    DescribeBase(out, o, area);
    DescribeAIBaseScalars(out, o);
    AddBytes(out, "resID", o + kTiledResId, 8);
    AddHex(out, "flags", Get<uint32_t>(o, kTiledFlags));
    AddPtrNullState(out, "primaryPtr", Get<uint32_t>(o, kTiledPrimary));
    AddInt(out, "primaryCount", Get<uint16_t>(o, kTiledPrimaryCount));
    AddPtrNullState(out, "secondaryPtr", Get<uint32_t>(o, kTiledSecondary));
    AddInt(out, "secondaryCount", Get<uint16_t>(o, kTiledSecondaryCount));
    AddBytes(out, "tiledObject", o + kTiledObject, 0x18);
    AddBytes(out, "scriptRes", o + kTiledScriptRes, 32);
    AddText(out, "points", DescribePoints(o));
}

// ---------------------------------------------------------------------------
// Container (0x47C890)

struct ContainerInput {
    std::string name;
    CRect rect;
    uint8_t addRc = 0;
    int32_t id = 0x12345678;
    unsigned int seed = 1;
};

struct Outcome {
    std::string log;
    std::string state;
};

void SetupStubsCommon(const void* object, void* area, const void* array, const void* named, const void* wed,
    bool oursSide, bool swapOnFailure, bool logVarInt)
{
    EnsureFakeVtables();
    EnsureNamedVtables();
    g_expectedObject = const_cast<void*>(object);
    g_expectedArea = area;
    g_expectedArray = const_cast<void*>(array);
    g_expectedNamed = const_cast<void*>(named);
    g_expectedWed = const_cast<void*>(wed);
    g_expectedTiledObject = reinterpret_cast<uint8_t*>(const_cast<void*>(object)) + kTiledObject;
    g_expectedVidCell = reinterpret_cast<uint8_t*>(const_cast<void*>(object)) + kStaticVidCell;
    g_expectedFont = reinterpret_cast<uint8_t*>(const_cast<void*>(object)) + kTextFont;
    g_expectedSearch = reinterpret_cast<uint8_t*>(area) + kAreaSearch;
    g_currentFakeVtable = oursSide ? g_ourFakeVtable : g_origFakeVtable;
    g_swapOnFailure = swapOnFailure;
    g_logVariableInt = logVarInt;
    g_deletedThis = false;
    g_log.clear();
}

Outcome RunContainerOriginal(const ContainerInput& in)
{
    Fixture fixture(Row::Container);
    uint8_t* object = OriginalBlock(sizeof(CGameContainer));
    SetupStubsCommon(object, fixture.origArea, fixture.origGame + kGameObjectArray, fixture.origArea + kAreaNamedCreatures,
        fixture.origWed, false, in.addRc != 0, false);
    g_addRc = in.addRc;
    g_addId = in.id;
    Outcome out;
    {
        PatchSet patches;
        patches.add(kOrigObjectArrayAdd, reinterpret_cast<const void*>(&AddStub));
        patches.add(kOrigAddToArea, reinterpret_cast<const void*>(&AddToAreaStub));
        OriginalSrand(in.seed);
        using CtorFn = void*(__fastcall*)(void* self, void* edx, void* pArea, const CRect* rect);
        reinterpret_cast<CtorFn>(kOrigContainerCtor)(object, nullptr, fixture.origArea, &in.rect);
    }
    out.log = JoinLog(g_log);
    DescribeContainer(out.state, object, fixture.origArea);
    return out;
}

Outcome RunContainerOurs(const ContainerInput& in)
{
    Fixture fixture(Row::Container);
    auto* storage = new uint8_t[sizeof(CGameContainer)]();
    SetupStubsCommon(storage, fixture.ourArea, &fixture.ourGame->m_cObjectArray,
        reinterpret_cast<uint8_t*>(fixture.ourArea) + offsetof(CGameArea, m_namedCreatures), fixture.ourWed,
        true, in.addRc != 0, false);
    g_addRc = in.addRc;
    g_addId = in.id;
    Outcome out;
    {
        PatchSet patches;
        patches.addOur(reinterpret_cast<const void*>(&ProbeObjectArrayAdd),
            reinterpret_cast<const void*>(&AddStub), "CGameObjectArray::Add");
        patches.addOur(reinterpret_cast<const void*>(&ProbeAddToArea),
            reinterpret_cast<const void*>(&AddToAreaStub), "CGameObject::AddToArea");
        iwd2r_srand(in.seed);
        new (storage) CGameContainer(fixture.ourArea, in.rect);
    }
    out.log = JoinLog(g_log);
    DescribeContainer(out.state, storage, fixture.ourArea);
    return out;
}

void ContainerCtorCase(CaseContext& ctx)
{
    std::vector<ContainerInput> inputs;
    const CRect rects[] = { CRect(0, 0, 0, 0), CRect(10, 20, 30, 40), CRect(-10, -20, 10, 20),
        CRect(64, 48, 127, 95), CRect(1000, 2000, 1001, 2001), CRect(-101, -51, -1, -1) };
    for (const CRect& rect : rects) {
        for (uint8_t addRc : { static_cast<uint8_t>(0), static_cast<uint8_t>(5) }) {
            ContainerInput in;
            in.name = "rect " + std::to_string(rect.left) + "," + std::to_string(rect.top) + ","
                + std::to_string(rect.right) + "," + std::to_string(rect.bottom)
                + (addRc == 0 ? " add success" : " add fail");
            in.rect = rect;
            in.addRc = addRc;
            in.id = 0x1000 + static_cast<int32_t>(inputs.size() * 7);
            in.seed = static_cast<unsigned int>(1 + inputs.size());
            inputs.push_back(in);
        }
    }

    for (const ContainerInput& in : inputs) {
        ctx.SetInputs("CGameContainer(CRect) " + in.name);
        Outcome original;
        ctx.CallOriginal([&] { original = RunContainerOriginal(in); });
        const Outcome ours = RunContainerOurs(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.log, ours.log);
        oracle::Compare(ctx, original.state, ours.state);
    }
}

// ---------------------------------------------------------------------------
// Spawning (0x4C9780)

struct SpawningInput {
    std::string name;
    CAreaFileRandomMonsterSpawningPoint record;
    uint8_t addRc = 0;
    int32_t id = 0x22334455;
};

void ResetSpawningRecord(CAreaFileRandomMonsterSpawningPoint& rec, const std::string& name)
{
    std::memset(&rec, 0, sizeof(rec));
    std::memset(rec.m_scriptName, ' ', 32);
    rec.m_scriptName[0] = static_cast<BYTE>(name.empty() ? 'S' : name[0]);
    for (size_t i = 1; i < 32 && i < name.size(); i++) {
        rec.m_scriptName[i] = static_cast<BYTE>(name[i]);
    }
    rec.m_posX = 100;
    rec.m_posY = 200;
    rec.m_randomCreature[0][0] = 'C';
    rec.m_randomCreatureNum = 1;
    rec.m_activated = 1;
    rec.m_wFlags = 0x1;
    rec.m_lifeSpan = 60;
}

Outcome RunSpawningOriginal(const SpawningInput& in)
{
    Fixture fixture(Row::Spawning);
    uint8_t* object = OriginalBlock(sizeof(CGameSpawning));
    SetupStubsCommon(object, fixture.origArea, fixture.origGame + kGameObjectArray,
        fixture.origArea + kAreaNamedCreatures, fixture.origWed, false, in.addRc != 0, false);
    g_addRc = in.addRc;
    g_addId = in.id;
    Outcome out;
    {
        PatchSet patches;
        patches.add(kOrigObjectArrayAdd, reinterpret_cast<const void*>(&AddStub));
        patches.add(kOrigAddToArea, reinterpret_cast<const void*>(&AddToAreaStub));
        using CtorFn = void*(__fastcall*)(void* self, void* edx, void* pArea, void* pSpawningObject);
        reinterpret_cast<CtorFn>(kOrigSpawningCtor)(object, nullptr, fixture.origArea,
            const_cast<CAreaFileRandomMonsterSpawningPoint*>(&in.record));
    }
    out.log = JoinLog(g_log);
    DescribeSpawning(out.state, object, fixture.origArea);
    return out;
}

Outcome RunSpawningOurs(const SpawningInput& in)
{
    Fixture fixture(Row::Spawning);
    auto* storage = new uint8_t[sizeof(CGameSpawning)]();
    SetupStubsCommon(storage, fixture.ourArea, &fixture.ourGame->m_cObjectArray,
        reinterpret_cast<uint8_t*>(fixture.ourArea) + offsetof(CGameArea, m_namedCreatures), fixture.ourWed,
        true, in.addRc != 0, false);
    g_addRc = in.addRc;
    g_addId = in.id;
    Outcome out;
    {
        PatchSet patches;
        patches.addOur(reinterpret_cast<const void*>(&ProbeObjectArrayAdd),
            reinterpret_cast<const void*>(&AddStub), "CGameObjectArray::Add");
        patches.addOur(reinterpret_cast<const void*>(&ProbeAddToArea),
            reinterpret_cast<const void*>(&AddToAreaStub), "CGameObject::AddToArea");
        new (storage) CGameSpawning(fixture.ourArea,
            const_cast<CAreaFileRandomMonsterSpawningPoint*>(&in.record));
    }
    out.log = JoinLog(g_log);
    DescribeSpawning(out.state, storage, fixture.ourArea);
    return out;
}

void SpawningCtorCase(CaseContext& ctx)
{
    std::vector<SpawningInput> inputs;
    auto add = [&](const std::string& name, uint16_t probDay, uint16_t probNight, uint8_t addRc) {
        SpawningInput in;
        in.name = name;
        ResetSpawningRecord(in.record, name);
        in.record.m_probDay = probDay;
        in.record.m_probNight = probNight;
        in.record.m_posX = static_cast<WORD>(100 + inputs.size() * 17);
        in.record.m_posY = static_cast<WORD>(200 + inputs.size() * 13);
        in.addRc = addRc;
        in.id = 0x30000000 + static_cast<int32_t>(inputs.size());
        inputs.push_back(in);
    };
    add("Spawning01", 0, 0, 0);
    add("Spawning02", 50, 0, 0);
    add("Spawning03", 0, 75, 0);
    add("Spawning04", 125, 250, 0);
    add("Spawning05", 0, 0, 5);
    add("Spawning06", 100, 100, 5);

    for (const SpawningInput& in : inputs) {
        ctx.SetInputs("CGameSpawning " + in.name);
        Outcome original;
        ctx.CallOriginal([&] { original = RunSpawningOriginal(in); });
        const Outcome ours = RunSpawningOurs(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.log, ours.log);
        oracle::Compare(ctx, original.state, ours.state);
    }
}

// ---------------------------------------------------------------------------
// Static (0x4CA530)

struct StaticInput {
    std::string name;
    CAreaFileStaticObject record;
    uint8_t seqLen = 1;
    uint8_t addRc = 0;
    int32_t id = 0x44445555;
};

void ResetStaticRecord(CAreaFileStaticObject& rec, const std::string& name, WORD posX, WORD posY,
    short height, uint32_t sequence)
{
    std::memset(&rec, 0, sizeof(rec));
    std::memset(rec.m_scriptName, 0, sizeof(rec.m_scriptName));
    for (size_t i = 0; i < 31 && i < name.size(); i++) {
        rec.m_scriptName[i] = static_cast<BYTE>(name[i]);
    }
    rec.m_posX = posX;
    rec.m_posY = posY;
    rec.m_height = height;
    rec.m_timeOfDayVisible = 0x00FFFFFF;
    rec.m_nSequence = sequence;
    rec.m_dwFlags = 0x4;
    rec.m_translucency = 0;
    // m_resRef stays empty: the CResHelper SetResRef equal-empty arm.
    rec.m_paletteResRef[0] = 0;
    rec.m_sizeX = 16;
    rec.m_sizeY = 32;
}

Outcome RunStaticOriginal(const StaticInput& in)
{
    Fixture fixture(Row::Static);
    uint8_t* object = OriginalBlock(sizeof(CGameStatic));
    SetupStubsCommon(object, fixture.origArea, fixture.origGame + kGameObjectArray,
        fixture.origArea + kAreaNamedCreatures, fixture.origWed, false, in.addRc != 0, false);
    g_addRc = in.addRc;
    g_addId = in.id;
    g_seqLength = in.seqLen;
    Outcome out;
    {
        PatchSet patches;
        patches.add(kOrigObjectArrayAdd, reinterpret_cast<const void*>(&AddStub));
        patches.add(kOrigAddToArea, reinterpret_cast<const void*>(&AddToAreaStub));
        patches.add(kOrigGetSequenceLength, reinterpret_cast<const void*>(&GetSequenceLengthStub));
        using CtorFn = void*(__fastcall*)(void* self, void* edx, void* pArea, void* pStaticObject);
        reinterpret_cast<CtorFn>(kOrigStaticCtor)(object, nullptr, fixture.origArea,
            const_cast<CAreaFileStaticObject*>(&in.record));
    }
    out.log = JoinLog(g_log);
    DescribeStatic(out.state, object, fixture.origArea);
    return out;
}

Outcome RunStaticOurs(const StaticInput& in)
{
    Fixture fixture(Row::Static);
    auto* storage = new uint8_t[sizeof(CGameStatic)]();
    SetupStubsCommon(storage, fixture.ourArea, &fixture.ourGame->m_cObjectArray,
        reinterpret_cast<uint8_t*>(fixture.ourArea) + offsetof(CGameArea, m_namedCreatures), fixture.ourWed,
        true, in.addRc != 0, false);
    g_addRc = in.addRc;
    g_addId = in.id;
    g_seqLength = in.seqLen;
    Outcome out;
    {
        PatchSet patches;
        patches.addOur(reinterpret_cast<const void*>(&ProbeObjectArrayAdd),
            reinterpret_cast<const void*>(&AddStub), "CGameObjectArray::Add");
        patches.addOur(reinterpret_cast<const void*>(&ProbeAddToArea),
            reinterpret_cast<const void*>(&AddToAreaStub), "CGameObject::AddToArea");
        patches.addOur(reinterpret_cast<const void*>(&ProbeGetSequenceLength),
            reinterpret_cast<const void*>(&GetSequenceLengthStub), "CVidCell::GetSequenceLength");
        new (storage) CGameStatic(fixture.ourArea, const_cast<CAreaFileStaticObject*>(&in.record));
    }
    out.log = JoinLog(g_log);
    DescribeStatic(out.state, storage, fixture.ourArea);
    return out;
}

void StaticCtorCase(CaseContext& ctx)
{
    std::vector<StaticInput> inputs;
    auto add = [&](const std::string& name, WORD posX, WORD posY, short height, uint32_t sequence, uint8_t seqLen,
                   uint8_t addRc) {
        StaticInput in;
        in.name = name;
        ResetStaticRecord(in.record, name, posX, posY, height, sequence);
        in.seqLen = seqLen;
        in.addRc = addRc;
        in.id = 0x50000000 + static_cast<int32_t>(inputs.size());
        inputs.push_back(in);
    };
    add("Static01", 0, 0, 0, 0, 0, 0);
    add("Static02", 1, 2, 5, 3, 1, 0);
    add("Static03", 10, 20, -7, 1, 2, 0);
    add("Static04", 31, 33, 100, 7, 7, 0);
    add("Static05", 63, 1, 1, 2, 3, 0);
    add("Static06", 10, 20, 5, 1, 2, 5);
    add("Static07", 31, 33, 100, 7, 7, 5);

    for (const StaticInput& in : inputs) {
        ctx.SetInputs("CGameStatic " + in.name);
        Outcome original;
        ctx.CallOriginal([&] { original = RunStaticOriginal(in); });
        const Outcome ours = RunStaticOurs(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.log, ours.log);
        oracle::Compare(ctx, original.state, ours.state);
    }
}

// ---------------------------------------------------------------------------
// Text (0x4CB340)

struct TextInput {
    std::string name;
    CPoint pt;
    uint8_t duration;
    uint8_t beginFade;
    std::string text;
    uint8_t addRc = 0;
    int32_t id = 0x66667777;
};

Outcome RunTextOriginal(const TextInput& in)
{
    Fixture fixture(Row::Text);
    uint8_t* object = OriginalBlock(sizeof(CGameText));
    SetupStubsCommon(object, fixture.origArea, fixture.origGame + kGameObjectArray,
        fixture.origArea + kAreaNamedCreatures, fixture.origWed, false, in.addRc != 0, false);
    g_addRc = in.addRc;
    g_addId = in.id;
    Outcome out;
    {
        uint8_t* cstring = OriginalBlock(4);
        reinterpret_cast<CStringCtorFn>(kCStringCtor)(cstring, nullptr, in.text.c_str());
        PatchSet patches;
        patches.add(kOrigObjectArrayAdd, reinterpret_cast<const void*>(&AddStub));
        patches.add(kOrigAddToArea, reinterpret_cast<const void*>(&AddToAreaStub));
        patches.add(kOrigFontSetResRef, reinterpret_cast<const void*>(&FontSetResRefStub));
        patches.add(kOrigSetText, reinterpret_cast<const void*>(&SetTextStub));
        using CtorFn = void*(__fastcall*)(void* self, void* edx, void* pArea, const CPoint* pt, uint32_t duration,
            uint32_t beginFade, const void* sText);
        reinterpret_cast<CtorFn>(kOrigTextCtor)(object, nullptr, fixture.origArea, &in.pt, in.duration,
            in.beginFade, cstring);
    }
    out.log = JoinLog(g_log);
    DescribeText(out.state, object, fixture.origArea);
    return out;
}

Outcome RunTextOurs(const TextInput& in)
{
    Fixture fixture(Row::Text);
    auto* storage = new uint8_t[sizeof(CGameText)]();
    SetupStubsCommon(storage, fixture.ourArea, &fixture.ourGame->m_cObjectArray,
        reinterpret_cast<uint8_t*>(fixture.ourArea) + offsetof(CGameArea, m_namedCreatures), fixture.ourWed,
        true, in.addRc != 0, false);
    g_addRc = in.addRc;
    g_addId = in.id;
    Outcome out;
    {
        PatchSet patches;
        patches.addOur(reinterpret_cast<const void*>(&ProbeObjectArrayAdd),
            reinterpret_cast<const void*>(&AddStub), "CGameObjectArray::Add");
        patches.addOur(reinterpret_cast<const void*>(&ProbeAddToArea),
            reinterpret_cast<const void*>(&AddToAreaStub), "CGameObject::AddToArea");
        patches.addOur(reinterpret_cast<const void*>(&ProbeFontSetResRef),
            reinterpret_cast<const void*>(&FontSetResRefStub), "CVidFont::SetResRef");
        patches.addOur(reinterpret_cast<const void*>(&ProbeSetText),
            reinterpret_cast<const void*>(&SetTextStub), "CGameText::SetText");
        CString text(in.text.c_str());
        new (storage) CGameText(fixture.ourArea, in.pt, in.duration, in.beginFade, text);
    }
    out.log = JoinLog(g_log);
    DescribeText(out.state, storage, fixture.ourArea);
    return out;
}

void TextCtorCase(CaseContext& ctx)
{
    std::vector<TextInput> inputs;
    auto add = [&](const std::string& name, int x, int y, uint8_t duration, uint8_t fade, const char* text,
                   uint8_t addRc) {
        TextInput in;
        in.name = name;
        in.pt = CPoint(x, y);
        in.duration = duration;
        in.beginFade = fade;
        in.text = text;
        in.addRc = addRc;
        in.id = 0x70000000 + static_cast<int32_t>(inputs.size());
        inputs.push_back(in);
    };
    add("Text01", 0, 0, 0, 0, "", 0);
    add("Text02", 100, 200, 1, 1, "Hello", 0);
    add("Text03", -50, 75, 255, 128, "  spaced text  ", 0);
    add("Text04", 640, 480, 10, 20, "A longer floating text line.", 0);
    add("Text05", 100, 200, 1, 1, "Hello", 5);
    add("Text06", -50, 75, 255, 128, "  spaced text  ", 5);

    for (const TextInput& in : inputs) {
        ctx.SetInputs("CGameText " + in.name);
        Outcome original;
        ctx.CallOriginal([&] { original = RunTextOriginal(in); });
        const Outcome ours = RunTextOurs(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.log, ours.log);
        oracle::Compare(ctx, original.state, ours.state);
    }
}

// ---------------------------------------------------------------------------
// Tiled object (0x4CC270)

struct TiledInput {
    std::string name;
    CAreaFileTiledObject record;
    std::vector<CAreaPoint> points;
    uint16_t maxPts = 0;
    uint8_t addRc = 0;
    int32_t id = 0x88889999;
    unsigned int seed = 1;
};

void ResetTiledRecord(TiledInput& in, const std::string& name, uint16_t primaryStart, uint16_t primaryCount,
    uint16_t secondaryStart, uint16_t secondaryCount, uint32_t flags)
{
    in.name = name;
    std::memset(&in.record, 0, sizeof(in.record));
    std::memset(in.record.m_scriptName, 0, sizeof(in.record.m_scriptName));
    for (size_t i = 0; i < 31 && i < name.size(); i++) {
        in.record.m_scriptName[i] = static_cast<BYTE>(name[i]);
    }
    in.record.m_tileID[0] = 'T';
    in.record.m_tileID[1] = 'I';
    in.record.m_tileID[2] = 'L';
    in.record.m_tileID[3] = 'E';
    in.record.m_dwFlags = flags;
    in.record.m_primarySearchSquaresStart = primaryStart;
    in.record.m_primarySearchSquaresCount = primaryCount;
    in.record.m_secondarySearchSquaresCount = secondaryCount;
    in.record.m_secondarySearchSquaresStart = secondaryStart;
    in.points.clear();
    for (uint16_t i = 0; i < 8; i++) {
        CAreaPoint pt;
        pt.m_xPos = static_cast<WORD>(10 + i * 3);
        pt.m_yPos = static_cast<WORD>(20 + i * 5);
        in.points.push_back(pt);
    }
}

Outcome RunTiledOriginal(const TiledInput& in)
{
    Fixture fixture(Row::Tiled);
    uint8_t* object = OriginalBlock(sizeof(CGameTiledObject));
    SetupStubsCommon(object, fixture.origArea, fixture.origGame + kGameObjectArray,
        fixture.origArea + kAreaNamedCreatures, fixture.origWed, false, in.addRc != 0, true);
    g_addRc = in.addRc;
    g_addId = in.id;
    Outcome out;
    {
        PatchSet patches;
        patches.add(kOrigObjectArrayAdd, reinterpret_cast<const void*>(&AddStub));
        patches.add(kOrigAddToArea, reinterpret_cast<const void*>(&AddToAreaStub));
        patches.add(kOrigTiledInitialize, reinterpret_cast<const void*>(&TiledInitializeStub));
        patches.add(kOrigSearchAddDoor, reinterpret_cast<const void*>(&AddDoorStub));
        OriginalSrand(in.seed);
        using CtorFn = void*(__fastcall*)(void* self, void* edx, void* pArea, void* pTiledObject, void* pPoints,
            uint32_t maxPts);
        reinterpret_cast<CtorFn>(kOrigTiledCtor)(object, nullptr, fixture.origArea,
            const_cast<CAreaFileTiledObject*>(&in.record), const_cast<CAreaPoint*>(in.points.data()), in.maxPts);
    }
    out.log = JoinLog(g_log);
    DescribeTiled(out.state, object, fixture.origArea);
    AddText(out.state, "list", DescribeList(fixture.origArea, kAreaTiledObjects, object + kTiledObject));
    return out;
}

Outcome RunTiledOurs(const TiledInput& in)
{
    Fixture fixture(Row::Tiled);
    auto* storage = new uint8_t[sizeof(CGameTiledObject)]();
    SetupStubsCommon(storage, fixture.ourArea, &fixture.ourGame->m_cObjectArray,
        reinterpret_cast<uint8_t*>(fixture.ourArea) + offsetof(CGameArea, m_namedCreatures), fixture.ourWed,
        true, in.addRc != 0, true);
    g_addRc = in.addRc;
    g_addId = in.id;
    Outcome out;
    {
        PatchSet patches;
        patches.addOur(reinterpret_cast<const void*>(&ProbeObjectArrayAdd),
            reinterpret_cast<const void*>(&AddStub), "CGameObjectArray::Add");
        patches.addOur(reinterpret_cast<const void*>(&ProbeAddToArea),
            reinterpret_cast<const void*>(&AddToAreaStub), "CGameObject::AddToArea");
        patches.addOur(reinterpret_cast<const void*>(&ProbeTiledInitialize),
            reinterpret_cast<const void*>(&TiledInitializeStub), "CTiledObject::Initialize");
        patches.addOur(reinterpret_cast<const void*>(&ProbeAddDoor),
            reinterpret_cast<const void*>(&AddDoorStub), "CSearchBitmap::AddDoor");
        iwd2r_srand(in.seed);
        new (storage) CGameTiledObject(fixture.ourArea, const_cast<CAreaFileTiledObject*>(&in.record),
            const_cast<CAreaPoint*>(in.points.data()), in.maxPts);
    }
    out.log = JoinLog(g_log);
    DescribeTiled(out.state, storage, fixture.ourArea);
    AddText(out.state, "list",
        DescribeList(reinterpret_cast<const uint8_t*>(fixture.ourArea),
            offsetof(CGameArea, m_lTiledObjects), storage + kTiledObject));
    return out;
}

void TiledCtorCase(CaseContext& ctx)
{
    std::vector<TiledInput> inputs;
    auto add = [&](const std::string& name, uint16_t pStart, uint16_t pCount, uint16_t sStart, uint16_t sCount,
                   uint32_t flags, uint8_t addRc) {
        TiledInput in;
        ResetTiledRecord(in, name, pStart, pCount, sStart, sCount, flags);
        in.maxPts = 8;
        in.addRc = addRc;
        in.id = 0x90000000 + static_cast<int32_t>(inputs.size());
        in.seed = static_cast<unsigned int>(11 + inputs.size());
        inputs.push_back(in);
    };
    add("Tiled001", 0, 0, 0, 0, 0, 0);
    add("Tiled002", 0, 2, 0, 0, 0, 0);
    add("Tiled003", 0, 2, 2, 3, 0, 0);
    add("Tiled004", 0, 2, 2, 3, 1, 0);
    add("Tiled005", 1, 3, 4, 2, 1, 0);
    add("Tiled006", 0, 0, 2, 4, 1, 0);
    add("Tiled007", 0, 2, 2, 3, 0, 5);
    add("Tiled008", 1, 3, 4, 2, 1, 5);

    for (const TiledInput& in : inputs) {
        ctx.SetInputs("CGameTiledObject " + in.name);
        Outcome original;
        ctx.CallOriginal([&] { original = RunTiledOriginal(in); });
        const Outcome ours = RunTiledOurs(in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original.log, ours.log);
        oracle::Compare(ctx, original.state, ours.state);
    }
}

} // namespace

ORACLE_CASE("world_object_ctors/container_rect", ContainerCtorCase);
ORACLE_CASE("world_object_ctors/spawning", SpawningCtorCase);
ORACLE_CASE("world_object_ctors/static", StaticCtorCase);
ORACLE_CASE("world_object_ctors/text", TextCtorCase);
ORACLE_CASE("world_object_ctors/tiled_object", TiledCtorCase);
