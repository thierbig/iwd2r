// CStore's inventory list operations, the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Covers 0x54C1D0 RemoveItemExt, 0x54C230 RemoveItemFromStore, 0x54C460
// RemoveItemFromBag, 0x54C5B0 AddItemExt, 0x54C5F0 AddItemToBag and 0x54C770
// AddItemToStore. The two Ext rows dispatch on the store type (4 is a bag) to
// the two list helpers; the cases drive the dispatch and both helpers' list
// arithmetic, one input per branch and then the additions and removals in
// sequence (a second call on the state the first one left).
//
// Fixtures. Every store comes from that side's own CStore() (0x54B0E0; the
// CResRef constructor 0x54B150 would load a .STO through the resource
// manager), with the header fields and inventory lines the functions read
// seeded afterwards: the original's lines are 0x1C-byte blocks appended
// through its CPtrList::AddTail (0x7FBE4E), ours through m_lInventory. The
// original's MFC CPtrList at +0xF0 has node head/tail/count at 0xF4/0xF8/0xFC
// and its nodes put the element at node+8; ours is 0x10 bytes and the members
// after it sit at different offsets, so each side is addressed by its own
// layout, never by one byte range.
//
// RemoveItemFromStore/RemoveItemFromBag construct a CItem(resRef, 0, 0, 0, 0,
// 0) internally to read the item's max stackable and type, and the add
// functions take a CItem; the item's resource must therefore be in the
// resource manager, which a case emulates. Each side gets a CResItem from
// that side's constructor (0x401560), parsed (0x4016F0) on a synthetic ITM
// V2.0 buffer, reached through a hand-built CDimmKeyTable entry: the table has
// a single slot, so Hash() is 0 for every name and the probing loop finds the
// one entry. The original's key table is in its CDimm at chitin+0x542+0x24C
// (m_nEntries +0xC, m_pEntries +0x10, entry resRef +0, pRes +4, nID +8,
// field_10 +0xC, nResType +0xE); ours is filled through m_cKeyTable. The
// resource also needs m_pData = the buffer, nSize, field_18 0, field_44 1 (so
// Request and the CItem destructor's CancelRequest take their
// field_44/field_40 bypass and never enter the request lists) and m_nID
// 0xFF000000 (so the resfiles are not touched). The original's
// CDimm::InternalDemand takes its in-memory shortcut for (dwFlags & 0x04) &&
// !(dwFlags & 0x10), while our port tests 0x10 the other way round (a
// pre-existing divergence ui_misc.cpp documents), so the original's resource
// flags are 0x04|0x20 and ours 0x04|0x10.
//
// Both sides' g_pBaldurChitin point at a zeroed block with the game pointer at
// the original's chitin+0x1C54 (ours through m_pObjectGame): the item
// constructor reaches g_pBaldurChitin->GetObjectGame()->GetRuleTables(), whose
// zeroed tables make the treasure lookup (0x5463E0) return FALSE before it
// reads a cell, and g_pChitin is the same block: it holds the CDimm the
// resource lookup enters and the CSoundMixer the item constructor's CSounds
// store. The item constructor also calls GetMaxStackable, GetAbilityCount and
// GetLoreValue on the resource's ITM header, so the buffer is a full V2.0
// header plus three 0x38-byte ability records.
//
// RemoveItemFromStore sets dynamic flag 0x1 on every line it looks at before
// comparing it, so a line with bit 0 clear only matches when dwFlags carries
// bit 0 as well; the list dumps show the side effect on the lines it passed
// over. RemoveItemFromBag has no such side effect. The stack-0 divide
// (0x54C3E7) is not fed: a stackable ordinary item with
// usageCount[0] 0 and wCount >= 0 traps on both sides, so those combinations
// are left out (the wCount < 0 arm there only subtracts).
//
// Calling conventions (objdump of the vanilla exe): __thiscall, called here
// through __fastcall pointers whose edx argument is unused; the CResRef by
// value is passed as its two dwords in memory order, as projectile.cpp does
// with a CPoint.
// The engine headers' anonymous unions (C4201) and packed members (C4121) are
// as the original lays them out; the runner's warning level does not hold
// them.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CDimmKeyTable.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CResItem.h"
#include "CSound.h"
#include "CStore.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>
#include <string>
#include <vector>

