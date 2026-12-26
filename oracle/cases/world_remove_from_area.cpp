// The seven shared RemoveFromArea bodies of the world objects, the original's
// against ours: CGameContainer::RemoveFromArea (0x47FE10),
// CGameDoor::RemoveFromArea (0x4892B0), CGameSpawning::RemoveFromArea
// (0x4CA3D0), CGameStatic::RemoveFromArea (0x4CA910),
// CGameText::RemoveFromArea (0x4CB7A0), CGameTiledObject::RemoveFromArea
// (0x4CC810) and CGameTrigger::RemoveFromArea (0x4CFC20).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// The shared shape. Every body calls the base CGameObject::RemoveFromArea
// (0x4C7F60), calls g_pBaldurChitin->GetObjectGame()->GetObjectArray()
// ->Delete(m_id, THREAD_ASYNCH, NULL, INFINITE) (0x59A530; the byte at
// 0x851873 is THREAD_ASYNCH and 0x85186C is SUCCESS), and on success
// `delete this` through the object's vtable slot 0 (the scalar deleting
// destructor). The six non-text rows assert through CUtil::UtilAssert
// (0x780C00 -> g_pChitin->ShutDown, vtable +0x9C) when Delete returns
// anything but SUCCESS and then return without deleting; CGameText loops
// Delete until it answers SUCCESS, then deletes.
//
// The door and tiled-object rows first remove their tile-list entry:
// m_pArea->m_lTiledObjects.RemoveAt(m_tiledObject.m_posAreaList)
// (m_lTiledObjects at CGameArea+0xA8E is an MFC CPtrList; its RemoveAt is
// 0x7FB3E3 and the original calls it, while our compat CList inlines the same
// operation). The list is a real three-node list here, so both sides run real
// removal code: the compared state is the list's head/tail/count and the two
// surviving nodes' next/prev links; the removed node itself is skipped (the
// original recycles it into the list free list, ours deletes it).
//
// Fixtures. The original's chitin is a zeroed 0x2000-byte block from its
// operator new (0x7FC95B) with its vtable pointed at a table of ShutDownHook
// (so an assertion throws AssertCaught rather than exiting), linked into both
// g_pChitin (0x8CF6D8) and g_pBaldurChitin (0x8CF6DC); m_pObjectGame at
// +0x1C54 points at a zeroed game block and the object array receiver the
// body computes is game+0x372C. Ours builds the same named members on zeroed
// CBaldurChitin/CInfGame storage, both globals pointing at it. The object is
// a zeroed block of the row's size with the id at +0x5C (or m_id) and a fake
// vtable whose slot 0 records `delete this` and calls the side's operator
// delete (0x7FC984 on the original, ::operator delete on ours). Door/tiled
// fixtures also plant a zeroed area block with the three-node list at
// CGameArea+0xA8E (original) / offsetof(CGameArea, m_lTiledObjects) (ours),
// m_pArea at +0x12 and the POSITION under test in m_tiledObject.
//
// Hooks: CGameObject::RemoveFromArea and CGameObjectArray::Delete are
// entry-patched on both sides to recording stubs (ours' addresses resolved
// through probes), and every call, the list state after removal and whether
// the assertion arm ran are compared. The assertion line itself is not
// compared: our source carries the original line in a comment, not __LINE__.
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
#include "CGameObjectArray.h"
#include "CGameSpawning.h"
#include "CGameStatic.h"
#include "CGameText.h"
#include "CGameTiledObject.h"
#include "CGameTrigger.h"
#include "CInfGame.h"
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
#include <vector>

