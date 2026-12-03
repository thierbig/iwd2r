// CStore's rule functions: the plain constructor (0x54B0E0), the sell price
// (0x54BDC0), whether the store takes an item (0x54CA80) and the inventory
// line -> CItem copy (0x54C080), the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Every store comes from that side's own CStore() (0x54B0E0; the
// CResRef constructor 0x54B150 would load a .STO through the resource
// manager), with the header fields and inventory lines the function reads
// seeded afterwards: the original's lines are 0x1C-byte blocks appended
// through its CPtrList::AddTail (0x7FBE4E), ours through m_lInventory.
//
// The item behind an inventory line or the item being priced is a side block
// from that side's CItem() (0x4E7840) holding a per-side CResItem from
// CResItem::CResItem (0x401560), parsed at 0x4016F0 on a synthetic ITM V2.0
// buffer whose header carries the fields under test. The resource is marked
// so the chitin's CDimm hands the buffer back without file access: the
// original's CDimm::InternalDemand takes its in-memory shortcut for
// (dwFlags & 0x04) && !(dwFlags & 0x10) and skips the OnResourceServiced call
// when (dwFlags & 0x60) is set, while our port tests 0x10 the other way
// round (a pre-existing divergence ui_misc.cpp documents), so the original's
// flags are 0x04|0x20 and ours 0x04|0x10. The resource also needs m_pData =
// the buffer, nSize, field_18 0, field_44 1 (so Release takes its bypass and
// never enters the request lists) and m_nID 0xFF000000 (so the resfiles are
// not touched). Both g_pChitin globals point at zeroed blocks, ours never
// freed; the CItem constructor builds its CSounds, which store
// &g_pChitin->cSoundMixer, so the blocks exist for that too.
//
// 0x54C080 pre-seeds the destination CItem's cResRef and pRes with the line's
// item, so CItem::SetResRef (0x4E8350 -> 0x4EC030) sees the same resref and
// keeps the resource it already has: either side would otherwise need the
// resource manager's key table. The pre-seed is compared after the call, so a
// re-demand shows up as a mismatch instead of a silent fixture change.
//
// Calling conventions (objdump of the vanilla exe): __thiscall, called here
// through __fastcall pointers whose edx argument is unused.
// The engine headers' anonymous unions (C4201) and packed members (C4121) are
// as the original lays them out; the runner's warning level does not hold
// them.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CChitin.h"
#include "CItem.h"
#include "CResItem.h"
#include "CSound.h"
#include "CStore.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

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

// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// CStore::CStore() (0x54B0E0): this in ecx, plain ret. CResRef::CResRef,
// 0xE8 zero bytes of header, CPtrList_Construct(10) and nine zero dwords.
using StoreCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kStoreCtor = 0x54B0E0;
constexpr size_t kStoreSize = 0x130;
// The original's MFC CPtrList at +0xF0 is 0x1C bytes (node head/tail/count at
// 0xF4/0xF8/0xFC, then the free list, blocks and block size); ours is 0x10
// and the members after it sit at different offsets. Each side is addressed
// by its own layout, never by one byte range.
constexpr size_t kStoreList = 0xF0;
constexpr size_t kStoreListHead = 0xF4;
constexpr size_t kStoreListTail = 0xF8;
constexpr size_t kStoreListCount = 0xFC;
constexpr size_t kStoreBuyTypes = 0x10C;
constexpr size_t kStoreBuyTypeCount = 0x110;
constexpr size_t kStoreDrinks = 0x114;
constexpr size_t kStoreDrinkCount = 0x118;
constexpr size_t kStoreSpells = 0x11C;
constexpr size_t kStoreSpellCount = 0x120;
constexpr size_t kStoreVersion = 0x124;
constexpr size_t kStoreLocalCopy = 0x12C;
// The header (m_header at +8): m_nStoreType 0, m_nSellMarkDown 0x10,
// m_nAdditionalMarkDown 0x14, m_nLore 0x34, field_94 0x94.
constexpr size_t kHeaderStoreType = 0x8;
constexpr size_t kHeaderSellMarkDown = 0x18;
constexpr size_t kHeaderAdditionalMarkDown = 0x1C;
// CStoreFileItem (0x1C).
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

// CItem::CItem() (0x4E7840): this in ecx, plain ret; sets the three use
// counts to 1 and the flags, wear and sound count to 0.
using ItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kItemCtor = 0x4E7840;
constexpr size_t kItemSize = 0x100;
// CItem is 0xEE bytes: its vtable at 0, CResHelper's bLoading 0x4, pRes 0x8
// and cResRef 0xC, m_nAbilities 0x14, m_useCount1-3 0x18-0x1C, m_wear 0x1E,
// m_flags 0x20.
constexpr size_t kItemPRes = 0x8;
constexpr size_t kItemResRef = 0xC;
constexpr size_t kItemUseCount1 = 0x18;
constexpr size_t kItemUseCount2 = 0x1A;
constexpr size_t kItemUseCount3 = 0x1C;
constexpr size_t kItemWear = 0x1E;
constexpr size_t kItemFlags = 0x20;

// CResItem::CResItem() (0x401560) and Parse (0x4016F0): `ret 4`, BOOL in eax.
using ResItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kResItemCtor = 0x401560;
using ParseFn = uint32_t(__fastcall*)(void* self, void* edx, const void* data);
constexpr uintptr_t kParse = 0x4016F0;
constexpr size_t kResItemSize = 0x60;
// CRes: dwFlags 4, m_pData 8, nSize 0x14, field_18 0x18, field_40 0x40,
// field_44 0x44, m_nID 0x4C.
constexpr size_t kResFlags = 0x4;
constexpr size_t kResData = 0x8;
constexpr size_t kResSize = 0x14;
constexpr size_t kResField18 = 0x18;
constexpr size_t kResField44 = 0x44;
constexpr size_t kResId = 0x4C;