namespace {

// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// g_pChitin and g_pBaldurChitin: the original's .data, restored before every
// case; ours is put back when the case ends.
constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr size_t kOriginalChitinSize = 0x2000;
// CBaldurChitin::m_pObjectGame.
constexpr size_t kOriginalChitinGame = 0x1C54;
// CInfGame is larger than this; the zeroed block covers the rule tables
// (+0), the options (+0x43EA) and the fields around them.
constexpr size_t kOriginalGameSize = 0x5200;
// CChitin::cDimm at +0x542; CDimm's CDimmKeyTable at +0x24C.
constexpr size_t kOriginalDimm = 0x542;
constexpr size_t kOriginalDimmKeyTable = 0x24C;

// CDimmKeyTable: m_nEntries +0xC, m_pEntries +0x10; a CDimmKeyTableEntry is
// 0x18 bytes: CResRef resRef (eight bytes) +0, CRes* pRes +8, RESID nID +0xC,
// short field_10 +0x10, USHORT nResType +0x12, int bUpdated +0x14.
constexpr size_t kKeyTableEntries = 0xC;
constexpr size_t kKeyTableArray = 0x10;
constexpr size_t kKeyEntrySize = 0x18;
constexpr size_t kKeyEntryResRef = 0x0;
constexpr size_t kKeyEntryRes = 0x8;
constexpr size_t kKeyEntryId = 0xC;
constexpr size_t kKeyEntryRefs = 0x10;
constexpr size_t kKeyEntryResType = 0x12;
constexpr size_t kKeyEntryUpdated = 0x14;
constexpr uint16_t kItemResType = 1005;

// CRes/CResItem: dwFlags 4, m_pData 8, m_pCurrentList 0xC,
// m_pDimmKeyTableEntry 0x10, nSize 0x14, field_18 0x18, field_40 0x40,
// field_44 0x44, m_nID 0x4C; CResItem 0x60 bytes with m_pAbilities 0x50,
// m_pEffects 0x54, m_pHeader 0x58, m_bParsed 0x5C.
constexpr size_t kResItemSize = 0x60;
constexpr size_t kResFlags = 0x4;
constexpr size_t kResData = 0x8;
constexpr size_t kResCurrentList = 0xC;
constexpr size_t kResDimmEntry = 0x10;
constexpr size_t kResSize = 0x14;
constexpr size_t kResField18 = 0x18;
constexpr size_t kResField40 = 0x40;
constexpr size_t kResField44 = 0x44;
constexpr size_t kResId = 0x4C;
using ResItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kResItemCtor = 0x401560;
using ParseFn = uint32_t(__fastcall*)(void* self, void* edx, const void* data);
constexpr uintptr_t kParse = 0x4016F0;

// CItem: vtable at 0, CResHelper's bLoading 0x4, pRes 0x8, cResRef 0xC,
// m_nAbilities 0x14, m_useCount1-3 0x18/0x1A/0x1C, m_wear 0x1E, m_flags
// 0x20; 0xEE bytes.
constexpr size_t kItemSize = 0x100;
constexpr size_t kItemPRes = 0x8;
constexpr size_t kItemResRef = 0xC;
constexpr size_t kItemUseCount1 = 0x18;
constexpr size_t kItemUseCount2 = 0x1A;
constexpr size_t kItemUseCount3 = 0x1C;
constexpr size_t kItemWear = 0x1E;
constexpr size_t kItemFlags = 0x20;
using ItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kItemCtor = 0x4E7840;

// CStore::CStore() (0x54B0E0): this in ecx, plain ret. CResRef, 0xE8 zero
// bytes of header, CPtrList_Construct(10) and the pointer/count block.
using StoreCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kStoreCtor = 0x54B0E0;
constexpr size_t kStoreSize = 0x140;
constexpr size_t kStoreList = 0xF0;
constexpr size_t kStoreListHead = 0xF4;
constexpr size_t kStoreListCount = 0xFC;
// The original's MFC CPtrList node: pNext 0, pPrev 4, element 8.
constexpr size_t kMfcNodeNext = 0x0;
constexpr size_t kMfcNodeData = 0x8;
// The header (m_header at +8): m_nStoreType at +8 and field_94 (the bag's
// capacity) at +0x9C.
constexpr size_t kHeaderStoreType = 0x8;
constexpr size_t kHeaderBagCapacity = 0x9C;
// CStoreFileItem (0x1C): m_itemId 0, m_wear 8, m_usageCount[3] 0xA,
// m_dynamicFlags 0x10, m_nInStock 0x14, m_nStoreFlags 0x18.
constexpr size_t kLineSize = 0x1C;
constexpr size_t kLineItemId = 0x0;
constexpr size_t kLineWear = 0x8;
constexpr size_t kLineUsageCount = 0xA;
constexpr size_t kLineDynamicFlags = 0x10;
constexpr size_t kLineInStock = 0x14;
constexpr size_t kLineStoreFlags = 0x18;

// CPtrList::AddTail(void*) (0x7FBE4E): this in ecx, `ret 4`.
using AddTailFn = void*(__fastcall*)(void* self, void* edx, void* element);
constexpr uintptr_t kAddTail = 0x7FBE4E;

// ITEM_HEADER of the synthetic ITM V2.0 buffer: itemType 0x1C, baseValue
// 0x34, maxStackable 0x38, loreValue 0x42, abilityOffset 0x64, abilityCount
// 0x68, effectsOffset 0x6A; ITEM_ABILITY is 0x38 bytes with maxUsageCount at
// +0x22, and the records start at 0x78.
constexpr size_t kItmType = 0x1C;
constexpr size_t kItmMaxStackable = 0x38;
constexpr size_t kItmLoreValue = 0x42;
constexpr size_t kItmAbilityOffset = 0x64;
constexpr size_t kItmAbilityCount = 0x68;
constexpr size_t kItmEffectsOffset = 0x6A;
constexpr size_t kAbilitySize = 0x38;
constexpr size_t kAbilityMaxUsage = 0x22;
constexpr size_t kAbilityBase = 0x78;

// The six functions under test. RemoveItemExt/RemoveItemFromStore/
// RemoveItemFromBag take (CResRef by value, DWORD dwFlags, INT nIndex, INT
// wCount, BOOLEAN* pbRemoved), `ret 0x18`; the CResRef by value is passed as
// its two dwords in memory order.
using RemoveFn = int32_t(__fastcall*)(void* self, void* edx, uint32_t resLo, uint32_t resHi, uint32_t dwFlags,
    int32_t nIndex, int32_t wCount, uint8_t* pbRemoved);
constexpr uintptr_t kRemoveItemExt = 0x54C1D0;
constexpr uintptr_t kRemoveItemFromStore = 0x54C230;
constexpr uintptr_t kRemoveItemFromBag = 0x54C460;
// AddItemExt(CItem&, DWORD storeFlags), `ret 8`; AddItemToBag/AddItemToStore
// (CItem&), `ret 4`.
using AddExtFn = int32_t(__fastcall*)(void* self, void* edx, void* item, uint32_t storeFlags);
using AddFn = int32_t(__fastcall*)(void* self, void* edx, void* item);
constexpr uintptr_t kAddItemExt = 0x54C5B0;
constexpr uintptr_t kAddItemToBag = 0x54C5F0;
constexpr uintptr_t kAddItemToStore = 0x54C770;

void* OriginalNew(size_t size)
{
    return reinterpret_cast<OriginalNewFn>(kOriginalNew)(size);
}

// A zeroed block from the original's operator new, leaked.
uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(OriginalNew(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Address(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

void Write32(uint8_t* at, size_t offset, uint32_t value)
{
    std::memcpy(at + offset, &value, 4);
}

void Write16(uint8_t* at, size_t offset, uint16_t value)
{
    std::memcpy(at + offset, &value, 2);
}

uint32_t Read32(const uint8_t* at, size_t offset)
{
    uint32_t value;
    std::memcpy(&value, at + offset, 4);
    return value;
}

uint16_t Read16(const uint8_t* at, size_t offset)
{
    uint16_t value;
    std::memcpy(&value, at + offset, 2);
    return value;
}

// An eight-byte resref, NUL-padded (the callers pass it upper case, as the
// CResRef constructors make it).
void WriteName(uint8_t* at, const std::string& name)
{
    std::memset(at, 0, 8);
    std::memcpy(at, name.data(), name.size() < 8 ? name.size() : 8);
}

std::string ByteHex(const uint8_t* bytes, size_t size)
{
    std::string text;
    char byte[4];
    for (size_t i = 0; i < size; ++i) {
        std::snprintf(byte, sizeof(byte), "%02X", static_cast<unsigned>(bytes[i]));
        text += byte;
    }
    return text;
}

std::string Hex(uint32_t value)
{
    char text[16];
    std::snprintf(text, sizeof(text), "0x%X", value);
    return text;
}

// What an item's resource carries; the run's item is this side's CItem with
// the values below, and the synthetic ITM buffer carries the header fields.
struct ItemSpec {
    std::string name;
    uint16_t wear = 0;
    uint16_t use[3] = {};
    uint32_t flags = 0;
    uint32_t itemFlags = 0;
    uint32_t baseValue = 0;
    uint16_t itemType = 0;
    uint16_t maxStackable = 1;
    uint16_t loreValue = 0;
    uint16_t abilityCount = 0;
    uint16_t maxUsage[3] = {};
};

// A hand-wired inventory line.
struct LineSpec {
    std::string name;
    uint16_t wear = 0;
    uint16_t usage[3] = {};
    uint32_t dynamicFlags = 0;
    uint32_t inStock = 0;
    uint32_t storeFlags = 0;
};

ItemSpec Item(const std::string& name, uint16_t maxStackable, uint16_t itemType)
{
    ItemSpec spec;
    spec.name = name;
    spec.maxStackable = maxStackable;
    spec.itemType = itemType;
    return spec;
}

LineSpec Line(const std::string& name, uint32_t dynamicFlags, uint32_t inStock, uint32_t storeFlags, uint16_t usage0)
{
    LineSpec line;
    line.name = name;
    line.dynamicFlags = dynamicFlags;
    line.inStock = inStock;
    line.storeFlags = storeFlags;
    line.usage[0] = usage0;
    return line;
}

// The synthetic ITM V2.0 image the CResItem parses: the header the item's
// getters read plus three ability records (for GetMaxUsageCount).
std::vector<uint8_t> ItmImage(const ItemSpec& spec)
{
    std::vector<uint8_t> bytes(kAbilityBase + 3 * kAbilitySize, 0);
    uint8_t* at = bytes.data();
    std::memcpy(at, "ITM ", 4);
    std::memcpy(at + 4, "V2.0", 4);
    Write32(at, 0x18, spec.itemFlags);
    Write16(at, kItmType, spec.itemType);
    Write32(at, 0x34, spec.baseValue);
    Write16(at, kItmMaxStackable, spec.maxStackable);
    Write16(at, kItmLoreValue, spec.loreValue);
    Write32(at, kItmAbilityOffset, static_cast<uint32_t>(kAbilityBase));
    Write16(at, kItmAbilityCount, spec.abilityCount);
    Write32(at, kItmEffectsOffset, 0);
    for (int i = 0; i < 3; ++i) {
        Write16(at, kAbilityBase + static_cast<size_t>(i) * kAbilitySize + kAbilityMaxUsage, spec.maxUsage[i]);
    }
    return bytes;
}

// ---------------------------------------------------------------------------
// Worlds: one fresh fixture per run, per side.

struct OriginalWorld {
    uint8_t* chitin = nullptr;
    uint8_t* store = nullptr;
    uint8_t* res = nullptr;
    uint8_t* item = nullptr;
};

struct OursWorld {
    std::vector<uint8_t> image;
    std::unique_ptr<unsigned char[]> chitinStorage;
    std::unique_ptr<unsigned char[]> gameStorage;
    std::unique_ptr<unsigned char[]> storeStorage;
    std::unique_ptr<unsigned char[]> itemStorage;
    CResItem* res = nullptr;
    CDimmKeyTableEntry* entry = nullptr;
    CStore* store = nullptr;
    CItem* item = nullptr;
};

// The original's world; must run inside CallOriginal (it calls the original's
// operator new and constructors). The resource's key table sits at the
// original's CDimm offset and both g_pChitin globals point at the block.
OriginalWorld BuildOriginalWorld(const ItemSpec& spec, const std::vector<LineSpec>& lines, uint32_t storeType,
    uint32_t bagCapacity, bool withItem)
{
    OriginalWorld world;
    world.chitin = OriginalBlock(kOriginalChitinSize);
    auto* game = OriginalBlock(kOriginalGameSize);
    Write32(world.chitin, kOriginalChitinGame, Address(game));

    auto* entry = OriginalBlock(kKeyEntrySize);
    WriteName(entry + kKeyEntryResRef, spec.name);
    Write16(entry, kKeyEntryRefs, 1);
    Write16(entry, kKeyEntryResType, kItemResType);
    Write32(entry, kKeyEntryUpdated, 1);
    auto* dimm = world.chitin + kOriginalDimm;
    Write32(dimm, kOriginalDimmKeyTable + kKeyTableEntries, 1);
    Write32(dimm, kOriginalDimmKeyTable + kKeyTableArray, Address(entry));

    const std::vector<uint8_t> image = ItmImage(spec);
    auto* buffer = OriginalBlock(image.size());
    std::memcpy(buffer, image.data(), image.size());
    world.res = OriginalBlock(kResItemSize);
    reinterpret_cast<ResItemCtorFn>(kResItemCtor)(world.res, nullptr);
    reinterpret_cast<ParseFn>(kParse)(world.res, nullptr, buffer);
    Write32(world.res, kResFlags, 0x04 | 0x20);
    Write32(world.res, kResData, Address(buffer));
    Write32(world.res, kResCurrentList, 0);
    Write32(world.res, kResDimmEntry, Address(entry));
    Write32(world.res, kResSize, static_cast<uint32_t>(image.size()));
    Write32(world.res, kResField18, 0);
    Write32(world.res, kResField40, 0);
    Write32(world.res, kResField44, 1);
    Write32(world.res, kResId, 0xFF000000);
    Write32(entry, kKeyEntryRes, Address(world.res));
    Write32(entry, kKeyEntryId, 0xFF000000);

    const uint32_t chitinAddress = Address(world.chitin);
    std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitinAddress, 4);
    std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitinAddress, 4);

    world.store = OriginalBlock(kStoreSize);
    reinterpret_cast<StoreCtorFn>(kStoreCtor)(world.store, nullptr);
    Write32(world.store, kHeaderStoreType, storeType);
    Write32(world.store, kHeaderBagCapacity, bagCapacity);
    for (const LineSpec& line : lines) {
        auto* at = OriginalBlock(kLineSize);
        WriteName(at + kLineItemId, line.name);
        Write16(at, kLineWear, line.wear);
        for (int i = 0; i < 3; ++i) {
            Write16(at, kLineUsageCount + static_cast<size_t>(i) * 2, line.usage[i]);
        }
        Write32(at, kLineDynamicFlags, line.dynamicFlags);
        Write32(at, kLineInStock, line.inStock);
        Write32(at, kLineStoreFlags, line.storeFlags);
        reinterpret_cast<AddTailFn>(kAddTail)(world.store + kStoreList, nullptr, at);
    }

    if (withItem) {
        world.item = OriginalBlock(kItemSize);
        reinterpret_cast<ItemCtorFn>(kItemCtor)(world.item, nullptr);
        Write32(world.item, kItemPRes, Address(world.res));
        WriteName(world.item + kItemResRef, spec.name);
        Write32(world.item, kItemFlags, spec.flags);
        Write16(world.item, kItemWear, spec.wear);
        Write16(world.item, kItemUseCount1, spec.use[0]);
        Write16(world.item, kItemUseCount2, spec.use[1]);
        Write16(world.item, kItemUseCount3, spec.use[2]);
    }

    return world;
}

// The same world through our headers, allocated and leaked on our heap (the
// blocks' destructors reach g_pChitin's resources).
OursWorld BuildOursWorld(const ItemSpec& spec, const std::vector<LineSpec>& lines, uint32_t storeType,
    uint32_t bagCapacity, bool withItem)
{
    OursWorld world;
    world.image = ItmImage(spec);
    world.chitinStorage.reset(new unsigned char[sizeof(CBaldurChitin)]());
    world.gameStorage.reset(new unsigned char[sizeof(CInfGame)]());
    auto* chitin = reinterpret_cast<CBaldurChitin*>(world.chitinStorage.get());
    chitin->m_pObjectGame = reinterpret_cast<CInfGame*>(world.gameStorage.get());
    g_pChitin = reinterpret_cast<CChitin*>(chitin);
    g_pBaldurChitin = chitin;

    world.res = new CResItem(); // leaked: its ~CRes reaches g_pChitin's resources
    world.res->Parse(world.image.data());
    world.entry = new CDimmKeyTableEntry();
    std::memset(world.entry, 0, sizeof(*world.entry));
    std::memcpy(&world.entry->resRef, spec.name.data(), spec.name.size() < 8 ? spec.name.size() : 8);
    world.entry->pRes = world.res;
    world.entry->nID = 0xFF000000;
    world.entry->field_10 = 1;
    world.entry->nResType = kItemResType;
    world.entry->bUpdated = 1;
    world.res->dwFlags = CRes::RES_FLAG_0x04 | CRes::RES_FLAG_0x10;
    world.res->m_pData = world.image.data();
    world.res->m_pCurrentList = nullptr;
    world.res->m_pDimmKeyTableEntry = world.entry;
    world.res->nSize = static_cast<DWORD>(world.image.size());
    world.res->field_18 = 0;
    world.res->field_40 = 0;
    world.res->field_44 = 1;
    world.res->m_nID = 0xFF000000;
    chitin->cDimm.m_cKeyTable.m_nEntries = 1;
    chitin->cDimm.m_cKeyTable.m_pEntries = world.entry;

    world.storeStorage.reset(new unsigned char[sizeof(CStore)]());
    world.store = new (world.storeStorage.get()) CStore();
    world.store->m_header.m_nStoreType = storeType;
    world.store->m_header.field_94 = bagCapacity;
    for (const LineSpec& line : lines) {
        auto* at = new CStoreFileItem();
        WriteName(at->m_itemId, line.name);
        at->m_wear = line.wear;
        for (int i = 0; i < 3; ++i) {
            at->m_usageCount[i] = line.usage[i];
        }
        at->m_dynamicFlags = line.dynamicFlags;
        at->m_nInStock = line.inStock;
        at->m_nStoreFlags = line.storeFlags;
        world.store->m_lInventory.AddTail(at);
    }

    if (withItem) {
        world.itemStorage.reset(new unsigned char[sizeof(CItem)]());
        world.item = new (world.itemStorage.get()) CItem();
        world.item->pRes = world.res;
        world.item->cResRef = CResRef(spec.name.c_str());
        world.item->m_flags = spec.flags;
        world.item->m_wear = spec.wear;
        world.item->m_useCount1 = spec.use[0];
        world.item->m_useCount2 = spec.use[1];
        world.item->m_useCount3 = spec.use[2];
    }

    return world;
}

// Puts our globals back when the case ends.
struct GlobalRestore {
    CChitin* chitin = g_pChitin;
    CBaldurChitin* baldurChitin = g_pBaldurChitin;
    CSoundMixer* mixer = CSound::m_pSoundMixer;
    ~GlobalRestore()
    {
        g_pChitin = chitin;
        g_pBaldurChitin = baldurChitin;
        CSound::m_pSoundMixer = mixer;
    }
};

// ---------------------------------------------------------------------------
// List dumps.

std::string LineText(const uint8_t* id, uint16_t wear, const uint16_t usage[3], uint32_t dynamicFlags,
    uint32_t inStock, uint32_t storeFlags)
{
    char text[200];
    std::snprintf(text, sizeof(text), "id %s wear %u usage %u/%u/%u flags %s stock %u storeFlags %s",
        ByteHex(id, 8).c_str(), static_cast<unsigned>(wear), static_cast<unsigned>(usage[0]),
        static_cast<unsigned>(usage[1]), static_cast<unsigned>(usage[2]), Hex(dynamicFlags).c_str(),
        static_cast<unsigned>(inStock), Hex(storeFlags).c_str());
    return text;
}

std::string DumpOriginalLines(const uint8_t* store)
{
    const uint32_t count = Read32(store, kStoreListCount);
    std::string text = "count " + std::to_string(count);
    auto* node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(store, kStoreListHead)));
    uint32_t walked = 0;
    while (node != nullptr) {
        if (++walked > 1000) {
            text += "\nnode loop";
            break;
        }
        // A CPtrList node stores the element pointer at node+8 (the list is
        // a CList<void*>, not a CList of inline records).
        const uint8_t* line
            = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(node, kMfcNodeData)));
        const uint16_t usage[3] = { Read16(line, kLineUsageCount), Read16(line, kLineUsageCount + 2),
            Read16(line, kLineUsageCount + 4) };
        text += "\n" + LineText(line + kLineItemId, Read16(line, kLineWear), usage, Read32(line, kLineDynamicFlags),
            Read32(line, kLineInStock), Read32(line, kLineStoreFlags));
        node = reinterpret_cast<const uint8_t*>(static_cast<uintptr_t>(Read32(node, kMfcNodeNext)));
    }
    if (walked != count) {
        text += "\nwalked " + std::to_string(walked) + " but count says " + std::to_string(count);
    }
    return text;
}