namespace {

static_assert(sizeof(CTypedPtrList<CPtrList, CTiledObject*>) == 0x1C, "CList layout");

using OriginalNewFn = void*(__cdecl*)(size_t);
using OriginalDeleteFn = void(__cdecl*)(void*);
using RemoveFromAreaFn = void(__fastcall*)(void* self, void* edx);

constexpr uintptr_t kOriginalNew = 0x7FC95B;
constexpr uintptr_t kOriginalDelete = 0x7FC984;
constexpr uintptr_t kOriginalBaseRemoveFromArea = 0x4C7F60;
constexpr uintptr_t kOriginalObjectArrayDelete = 0x59A530;
constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;

constexpr uintptr_t kContainerRemoveFromArea = 0x47FE10;
constexpr uintptr_t kDoorRemoveFromArea = 0x4892B0;
constexpr uintptr_t kSpawningRemoveFromArea = 0x4CA3D0;
constexpr uintptr_t kStaticRemoveFromArea = 0x4CA910;
constexpr uintptr_t kTextRemoveFromArea = 0x4CB7A0;
constexpr uintptr_t kTiledObjectRemoveFromArea = 0x4CC810;
constexpr uintptr_t kTriggerRemoveFromArea = 0x4CFC20;

constexpr size_t kChitinSize = 0x2000;
constexpr size_t kChitinVtableSlots = 64;
constexpr size_t kChitinObjectGame = 0x1C54;
constexpr size_t kGameObjectArray = 0x372C;
constexpr size_t kObjectBlockSize = 0x1000;
constexpr size_t kOriginalObjectId = 0x5C;
constexpr size_t kOriginalObjectArea = 0x12;
constexpr size_t kOriginalDoorPosAreaList = 0x604;
constexpr size_t kOriginalTiledPosAreaList = 0x5BC;
constexpr size_t kAreaSize = 0xB00;
constexpr size_t kOriginalAreaTiledObjects = 0xA8E;
constexpr size_t kNodeSize = 0x10;
constexpr size_t kListNodeNext = 0x0;
constexpr size_t kListNodePrev = 0x4;
constexpr size_t kListNodeData = 0x8;
constexpr size_t kListHead = 0x4;
constexpr size_t kListTail = 0x8;
constexpr size_t kListCount = 0xC;
constexpr size_t kListFree = 0x10;
constexpr size_t kListBlocks = 0x14;
constexpr size_t kListBlockSize = 0x18;

enum class Row {
    Container,
    Door,
    Spawning,
    Static,
    Text,
    TiledObject,
    Trigger,
};

struct RowInput {
    std::string name;
    int32_t id;
    int removeIndex; // 0..2 for Door/TiledObject; ignored otherwise
    std::vector<uint8_t> deleteRcs;
};

struct Outcome {
    std::vector<std::string> log;
    bool asserted = false;
    std::string listState;
};

void* g_originalObjectVtable[2];
void* g_ourObjectVtable[2];
void* g_chitinVtable[kChitinVtableSlots];

std::vector<std::string> g_log;
const void* g_expectedObject = nullptr;
const void* g_expectedArray = nullptr;
std::vector<uint8_t> g_deleteRcs;
size_t g_deleteIndex = 0;
bool g_deletedThis = false;
volatile int g_probeSink = 0;

struct AssertCaught {
    int line;
};

void __fastcall ShutDownHook(void* self, void* edx, int line, const char* file, const char* text)
{
    (void)self;
    (void)edx;
    (void)file;
    (void)text;
    g_log.push_back("assert");
    throw AssertCaught { line };
}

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

void* __fastcall DeletingDtorOriginalStub(void* self, void*, uint32_t flags);
void* __fastcall DeletingDtorOursStub(void* self, void*, uint32_t flags);

void EnsureFixtures()
{
    static bool initialized = false;
    if (initialized) {
        return;
    }
    for (void*& slot : g_chitinVtable) {
        slot = reinterpret_cast<void*>(&ShutDownHook);
    }
    g_originalObjectVtable[0] = reinterpret_cast<void*>(&DeletingDtorOriginalStub);
    g_ourObjectVtable[0] = reinterpret_cast<void*>(&DeletingDtorOursStub);
    initialized = true;
}

void __fastcall BaseRemoveFromAreaStub(void* self, void*)
{
    g_log.push_back(std::string("base self=") + (self == g_expectedObject ? "ok" : "bad"));
}

uint8_t __fastcall DeleteStub(void* self, void*, LONG index, BYTE threadNum, CGameObject** ptr, DWORD dwTimeOut)
{
    uint8_t rc = 0;
    if (g_deleteIndex < g_deleteRcs.size()) {
        rc = g_deleteRcs[g_deleteIndex++];
    }
    char buffer[192];
    std::snprintf(buffer, sizeof(buffer), "delete array=%s index=%ld thread=%u ptr=%s timeout=0x%08lX rc=%u",
        self == g_expectedArray ? "ok" : "bad", static_cast<long>(index), static_cast<unsigned>(threadNum),
        ptr == nullptr ? "null" : "set", static_cast<unsigned long>(dwTimeOut), static_cast<unsigned>(rc));
    g_log.push_back(buffer);
    return rc;
}

void* __fastcall DeletingDtorOriginalStub(void* self, void*, uint32_t flags)
{
    char buffer[128];
    std::snprintf(buffer, sizeof(buffer), "deleting_dtor self=%s flags=%lu",
        self == g_expectedObject ? "ok" : "bad", static_cast<unsigned long>(flags));
    g_log.push_back(buffer);
    g_deletedThis = true;
    if ((flags & 1) != 0) {
        reinterpret_cast<OriginalDeleteFn>(kOriginalDelete)(self);
    }
    return self;
}

void* __fastcall DeletingDtorOursStub(void* self, void*, uint32_t flags)
{
    char buffer[128];
    std::snprintf(buffer, sizeof(buffer), "deleting_dtor self=%s flags=%lu",
        self == g_expectedObject ? "ok" : "bad", static_cast<unsigned long>(flags));
    g_log.push_back(buffer);
    g_deletedThis = true;
    if ((flags & 1) != 0) {
        ::operator delete(self);
    }
    return self;
}

__declspec(noinline) void ProbeBaseRemoveFromArea(CGameObject* self)
{
    self->CGameObject::RemoveFromArea();
    g_probeSink = 1;
}

__declspec(noinline) uint8_t ProbeObjectArrayDelete(CGameObjectArray* self, LONG index, BYTE threadNum,
    CGameObject** ptr, DWORD dwTimeOut)
{
    const uint8_t rc = self->Delete(index, threadNum, ptr, dwTimeOut);
    g_probeSink = 2;
    return rc;
}

struct OurAddresses {
    uintptr_t baseRemoveFromArea;
    uintptr_t objectArrayDelete;
};

const OurAddresses& GetOurAddresses()
{
    static const OurAddresses addresses = [] {
        const uintptr_t base = oracle_test::ResolveProbeCall(
            reinterpret_cast<const void*>(&ProbeBaseRemoveFromArea));
        const uintptr_t del = oracle_test::ResolveProbeCall(
            reinterpret_cast<const void*>(&ProbeObjectArrayDelete));
        if (base == 0 || del == 0) {
            throw std::runtime_error("world_remove_from_area: could not resolve our hook addresses");
        }
        return OurAddresses { base, del };
    }();
    return addresses;
}

uintptr_t OriginalFunction(Row row)
{
    switch (row) {
    case Row::Container:
        return kContainerRemoveFromArea;
    case Row::Door:
        return kDoorRemoveFromArea;
    case Row::Spawning:
        return kSpawningRemoveFromArea;
    case Row::Static:
        return kStaticRemoveFromArea;
    case Row::Text:
        return kTextRemoveFromArea;
    case Row::TiledObject:
        return kTiledObjectRemoveFromArea;
    case Row::Trigger:
        return kTriggerRemoveFromArea;
    }
    return 0;
}

size_t OursObjectSize(Row row)
{
    switch (row) {
    case Row::Container:
        return sizeof(CGameContainer);
    case Row::Door:
        return sizeof(CGameDoor);
    case Row::Spawning:
        return sizeof(CGameSpawning);
    case Row::Static:
        return sizeof(CGameStatic);
    case Row::Text:
        return sizeof(CGameText);
    case Row::TiledObject:
        return sizeof(CGameTiledObject);
    case Row::Trigger:
        return sizeof(CGameTrigger);
    }
    return 0;
}

bool HasTileList(Row row)
{
    return row == Row::Door || row == Row::TiledObject;
}

void CallOurs(Row row, void* object)
{
    switch (row) {
    case Row::Container:
        reinterpret_cast<CGameContainer*>(object)->CGameContainer::RemoveFromArea();
        break;
    case Row::Door:
        reinterpret_cast<CGameDoor*>(object)->CGameDoor::RemoveFromArea();
        break;
    case Row::Spawning:
        reinterpret_cast<CGameSpawning*>(object)->CGameSpawning::RemoveFromArea();
        break;
    case Row::Static:
        reinterpret_cast<CGameStatic*>(object)->CGameStatic::RemoveFromArea();
        break;
    case Row::Text:
        reinterpret_cast<CGameText*>(object)->CGameText::RemoveFromArea();
        break;
    case Row::TiledObject:
        reinterpret_cast<CGameTiledObject*>(object)->CGameTiledObject::RemoveFromArea();
        break;
    case Row::Trigger:
        reinterpret_cast<CGameTrigger*>(object)->CGameTrigger::RemoveFromArea();
        break;
    }
}

void BuildList(uint8_t* list, void* nodes[3], uint8_t* (*allocate)(size_t))
{
    for (int i = 0; i < 3; i++) {
        nodes[i] = allocate(kNodeSize);
    }
    for (int i = 0; i < 3; i++) {
        uint8_t* node = static_cast<uint8_t*>(nodes[i]);
        Put<uint32_t>(node, kListNodeNext, Ptr32(i < 2 ? nodes[i + 1] : nullptr));
        Put<uint32_t>(node, kListNodePrev, Ptr32(i > 0 ? nodes[i - 1] : nullptr));
        Put<uint32_t>(node, kListNodeData, 0x1000u + static_cast<uint32_t>(i));
    }
    Put<uint32_t>(list, 0, 0);
    Put<uint32_t>(list, kListHead, Ptr32(nodes[0]));
    Put<uint32_t>(list, kListTail, Ptr32(nodes[2]));
    Put<uint32_t>(list, kListCount, 3);
    Put<uint32_t>(list, kListFree, 0);
    Put<uint32_t>(list, kListBlocks, 0);
    Put<uint32_t>(list, kListBlockSize, 10);
}

std::string DescribeList(const uint8_t* list, void* const nodes[3], int removedIndex)
{
    auto name = [&](uint32_t pointer) {
        if (pointer == 0) {
            return std::string("null");
        }
        for (int i = 0; i < 3; i++) {
            if (Ptr32(nodes[i]) == pointer) {
                return "n" + std::to_string(i);
            }
        }
        return std::string("other");
    };
    std::string text = "list count=" + std::to_string(Get<uint32_t>(list, kListCount))
        + " head=" + name(Get<uint32_t>(list, kListHead))
        + " tail=" + name(Get<uint32_t>(list, kListTail));
    for (int i = 0; i < 3; i++) {
        if (i == removedIndex) {
            continue;
        }
        const uint8_t* node = static_cast<const uint8_t*>(nodes[i]);
        text += " n" + std::to_string(i) + ".next=" + name(Get<uint32_t>(node, kListNodeNext))
            + " n" + std::to_string(i) + ".prev=" + name(Get<uint32_t>(node, kListNodePrev));
    }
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

uint8_t* AllocateOriginalNode(size_t size)
{
    return OriginalBlock(size);
}

uint8_t* AllocateOurNode(size_t size)
{
    auto* at = static_cast<uint8_t*>(::operator new(size));
    std::memset(at, 0, size);
    return at;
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

Outcome RunOriginal(Row row, const RowInput& in)
{
    Outcome out;
    uint8_t* chitin = OriginalBlock(kChitinSize);
    Put<uint32_t>(chitin, 0, Ptr32(g_chitinVtable));
    uint8_t* game = OriginalBlock(0x4000);
    Put<uint32_t>(chitin, kChitinObjectGame, Ptr32(game));
    OriginalGlobalsGuard globals;
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalChitin), 0, Ptr32(chitin));
    Put<uint32_t>(reinterpret_cast<uint8_t*>(kOriginalBaldurChitin), 0, Ptr32(chitin));

    uint8_t* object = OriginalBlock(kObjectBlockSize);
    Put<uint32_t>(object, 0, Ptr32(g_originalObjectVtable));
    Put<int32_t>(object, kOriginalObjectId, in.id);

    uint8_t* area = nullptr;
    void* nodes[3] = {};
    size_t listOffset = 0;
    if (HasTileList(row)) {
        area = OriginalBlock(kAreaSize);
        listOffset = kOriginalAreaTiledObjects;
        Put<uint32_t>(object, kOriginalObjectArea, Ptr32(area));
        BuildList(area + listOffset, nodes, AllocateOriginalNode);
        const size_t posOffset = row == Row::Door ? kOriginalDoorPosAreaList : kOriginalTiledPosAreaList;
        Put<uint32_t>(object, posOffset, Ptr32(nodes[in.removeIndex]));
    }

    g_expectedObject = object;
    g_expectedArray = game + kGameObjectArray;
    g_deleteRcs = in.deleteRcs;
    g_deleteIndex = 0;
    g_deletedThis = false;
    g_log.clear();
    {
        oracle_test::EntryPatch basePatch(kOriginalBaseRemoveFromArea,
            reinterpret_cast<const void*>(&BaseRemoveFromAreaStub));
        oracle_test::EntryPatch deletePatch(kOriginalObjectArrayDelete,
            reinterpret_cast<const void*>(&DeleteStub));
        try {
            reinterpret_cast<RemoveFromAreaFn>(OriginalFunction(row))(object, nullptr);
        } catch (const AssertCaught&) {
            out.asserted = true;
        }
    }
    out.log = g_log;
    if (area != nullptr) {
        out.listState = DescribeList(area + listOffset, nodes, in.removeIndex);
    }
    return out;
}

Outcome RunOurs(Row row, const RowInput& in)
{
    Outcome out;
    EnsureFixtures();
    const OurAddresses& addresses = GetOurAddresses();

    auto* chitin = reinterpret_cast<CBaldurChitin*>(new uint8_t[sizeof(CBaldurChitin)]());
    Put<uint32_t>(reinterpret_cast<uint8_t*>(chitin), 0, Ptr32(g_chitinVtable));
    auto* game = reinterpret_cast<CInfGame*>(new uint8_t[sizeof(CInfGame)]());
    chitin->m_pObjectGame = game;
    CBaldurChitin* savedBaldur = g_pBaldurChitin;
    CChitin* savedChitin = g_pChitin;
    g_pBaldurChitin = chitin;
    g_pChitin = static_cast<CChitin*>(chitin);

    uint8_t* object = static_cast<uint8_t*>(::operator new(OursObjectSize(row)));
    std::memset(object, 0, OursObjectSize(row));
    Put<uint32_t>(object, 0, Ptr32(g_ourObjectVtable));
    reinterpret_cast<CGameObject*>(object)->m_id = in.id;

    uint8_t* area = nullptr;
    void* nodes[3] = {};
    size_t listOffset = 0;
    if (HasTileList(row)) {
        area = new uint8_t[sizeof(CGameArea)]();
        listOffset = offsetof(CGameArea, m_lTiledObjects);
        reinterpret_cast<CGameObject*>(object)->m_pArea = reinterpret_cast<CGameArea*>(area);
        BuildList(area + listOffset, nodes, AllocateOurNode);
        POSITION position = reinterpret_cast<POSITION>(nodes[in.removeIndex]);
        if (row == Row::Door) {
            reinterpret_cast<CGameDoor*>(object)->m_tiledObject.m_posAreaList = position;
        } else {
            reinterpret_cast<CGameTiledObject*>(object)->m_tiledObject.m_posAreaList = position;
        }
    }

    g_expectedObject = object;
    g_expectedArray = &game->m_cObjectArray;
    g_deleteRcs = in.deleteRcs;
    g_deleteIndex = 0;
    g_deletedThis = false;
    g_log.clear();
    {
        oracle_test::EntryPatch basePatch(addresses.baseRemoveFromArea,
            reinterpret_cast<const void*>(&BaseRemoveFromAreaStub));
        oracle_test::EntryPatch deletePatch(addresses.objectArrayDelete,
            reinterpret_cast<const void*>(&DeleteStub));
        try {
            CallOurs(row, object);
        } catch (const AssertCaught&) {
            out.asserted = true;
        }
    }
    out.log = g_log;
    if (area != nullptr) {
        out.listState = DescribeList(area + listOffset, nodes, in.removeIndex);
        for (int i = 0; i < 3; i++) {
            if (i != in.removeIndex) {
                ::operator delete(nodes[i]);
            }
        }
    }
    if (!g_deletedThis) {
        ::operator delete(object);
    }
    if (area != nullptr) {
        delete[] area;
    }
    g_pBaldurChitin = savedBaldur;
    g_pChitin = savedChitin;
    delete[] reinterpret_cast<uint8_t*>(game);
    delete[] reinterpret_cast<uint8_t*>(chitin);
    return out;
}

std::vector<RowInput> InputsFor(Row row)
{
    std::vector<RowInput> inputs;
    if (row == Row::Text) {
        inputs.push_back(RowInput { "Success single call", 0x1234, 0, { 0 } });
        inputs.push_back(RowInput { "Denied then success", -7, 0, { 5, 0 } });
        inputs.push_back(RowInput { "Three retries then success", 0x7FFFFFFF, 0, { 4, 2, 5, 0 } });
        return inputs;
    }
    if (HasTileList(row)) {
        for (int index = 0; index < 3; index++) {
            inputs.push_back(RowInput { "Remove node " + std::to_string(index) + " success",
                static_cast<int32_t>(0x100 + index), index, { 0 } });
        }
        inputs.push_back(RowInput { "Remove node 1 denied assert", 0x12345, 1, { 5 } });
        return inputs;
    }
    inputs.push_back(RowInput { "Success id 0", 0, 0, { 0 } });
    inputs.push_back(RowInput { "Success id -1", -1, 0, { 0 } });
    inputs.push_back(RowInput { "Denied assert", 0x12345, 0, { 5 } });
    return inputs;
}

const char* RowLabel(Row row)
{
    switch (row) {
    case Row::Container:
        return "container";
    case Row::Door:
        return "door";
    case Row::Spawning:
        return "spawning";
    case Row::Static:
        return "static";
    case Row::Text:
        return "text";
    case Row::TiledObject:
        return "tiled_object";
    case Row::Trigger:
        return "trigger";
    }
    return "?";
}

void RunRow(CaseContext& ctx, Row row)
{
    EnsureFixtures();
    // The names above point into local vectors; keep them stable for the
    // whole sweep.
    const std::vector<RowInput> inputs = InputsFor(row);
    for (const RowInput& in : inputs) {
        ctx.SetInputs(std::string(RowLabel(row)) + ": " + in.name);

        Outcome original;
        ctx.CallOriginal([&] { original = RunOriginal(row, in); });
        const Outcome ours = RunOurs(row, in);
        ctx.CountInputs(1);
        oracle::Compare(ctx, JoinLog(original.log), JoinLog(ours.log));
        oracle::Compare(ctx, original.asserted, ours.asserted);
        oracle::Compare(ctx, original.listState, ours.listState);
    }
}

void ContainerCase(CaseContext& ctx) { RunRow(ctx, Row::Container); }
void DoorCase(CaseContext& ctx) { RunRow(ctx, Row::Door); }
void SpawningCase(CaseContext& ctx) { RunRow(ctx, Row::Spawning); }
void StaticCase(CaseContext& ctx) { RunRow(ctx, Row::Static); }
void TextCase(CaseContext& ctx) { RunRow(ctx, Row::Text); }
void TiledObjectCase(CaseContext& ctx) { RunRow(ctx, Row::TiledObject); }
void TriggerCase(CaseContext& ctx) { RunRow(ctx, Row::Trigger); }

} // namespace

ORACLE_CASE("world_remove_from_area/container", ContainerCase);
ORACLE_CASE("world_remove_from_area/door", DoorCase);
ORACLE_CASE("world_remove_from_area/spawning", SpawningCase);
ORACLE_CASE("world_remove_from_area/static", StaticCase);
ORACLE_CASE("world_remove_from_area/text", TextCase);
ORACLE_CASE("world_remove_from_area/tiled_object", TiledObjectCase);
ORACLE_CASE("world_remove_from_area/trigger", TriggerCase);