// The ITM V2.0 header both sides read: itemFlags 0x18, itemType 0x1C,
// baseValue 0x34, maxStackable 0x38, loreValue 0x42, abilityOffset 0x64,
// abilityCount 0x68, effectsOffset 0x6A; ITEM_ABILITY.maxUsageCount at +0x22
// and the structure is 0x38 bytes.
constexpr size_t kItmFlags = 0x18;
constexpr size_t kItmType = 0x1C;
constexpr size_t kItmBaseValue = 0x34;
constexpr size_t kItmMaxStackable = 0x38;
constexpr size_t kItmLoreValue = 0x42;
constexpr size_t kItmAbilityOffset = 0x64;
constexpr size_t kItmAbilityCount = 0x68;
constexpr size_t kItmEffectsOffset = 0x6A;
constexpr size_t kAbilitySize = 0x38;
constexpr size_t kAbilityMaxUsage = 0x22;
constexpr size_t kAbilityBase = 0x78;

// g_pChitin: the original's .data, restored before every case; ours is put
// back when the case ends.
constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr size_t kChitinSize = 0x2000;

// CStore::GetItemSellValue(CItem&, unsigned char) (0x54BDC0): `ret 8`.
using SellValueFn = uint32_t(__fastcall*)(void* self, void* edx, void* item, uint32_t a2);
constexpr uintptr_t kGetItemSellValue = 0x54BDC0;
// CStore::IsItemAcceptable(CItem*) (0x54CA80): `ret 4`, the BOOL in eax.
using AcceptableFn = uint32_t(__fastcall*)(void* self, void* edx, void* item);
constexpr uintptr_t kIsItemAcceptable = 0x54CA80;
// CStore::GetItem(INT, CItem&) (0x54C080): `ret 8`, BOOL in eax.
using GetItemFn = uint32_t(__fastcall*)(void* self, void* edx, int32_t index, void* item);
constexpr uintptr_t kGetItem = 0x54C080;

void* OriginalNew(size_t size)
{
    return reinterpret_cast<OriginalNewFn>(kOriginalNew)(size);
}

// A zeroed (or filled) block from the original's operator new, leaked.
uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(OriginalNew(size));
    std::memset(at, 0, size);
    return at;
}

uint8_t* OriginalFillBlock(size_t size, uint8_t fill)
{
    auto* at = static_cast<uint8_t*>(OriginalNew(size));
    std::memset(at, fill, size);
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

// An eight-byte resref, NUL-padded; the CResRef constructors upper-case.
void WriteName(uint8_t* at, const std::string& name)
{
    std::memset(at, 0, 8);
    std::memcpy(at, name.data(), name.size() < 8 ? name.size() : 8);
}

std::string Hex(uint32_t value)
{
    char text[16];
    std::snprintf(text, sizeof(text), "0x%X", value);
    return text;
}

// Fields compared one line at a time, so a mismatch names the field.
struct Fields {
    std::string text;
    void Add(const std::string& name, uint32_t value) { text += name + " " + Hex(value) + "\n"; }
    void AddBytes(const std::string& name, const uint8_t* bytes, size_t size)
    {
        std::string hex;
        char byte[4];
        for (size_t i = 0; i < size; ++i) {
            std::snprintf(byte, sizeof(byte), "%02X", static_cast<unsigned>(bytes[i]));
            hex += byte;
        }
        text += name + " " + hex + "\n";
    }
};

// One failure per differing line, as items.cpp does.
void CompareFields(CaseContext& ctx, const Fields& original, const Fields& ours)
{
    size_t a = 0;
    size_t b = 0;
    while (a < original.text.size() || b < ours.text.size()) {
        const size_t endA = original.text.find('\n', a);
        const size_t endB = ours.text.find('\n', b);
        const std::string lineA = a < original.text.size()
            ? original.text.substr(a, endA == std::string::npos ? std::string::npos : endA - a)
            : std::string();
        const std::string lineB = b < ours.text.size()
            ? ours.text.substr(b, endB == std::string::npos ? std::string::npos : endB - b)
            : std::string();
        if (lineA != lineB) {
            ctx.Fail(ctx.Inputs(), lineA, lineB);
        }
        a = endA == std::string::npos ? original.text.size() : endA + 1;
        b = endB == std::string::npos ? ours.text.size() : endB + 1;
    }
}

// Puts our g_pChitin and CSound::m_pSoundMixer back when the case ends.
struct GlobalRestore {
    CChitin* chitin = g_pChitin;
    CSoundMixer* mixer = CSound::m_pSoundMixer;
    ~GlobalRestore()
    {
        g_pChitin = chitin;
        CSound::m_pSoundMixer = mixer;
    }
};

// Points both sides' g_pChitin at zeroed blocks: the resource Demand/Release
// path and CItem's CSounds read through them. Ours is never freed.
void InstallChitins(CaseContext& ctx)
{
    ctx.SetInputs("pointing both g_pChitin globals at zeroed blocks");
    ctx.CallOriginal([&] {
        auto* chitin = static_cast<uint8_t*>(OriginalBlock(kChitinSize));
        const uint32_t pointer = Address(chitin);
        std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &pointer, 4);
    });
    auto* ours = static_cast<uint8_t*>(::operator new(sizeof(CChitin)));
    std::memset(ours, 0, sizeof(CChitin));
    g_pChitin = reinterpret_cast<CChitin*>(ours);
}

// ---------------------------------------------------------------------------
// CStore::CStore() (0x54B0E0)