std::string DumpOursLines(CStore* store)
{
    std::string text = "count " + std::to_string(store->m_lInventory.GetCount());
    POSITION pos = store->m_lInventory.GetHeadPosition();
    while (pos != nullptr) {
        const CStoreFileItem* line = store->m_lInventory.GetNext(pos);
        text += "\n" + LineText(line->m_itemId, line->m_wear, line->m_usageCount, line->m_dynamicFlags,
            line->m_nInStock, line->m_nStoreFlags);
    }
    return text;
}

std::string DumpOriginalItemUsage(const uint8_t* item)
{
    return std::to_string(Read16(item, kItemUseCount1)) + "/" + std::to_string(Read16(item, kItemUseCount2)) + "/"
        + std::to_string(Read16(item, kItemUseCount3));
}

std::string DumpOursItemUsage(const CItem* item)
{
    return std::to_string(item->m_useCount1) + "/" + std::to_string(item->m_useCount2) + "/"
        + std::to_string(item->m_useCount3);
}

// ---------------------------------------------------------------------------
// Runs. A session is a fresh fixture plus a list of calls on it, so an
// addition or removal can be compared in sequence (the second call runs on
// the state the first left).

struct RemoveStep {
    uint32_t dwFlags = 1;
    int32_t nIndex = -1;
    int32_t wCount = 1;
    bool withFlag = true;
};

struct RemoveSession {
    ItemSpec item;
    std::string resRef;
    std::vector<LineSpec> lines;
    uint32_t storeType = 0;
    std::vector<RemoveStep> steps;
};

struct AddStep {
    uint32_t storeFlags = 0;
};

struct AddSession {
    ItemSpec item;
    std::vector<LineSpec> lines;
    uint32_t storeType = 0;
    uint32_t bagCapacity = 0xFFFF;
    std::vector<AddStep> steps;
};

struct StepOutcome {
    int32_t ret = 0;
    int32_t removed = 0;
    bool withFlag = false;
    std::string list;
    std::string itemUsage;
};

std::string RemoveSessionInputs(const RemoveSession& session)
{
    std::string text = "item " + session.item.name + " type " + std::to_string(session.item.itemType) + " stackable "
        + std::to_string(session.item.maxStackable) + ", store type " + Hex(session.storeType) + ", lines";
    if (session.lines.empty()) {
        text += " none";
    }
    for (const LineSpec& line : session.lines) {
        text += " (" + line.name + " flags " + Hex(line.dynamicFlags) + " stock " + std::to_string(line.inStock)
            + " storeFlags " + Hex(line.storeFlags) + " usage " + std::to_string(line.usage[0]) + ")";
    }
    return text;
}

std::string RemoveStepInputs(const RemoveSession& session, size_t index)
{
    const RemoveStep& step = session.steps[index];
    return " " + session.resRef + " dwFlags " + Hex(step.dwFlags) + " index "
        + std::to_string(step.nIndex) + " count " + std::to_string(step.wCount)
        + (step.withFlag ? " flag" : " null flag") + ", step " + std::to_string(index);
}

std::string AddSessionInputs(const AddSession& session)
{
    std::string text = "item " + session.item.name + " type " + std::to_string(session.item.itemType) + " stackable "
        + std::to_string(session.item.maxStackable) + " counts " + std::to_string(session.item.use[0]) + "/"
        + std::to_string(session.item.use[1]) + "/" + std::to_string(session.item.use[2]) + " abilities "
        + std::to_string(session.item.abilityCount) + ", store type " + Hex(session.storeType) + " capacity "
        + std::to_string(static_cast<uint16_t>(session.bagCapacity)) + ", lines";
    if (session.lines.empty()) {
        text += " none";
    }
    for (const LineSpec& line : session.lines) {
        text += " (" + line.name + " flags " + Hex(line.dynamicFlags) + " stock " + std::to_string(line.inStock)
            + " storeFlags " + Hex(line.storeFlags) + " usage " + std::to_string(line.usage[0]) + ")";
    }
    return text;
}

std::string AddStepInputs(const AddSession& session, size_t index)
{
    return ", storeFlags " + Hex(session.steps[index].storeFlags) + ", step " + std::to_string(index);
}

int32_t CallOriginalRemove(uintptr_t function, void* store, const std::string& resRef, const RemoveStep& step,
    uint8_t* flag)
{
    uint32_t words[2] = {};
    std::memcpy(words, resRef.data(), resRef.size() < 8 ? resRef.size() : 8);
    return reinterpret_cast<RemoveFn>(function)(
        store, nullptr, words[0], words[1], step.dwFlags, step.nIndex, step.wCount, flag);
}

int32_t CallOursRemove(CStore* store, uintptr_t function, const std::string& resRef, const RemoveStep& step,
    uint8_t* flag)
{
    const CResRef ref(resRef.c_str());
    if (function == kRemoveItemExt) {
        return store->RemoveItemExt(ref, static_cast<int>(step.dwFlags), step.nIndex, step.wCount,
            reinterpret_cast<BOOLEAN*>(flag));
    }
    if (function == kRemoveItemFromStore) {
        return store->RemoveItemFromStore(ref, step.dwFlags, step.nIndex, step.wCount,
            reinterpret_cast<BOOLEAN*>(flag));
    }
    return store->RemoveItemFromBag(ref, step.dwFlags, step.nIndex, step.wCount, reinterpret_cast<BOOLEAN*>(flag));
}

int32_t CallOriginalAdd(uintptr_t function, void* store, void* item, uint32_t storeFlags)
{
    if (function == kAddItemExt) {
        return reinterpret_cast<AddExtFn>(function)(store, nullptr, item, storeFlags);
    }
    return reinterpret_cast<AddFn>(function)(store, nullptr, item);
}

int32_t CallOursAdd(CStore* store, uintptr_t function, CItem* item, uint32_t storeFlags)
{
    if (function == kAddItemExt) {
        return store->AddItemExt(*item, storeFlags);
    }
    if (function == kAddItemToBag) {
        return store->AddItemToBag(*item);
    }
    return store->AddItemToStore(*item);
}