Fields OriginalStoreFields(const uint8_t* store)
{
    Fields fields;
    fields.AddBytes("m_resRef", store, 8);
    fields.AddBytes("m_header", store + 8, 0xE8);
    fields.Add("m_lInventory head null", Read32(store, kStoreListHead) == 0 ? 1u : 0u);
    fields.Add("m_lInventory tail null", Read32(store, kStoreListTail) == 0 ? 1u : 0u);
    fields.Add("m_lInventory count", Read32(store, kStoreListCount));
    fields.Add("m_pBuyTypes", Read32(store, kStoreBuyTypes));
    fields.Add("m_nBuyTypes", Read32(store, kStoreBuyTypeCount));
    fields.Add("m_pDrinks", Read32(store, kStoreDrinks));
    fields.Add("m_nDrinks", Read32(store, kStoreDrinkCount));
    fields.Add("m_pSpells", Read32(store, kStoreSpells));
    fields.Add("m_nSpells", Read32(store, kStoreSpellCount));
    fields.AddBytes("m_pVersion", store + kStoreVersion, 8);
    fields.Add("m_bLocalCopy", Read32(store, kStoreLocalCopy));
    return fields;
}

Fields OursStoreFields(const CStore* store)
{
    Fields fields;
    fields.AddBytes("m_resRef", store->m_resRef.GetResRef(), 8);
    fields.AddBytes("m_header", reinterpret_cast<const uint8_t*>(&store->m_header), sizeof(CStoreFileHeader));
    fields.Add("m_lInventory head null", store->m_lInventory.GetHeadPosition() == nullptr ? 1u : 0u);
    fields.Add("m_lInventory tail null", store->m_lInventory.GetTailPosition() == nullptr ? 1u : 0u);
    fields.Add("m_lInventory count", static_cast<uint32_t>(store->m_lInventory.GetCount()));
    fields.Add("m_pBuyTypes", Address(store->m_pBuyTypes));
    fields.Add("m_nBuyTypes", store->m_nBuyTypes);
    fields.Add("m_pDrinks", Address(store->m_pDrinks));
    fields.Add("m_nDrinks", store->m_nDrinks);
    fields.Add("m_pSpells", Address(store->m_pSpells));
    fields.Add("m_nSpells", store->m_nSpells);
    fields.AddBytes("m_pVersion", store->m_pVersion, 8);
    fields.Add("m_bLocalCopy", static_cast<uint32_t>(store->m_bLocalCopy));
    return fields;
}

// CStore() on storage pre-filled with each fill byte (0x00, 0xCD, 0xFF), so a
// field the constructor leaves alone shows the fill. Compared: the resref, the
// whole 0xE8-byte header, the inventory list's head/tail/count (the list's
// vptr is not compared: ours is our build's, and the original's MFC list has
// three more members whose values are its own allocator state), the buy type,
// drink and spell pointers and counts, the 8-byte version and m_bLocalCopy,
// each by its own side's offset.
void StoreConstructor(CaseContext& ctx)
{
    for (const uint8_t fill : { uint8_t { 0x00 }, uint8_t { 0xCD }, uint8_t { 0xFF } }) {
        ctx.SetInputs("CStore() on storage filled with " + Hex(fill));
        uint8_t* original = nullptr;
        ctx.CallOriginal([&] {
            original = OriginalFillBlock(kStoreSize, fill);
            reinterpret_cast<StoreCtorFn>(kStoreCtor)(original, nullptr);
        });
        auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CStore)));
        std::memset(storage, fill, sizeof(CStore));
        const CStore* ours = new (storage) CStore(); // leaked: its destructor is not built for a raw block
        ctx.CountInputs(1);
        CompareFields(ctx, OriginalStoreFields(original), OursStoreFields(ours));
    }
}

// ---------------------------------------------------------------------------
// Shared fixture: stores with inventory lines, and items with a prepared
// resource.

// A CStoreFileItem: RESREF m_itemId, WORD m_wear, WORD m_usageCount[3], DWORD
// m_dynamicFlags, DWORD m_nInStock, DWORD m_nStoreFlags.
struct StoreLine {
    std::string name;
    uint16_t wear = 0;
    uint16_t usage[3] = {};
    uint32_t dynamicFlags = 0;
    uint32_t inStock = 0;
    uint32_t storeFlags = 0;
};

StoreLine SellLine(const char* name, uint32_t storeFlags, uint32_t inStock, uint16_t usage0)
{
    StoreLine line;
    line.name = name;
    line.storeFlags = storeFlags;
    line.inStock = inStock;
    line.usage[0] = usage0;
    return line;
}

StoreLine ItemLine(const char* name, uint16_t wear, uint32_t dynamicFlags, uint16_t usage0, uint16_t usage1,
    uint16_t usage2, uint32_t storeFlags)
{
    StoreLine line;
    line.name = name;
    line.wear = wear;
    line.dynamicFlags = dynamicFlags;
    line.usage[0] = usage0;
    line.usage[1] = usage1;
    line.usage[2] = usage2;
    line.storeFlags = storeFlags;
    return line;
}

// The CItem being priced or tested: CResHelper's pRes/cResRef, CItem's
// m_nAbilities/use counts/wear/flags, and the ITM header fields the getters
// read (item flags, type, base value, max stackable, lore, abilities).
struct ItemSpec {
    std::string name;
    uint16_t wear = 0;
    uint16_t use[3] = {};
    uint32_t flags = 1;
    uint32_t itemFlags = 0;
    uint32_t baseValue = 0;
    uint16_t itemType = 0;
    uint16_t maxStackable = 1;
    uint16_t loreValue = 0;
    uint16_t abilityCount = 0;
    uint16_t maxUsage[3] = {};
};

ItemSpec Item(const char* name, uint32_t flags, uint32_t itemType, uint32_t baseValue)
{
    ItemSpec spec;
    spec.name = name;
    spec.flags = flags;
    spec.itemType = static_cast<uint16_t>(itemType);
    spec.baseValue = baseValue;
    return spec;
}