std::vector<StepOutcome> RunOriginalRemove(
    CaseContext& ctx, uintptr_t function, const RemoveSession& session)
{
    std::vector<StepOutcome> outcomes;
    ctx.CallOriginal([&] {
        const OriginalWorld world = BuildOriginalWorld(
            session.item, session.lines, session.storeType, 0xFFFF, false);
        for (const RemoveStep& step : session.steps) {
            uint8_t flag = 0x5A;
            StepOutcome outcome;
            outcome.withFlag = step.withFlag;
            outcome.ret = CallOriginalRemove(
                function, world.store, session.resRef, step, step.withFlag ? &flag : nullptr);
            outcome.removed = flag;
            outcome.list = DumpOriginalLines(world.store);
            outcomes.push_back(outcome);
        }
    });
    return outcomes;
}

std::vector<StepOutcome> RunOursRemove(uintptr_t function, const RemoveSession& session)
{
    std::vector<StepOutcome> outcomes;
    const OursWorld world = BuildOursWorld(session.item, session.lines, session.storeType, 0xFFFF, false);
    for (const RemoveStep& step : session.steps) {
        uint8_t flag = 0x5A;
        StepOutcome outcome;
        outcome.withFlag = step.withFlag;
        outcome.ret = CallOursRemove(world.store, function, session.resRef, step, step.withFlag ? &flag : nullptr);
        outcome.removed = flag;
        outcome.list = DumpOursLines(world.store);
        outcomes.push_back(outcome);
    }
    return outcomes;
}

std::vector<StepOutcome> RunOriginalAdd(CaseContext& ctx, uintptr_t function, const AddSession& session)
{
    std::vector<StepOutcome> outcomes;
    ctx.CallOriginal([&] {
        const OriginalWorld world
            = BuildOriginalWorld(session.item, session.lines, session.storeType, session.bagCapacity, true);
        for (const AddStep& step : session.steps) {
            StepOutcome outcome;
            outcome.ret = CallOriginalAdd(function, world.store, world.item, step.storeFlags);
            outcome.list = DumpOriginalLines(world.store);
            outcome.itemUsage = DumpOriginalItemUsage(world.item);
            outcomes.push_back(outcome);
        }
    });
    return outcomes;
}

std::vector<StepOutcome> RunOursAdd(uintptr_t function, const AddSession& session)
{
    std::vector<StepOutcome> outcomes;
    const OursWorld world
        = BuildOursWorld(session.item, session.lines, session.storeType, session.bagCapacity, true);
    for (const AddStep& step : session.steps) {
        StepOutcome outcome;
        outcome.ret = CallOursAdd(world.store, function, world.item, step.storeFlags);
        outcome.list = DumpOursLines(world.store);
        outcome.itemUsage = DumpOursItemUsage(world.item);
        outcomes.push_back(outcome);
    }
    return outcomes;
}

// One failure per differing field; the list dump compares whole (its lines
// name the item id and each compared field).
void CompareRemoveSessions(CaseContext& ctx, uintptr_t function, const std::string& label,
    const RemoveSession& session)
{
    ctx.SetInputs(label);
    const std::vector<StepOutcome> original = RunOriginalRemove(ctx, function, session);
    const std::vector<StepOutcome> ours = RunOursRemove(function, session);
    for (size_t i = 0; i < original.size() && i < ours.size(); ++i) {
        ctx.SetInputs(label + ", " + RemoveSessionInputs(session) + RemoveStepInputs(session, i));
        ctx.CountInputs(1);
        oracle::Compare(ctx, original[i].ret, ours[i].ret);
        if (session.steps[i].withFlag) {
            oracle::Compare(ctx, original[i].removed, ours[i].removed);
        }
        if (original[i].list != ours[i].list) {
            ctx.Fail(ctx.Inputs(), original[i].list, ours[i].list);
        }
    }
}

void CompareAddSessions(CaseContext& ctx, uintptr_t function, const std::string& label, const AddSession& session)
{
    ctx.SetInputs(label);
    const std::vector<StepOutcome> original = RunOriginalAdd(ctx, function, session);
    const std::vector<StepOutcome> ours = RunOursAdd(function, session);
    for (size_t i = 0; i < original.size() && i < ours.size(); ++i) {
        ctx.SetInputs(label + ", " + AddSessionInputs(session) + AddStepInputs(session, i));
        ctx.CountInputs(1);
        oracle::Compare(ctx, original[i].ret, ours[i].ret);
        if (original[i].list != ours[i].list) {
            ctx.Fail(ctx.Inputs() + ", list", original[i].list, ours[i].list);
        }
        if (original[i].itemUsage != ours[i].itemUsage) {
            ctx.Fail(ctx.Inputs() + ", item use counts", original[i].itemUsage, ours[i].itemUsage);
        }
    }
}

// A one-step session on a fresh fixture.
RemoveSession RemoveOnce(const ItemSpec& item, const std::vector<LineSpec>& lines, uint32_t storeType,
    const RemoveStep& step)
{
    RemoveSession session;
    session.item = item;
    session.resRef = item.name;
    session.lines = lines;
    session.storeType = storeType;
    session.steps.push_back(step);
    return session;
}

RemoveStep Remove(uint32_t dwFlags, int32_t nIndex, int32_t wCount, bool withFlag = true)
{
    RemoveStep step;
    step.dwFlags = dwFlags;
    step.nIndex = nIndex;
    step.wCount = wCount;
    step.withFlag = withFlag;
    return step;
}

AddSession AddOnce(
    const ItemSpec& item, const std::vector<LineSpec>& lines, uint32_t storeType, uint32_t bagCapacity)
{
    AddSession session;
    session.item = item;
    session.lines = lines;
    session.storeType = storeType;
    session.bagCapacity = bagCapacity;
    session.steps.push_back(AddStep {});
    return session;
}

// ---------------------------------------------------------------------------
// 0x54C1D0 CStore::RemoveItemExt

// Empty resref returns 0 before the dispatch; store type 4 takes the bag
// route and every other value the store route. The same line and item run
// through both routes: the bag route deletes the non-stackable line and sets
// the removed flag, the store route only draws its stock down, so the two
// dumps differ; the store route's identification bit is set on the lines it
// walks. The stackable pair draws stock vs a wrapped usage count.
void RemoveItemExt(CaseContext& ctx)
{
    GlobalRestore restore;
    const ItemSpec item = Item("TEST01", 1, 5);
    const std::vector<LineSpec> lines = { Line("TEST01", 0, 3, 0, 1) };
    for (const uint32_t storeType : { 0u, 1u, 4u, 0xFFu }) {
        for (const bool withFlag : { true, false }) {
            CompareRemoveSessions(ctx, kRemoveItemExt, "RemoveItemExt store type " + Hex(storeType),
                RemoveOnce(item, lines, storeType, Remove(1, -1, 1, withFlag)));
        }
    }
    // The empty resref: 0 on every store type, nothing touched (the flag
    // pointer keeps the sentinel).
    for (const uint32_t storeType : { 0u, 4u }) {
        for (const bool withFlag : { true, false }) {
            RemoveSession session = RemoveOnce(item, lines, storeType, Remove(1, -1, 1, withFlag));
            session.resRef = "";
            CompareRemoveSessions(ctx, kRemoveItemExt, "RemoveItemExt empty resref store type " + Hex(storeType),
                session);
        }
    }
    // A stackable item: the bag route wraps usageCount[0] down by wCount, the
    // store route divides wCount by the stack and draws one per stack.
    const ItemSpec stack = Item("TEST01", 4, 5);
    const std::vector<LineSpec> stackLines = { Line("TEST01", 0, 5, 0, 3) };
    for (const uint32_t storeType : { 0u, 4u }) {
        CompareRemoveSessions(ctx, kRemoveItemExt, "RemoveItemExt stackable store type " + Hex(storeType),
            RemoveOnce(stack, stackLines, storeType, Remove(1, -1, 5)));
    }
    // A type-set item keeps the store route on the stock path even when the
    // stack would divide.
    const ItemSpec typeSet = Item("TEST01", 4, 9);
    for (const uint32_t storeType : { 0u, 4u }) {
        CompareRemoveSessions(ctx, kRemoveItemExt, "RemoveItemExt type-set store type " + Hex(storeType),
            RemoveOnce(typeSet, stackLines, storeType, Remove(1, -1, 5)));
    }
}