// The synthetic ITM V2.0 resource image the CResItem parses: the header the
// getters read plus three ability records (for maxUsageCount).
std::vector<uint8_t> ItmImage(const ItemSpec& spec)
{
    std::vector<uint8_t> bytes(kAbilityBase + 3 * kAbilitySize, 0);
    uint8_t* at = bytes.data();
    std::memcpy(at, "ITM ", 4);
    std::memcpy(at + 4, "V2.0", 4);
    Write32(at, kItmFlags, spec.itemFlags);
    Write16(at, kItmType, spec.itemType);
    Write32(at, kItmBaseValue, spec.baseValue);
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

struct OriginalItem {
    uint8_t* res = nullptr;
    uint8_t* item = nullptr;
};

struct OursItem {
    CResItem* res = nullptr;
    CItem* item = nullptr;
};

// Both item builders must run inside or outside CallOriginal as noted: the
// original's allocate through the original's operator new, ours through the
// runner's.

uint8_t* BuildOriginalStore(const std::vector<StoreLine>& lines)
{
    auto* store = static_cast<uint8_t*>(OriginalBlock(kStoreSize));
    reinterpret_cast<StoreCtorFn>(kStoreCtor)(store, nullptr);
    for (const StoreLine& line : lines) {
        auto* at = static_cast<uint8_t*>(OriginalBlock(kLineSize));
        WriteName(at + kLineItemId, line.name);
        Write16(at, kLineWear, line.wear);
        for (int i = 0; i < 3; ++i) {
            Write16(at, kLineUsageCount + static_cast<size_t>(i) * 2, line.usage[i]);
        }
        Write32(at, kLineDynamicFlags, line.dynamicFlags);
        Write32(at, kLineInStock, line.inStock);
        Write32(at, kLineStoreFlags, line.storeFlags);
        reinterpret_cast<AddTailFn>(kAddTail)(store + kStoreList, nullptr, at);
    }
    return store;
}

CStore* BuildOursStore(const std::vector<StoreLine>& lines)
{
    auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CStore)));
    std::memset(storage, 0, sizeof(CStore));
    auto* store = new (storage) CStore(); // leaked
    for (const StoreLine& line : lines) {
        auto* at = new CStoreFileItem();
        WriteName(at->m_itemId, line.name);
        at->m_wear = line.wear;
        for (int i = 0; i < 3; ++i) {
            at->m_usageCount[i] = line.usage[i];
        }
        at->m_dynamicFlags = line.dynamicFlags;
        at->m_nInStock = line.inStock;
        at->m_nStoreFlags = line.storeFlags;
        store->m_lInventory.AddTail(at);
    }
    return store;
}

// The original's CItem holding a prepared CResItem (see the file comment for
// why the flags differ per side).
OriginalItem BuildOriginalItem(const ItemSpec& spec)
{
    const std::vector<uint8_t> image = ItmImage(spec);
    OriginalItem pair;
    pair.res = static_cast<uint8_t*>(OriginalBlock(kResItemSize));
    reinterpret_cast<ResItemCtorFn>(kResItemCtor)(pair.res, nullptr);
    auto* buffer = static_cast<uint8_t*>(OriginalBlock(image.size()));
    std::memcpy(buffer, image.data(), image.size());
    reinterpret_cast<ParseFn>(kParse)(pair.res, nullptr, buffer);
    Write32(pair.res, kResFlags, 0x04 | 0x20);
    Write32(pair.res, kResData, Address(buffer));
    Write32(pair.res, kResSize, static_cast<uint32_t>(image.size()));
    Write32(pair.res, kResField18, 0);
    Write32(pair.res, kResField44, 1);
    Write32(pair.res, kResId, 0xFF000000);
    pair.item = static_cast<uint8_t*>(OriginalBlock(kItemSize));
    reinterpret_cast<ItemCtorFn>(kItemCtor)(pair.item, nullptr);
    Write32(pair.item, kItemPRes, Address(pair.res));
    WriteName(pair.item + kItemResRef, spec.name);
    Write32(pair.item, kItemFlags, spec.flags);
    Write16(pair.item, kItemWear, spec.wear);
    Write16(pair.item, kItemUseCount1, spec.use[0]);
    Write16(pair.item, kItemUseCount2, spec.use[1]);
    Write16(pair.item, kItemUseCount3, spec.use[2]);
    return pair;
}

OursItem BuildOursItem(const ItemSpec& spec)
{
    const std::vector<uint8_t> image = ItmImage(spec);
    OursItem pair;
    auto* buffer = static_cast<uint8_t*>(::operator new(image.size()));
    std::memcpy(buffer, image.data(), image.size());
    pair.res = new CResItem(); // leaked: its ~CRes reaches g_pChitin's resources
    pair.res->Parse(buffer);
    pair.res->dwFlags = CRes::RES_FLAG_0x04 | CRes::RES_FLAG_0x10;
    pair.res->m_pData = buffer;
    pair.res->nSize = static_cast<DWORD>(image.size());
    pair.res->field_18 = 0;
    pair.res->field_44 = 1;
    pair.res->m_nID = 0xFF000000;
    auto* storage = static_cast<uint8_t*>(::operator new(sizeof(CItem)));
    std::memset(storage, 0, sizeof(CItem));
    pair.item = new (storage) CItem(); // leaked
    pair.item->pRes = pair.res;
    pair.item->cResRef = CResRef(spec.name.c_str());
    pair.item->m_flags = spec.flags;
    pair.item->m_wear = spec.wear;
    pair.item->m_useCount1 = spec.use[0];
    pair.item->m_useCount2 = spec.use[1];
    pair.item->m_useCount3 = spec.use[2];
    return pair;
}

// ---------------------------------------------------------------------------
// CStore::GetItemSellValue (0x54BDC0)

std::string SellInputs(const ItemSpec& item, const std::vector<StoreLine>& lines, uint32_t sellMarkDown,
    uint32_t additionalMarkDown, uint32_t a2)
{
    std::string text = std::string("m_flags ") + Hex(item.flags) + ", type " + std::to_string(item.itemType)
        + ", base " + Hex(item.baseValue) + ", stackable " + std::to_string(item.maxStackable)
        + ", abilities " + std::to_string(item.abilityCount) + " (max " + std::to_string(item.maxUsage[0]) + "/"
        + std::to_string(item.maxUsage[1]) + "/" + std::to_string(item.maxUsage[2]) + "), counts "
        + std::to_string(item.use[0]) + "/" + std::to_string(item.use[1]) + "/" + std::to_string(item.use[2])
        + ", markdowns " + Hex(sellMarkDown) + "/" + Hex(additionalMarkDown) + ", a2 " + std::to_string(a2)
        + ", lines";
    for (const StoreLine& line : lines) {
        text += " (" + line.name + " storeFlags " + Hex(line.storeFlags) + " stock " + Hex(line.inStock)
            + " usage " + std::to_string(line.usage[0]) + ")";
    }
    return text;
}

// GetItemSellValue over zeroed stores seeded with the header mark-downs and
// hand-wired lines. The pricing item's resource carries the base value, the
// item type, the max stackable, the ability count and the three abilities'
// maxUsageCount; its m_flags, resref and use counts are the item's own.
// Compared: the return value (the DWORD pricing result).
void SellValue(CaseContext& ctx)
{
    GlobalRestore restore;
    InstallChitins(ctx);

    auto run = [&](const ItemSpec& item, const std::vector<StoreLine>& lines, uint32_t sellMarkDown,
                   uint32_t additionalMarkDown, uint32_t a2) {
        ctx.SetInputs(SellInputs(item, lines, sellMarkDown, additionalMarkDown, a2));
        uint32_t original = 0;
        ctx.CallOriginal([&] {
            uint8_t* store = BuildOriginalStore(lines);
            Write32(store, kHeaderSellMarkDown, sellMarkDown);
            Write32(store, kHeaderAdditionalMarkDown, additionalMarkDown);
            const OriginalItem pair = BuildOriginalItem(item);
            original = reinterpret_cast<SellValueFn>(kGetItemSellValue)(store, nullptr, pair.item, a2);
        });
        CStore* store = BuildOursStore(lines);
        store->m_header.m_nSellMarkDown = sellMarkDown;
        store->m_header.m_nAdditionalMarkDown = additionalMarkDown;
        const OursItem pair = BuildOursItem(item);
        const uint32_t ours = store->GetItemSellValue(*pair.item, static_cast<unsigned char>(a2));
        ctx.CountInputs(1);
        oracle::Compare(ctx, original, ours);
    };

    const std::vector<StoreLine> matching = { SellLine("00SWDL01", 0, 1, 0) };
    const ItemSpec plain = Item("00SWDL01", 1, 5, 100);

    // The two early returns: m_flags bit 0 clear, then a base value of 0.
    for (const uint32_t flags : { 0u, 2u, 0xFFFFFFFEu }) {
        ItemSpec item = plain;
        item.flags = flags;
        run(item, matching, 50, 0, 100);
    }
    ItemSpec worthless = plain;
    worthless.baseValue = 0;
    run(worthless, matching, 50, 0, 100);
    run(worthless, {}, 50, 0, 100);

    // The four type-set item types take the header mark-down directly; an
    // ordinary type walks the inventory. Every type-set type, and a spread of
    // mark-downs including the ones that make the result 0 and 1.
    for (const uint16_t type : { uint16_t { 1 }, uint16_t { 10 }, uint16_t { 34 }, uint16_t { 70 },
             uint16_t { 5 }, uint16_t { 0 }, uint16_t { 0xFFFF } }) {
        for (const uint32_t markDown : { 0u, 19u, 20u, 50u, 100u, 0xFFFFFFFFu }) {
            ItemSpec item = plain;
            item.itemType = type;
            run(item, matching, markDown, 0, 100);
        }
    }

    // The inventory walk: an empty list, a line for another resref, the same
    // resref with the infinite-supply flag (mark-down 20 and the loop stops,
    // so a later matching line is not counted), stock 0, 1 and a large value,
    // and a stackable item counting stock * usageCount[0].
    run(plain, {}, 50, 5, 100);
    run(plain, { SellLine("00SCRL01", 0, 7, 0) }, 50, 5, 100);
    run(plain, { SellLine("00SWDL01", 1, 1, 0) }, 50, 5, 100);
    run(plain, { SellLine("00SWDL01", 0, 0, 0) }, 50, 5, 100);
    run(plain, { SellLine("00SWDL01", 0, 1, 0) }, 50, 5, 100);
    run(plain, { SellLine("00SWDL01", 0, 100, 0) }, 50, 5, 100);
    run(plain, { SellLine("00SWDL01", 0, 0xFFFFFFFFu, 0) }, 100, 1, 100);
    run(plain, { SellLine("00SWDL01", 0, 3, 0), SellLine("00SWDL01", 0, 4, 0) }, 100, 1, 100);
    run(plain, { SellLine("00SWDL01", 0, 3, 0), SellLine("00SWDL01", 1, 4, 0) }, 100, 1, 100);
    run(plain, { SellLine("00SWDL01", 1, 3, 0), SellLine("00SWDL01", 0, 4, 0) }, 100, 1, 100);
    run(plain, { SellLine("00SWDL01", 0, 1, 0), SellLine("00SCRL01", 1, 4, 0) }, 100, 1, 100);
    ItemSpec stack = plain;
    stack.maxStackable = 2;
    stack.use[0] = 3;
    run(stack, { SellLine("00SWDL01", 0, 5, 3) }, 100, 1, 100);
    run(stack, { SellLine("00SWDL01", 0, 0, 0) }, 100, 1, 100);
    run(stack, { SellLine("00SWDL01", 0, 1, 0xFFFF) }, 100, 1, 100);

    // The signed "< 20" clamp: the computed mark-down below, at and above 20,
    // and one that underflows the unsigned subtraction.
    for (const uint32_t markDown : { 20u, 21u, 25u, 100u }) {
        for (const uint32_t additional : { 0u, 1u, 5u, 20u }) {
            ItemSpec item = plain;
            run(item, { SellLine("00SWDL01", 0, 1, 0) }, markDown, additional, 100);
        }
    }
    run(plain, { SellLine("00SWDL01", 0, 1, 0) }, 10, 20, 100);
    run(plain, { SellLine("00SWDL01", 0, 2, 0) }, 10, 20, 100);

    // The charge loop: 0, 1, 2 and 3 abilities, maxUsageCount 0 and non-zero,
    // charges below, at and above the total.
    for (const uint16_t abilities : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 2 }, uint16_t { 3 } }) {
        for (const uint16_t maxUsage : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 10 }, uint16_t { 0xFFFF } }) {
            ItemSpec item = plain;
            item.abilityCount = abilities;
            item.maxUsage[0] = maxUsage;
            item.maxUsage[1] = maxUsage;
            item.maxUsage[2] = maxUsage;
            item.use[0] = 1;
            item.use[1] = 2;
            item.use[2] = 3;
            run(item, matching, 50, 0, 100);
        }
    }
    ItemSpec charges = plain;
    charges.abilityCount = 2;
    charges.maxUsage[0] = 3;
    charges.maxUsage[1] = 7;
    for (const uint16_t use0 : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 5 }, uint16_t { 0xFFFF } }) {
        charges.use[0] = use0;
        charges.use[1] = 5;
        run(charges, matching, 50, 0, 100);
    }

    // a2: every byte edge, with a mark-down that keeps the result non-zero and
    // one that drives it to 0 (clamped to 1).
    for (const uint32_t a2 : { 0u, 1u, 100u, 255u }) {
        run(plain, matching, 50, 0, a2);
    }
    ItemSpec cheap = plain;
    cheap.baseValue = 1;
    for (const uint32_t a2 : { 0u, 1u, 255u }) {
        run(cheap, matching, 0, 0, a2);
    }

    // Base values large enough to wrap the DWORD multiplies.
    for (const uint32_t baseValue : { 1u, 0x7FFFFFFFu, 0x80000000u, 0xFFFFFFFFu }) {
        ItemSpec item = plain;
        item.baseValue = baseValue;
        run(item, matching, 100, 0, 255);
        run(item, matching, 0xFFFFFFFFu, 0, 255);
    }
}