// ---------------------------------------------------------------------------
// 0x54C230 CStore::RemoveItemFromStore

void RemoveFromStore(CaseContext& ctx)
{
    GlobalRestore restore;
    const ItemSpec plain = Item("TEST01", 1, 5);

    // The stock path and the delete arm: wCount below, at and past the stock,
    // 0 and the signed/16-bit wraps.
    for (const uint32_t stock : { 1u, 2u, 3u }) {
        for (const int32_t wCount : { 1, 3, -1, 0, 0x10000 }) {
            CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore stock",
                RemoveOnce(plain, { Line("TEST01", 0, stock, 0, 1) }, 0, Remove(1, -1, wCount)));
        }
    }
    CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore overdraw",
        RemoveOnce(plain, { Line("TEST01", 0, 2, 0, 1) }, 0, Remove(1, -1, 3)));

    // The identification bit: the line's bit 0 is set before the compare, so
    // a line whose bit 0 was clear matches only when dwFlags carries bit 0.
    const std::vector<std::pair<uint32_t, uint32_t>> bits = { { 0, 0 }, { 0, 1 }, { 1, 0 }, { 1, 1 }, { 2, 1 },
        { 0, 0xFFFFFFFF }, { 0, 0xFFFFFFFE } };
    for (const auto& bit : bits) {
        CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore identification",
            RemoveOnce(plain, { Line("TEST01", bit.first, 3, 0, 1) }, 0, Remove(bit.second, -1, 1)));
    }

    // The removed flag pointer NULL and non-NULL on a stock draw and on the
    // delete arm.
    for (const bool withFlag : { true, false }) {
        CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore stock flag pointer",
            RemoveOnce(plain, { Line("TEST01", 0, 3, 0, 1) }, 0, Remove(1, -1, 1, withFlag)));
        CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore delete flag pointer",
            RemoveOnce(plain, { Line("TEST01", 0, 1, 0, 1) }, 0, Remove(1, -1, 1, withFlag)));
    }

    // A line for another resref: the store route still marks it, the ret is 0.
    CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore missing resref",
        RemoveOnce(plain, { Line("OTHER01", 0, 3, 0, 1) }, 0, Remove(1, -1, 1)));

    // Infinite supply: return 1 before the item is built, nothing but the
    // identification bit changes.
    CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore infinite supply",
        RemoveOnce(plain, { Line("TEST01", 0, 5, 1, 1) }, 0, Remove(1, -1, 1)));

    // Stock 0 is passed over and the walk continues to the next line.
    CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore stock 0 then match",
        RemoveOnce(plain, { Line("TEST01", 0, 0, 0, 1), Line("TEST01", 0, 2, 0, 1) }, 0, Remove(1, -1, 1)));
    CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore stock 0 only",
        RemoveOnce(plain, { Line("TEST01", 0, 0, 0, 1) }, 0, Remove(1, -1, 1)));

    // nIndex: one line selected, -1 the first match, and the out-of-range
    // and negative (other than -1) values that match no line.
    const std::vector<LineSpec> three = { Line("OTHER01", 0, 3, 0, 1), Line("TEST01", 0, 3, 0, 1),
        Line("TEST01", 0, 3, 0, 1) };
    for (const int32_t index : { -1, 0, 1, 2, 3, 5, -2 }) {
        CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore index",
            RemoveOnce(plain, three, 0, Remove(1, index, 1)));
    }
    CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore index with a mismatch first",
        RemoveOnce(plain, { Line("OTHER01", 0, 3, 0, 1), Line("TEST01", 0, 3, 0, 1) }, 0, Remove(1, -1, 1)));

    // The stackable arms: wCount below usageCount[0] decrements the stack,
    // at or above it divides wCount by the stack and draws the stock, and a
    // type-set item (9, 71, 11, 13, 34, 0) takes the stock path.
    const ItemSpec stack = Item("TEST01", 4, 5);
    for (const uint16_t usage0 : { uint16_t { 1 }, uint16_t { 2 }, uint16_t { 3 } }) {
        for (const int32_t wCount : { 0, 1, 2, 5, -1, 0x10000 }) {
            CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore stack",
                RemoveOnce(stack, { Line("TEST01", 0, 5, 0, usage0) }, 0, Remove(1, -1, wCount)));
        }
    }
    // usageCount[0] 0 with a negative wCount: the "<" arm only subtracts, so
    // the divide (0x54C3E7) is not reached.
    CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore stack 0 negative count",
        RemoveOnce(stack, { Line("TEST01", 0, 5, 0, 0) }, 0, Remove(1, -1, -1)));
    for (const uint16_t type : { uint16_t { 0 }, uint16_t { 9 }, uint16_t { 11 }, uint16_t { 13 },
             uint16_t { 34 }, uint16_t { 71 } }) {
        ItemSpec typeSet = stack;
        typeSet.itemType = type;
        CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore type-set",
            RemoveOnce(typeSet, { Line("TEST01", 0, 5, 0, 3) }, 0, Remove(1, -1, 5)));
        ItemSpec nonStack = typeSet;
        nonStack.maxStackable = 1;
        CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore type-set non-stackable",
            RemoveOnce(nonStack, { Line("TEST01", 0, 5, 0, 3) }, 0, Remove(1, -1, 2)));
    }

    // In sequence: a stock of 2 drawn down to 1, then to the delete arm; and
    // a stack decremented twice.
    {
        RemoveSession session = RemoveOnce(plain, { Line("TEST01", 0, 2, 0, 1) }, 0, Remove(1, -1, 1));
        session.steps.push_back(Remove(1, -1, 1));
        session.steps.push_back(Remove(1, -1, 1));
        CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore sequence", session);
    }
    {
        RemoveSession session = RemoveOnce(stack, { Line("TEST01", 0, 5, 0, 2) }, 0, Remove(1, -1, 1));
        session.steps.push_back(Remove(1, -1, 1));
        CompareRemoveSessions(ctx, kRemoveItemFromStore, "RemoveItemFromStore stack sequence", session);
    }
}

// ---------------------------------------------------------------------------
// 0x54C460 CStore::RemoveItemFromBag