// ---------------------------------------------------------------------------
// CStore::IsItemAcceptable (0x54CA80)

std::string AcceptInputs(uint32_t storeType, const std::vector<uint32_t>& buyTypes, const ItemSpec& item)
{
    std::string text = "store type " + Hex(storeType) + ", item type " + Hex(item.itemType) + ", item flags "
        + Hex(item.itemFlags) + ", buy types";
    for (const uint32_t type : buyTypes) {
        text += " " + Hex(type);
    }
    return text;
}

// IsItemAcceptable: a bag (store type 4) refuses a bag (item type 58) before
// the buy-type walk; otherwise the first buy type equal to the item's type
// answers whether the item's file flags lack bit 11 (0x800), and no match
// answers FALSE. Compared: the BOOL.
void IsItemAcceptable(CaseContext& ctx)
{
    GlobalRestore restore;
    InstallChitins(ctx);

    auto run = [&](uint32_t storeType, const std::vector<uint32_t>& buyTypes, const ItemSpec& item) {
        ctx.SetInputs(AcceptInputs(storeType, buyTypes, item));
        uint32_t original = 0;
        ctx.CallOriginal([&] {
            uint8_t* store = BuildOriginalStore({});
            Write32(store, kHeaderStoreType, storeType);
            uint8_t* types = nullptr;
            if (!buyTypes.empty()) {
                types = static_cast<uint8_t*>(OriginalBlock(buyTypes.size() * 4));
                for (size_t i = 0; i < buyTypes.size(); ++i) {
                    Write32(types, i * 4, buyTypes[i]);
                }
            }
            Write32(store, kStoreBuyTypes, Address(types));
            Write32(store, kStoreBuyTypeCount, static_cast<uint32_t>(buyTypes.size()));
            const OriginalItem pair = BuildOriginalItem(item);
            original = reinterpret_cast<AcceptableFn>(kIsItemAcceptable)(store, nullptr, pair.item);
        });
        CStore* store = BuildOursStore({});
        store->m_header.m_nStoreType = storeType;
        if (!buyTypes.empty()) {
            store->m_pBuyTypes = new DWORD[buyTypes.size()];
            for (size_t i = 0; i < buyTypes.size(); ++i) {
                store->m_pBuyTypes[i] = buyTypes[i];
            }
        }
        store->m_nBuyTypes = static_cast<DWORD>(buyTypes.size());
        const OursItem pair = BuildOursItem(item);
        const uint32_t ours = store->IsItemAcceptable(pair.item);
        ctx.CountInputs(1);
        oracle::Compare(ctx, original, ours);
    };

    // A bag refuses a bag, whether or not 58 is a buy type, and takes any
    // other type through the normal walk.
    run(4, { 58 }, Item("00BAG001", 0, 58, 1));
    ItemSpec bag = Item("00BAG001", 0, 58, 1);
    bag.itemFlags = 0x800;
    run(4, { 58 }, bag);
    run(4, { 5 }, Item("00SWDL01", 0, 5, 1));
    run(4, {}, Item("00SWDL01", 0, 5, 1));
    run(0, { 58 }, bag);

    // The store types, item types and file flags that reach the walk, with one
    // buy type.
    for (const uint32_t storeType : { 0u, 4u, 5u, 0xFFFFFFFFu }) {
        for (const uint16_t type : { uint16_t { 0 }, uint16_t { 5 }, uint16_t { 58 }, uint16_t { 0xFFFF } }) {
            for (const uint32_t itemFlags : { 0u, 0x800u, 0xFFFFFFFFu, 0x7FFu }) {
                ItemSpec item = Item("00SWDL01", 0, 5, 1);
                item.itemType = type;
                item.itemFlags = itemFlags;
                run(storeType, { 5 }, item);
            }
        }
    }

    // The buy-type lists: empty, a single matching and a single other type,
    // the match at the first and at the last of several, duplicates, and types
    // beyond 16 bits.
    const std::vector<std::vector<uint32_t>> lists = { {}, { 5 }, { 7 }, { 5, 7 }, { 7, 5 }, { 1, 2, 3, 4, 5 },
        { 5, 5, 5 }, { 0x10005 }, { 0xFFFFFFFFu }, { 0, 0xFFFF } };
    for (const std::vector<uint32_t>& buyTypes : lists) {
        for (const uint16_t type : { uint16_t { 0 }, uint16_t { 5 }, uint16_t { 7 }, uint16_t { 0xFFFF } }) {
            for (const uint32_t itemFlags : { 0u, 0x400u, 0x800u, 0x1000u }) {
                ItemSpec item = Item("00SWDL01", 0, 5, 1);
                item.itemType = type;
                item.itemFlags = itemFlags;
                run(0, buyTypes, item);
            }
        }
    }
}

// ---------------------------------------------------------------------------
// CStore::GetItem (0x54C080)

// The destination CItem is pre-seeded with the line's resref and prepared
// resource (so CItem::SetResRef is a no-op, see the file comment) and with
// sentinel wear, flags and use counts, so every store the function makes shows
// in the comparison. `res` is the item behind the line at `index`.
struct GetItemInput {
    int32_t index = 0;
    std::vector<StoreLine> lines;
    ItemSpec res;
    uint16_t destWear = 0xABCD;
    uint32_t destFlags = 0xFFFFFFFFu;
    uint16_t destUse[3] = { 0x1111, 0x2222, 0x3333 };
};

std::string GetItemText(const GetItemInput& in)
{
    std::string text = "GetItem(" + std::to_string(in.index) + "), item " + in.res.name + " (lore "
        + std::to_string(in.res.loreValue) + ", abilities " + std::to_string(in.res.abilityCount) + ", stackable "
        + std::to_string(in.res.maxStackable) + "), destination wear " + Hex(in.destWear) + " flags "
        + Hex(in.destFlags) + " counts " + std::to_string(in.destUse[0]) + "/" + std::to_string(in.destUse[1]) + "/"
        + std::to_string(in.destUse[2]);
    for (const StoreLine& line : in.lines) {
        text += " line (" + line.name + " wear " + Hex(line.wear) + " flags " + Hex(line.dynamicFlags) + " usage "
            + std::to_string(line.usage[0]) + "/" + std::to_string(line.usage[1]) + "/"
            + std::to_string(line.usage[2]) + " storeFlags " + Hex(line.storeFlags) + ")";
    }
    return text;
}

void AddOriginalItemFields(Fields& fields, const uint8_t* item, uint32_t res)
{
    fields.Add("m_wear", Read16(item, kItemWear));
    fields.Add("m_flags", Read32(item, kItemFlags));
    fields.Add("m_useCount1", Read16(item, kItemUseCount1));
    fields.Add("m_useCount2", Read16(item, kItemUseCount2));
    fields.Add("m_useCount3", Read16(item, kItemUseCount3));
    fields.Add("pRes kept", Read32(item, kItemPRes) == res ? 1u : 0u);
    fields.AddBytes("cResRef", item + kItemResRef, 8);
}

void AddOursItemFields(Fields& fields, const CItem* item, const CResItem* res)
{
    fields.Add("m_wear", static_cast<uint32_t>(item->m_wear));
    fields.Add("m_flags", static_cast<uint32_t>(item->m_flags));
    fields.Add("m_useCount1", static_cast<uint32_t>(item->m_useCount1));
    fields.Add("m_useCount2", static_cast<uint32_t>(item->m_useCount2));
    fields.Add("m_useCount3", static_cast<uint32_t>(item->m_useCount3));
    fields.Add("pRes kept", item->pRes == res ? 1u : 0u);
    fields.AddBytes("cResRef", item->cResRef.GetResRef(), 8);
}