void RemoveFromBag(CaseContext& ctx)
{
    GlobalRestore restore;
    const ItemSpec plain = Item("TEST01", 1, 5);

    // A non-stackable line is deleted as soon as it matches, whatever its
    // stock; the match needs the line's dynamic bit 0 to equal dwFlags' bit 0
    // and nothing is marked on the lines that do not match.
    const std::vector<std::pair<uint32_t, uint32_t>> bits = { { 0, 0 }, { 0, 1 }, { 1, 0 }, { 1, 1 }, { 2, 0 },
        { 0, 0xFFFFFFFF }, { 0, 0xFFFFFFFE } };
    for (const auto& bit : bits) {
        CompareRemoveSessions(ctx, kRemoveItemFromBag, "RemoveItemFromBag non-stackable",
            RemoveOnce(plain, { Line("TEST01", bit.first, 5, 0, 1) }, 0, Remove(bit.second, -1, 1)));
    }
    for (const bool withFlag : { true, false }) {
        CompareRemoveSessions(ctx, kRemoveItemFromBag, "RemoveItemFromBag delete flag pointer",
            RemoveOnce(plain, { Line("TEST01", 0, 5, 0, 1) }, 0, Remove(0, -1, 1, withFlag)));
    }
    // A line for another resref: no identification side effect, ret 0.
    CompareRemoveSessions(ctx, kRemoveItemFromBag, "RemoveItemFromBag missing resref",
        RemoveOnce(plain, { Line("OTHER01", 3, 5, 0, 1) }, 0, Remove(0, -1, 1)));

    // The stackable arm: usageCount[0] -= wCount as a WORD, delete only when
    // it reaches 0.
    const ItemSpec stack = Item("TEST01", 4, 5);
    for (const uint16_t usage0 : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 3 } }) {
        for (const int32_t wCount : { 0, 1, 2, 3, 4, -1, 0x10000 }) {
            CompareRemoveSessions(ctx, kRemoveItemFromBag, "RemoveItemFromBag stack",
                RemoveOnce(stack, { Line("TEST01", 0, 5, 0, usage0) }, 0, Remove(0, -1, wCount)));
        }
    }
    for (const bool withFlag : { true, false }) {
        CompareRemoveSessions(ctx, kRemoveItemFromBag, "RemoveItemFromBag stack delete flag pointer",
            RemoveOnce(stack, { Line("TEST01", 0, 5, 0, 1) }, 0, Remove(0, -1, 1, withFlag)));
        CompareRemoveSessions(ctx, kRemoveItemFromBag, "RemoveItemFromBag stack draw flag pointer",
            RemoveOnce(stack, { Line("TEST01", 0, 5, 0, 3) }, 0, Remove(0, -1, 1, withFlag)));
    }

    // nIndex: one line selected, -1 the first match, out of range and -2.
    const std::vector<LineSpec> three = { Line("OTHER01", 0, 5, 0, 1), Line("TEST01", 0, 5, 0, 1),
        Line("TEST01", 0, 5, 0, 3) };
    for (const int32_t index : { -1, 0, 1, 2, 3, 5, -2 }) {
        CompareRemoveSessions(ctx, kRemoveItemFromBag, "RemoveItemFromBag index",
            RemoveOnce(stack, three, 0, Remove(0, index, 1)));
    }
    CompareRemoveSessions(ctx, kRemoveItemFromBag, "RemoveItemFromBag index with a mismatch first",
        RemoveOnce(plain, { Line("OTHER01", 0, 5, 0, 1), Line("TEST01", 0, 5, 0, 1) }, 0, Remove(0, -1, 1)));

    // In sequence: a stack of 2 decremented to 1, then deleted.
    {
        RemoveSession session = RemoveOnce(stack, { Line("TEST01", 0, 5, 0, 2) }, 0, Remove(0, -1, 1));
        session.steps.push_back(Remove(0, -1, 1));
        session.steps.push_back(Remove(0, -1, 1));
        CompareRemoveSessions(ctx, kRemoveItemFromBag, "RemoveItemFromBag sequence", session);
    }
}

// ---------------------------------------------------------------------------
// 0x54C5B0 CStore::AddItemExt

// An empty item resref returns -1 before the dispatch; store type 4 takes the
// bag route and every other value the store route; storeFlags is read by
// neither. The same item run through both routes leaves visibly different
// lines (the bag carries the overflow count onto the appended line, the store
// appends the item's own count), and the type-set item's new line restores
// the item's usageCount(0) on the store route only.
void AddItemExt(CaseContext& ctx)
{
    GlobalRestore restore;
    ItemSpec stack = Item("TEST01", 4, 5);
    stack.use[0] = 2;
    stack.flags = 2;
    stack.wear = 3;
    const std::vector<LineSpec> lines = { Line("TEST01", 0, 2, 0, 3) };
    for (const uint32_t storeType : { 0u, 1u, 4u, 0xFFu }) {
        for (const uint32_t storeFlags : { 0u, 1u, 0xFFFFFFFFu }) {
            AddSession session = AddOnce(stack, lines, storeType, 0xFFFF);
            session.steps[0].storeFlags = storeFlags;
            CompareAddSessions(ctx, kAddItemExt,
                "AddItemExt store type " + Hex(storeType) + " storeFlags " + Hex(storeFlags), session);
        }
    }
    // The empty resref: -1 on both routes, nothing touched.
    for (const uint32_t storeType : { 0u, 4u }) {
        ItemSpec empty;
        empty.name = "";
        empty.maxStackable = 4;
        empty.itemType = 5;
        CompareAddSessions(ctx, kAddItemExt, "AddItemExt empty resref store type " + Hex(storeType),
            AddOnce(empty, lines, storeType, 0xFFFF));
    }
    // The type-set stackable item: the store route appends usageCount[0] 1
    // with the count as stock and restores the item's count; the bag route
    // appends the item's count. A matching line shows the stock add.
    ItemSpec typeSet = stack;
    typeSet.itemType = 9;
    typeSet.use[0] = 3;
    for (const uint32_t storeType : { 0u, 4u }) {
        CompareAddSessions(ctx, kAddItemExt, "AddItemExt type-set store type " + Hex(storeType),
            AddOnce(typeSet, {}, storeType, 0xFFFF));
        CompareAddSessions(ctx, kAddItemExt, "AddItemExt type-set on a line store type " + Hex(storeType),
            AddOnce(typeSet, { Line("TEST01", 0, 2, 0, 1) }, storeType, 0xFFFF));
    }
    // A non-stackable item on both routes (the appended lines agree; the
    // dispatch is the same callee's output).
    const ItemSpec plain = Item("TEST01", 1, 5);
    for (const uint32_t storeType : { 0u, 4u }) {
        CompareAddSessions(ctx, kAddItemExt, "AddItemExt non-stackable store type " + Hex(storeType),
            AddOnce(plain, {}, storeType, 0xFFFF));
    }
    // An infinite-supply line: the store route returns before building the
    // line, the bag route merges into it.
    for (const uint32_t storeType : { 0u, 4u }) {
        CompareAddSessions(ctx, kAddItemExt, "AddItemExt infinite supply store type " + Hex(storeType),
            AddOnce(stack, { Line("TEST01", 0, 5, 1, 1) }, storeType, 0xFFFF));
    }
}

// ---------------------------------------------------------------------------
// 0x54C5F0 CStore::AddItemToBag