// GetItem copies one inventory line into a CItem: the resref, the wear, the
// dynamic flags, the identified (0x1) and unidentified (0x8) bits from the
// store line's flag and the item's lore, and the three use counts through
// SetUsageCount. Compared: the return and every field the function writes,
// plus the pre-seeded resref and resource, which must survive untouched (a
// re-demand inside SetResRef would show there).
void GetItem(CaseContext& ctx)
{
    GlobalRestore restore;
    InstallChitins(ctx);

    auto run = [&](const GetItemInput& in) {
        ctx.SetInputs(GetItemText(in));
        Fields originalFields;
        ctx.CallOriginal([&] {
            uint8_t* store = BuildOriginalStore(in.lines);
            OriginalItem pair = BuildOriginalItem(in.res);
            Write16(pair.item, kItemWear, in.destWear);
            Write32(pair.item, kItemFlags, in.destFlags);
            Write16(pair.item, kItemUseCount1, in.destUse[0]);
            Write16(pair.item, kItemUseCount2, in.destUse[1]);
            Write16(pair.item, kItemUseCount3, in.destUse[2]);
            const uint32_t returned = reinterpret_cast<GetItemFn>(kGetItem)(store, nullptr, in.index, pair.item);
            originalFields.Add("return", returned);
            AddOriginalItemFields(originalFields, pair.item, Address(pair.res));
        });
        CStore* store = BuildOursStore(in.lines);
        OursItem pair = BuildOursItem(in.res);
        pair.item->m_wear = in.destWear;
        pair.item->m_flags = in.destFlags;
        pair.item->m_useCount1 = in.destUse[0];
        pair.item->m_useCount2 = in.destUse[1];
        pair.item->m_useCount3 = in.destUse[2];
        const uint32_t returned = static_cast<uint32_t>(store->GetItem(in.index, *pair.item));
        Fields oursFields;
        oursFields.Add("return", returned);
        AddOursItemFields(oursFields, pair.item, pair.res);
        ctx.CountInputs(1);
        CompareFields(ctx, originalFields, oursFields);
    };

    const std::vector<StoreLine> one = { ItemLine("00SWDL01", 0, 0, 0, 0, 0, 0) };
    const std::vector<StoreLine> three = { ItemLine("00SCRL01", 0, 0, 0, 0, 0, 0),
        ItemLine("00SWDL01", 1, 2, 3, 4, 5, 0), ItemLine("00AMUL01", 0, 0, 0, 0, 0, 0) };

    auto add = [&](int32_t index, const std::vector<StoreLine>& lines, const ItemSpec& res) {
        GetItemInput in;
        in.index = index;
        in.lines = lines;
        in.res = res;
        run(in);
    };

    // Lore 0, no abilities and not stackable: only the identified flag lands,
    // so the sentinel counts stay.
    const ItemSpec plain = Item("00SWDL01", 0, 5, 100);
    add(0, one, plain);
    // Lore > 0 on a line not flagged 1: flag 8. The same item on a flagged
    // line: flag 1 instead.
    ItemSpec lore = plain;
    lore.loreValue = 5;
    add(0, one, lore);
    add(0, { ItemLine("00SWDL01", 0, 0, 0, 0, 0, 1) }, lore);
    add(0, { ItemLine("00SWDL01", 0, 2, 0, 0, 0, 1) }, plain);

    // Three abilities: counts 0..2 all land. One ability: only count 0. No
    // abilities but stackable: only count 0, through the max-stack arm.
    ItemSpec threeAbilities = plain;
    threeAbilities.abilityCount = 3;
    add(0, { ItemLine("00SWDL01", 0, 0, 1, 2, 3, 0) }, threeAbilities);
    add(0, { ItemLine("00SWDL01", 0, 1, 0, 1, 0, 0) }, threeAbilities);
    ItemSpec oneAbility = plain;
    oneAbility.abilityCount = 1;
    add(0, { ItemLine("00SWDL01", 0, 0, 1, 2, 3, 0) }, oneAbility);
    ItemSpec stack = plain;
    stack.maxStackable = 2;
    add(0, { ItemLine("00SWDL01", 0, 0, 1, 2, 3, 0) }, stack);
    ItemSpec stackThree = threeAbilities;
    stackThree.maxStackable = 2;
    add(0, { ItemLine("00SWDL01", 0, 0, 0xFFFF, 0xFFFF, 0xFFFF, 0) }, stackThree);

    // Every store value at its edge.
    add(0, { ItemLine("00SWDL01", 0xFFFF, 0xFFFFFFFF, 0, 1, 0, 0) }, threeAbilities);
    add(0, { ItemLine("00SWDL01", 1, 1, 0xFFFF, 0, 0, 0) }, threeAbilities);
    add(0, { ItemLine("00SWDL01", 0, 0, 0, 0, 0, 0xFFFFFFFF) }, threeAbilities);

    // The use-count stores at their edges crossed with the ability counts and
    // max-stackable values that decide which of them land; the line's wear and
    // dynamic flags ride along as the other two values.
    const uint16_t edges[3] = { 0, 1, 0xFFFF };
    for (const uint16_t abilities : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 3 } }) {
        for (const uint16_t maxStackable : { uint16_t { 1 }, uint16_t { 2 } }) {
            for (const uint16_t use0 : edges) {
                for (const uint16_t use1 : edges) {
                    for (const uint16_t use2 : edges) {
                        ItemSpec res = plain;
                        res.abilityCount = abilities;
                        res.maxStackable = maxStackable;
                        add(0, { ItemLine("00SWDL01", use0, use1, use0, use1, use2, 0) }, res);
                    }
                }
            }
        }
    }

    // The lore and line-flag combinations that decide the identified and
    // unidentified bits.
    for (const uint16_t loreValue : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 0xFFFF } }) {
        for (const uint32_t storeFlags : { 0u, 1u, 0xFFFFFFFFu }) {
            for (const uint32_t dynamicFlags : { 0u, 1u, 0x8u, 0xFFFFFFFFu }) {
                ItemSpec res = plain;
                res.loreValue = loreValue;
                add(0, { ItemLine("00SWDL01", 0, dynamicFlags, 0, 0, 0, storeFlags) }, res);
            }
        }
    }

    // Not found: the index equals the count or is out of range, so the line is
    // never reached and the destination item keeps every pre-seeded value.
    add(1, one, plain);
    add(-1, one, plain);
    add(-2, one, plain);
    add(0x7FFFFFFF, one, plain);
    add(-1, {}, plain);
    add(0, {}, plain);

    // The middle and the last of three lines.
    add(1, three, plain);
    add(2, three, Item("00AMUL01", 0, 5, 100));

    // A line whose item id is empty: the destination's resref is empty too and
    // its prepared resource keeps lore 0, so the getters agree whether they
    // test the resref or the resource.
    add(0, { ItemLine("", 0, 0, 0, 0, 0, 0) }, Item("", 0, 5, 0));

    // The destination's sentinel fields replaced by zeroes, so a field the
    // function leaves alone would show.
    GetItemInput zeroed;
    zeroed.index = 0;
    zeroed.lines = one;
    zeroed.res = plain;
    zeroed.destWear = 0;
    zeroed.destFlags = 0;
    zeroed.destUse[0] = 0;
    zeroed.destUse[1] = 0;
    zeroed.destUse[2] = 0;
    run(zeroed);
}

} // namespace

ORACLE_CASE("store_rules/ctor", StoreConstructor);
ORACLE_CASE("store_rules/sell_value", SellValue);
ORACLE_CASE("store_rules/is_item_acceptable", IsItemAcceptable);
ORACLE_CASE("store_rules/get_item", GetItem);