// The appended line carries the item's resref, wear and m_flags, stock 1,
// storeFlags 0 and the item's usage counts (or the overflow count when a
// stackable merge carried one). The merge needs the resref, the line's
// dynamic flags and a non-zero count; it adds the count to usageCount[0] and
// clamps to the max stackable, carrying the remainder into the appended line.
// The capacity is the WORD at the header's +0x94 and is tested against the
// number of lines walked, so capacity 0 or one per line refuses the append.
void AddItemToBag(CaseContext& ctx)
{
    GlobalRestore restore;
    ItemSpec stack = Item("TEST01", 4, 5);
    stack.use[0] = 2;
    ItemSpec plainAbilities = Item("TEST01", 1, 5);
    plainAbilities.use[1] = 7;
    plainAbilities.use[2] = 9;
    plainAbilities.abilityCount = 3;
    ItemSpec stackAbilities = stack;
    stackAbilities.use[1] = 7;
    stackAbilities.use[2] = 9;
    stackAbilities.abilityCount = 3;
    stackAbilities.flags = 2;
    stackAbilities.wear = 3;
    const ItemSpec plain = Item("TEST01", 1, 5);

    // Append on an empty list: the usage counts are the item's.
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag empty plain",
        AddOnce(plain, {}, 4, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag empty plain with abilities",
        AddOnce(plainAbilities, {}, 4, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag empty stackable",
        AddOnce(stack, {}, 4, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag empty stackable with abilities",
        AddOnce(stackAbilities, {}, 4, 0xFFFF));

    // The merge: within the stack, over it (clamped with the remainder
    // carried to the appended line), a flags mismatch and a count of 0.
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag merge within",
        AddOnce(stack, { Line("TEST01", 0, 1, 0, 1) }, 4, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag merge overflow",
        AddOnce(stack, { Line("TEST01", 0, 1, 0, 3) }, 4, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag merge flags mismatch",
        AddOnce(stack, { Line("TEST01", 1, 1, 0, 1) }, 4, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag merge count 0",
        AddOnce(stack, { Line("TEST01", 0, 1, 0, 1) }, 4, 0xFFFF));
    ItemSpec zeroCount = stack;
    zeroCount.use[0] = 0;
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag zero count",
        AddOnce(zeroCount, { Line("TEST01", 0, 1, 0, 1) }, 4, 0xFFFF));

    // Two matching lines: the remainder merges into the second, or it is
    // carried past both into the appended line.
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag merge into a second line",
        AddOnce(stack, { Line("TEST01", 0, 1, 0, 3), Line("TEST01", 0, 1, 0, 0) }, 4, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag remainder past two lines",
        AddOnce(stack, { Line("TEST01", 0, 1, 0, 3), Line("TEST01", 0, 1, 0, 4) }, 4, 0xFFFF));

    // A line for another resref: appended, return = lines walked.
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag other resref",
        AddOnce(stack, { Line("OTHER01", 0, 1, 0, 1) }, 4, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag two other resrefs",
        AddOnce(stack, { Line("OTHER01", 0, 1, 0, 1), Line("OTHER02", 0, 1, 0, 1) }, 4, 0xFFFF));

    // The capacity at the header's +0x94 against the number of lines walked.
    for (const uint32_t capacity : { 0u, 1u, 2u, 3u, 0xFFFFu, 0x10000u, 0x10001u }) {
        CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag capacity",
            AddOnce(stack, { Line("OTHER01", 0, 1, 0, 1) }, 4, capacity));
        CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag capacity two lines",
            AddOnce(stack, { Line("OTHER01", 0, 1, 0, 1), Line("OTHER02", 0, 1, 0, 1) }, 4, capacity));
    }

    // In sequence: an empty bag takes a stack of 2, a second add merges to
    // the max, a third overflows into a new line.
    {
        AddSession session = AddOnce(stack, {}, 4, 0xFFFF);
        session.steps.push_back(AddStep {});
        session.steps.push_back(AddStep {});
        CompareAddSessions(ctx, kAddItemToBag, "AddItemToBag sequence", session);
    }
}

// ---------------------------------------------------------------------------
// 0x54C770 CStore::AddItemToStore

// The sell path: a new line stores the max usage count for a non-stackable
// item, the usage counts themselves for a stackable one, and for a type-set
// stackable item usageCount[0] 1 with the item's count as stock, restoring
// the item's count afterwards. An existing line: infinite supply returns
// before anything, a zero count increments the stock, a type-set item adds
// its count to the stock, and a stackable ordinary item adds to
// usageCount[0] within the max stackable, splits at it (setting posSplit,
// adding a full stack to the stock, or continuing to a later matching line
// whose stock is then incremented), and appends the remainder as a new line.
void AddItemToStore(CaseContext& ctx)
{
    GlobalRestore restore;
    ItemSpec stack = Item("TEST01", 4, 5);
    stack.use[0] = 2;
    stack.use[1] = 3;
    stack.use[2] = 4;
    stack.abilityCount = 3;
    const ItemSpec plain = Item("TEST01", 1, 5);
    ItemSpec plainAbilities = plain;
    plainAbilities.abilityCount = 3;
    plainAbilities.maxUsage[0] = 5;
    plainAbilities.maxUsage[1] = 6;
    plainAbilities.maxUsage[2] = 7;

    // A new line on an empty inventory: stackable ordinary, type-set
    // stackable (each type), non-stackable with and without abilities.
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore new stackable", AddOnce(stack, {}, 0, 0xFFFF));
    for (const uint16_t type : { uint16_t { 0 }, uint16_t { 9 }, uint16_t { 11 }, uint16_t { 13 },
             uint16_t { 34 }, uint16_t { 71 } }) {
        ItemSpec typeSet = stack;
        typeSet.itemType = type;
        typeSet.use[0] = 3;
        CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore new type-set",
            AddOnce(typeSet, {}, 0, 0xFFFF));
    }
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore new non-stackable",
        AddOnce(plain, {}, 0, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore new non-stackable abilities",
        AddOnce(plainAbilities, {}, 0, 0xFFFF));
    ItemSpec oneAbility = plainAbilities;
    oneAbility.abilityCount = 1;
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore new non-stackable one ability",
        AddOnce(oneAbility, {}, 0, 0xFFFF));
    ItemSpec zeroUsage = plainAbilities;
    zeroUsage.maxUsage[0] = 0;
    zeroUsage.maxUsage[1] = 0;
    zeroUsage.maxUsage[2] = 0;
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore new non-stackable zero max usage",
        AddOnce(zeroUsage, {}, 0, 0xFFFF));

    // An existing line: infinite supply, a zero count (non-stackable and a
    // stackable whose count is 0), a type-set item's stock add and a
    // stackable ordinary merge within the max.
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore infinite supply",
        AddOnce(stack, { Line("TEST01", 0, 5, 1, 1) }, 0, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore count 0 non-stackable",
        AddOnce(plain, { Line("TEST01", 0, 2, 0, 1) }, 0, 0xFFFF));
    ItemSpec zeroCount = stack;
    zeroCount.use[0] = 0;
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore count 0 stackable",
        AddOnce(zeroCount, { Line("TEST01", 0, 2, 0, 1) }, 0, 0xFFFF));
    ItemSpec typeSetOnLine = stack;
    typeSetOnLine.itemType = 11;
    typeSetOnLine.use[0] = 3;
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore type-set stock add",
        AddOnce(typeSetOnLine, { Line("TEST01", 0, 5, 0, 1) }, 0, 0xFFFF));
    for (const uint32_t stock : { 0u, 1u }) {
        for (const uint16_t usage0 : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 3 } }) {
            CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore stack merge",
                AddOnce(stack, { Line("TEST01", 0, stock, 0, usage0) }, 0, 0xFFFF));
        }
    }
    // A line whose stack is at the max already: the addition splits.
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore stack at max line",
        AddOnce(stack, { Line("TEST01", 0, 5, 0, 4) }, 0, 0xFFFF));
    // A full stack's worth of overflow goes to the stock instead of a line.
    ItemSpec fourCount = stack;
    fourCount.use[0] = 4;
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore full stack overflow",
        AddOnce(fourCount, { Line("TEST01", 0, 1, 0, 4) }, 0, 0xFFFF));
    // A remainder carried past the first line and split on a second one.
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore split on a second line",
        AddOnce(stack, { Line("TEST01", 0, 1, 0, 2), Line("TEST01", 0, 0, 0, 4) }, 0, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore split then append",
        AddOnce(stack, { Line("TEST01", 0, 1, 0, 3), Line("TEST01", 0, 5, 0, 1) }, 0, 0xFFFF));

    // A line for another resref: appended, return = lines walked.
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore other resref",
        AddOnce(stack, { Line("OTHER01", 0, 1, 0, 1) }, 0, 0xFFFF));
    CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore two other resrefs",
        AddOnce(stack, { Line("OTHER01", 0, 1, 0, 1), Line("OTHER02", 0, 1, 0, 1) }, 0, 0xFFFF));

    // In sequence: a new stack line, a merge to the max, then a split that
    // appends the remainder.
    {
        AddSession session = AddOnce(stack, {}, 0, 0xFFFF);
        session.steps.push_back(AddStep {});
        session.steps.push_back(AddStep {});
        CompareAddSessions(ctx, kAddItemToStore, "AddItemToStore sequence", session);
    }
}

} // namespace

ORACLE_CASE("store_lists/remove_item_ext", RemoveItemExt);
ORACLE_CASE("store_lists/remove_item_from_store", RemoveFromStore);
ORACLE_CASE("store_lists/remove_item_from_bag", RemoveFromBag);
ORACLE_CASE("store_lists/add_item_ext", AddItemExt);
ORACLE_CASE("store_lists/add_item_to_bag", AddItemToBag);
ORACLE_CASE("store_lists/add_item_to_store", AddItemToStore);
