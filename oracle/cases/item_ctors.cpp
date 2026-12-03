// CItem's three value constructors, the original's against ours: the copy
// constructor (0x4E7900), the one from a CRE item record (0x4E7B60) and the
// one from a resref, three use counts, wear and flags (0x4E7E90). All three
// run the same resref pipeline (sub_4EA4A0's use-count roll, the rule tables'
// sub_5463E0, the "no_drop" substitution, the MISC07 gold roll, SetResRef,
// the inlined GetAbilityCount/GetLoreValue and the 0x1/0x8 flag bits) on top
// of their own field copies; 0x4E7B60 and 0x4E7E90 also make the resref upper
// case and clamp the counts of a stackable item, the copy constructor does
// neither.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Each case has one CBaldurChitin block per side with both
// g_pChitin (0x8CF6D8) and g_pBaldurChitin (0x8CF6DC) pointing at it, its
// m_pObjectGame and a zeroed CInfGame whose zeroed C2DArray "m_tRtNorm"
// (game + 0x8F8, nightmare mode game + 0x44AC = 0 so it is the normal table)
// makes CRuleTables::sub_5463E0 take its Find-miss early return: the
// pipeline's rule-table arm is therefore a no-op on both sides. That is why
// the RT_NORM.2DA treasure arm is not exercised here (sub_5463E0's own case
// covers the table walk); the "00RTAVE1" inputs still reach sub_4EA4A0's own
// roll.
//
// The SetResRef inside each constructor needs the resource manager to resolve
// the resref, so both chitins' CDimm carries a hand-built key table
// (cDimm + 0x24C, i.e. chitin + 0x78E: m_nEntries +0xC, m_pEntries +0x10,
// entry 0x18 bytes: resRef 0, pRes 8, nID 0xC, field_10 0x10, nResType 0x12,
// bUpdated 0x14). Every entry of the table holds the resref under test and
// points at the prepared CResItem, so FindKey matches at whichever index its
// Hash picks - the case does not need to reproduce the hash. The prepared
// resource is that side's CResItem (0x401560) parsed (0x4016F0) on a
// synthetic ITM V2.0 image whose header carries the fields the getters read
// (lore 0x42, maxStackable 0x38, abilityCount 0x68); it is flagged so
// Demand/Release never reach the file layer: the original's
// CDimm::InternalDemand (0x783EF9) takes its in-memory shortcut for
// (dwFlags & 0x04) && !(dwFlags & 0x10) and skips the OnResourceServiced
// vtable call when (dwFlags & 0x60) is set, while our port (#guess) tests
// 0x10 the other way round (a pre-existing divergence ui_misc.cpp documents),
// so the original's flags are 0x04|0x20 and ours 0x04|0x10. The resource also
// needs m_pData = the image, nSize, field_18 0, field_44 1 (so CDimm::Request
// skips its request lists and only bumps the auto-request count) and m_nID
// 0xFF000000 (so the resfile path is skipped); field_40 stays 0, so each
// inlined getter's Demand/Release balances. Both chitins are zeroed blocks,
// the original's from its operator new; ours never freed. The chitins exist
// for the CSounds the constructors build as well: CSound::CSound stores
// &g_pChitin->cSoundMixer.
//
// A resref the key table does not have ("NOSUCH01") makes SetResRef clear
// pRes and cResRef, which the constructors then handle through the
// cResRef == "" arms; the table is filled with a dummy resref for those
// inputs so FindKey still terminates.
//
// Each constructor is compared field by field against the original, on
// storage pre-filled with 0x00, 0xCD or 0xFF so a field the constructor
// leaves alone shows the fill: the helper's bLoading, pRes (whether it is the
// prepared resource) and cResRef, m_nAbilities, the three use counts, wear,
// flags, m_numSounds, and every CSound member items.cpp compares (the vtable
// is not compared: ours is our build's). The rand value drawn after the call
// is compared too, so the pipeline must consume the same number of rand
// draws. Each input srand()s both sides identically.
//
// Calling conventions (objdump of the vanilla exe): __thiscall, called here
// through __fastcall pointers whose edx argument is unused. 0x4E7900 and
// 0x4E7B60 take one pointer argument and end in `ret 4`; 0x4E7E90 takes the
// by-value eight-byte CResRef, three WORDs, an int and a DWORD and ends in
// `ret 0x1c`, so its CResRef is passed here as the two stack dwords it
// occupies.
//
// The engine headers' anonymous unions (C4201) and packed members (C4121) are
// as the original lays them out; the runner's warning level does not hold
// them.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CDimmKeyTable.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CResItem.h"
#include "CSound.h"
#include "msvc_rand.h"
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
#include <new>
#include <string>
#include <vector>

namespace {

// operator new (0x7FC95B): __cdecl, the size at [esp+4], plain ret.
using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// CItem::CItem() (0x4E7840): this in ecx, plain ret. Used for the copy
// constructor's source, which the copy only reads fields from.
using ItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kItemCtor = 0x4E7840;
// CItem::CItem(const CItem&) (0x4E7900): one pointer argument, `ret 4`.
using CopyCtorFn = void*(__fastcall*)(void* self, void* edx, const void* source);
constexpr uintptr_t kCopyCtor = 0x4E7900;
// CItem::CItem(const CCreatureFileItem&) (0x4E7B60): one pointer argument,
// `ret 4`.
using CreCtorFn = void*(__fastcall*)(void* self, void* edx, const void* record);
constexpr uintptr_t kCreCtor = 0x4E7B60;
// CItem::CItem(CResRef, WORD, WORD, WORD, int, DWORD) (0x4E7E90): `ret 0x1c`.
// The by-value CResRef is the first eight bytes of the stack arguments; the
// fastcall shape gives the same layout with those eight bytes passed as two
// dwords (self in ecx, edx unused, the rest left to right on the stack).
using ParamCtorFn = void*(__fastcall*)(void* self, void* edx, uint32_t resRefLow, uint32_t resRefHigh,
    uint32_t useCount1, uint32_t useCount2, uint32_t useCount3, uint32_t wear, uint32_t flags);
constexpr uintptr_t kParamCtor = 0x4E7E90;

// CResItem::CResItem() (0x401560) and Parse (0x4016F0): the latter `ret 4`,
// BOOL in eax.
using ResItemCtorFn = void*(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kResItemCtor = 0x401560;
using ParseFn = uint32_t(__fastcall*)(void* self, void* edx, const void* data);
constexpr uintptr_t kParse = 0x4016F0;

// The original's g_pChitin and g_pBaldurChitin (.data, restored by the runner
// before every case), its chitin's cDimm (+0x542, m_cKeyTable +0x24C),
// cSoundMixer (+0x3C8) and CBaldurChitin::m_pObjectGame (+0x1C54).
constexpr uintptr_t kOriginalChitin = 0x8CF6D8;
constexpr uintptr_t kOriginalBaldurChitin = 0x8CF6DC;
constexpr size_t kChitinSize = 0x2000;
constexpr size_t kObjectGame = 0x1C54;
constexpr size_t kChitinDimm = 0x542;
constexpr size_t kChitinKeyTable = kChitinDimm + 0x24C;
constexpr size_t kChitinSoundMixer = 0x3C8;
// CInfGame: m_ruleTables at 0 (the zeroed m_tRtNorm at +0x8F8) and
// m_cOptions.m_nNightmareMode at +0x44AC (m_cOptions at +0x43EA, the member at
// +0xC2). The block is larger than both.
constexpr size_t kGameSize = 0x4500;
// CSound::CSound stores &g_pChitin->cSoundMixer in this static.
constexpr uintptr_t kOriginalSoundMixer = 0x9060EC;
// A lookup the key table misses takes CDimmKeyTable::FindKey's warning path,
// which calls g_pChitin->TranslateType through the chitin's vtable slot
// +0x4C to name the file extension. The zeroed chitin block has no vtable, so
// every slot of a hook table points at a no-op that leaves the extension
// empty; the warning's text is discarded (it is compared with "NONE" and
// dropped), so the extension's content is not observable.
constexpr size_t kChitinVtableSlots = 64;

// The CItem layout (0xEE bytes; a block of 0x100 is used). The original has
// its vtable at 0, so CResHelper's bLoading/pRes/cResRef are at 0x4/0x8/0xC.
constexpr size_t kItemSize = 0x100;
constexpr size_t kItemBLoading = 0x4;
constexpr size_t kItemPRes = 0x8;
constexpr size_t kItemResRef = 0xC;
constexpr size_t kItemAbilities = 0x14;
constexpr size_t kItemUseCount1 = 0x18;
constexpr size_t kItemUseCount2 = 0x1A;
constexpr size_t kItemUseCount3 = 0x1C;
constexpr size_t kItemWear = 0x1E;
constexpr size_t kItemFlags = 0x20;
constexpr size_t kItemSounds = 0x24;
constexpr size_t kSoundSize = 0x64;
constexpr size_t kItemNumSounds = 0xEC;

// CRes (base of CResItem): dwFlags 4, m_pData 8, nSize 0x14, field_18 0x18,
// field_44 0x44, m_nID 0x4C; CResItem adds m_pHeader 0x58 and is 0x60 bytes.
constexpr size_t kResFlags = 0x4;
constexpr size_t kResData = 0x8;
constexpr size_t kResSize = 0x14;
constexpr size_t kResField18 = 0x18;
constexpr size_t kResField44 = 0x44;
constexpr size_t kResId = 0x4C;
constexpr size_t kResItemSize = 0x60;

// CCreatureFileItem (0x14): m_itemId 0, m_wear 8, m_usageCount[3] 0xA, 0xC,
// 0xE, m_dynamicFlags 0x10. The original's constructor reads the item id as a
// C string, so its block is padded past the record and zeroed.
constexpr size_t kCreatureItemBlock = 0x20;

// The key table entry (0x18 bytes): CResRef resRef at 0, CRes* pRes at 8,
// RESID nID 0xC, short field_10 0x10, USHORT nResType 0x12, int bUpdated
// 0x14. The key table's m_nEntries is at +0xC and m_pEntries at +0x10.
constexpr size_t kKeyEntries = 64;
constexpr size_t kKeyEntrySize = 0x18;
constexpr size_t kKeyEntryPRes = 0x8;
constexpr size_t kKeyEntryId = 0xC;
constexpr size_t kKeyEntryField10 = 0x10;
constexpr size_t kKeyEntryResType = 0x12;
constexpr size_t kKeyEntryUpdated = 0x14;
constexpr uint16_t kItemResType = 1005;

// The ITM V2.0 image the prepared resource parses: the header fields the
// constructors' inlined getters read, plus room for the ability records the
// parse points at.
constexpr size_t kItmSize = 0x120;
constexpr size_t kItmMaxStackable = 0x38;
constexpr size_t kItmLoreValue = 0x42;
constexpr size_t kItmAbilityOffset = 0x64;
constexpr size_t kItmAbilityCount = 0x68;
constexpr size_t kItmEffectsOffset = 0x6A;
constexpr uint32_t kItmAbilityBase = 0x78;

const char* const kMissingKey = "ZZZZZZZZ";

using Srand = void(__cdecl*)(unsigned int);
using Rand = int(__cdecl*)();

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<Srand>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

int OriginalRand()
{
    return reinterpret_cast<Rand>(static_cast<uintptr_t>(kVanillaRand))();
}

// g_pChitin->TranslateType(USHORT nResType, CString& sExt) (__thiscall, `ret
// 8`): this in ecx, the type and the extension reference on the stack.
void __fastcall TranslateTypeNoOp(void* self, void* edx, uint32_t nResType, void* sExt)
{
    (void)self;
    (void)edx;
    (void)nResType;
    (void)sExt;
}

void* g_chitinVtable[kChitinVtableSlots];

void* ChitinVtable()
{
    for (void*& slot : g_chitinVtable) {
        slot = reinterpret_cast<void*>(&TranslateTypeNoOp);
    }
    return g_chitinVtable;
}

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

// The eight bytes of a resref, NUL-padded, verbatim (no upper-casing: the
// constructors themselves decide when to upper-case).
void NameBytes(uint8_t* at, const std::string& name)
{
    std::memset(at, 0, 8);
    std::memcpy(at, name.data(), name.size() < 8 ? name.size() : 8);
}

std::string UpperName(const std::string& name)
{
    std::string upper = name;
    for (char& c : upper) {
        if (c > '`' && c < '{') {
            c = static_cast<char>(c - 'a' + 'A');
        }
    }
    return upper;
}

// The original's CompareStrings is the CRT's case-insensitive compare.
bool EqualsNoCase(const std::string& a, const std::string& b)
{
    if (a.size() != b.size()) {
        return false;
    }
    for (size_t i = 0; i < a.size(); ++i) {
        char ca = a[i];
        char cb = b[i];
        if (ca > '`' && ca < '{') {
            ca = static_cast<char>(ca - 'a' + 'A');
        }
        if (cb > '`' && cb < '{') {
            cb = static_cast<char>(cb - 'a' + 'A');
        }
        if (ca != cb) {
            return false;
        }
    }
    return true;
}

// The resref SetResRef inside the constructor resolves: the pipeline's
// "no_drop" -> "" substitution first (case-insensitive, as the original's
// CompareStrings), then the CResRef the helper builds from the name, which
// upper-cases. makeUpper is the constructor's own CString::MakeUpper (absent
// in the copy constructor), which is what makes a lowercase source resref a
// different path there: "misc07" does not take the MISC07 roll in the copy
// constructor but does after 0x4E7B60/0x4E7E90 upper-case it.
std::string ResolvedKey(const std::string& raw, bool makeUpper)
{
    const std::string name = makeUpper ? UpperName(raw) : raw;
    if (EqualsNoCase(name, "no_drop")) {
        return "";
    }
    return UpperName(name);
}

std::string Hex(uint32_t value)
{
    char text[16];
    std::snprintf(text, sizeof(text), "0x%X", value);
    return text;
}

std::string Quoted(const std::string& text)
{
    std::string out = "\"";
    for (unsigned char c : text) {
        if (c < 0x20 || c >= 0x7F) {
            char hex[8];
            std::snprintf(hex, sizeof(hex), "\\x%02X", c);
            out += hex;
        } else {
            out += static_cast<char>(c);
        }
    }
    return out + "\"";
}

std::string UseCounts(const uint16_t (&counts)[3])
{
    return std::to_string(counts[0]) + "/" + std::to_string(counts[1]) + "/" + std::to_string(counts[2]);
}

// The ITM header fields the constructors' getters read, plus the parse's
// ability/effect offsets.
struct ItemHeader {
    uint16_t abilityCount = 0;
    uint16_t maxStackable = 1;
    uint16_t loreValue = 0;
};

ItemHeader Header(uint32_t abilityCount, uint32_t maxStackable, uint32_t loreValue)
{
    ItemHeader header;
    header.abilityCount = static_cast<uint16_t>(abilityCount);
    header.maxStackable = static_cast<uint16_t>(maxStackable);
    header.loreValue = static_cast<uint16_t>(loreValue);
    return header;
}

std::vector<uint8_t> ItmImage(const ItemHeader& header)
{
    std::vector<uint8_t> bytes(kItmSize, 0);
    uint8_t* at = bytes.data();
    std::memcpy(at, "ITM ", 4);
    std::memcpy(at + 4, "V2.0", 4);
    Write16(at, kItmMaxStackable, header.maxStackable);
    Write16(at, kItmLoreValue, header.loreValue);
    Write32(at, kItmAbilityOffset, kItmAbilityBase);
    Write16(at, kItmAbilityCount, header.abilityCount);
    Write32(at, kItmEffectsOffset, 0);
    return bytes;
}

// ---------------------------------------------------------------------------
// Shared fixture

struct Fixture {
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    uint8_t* originalEntries = nullptr;
    uint8_t* oursChitinStorage = nullptr;
    CInfGame* oursGame = nullptr;
    CDimmKeyTableEntry* oursEntries = nullptr;
};

// Puts our globals back when the case ends, however it ends.
struct GlobalsRestore {
    CChitin* chitin = g_pChitin;
    CBaldurChitin* baldurChitin = g_pBaldurChitin;
    CSoundMixer* mixer = CSound::m_pSoundMixer;
    ~GlobalsRestore()
    {
        g_pChitin = chitin;
        g_pBaldurChitin = baldurChitin;
        CSound::m_pSoundMixer = mixer;
    }
};

// One chitin block per side with both globals pointing at it, its
// m_pObjectGame and zeroed CInfGame, and the hand-built key table every
// lookup goes through (see the file comment).
Fixture MakeFixture(CaseContext& ctx)
{
    Fixture f;
    auto* chitinStorage = static_cast<uint8_t*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitinStorage, 0, sizeof(CBaldurChitin));
    auto* gameStorage = static_cast<uint8_t*>(::operator new(sizeof(CInfGame)));
    std::memset(gameStorage, 0, sizeof(CInfGame));
    f.oursChitinStorage = chitinStorage;
    f.oursGame = reinterpret_cast<CInfGame*>(gameStorage);
    g_pChitin = reinterpret_cast<CChitin*>(chitinStorage);
    g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(chitinStorage);
    g_pBaldurChitin->m_pObjectGame = f.oursGame;
    // Leaked: the case restores the globals itself and never destructs the fixture.
    f.oursEntries = new CDimmKeyTableEntry[kKeyEntries]();
    g_pChitin->cDimm.m_cKeyTable.m_nEntries = static_cast<int>(kKeyEntries);
    g_pChitin->cDimm.m_cKeyTable.m_pEntries = f.oursEntries;

    ctx.SetInputs("building both chitins, games and key tables");
    ctx.CallOriginal([&] {
        f.originalChitin = OriginalBlock(kChitinSize);
        f.originalGame = OriginalBlock(kGameSize);
        f.originalEntries = OriginalBlock(kKeyEntries * kKeyEntrySize);
        const uint32_t vtable = Address(ChitinVtable());
        std::memcpy(f.originalChitin, &vtable, 4);
        const uint32_t game = Address(f.originalGame);
        std::memcpy(f.originalChitin + kObjectGame, &game, 4);
        const uint32_t chitin = Address(f.originalChitin);
        std::memcpy(reinterpret_cast<void*>(kOriginalChitin), &chitin, 4);
        std::memcpy(reinterpret_cast<void*>(kOriginalBaldurChitin), &chitin, 4);
        uint8_t* table = f.originalChitin + kChitinKeyTable;
        Write32(table, 0xC, static_cast<uint32_t>(kKeyEntries));
        Write32(table, 0x10, Address(f.originalEntries));
    });
    return f;
}

// Every entry of the original's key table names `key` and holds `res`, so
// FindKey matches at the index its hash picks.
void InstallOriginalLookup(const Fixture& f, const std::string& key, uint8_t* res)
{
    uint8_t name[8];
    NameBytes(name, key);
    const uint32_t resAddress = Address(res);
    for (size_t i = 0; i < kKeyEntries; ++i) {
        uint8_t* entry = f.originalEntries + i * kKeyEntrySize;
        std::memcpy(entry, name, 8);
        Write32(entry, kKeyEntryPRes, resAddress);
        Write32(entry, kKeyEntryId, 0xFF000000u);
        Write16(entry, kKeyEntryField10, 0);
        Write16(entry, kKeyEntryResType, kItemResType);
        Write32(entry, kKeyEntryUpdated, 0);
    }
}

void InstallOursLookup(const Fixture& f, const std::string& key, CResItem* res)
{
    const CResRef name(key.c_str());
    for (size_t i = 0; i < kKeyEntries; ++i) {
        CDimmKeyTableEntry& entry = f.oursEntries[i];
        entry.resRef = name;
        entry.pRes = res;
        entry.nID = 0xFF000000u;
        entry.field_10 = 0;
        entry.nResType = kItemResType;
        entry.bUpdated = 0;
    }
}

// A prepared resource on the original's side: its CResItem constructor, a
// parse of the image, then the state that makes Demand hand the image back
// without file access (see the file comment).
uint8_t* BuildOriginalResource(const std::vector<uint8_t>& image)
{
    uint8_t* res = OriginalBlock(kResItemSize);
    reinterpret_cast<ResItemCtorFn>(kResItemCtor)(res, nullptr);
    auto* buffer = OriginalBlock(image.size());
    std::memcpy(buffer, image.data(), image.size());
    reinterpret_cast<ParseFn>(kParse)(res, nullptr, buffer);
    Write32(res, kResFlags, 0x04 | 0x20);
    Write32(res, kResData, Address(buffer));
    Write32(res, kResSize, static_cast<uint32_t>(image.size()));
    Write32(res, kResField18, 0);
    Write32(res, kResField44, 1);
    Write32(res, kResId, 0xFF000000u);
    return res;
}

CResItem* BuildOursResource(const std::vector<uint8_t>& image)
{
    auto* buffer = static_cast<uint8_t*>(::operator new(image.size()));
    std::memcpy(buffer, image.data(), image.size());
    auto* res = new CResItem(); // leaked: its destructor reaches g_pChitin's resources
    res->Parse(buffer);
    res->dwFlags = CRes::RES_FLAG_0x04 | CRes::RES_FLAG_0x10;
    res->m_pData = buffer;
    res->nSize = static_cast<DWORD>(image.size());
    res->field_18 = 0;
    res->field_44 = 1;
    res->m_nID = 0xFF000000u;
    return res;
}

// The lookup key for an input: the resolved resref when the table should have
// it, a dummy one (so FindKey still terminates) otherwise.
std::string LookupKey(const std::string& raw, bool makeUpper, bool present)
{
    const std::string key = ResolvedKey(raw, makeUpper);
    return present && !key.empty() ? key : std::string(kMissingKey);
}

// ---------------------------------------------------------------------------
// Compared fields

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

// The CSound members CSound::CSound writes, by name, from an original CSound
// (items.cpp's list).
void OriginalSoundFields(Fields& f, const std::string& prefix, const uint8_t* sound)
{
    f.Add(prefix + "bLoading", Read32(sound, 0x4));
    f.Add(prefix + "pRes", Read32(sound, 0x8));
    f.AddBytes(prefix + "cResRef", sound + 0xC, 8);
    const struct {
        const char* name;
        size_t offset;
    } members[] = { { "m_bPositionedSound", 0x14 }, { "m_nBuffer", 0x18 }, { "m_dwFrequency", 0x1C },
        { "m_nRange", 0x20 }, { "m_nRangeVolume", 0x24 }, { "m_nXCoordinate", 0x28 }, { "m_nYCoordinate", 0x2C },
        { "m_nZCoordinate", 0x30 }, { "m_nPan", 0x34 }, { "m_nVolume", 0x38 }, { "field_3C", 0x3C },
        { "m_nChannel", 0x40 }, { "m_nPriority", 0x44 }, { "m_nLooping", 0x48 }, { "m_nPitchVariance", 0x4C },
        { "m_nVolumeVariance", 0x50 }, { "m_b3DPositioning", 0x54 }, { "pSoundBuffer", 0x58 },
        { "m_bFireForget", 0x5C }, { "m_nArea", 0x60 } };
    for (const auto& m : members) {
        f.Add(prefix + m.name, Read32(sound, m.offset));
    }
}

void OursSoundFields(Fields& f, const std::string& prefix, const CSound& sound)
{
    f.Add(prefix + "bLoading", static_cast<uint32_t>(sound.bLoading));
    f.Add(prefix + "pRes", Address(sound.pRes));
    f.AddBytes(prefix + "cResRef", sound.cResRef.GetResRef(), 8);
    f.Add(prefix + "m_bPositionedSound", static_cast<uint32_t>(sound.m_bPositionedSound));
    f.Add(prefix + "m_nBuffer", static_cast<uint32_t>(sound.m_nBuffer));
    f.Add(prefix + "m_dwFrequency", static_cast<uint32_t>(sound.m_dwFrequency));
    f.Add(prefix + "m_nRange", static_cast<uint32_t>(sound.m_nRange));
    f.Add(prefix + "m_nRangeVolume", static_cast<uint32_t>(sound.m_nRangeVolume));
    f.Add(prefix + "m_nXCoordinate", static_cast<uint32_t>(sound.m_nXCoordinate));
    f.Add(prefix + "m_nYCoordinate", static_cast<uint32_t>(sound.m_nYCoordinate));
    f.Add(prefix + "m_nZCoordinate", static_cast<uint32_t>(sound.m_nZCoordinate));
    f.Add(prefix + "m_nPan", static_cast<uint32_t>(sound.m_nPan));
    f.Add(prefix + "m_nVolume", static_cast<uint32_t>(sound.m_nVolume));
    f.Add(prefix + "field_3C", static_cast<uint32_t>(sound.field_3C));
    f.Add(prefix + "m_nChannel", static_cast<uint32_t>(sound.m_nChannel));
    f.Add(prefix + "m_nPriority", static_cast<uint32_t>(sound.m_nPriority));
    f.Add(prefix + "m_nLooping", static_cast<uint32_t>(sound.m_nLooping));
    f.Add(prefix + "m_nPitchVariance", static_cast<uint32_t>(sound.m_nPitchVariance));
    f.Add(prefix + "m_nVolumeVariance", static_cast<uint32_t>(sound.m_nVolumeVariance));
    f.Add(prefix + "m_b3DPositioning", static_cast<uint32_t>(sound.m_b3DPositioning));
    f.Add(prefix + "pSoundBuffer", Address(sound.pSoundBuffer));
    f.Add(prefix + "m_bFireForget", static_cast<uint32_t>(sound.m_bFireForget));
    f.Add(prefix + "m_nArea", static_cast<uint32_t>(sound.m_nArea));
}

// The fields every constructor writes (and the ones it leaves at the fill),
// one line each; the vtable is not compared.
Fields OriginalItemFields(const Fixture& f, const uint8_t* item, uint32_t prepared)
{
    Fields fields;
    fields.Add("bLoading", Read32(item, kItemBLoading));
    fields.Add("pRes == prepared", Read32(item, kItemPRes) == prepared ? 1u : 0u);
    fields.AddBytes("cResRef", item + kItemResRef, 8);
    fields.Add("m_nAbilities", Read32(item, kItemAbilities));
    fields.Add("m_useCount1", Read16(item, kItemUseCount1));
    fields.Add("m_useCount2", Read16(item, kItemUseCount2));
    fields.Add("m_useCount3", Read16(item, kItemUseCount3));
    fields.Add("m_wear", Read16(item, kItemWear));
    fields.Add("m_flags", Read32(item, kItemFlags));
    for (int i = 0; i < 2; ++i) {
        OriginalSoundFields(fields, "m_useSound[" + std::to_string(i) + "].", item + kItemSounds + i * kSoundSize);
    }
    fields.Add("m_numSounds", Read16(item, kItemNumSounds));
    const uint32_t mixer = Read32(reinterpret_cast<const uint8_t*>(kOriginalSoundMixer), 0);
    if (mixer == Address(f.originalChitin) + kChitinSoundMixer) {
        fields.text += "CSound::m_pSoundMixer &g_pChitin->cSoundMixer\n";
    } else {
        fields.Add("CSound::m_pSoundMixer", mixer);
    }
    return fields;
}

Fields OursItemFields(const CItem* item, const CResItem* prepared)
{
    Fields fields;
    fields.Add("bLoading", static_cast<uint32_t>(item->bLoading));
    fields.Add("pRes == prepared", item->pRes == prepared ? 1u : 0u);
    fields.AddBytes("cResRef", item->cResRef.GetResRef(), 8);
    fields.Add("m_nAbilities", static_cast<uint32_t>(item->m_nAbilities));
    fields.Add("m_useCount1", item->m_useCount1);
    fields.Add("m_useCount2", item->m_useCount2);
    fields.Add("m_useCount3", item->m_useCount3);
    fields.Add("m_wear", item->m_wear);
    fields.Add("m_flags", static_cast<uint32_t>(item->m_flags));
    for (int i = 0; i < 2; ++i) {
        OursSoundFields(fields, "m_useSound[" + std::to_string(i) + "].", item->m_useSound[i]);
    }
    fields.Add("m_numSounds", static_cast<uint16_t>(item->m_numSounds));
    if (CSound::m_pSoundMixer == &g_pChitin->cSoundMixer) {
        fields.text += "CSound::m_pSoundMixer &g_pChitin->cSoundMixer\n";
    } else {
        fields.Add("CSound::m_pSoundMixer", Address(CSound::m_pSoundMixer));
    }
    return fields;
}

// Compares the rand value drawn after the constructor, so a pipeline that
// consumed a different number of rand draws (the MISC07 and 00RTAVE1 rolls)
// shows even when the fields happen to match.
void CompareNextRand(CaseContext& ctx, int original, int ours)
{
    oracle::Compare(ctx, original, ours);
}

// The use-count triples the stackable-clamp inputs sweep (0x4E7B60 and
// 0x4E7E90; the copy constructor does not clamp).
struct UseCountSet {
    uint16_t use[3];
};
const UseCountSet kUseCountSets[] = {
    { { 0, 0, 0 } },
    { { 1, 1, 1 } },
    { { 0xFFFF, 0xFFFF, 0xFFFF } },
    { { 0x7FFF, 0x8000, 0 } },
};

// ---------------------------------------------------------------------------
// CItem::CItem(const CItem&) (0x4E7900)

struct CopyInput {
    std::string resRef;
    bool present = true;
    uint16_t use[3] = { 1, 1, 1 };
    uint16_t wear = 0;
    uint32_t flags = 0;
    uint16_t numSounds = 0;
    ItemHeader header;
    uint8_t fill = 0x00;
    unsigned int seed = 1;
};

std::string CopyText(const CopyInput& in)
{
    return "CItem(const CItem&) from " + Quoted(in.resRef) + (in.present ? "" : " (not in the key table)")
        + ", counts " + UseCounts(in.use) + ", wear " + Hex(in.wear) + ", flags " + Hex(in.flags)
        + ", m_numSounds " + Hex(in.numSounds) + ", header abilities " + std::to_string(in.header.abilityCount)
        + " maxStackable " + std::to_string(in.header.maxStackable) + " lore "
        + std::to_string(in.header.loreValue) + ", storage " + Hex(in.fill) + ", srand("
        + std::to_string(in.seed) + ")";
}

void RunCopyCtor(CaseContext& ctx, const Fixture& f, const CopyInput& in)
{
    ctx.SetInputs(CopyText(in));
    const std::string lookup = LookupKey(in.resRef, false, in.present);
    const std::vector<uint8_t> image = ItmImage(in.header);

    Fields originalFields;
    int originalNext = 0;
    ctx.CallOriginal([&] {
        uint8_t* res = BuildOriginalResource(image);
        InstallOriginalLookup(f, lookup, res);
        uint8_t* source = OriginalBlock(kItemSize);
        reinterpret_cast<ItemCtorFn>(kItemCtor)(source, nullptr);
        NameBytes(source + kItemResRef, in.resRef);
        Write16(source, kItemUseCount1, in.use[0]);
        Write16(source, kItemUseCount2, in.use[1]);
        Write16(source, kItemUseCount3, in.use[2]);
        Write16(source, kItemWear, in.wear);
        Write32(source, kItemFlags, in.flags);
        Write16(source, kItemNumSounds, in.numSounds);
        uint8_t* dest = OriginalFillBlock(kItemSize, in.fill);
        OriginalSrand(in.seed);
        reinterpret_cast<CopyCtorFn>(kCopyCtor)(dest, nullptr, source);
        originalNext = OriginalRand();
        originalFields = OriginalItemFields(f, dest, Address(res));
    });

    CResItem* res = BuildOursResource(image);
    InstallOursLookup(f, lookup, res);
    auto* sourceStorage = static_cast<uint8_t*>(::operator new(sizeof(CItem)));
    std::memset(sourceStorage, 0, sizeof(CItem));
    auto* source = new (sourceStorage) CItem(); // leaked
    NameBytes(const_cast<BYTE*>(source->cResRef.GetResRef()), in.resRef);
    source->m_useCount1 = in.use[0];
    source->m_useCount2 = in.use[1];
    source->m_useCount3 = in.use[2];
    source->m_wear = in.wear;
    source->m_flags = in.flags;
    source->m_numSounds = static_cast<SHORT>(in.numSounds);
    auto* destStorage = static_cast<uint8_t*>(::operator new(sizeof(CItem)));
    std::memset(destStorage, in.fill, sizeof(CItem));
    iwd2r_srand(in.seed);
    auto* dest = new (destStorage) CItem(*source); // leaked: its destructor reaches g_pChitin's resources
    const int oursNext = iwd2r_rand();

    ctx.CountInputs(1);
    CompareNextRand(ctx, originalNext, oursNext);
    CompareFields(ctx, originalFields, OursItemFields(dest, res));
}

CopyInput CopyOf(const char* resRef, bool present, uint32_t useCount1, uint32_t useCount2, uint32_t useCount3,
    uint32_t wear, uint32_t flags, uint32_t numSounds, const ItemHeader& header, uint8_t fill, unsigned int seed)
{
    CopyInput in;
    in.resRef = resRef;
    in.present = present;
    in.use[0] = static_cast<uint16_t>(useCount1);
    in.use[1] = static_cast<uint16_t>(useCount2);
    in.use[2] = static_cast<uint16_t>(useCount3);
    in.wear = static_cast<uint16_t>(wear);
    in.flags = flags;
    in.numSounds = static_cast<uint16_t>(numSounds);
    in.header = header;
    in.fill = fill;
    in.seed = seed;
    return in;
}

// The pipeline's own inputs first (resrefs the special arms test, the three
// use counts and the MISC07/00RTAVE1 rolls), then the copied fields across
// the fill bytes, then the same trees with the resource absent; each with
// several srand seeds.
void CopyConstructor(CaseContext& ctx)
{
    GlobalsRestore restore;
    Fixture f = MakeFixture(ctx);

    const ItemHeader plain = Header(0, 1, 0);
    const ItemHeader lore = Header(1, 1, 5);
    const ItemHeader stack = Header(3, 2, 0);
    const ItemHeader extreme = Header(0xFFFF, 0xFFFF, 0xFFFF);

    std::vector<CopyInput> inputs;
    for (const uint8_t fill : { uint8_t { 0x00 }, uint8_t { 0xCD }, uint8_t { 0xFF } }) {
        // The special resrefs, the empty one and one the table does not have.
        inputs.push_back(CopyOf("", true, 1, 1, 1, 0, 0, 0, plain, fill, 1));
        inputs.push_back(CopyOf("00SWDL01", true, 1, 1, 1, 0, 0, 0, plain, fill, 1));
        inputs.push_back(CopyOf("00SWDL01", true, 1, 1, 1, 0, 0, 0, lore, fill, 1));
        inputs.push_back(CopyOf("00SWDL01", true, 1, 1, 1, 0, 0, 0, stack, fill, 1));
        inputs.push_back(CopyOf("00SWDL01", true, 1, 1, 1, 0, 0, 0, extreme, fill, 1));
        inputs.push_back(CopyOf("MISC07", true, 3, 5, 1, 0, 0, 0, plain, fill, 1));
        inputs.push_back(CopyOf("misc07", true, 3, 5, 1, 0, 0, 0, plain, fill, 1));
        inputs.push_back(CopyOf("no_drop", true, 1, 1, 1, 0, 0, 0, plain, fill, 1));
        inputs.push_back(CopyOf("NO_DROP", true, 1, 1, 1, 0, 0, 0, plain, fill, 1));
        inputs.push_back(CopyOf("00RTAVE1", true, 3, 5, 1, 0, 0, 0, plain, fill, 1));
        inputs.push_back(CopyOf("00rtave1", true, 3, 5, 1, 0, 0, 0, plain, fill, 1));
        inputs.push_back(CopyOf("00RIITM", true, 3, 5, 1, 0, 0, 0, plain, fill, 1));
        inputs.push_back(CopyOf("NOSUCH01", false, 3, 5, 1, 0, 0, 0, plain, fill, 1));
        // The copied fields across their edges.
        inputs.push_back(CopyOf("00SWDL01", true, 0, 0, 0, 0xFFFF, 0xFFFFFFFFu, 0xFFFF, plain, fill, 1));
        inputs.push_back(CopyOf("00SWDL01", true, 0x7FFF, 0x8000, 0xFFFF, 1, 1, 1, plain, fill, 1));
    }

    // The use counts: each pair, the third following the first, so the
    // MISC07/gold roll and the plain copy see the 16-bit edges.
    const uint16_t counts[] = { 0, 1, 2, 0x7FFF, 0x8000, 0xFFFF };
    for (const uint16_t useCount1 : counts) {
        for (const uint16_t useCount2 : counts) {
            inputs.push_back(CopyOf("00SWDL01", true, useCount1, useCount2, useCount1, 0, 0, 0, plain, 0x00, 7));
        }
    }

    // The copied wear, flags and sound count across the fill bytes.
    for (const uint16_t wear : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 0xFFFF } }) {
        for (const uint32_t flags : { 0u, 1u, 2u, 8u, 0xFFFFFFFFu }) {
            for (const uint16_t numSounds : { uint16_t { 0 }, uint16_t { 0xFFFF } }) {
                inputs.push_back(CopyOf("00SWDL01", true, 1, 1, 1, wear, flags, numSounds, plain, 0xCD, 3));
            }
        }
    }

    // The MISC07 roll: useCount1 zero (-> 1), zero and non-zero useCount2,
    // counts large enough that the remainder is the whole value, and the
    // same tree under each ctor fill. Both the counts and the rand drawn
    // after are compared.
    for (const uint8_t fill : { uint8_t { 0x00 }, uint8_t { 0xCD }, uint8_t { 0xFF } }) {
        for (const unsigned int seed : { 1u, 2u, 0x7FFFFFFFu }) {
            inputs.push_back(CopyOf("MISC07", true, 0, 0, 1, 0, 0, 0, plain, fill, seed));
            inputs.push_back(CopyOf("MISC07", true, 0, 5, 1, 0, 0, 0, plain, fill, seed));
            inputs.push_back(CopyOf("MISC07", true, 3, 0, 1, 0, 0, 0, plain, fill, seed));
            inputs.push_back(CopyOf("MISC07", true, 3, 5, 1, 0, 0, 0, plain, fill, seed));
            inputs.push_back(CopyOf("MISC07", true, 3, 0xFFFF, 1, 0, 0, 0, plain, fill, seed));
            inputs.push_back(CopyOf("MISC07", true, 0x7FFF, 0x8000, 1, 0, 0, 0, plain, fill, seed));
            inputs.push_back(CopyOf("MISC07", true, 0xFFFF, 0xFFFF, 1, 0, 0, 0, plain, fill, seed));
        }
    }

    // sub_4EA4A0's own roll (the 00RTAVE1 branch): counts 0/0, 0/non-zero,
    // non-zero/0, both non-zero, read through both its upper and lower case
    // spellings.
    for (const char* name : { "00RTAVE1", "00rtave1" }) {
        for (const unsigned int seed : { 1u, 2u }) {
            inputs.push_back(CopyOf(name, true, 0, 0, 1, 0, 0, 0, plain, 0x00, seed));
            inputs.push_back(CopyOf(name, true, 0, 5, 1, 0, 0, 0, plain, 0x00, seed));
            inputs.push_back(CopyOf(name, true, 3, 0, 1, 0, 0, 0, plain, 0x00, seed));
            inputs.push_back(CopyOf(name, true, 3, 5, 1, 0, 0, 0, plain, 0x00, seed));
            inputs.push_back(CopyOf(name, true, 0xFFFF, 0x8000, 1, 0, 0, 0, plain, 0x00, seed));
        }
    }

    // Randomised combinations from the run's seed, drawn apart from the
    // other cases' streams by a salt.
    struct RefChoice {
        const char* name;
        bool present;
    };
    const RefChoice refs[] = { { "", true }, { "00SWDL01", true }, { "00swdl01", true }, { "00CHAN01", true },
        { "MISC07", true }, { "misc07", true }, { "no_drop", true }, { "No_DrOp", true }, { "00RTAVE1", true },
        { "00rtave1", true }, { "00RIITM", true }, { "NOSUCH01", false } };
    const uint16_t headers[] = { 0, 1, 3, 0xFFFF };
    const uint16_t maxStacks[] = { 1, 2, 0xFFFF };
    uint64_t state = ctx.seed ^ 0x4E7900ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const int extra = ctx.iterations < 80 ? ctx.iterations : 80;
    for (int n = 0; n < extra; ++n) {
        const RefChoice& ref = refs[next() % (sizeof(refs) / sizeof(refs[0]))];
        const uint8_t fills[] = { 0x00, 0xCD, 0xFF };
        const ItemHeader header = Header(headers[next() % 4], maxStacks[next() % 3], headers[next() % 4]);
        inputs.push_back(CopyOf(ref.name, ref.present, static_cast<uint16_t>(next()),
            static_cast<uint16_t>(next() % 8 == 0 ? 0 : next()), static_cast<uint16_t>(next()),
            static_cast<uint16_t>(next()), next(), static_cast<uint16_t>(next()), header,
            fills[next() % 3], next()));
    }

    for (const CopyInput& in : inputs) {
        RunCopyCtor(ctx, f, in);
    }
}

// ---------------------------------------------------------------------------
// CItem::CItem(const CCreatureFileItem&) (0x4E7B60)

struct CreInput {
    std::string resRef;
    bool present = true;
    uint16_t wear = 0;
    uint16_t use[3] = { 1, 1, 1 };
    uint32_t flags = 0;
    ItemHeader header;
    uint8_t fill = 0x00;
    unsigned int seed = 1;
};

std::string CreText(const CreInput& in)
{
    return "CItem(const CCreatureFileItem&) from " + Quoted(in.resRef) + (in.present ? "" : " (not in the key table)")
        + ", wear " + Hex(in.wear) + ", counts " + UseCounts(in.use) + ", dynamic flags " + Hex(in.flags)
        + ", header abilities " + std::to_string(in.header.abilityCount) + " maxStackable "
        + std::to_string(in.header.maxStackable) + " lore " + std::to_string(in.header.loreValue) + ", storage "
        + Hex(in.fill) + ", srand(" + std::to_string(in.seed) + ")";
}

void RunCreCtor(CaseContext& ctx, const Fixture& f, const CreInput& in)
{
    ctx.SetInputs(CreText(in));
    const std::string lookup = LookupKey(in.resRef, true, in.present);
    const std::vector<uint8_t> image = ItmImage(in.header);

    Fields originalFields;
    int originalNext = 0;
    ctx.CallOriginal([&] {
        uint8_t* res = BuildOriginalResource(image);
        InstallOriginalLookup(f, lookup, res);
        uint8_t* record = OriginalBlock(kCreatureItemBlock);
        NameBytes(record, in.resRef);
        Write16(record, 0x8, in.wear);
        Write16(record, 0xA, in.use[0]);
        Write16(record, 0xC, in.use[1]);
        Write16(record, 0xE, in.use[2]);
        Write32(record, 0x10, in.flags);
        uint8_t* dest = OriginalFillBlock(kItemSize, in.fill);
        OriginalSrand(in.seed);
        reinterpret_cast<CreCtorFn>(kCreCtor)(dest, nullptr, record);
        originalNext = OriginalRand();
        originalFields = OriginalItemFields(f, dest, Address(res));
    });

    CResItem* res = BuildOursResource(image);
    InstallOursLookup(f, lookup, res);
    CCreatureFileItem record;
    uint8_t name[8];
    NameBytes(name, in.resRef);
    std::memcpy(record.m_itemId, name, 8);
    record.m_wear = in.wear;
    record.m_usageCount[0] = in.use[0];
    record.m_usageCount[1] = in.use[1];
    record.m_usageCount[2] = in.use[2];
    record.m_dynamicFlags = in.flags;
    auto* destStorage = static_cast<uint8_t*>(::operator new(sizeof(CItem)));
    std::memset(destStorage, in.fill, sizeof(CItem));
    iwd2r_srand(in.seed);
    auto* dest = new (destStorage) CItem(record); // leaked: its destructor reaches g_pChitin's resources
    const int oursNext = iwd2r_rand();

    ctx.CountInputs(1);
    CompareNextRand(ctx, originalNext, oursNext);
    CompareFields(ctx, originalFields, OursItemFields(dest, res));
}

CreInput CreOf(const char* resRef, bool present, uint32_t wear, uint32_t useCount1, uint32_t useCount2,
    uint32_t useCount3, uint32_t flags, const ItemHeader& header, uint8_t fill, unsigned int seed)
{
    CreInput in;
    in.resRef = resRef;
    in.present = present;
    in.wear = static_cast<uint16_t>(wear);
    in.use[0] = static_cast<uint16_t>(useCount1);
    in.use[1] = static_cast<uint16_t>(useCount2);
    in.use[2] = static_cast<uint16_t>(useCount3);
    in.flags = flags;
    in.header = header;
    in.fill = fill;
    in.seed = seed;
    return in;
}

// 0x4E7B60: the copy constructor's pipeline on top of a plain CRE record, plus
// the MakeUpper of the item id, the stackable clamp and the 0x8 bit, across
// the record's fields, the header's stack/lore/ability values, every fill
// byte and the lower/mixed case ids the MakeUpper is for.
void CreConstructor(CaseContext& ctx)
{
    GlobalsRestore restore;
    Fixture f = MakeFixture(ctx);

    const ItemHeader plain = Header(0, 1, 0);
    const ItemHeader lore = Header(1, 1, 5);
    const ItemHeader stack = Header(3, 2, 0);
    const ItemHeader extreme = Header(0xFFFF, 0xFFFF, 0xFFFF);

    std::vector<CreInput> inputs;
    for (const uint8_t fill : { uint8_t { 0x00 }, uint8_t { 0xCD }, uint8_t { 0xFF } }) {
        for (const char* ref : { "", "00SWDL01", "00swdl01", "00SwDl01", "00RtAvE1", "No_DrOp", "MISC07", "misc07",
                 "NOSUCH01", "00RIITM" }) {
            inputs.push_back(CreOf(ref, std::string(ref) != "NOSUCH01", 0, 1, 1, 1, 0, plain, fill, 1));
        }
        inputs.push_back(CreOf("00SWDL01", true, 0xFFFF, 0, 0, 0, 0xFFFFFFFFu, plain, fill, 1));
        inputs.push_back(CreOf("00SWDL01", true, 1, 0x7FFF, 0x8000, 0xFFFF, 1, plain, fill, 1));
    }

    // The stackable clamp: the same counts on a stackable (maxStackable 2 and
    // 0xFFFF) and a non-stackable item, including the counts a CRE file has
    // as zero.
    for (const UseCountSet& set : kUseCountSets) {
        for (const ItemHeader& header : { plain, stack, extreme }) {
            inputs.push_back(CreOf("00SWDL01", true, 0, set.use[0], set.use[1], set.use[2], 0, header, 0x00, 1));
        }
    }

    // The dynamic flags and the header's lore: 0x1 when lore is 0, 0x8 when
    // 0x1 is clear, and the input's own bits kept.
    for (const uint32_t flags : { 0u, 1u, 2u, 8u, 0xFFFFFFFFu }) {
        for (const ItemHeader& header : { plain, lore }) {
            inputs.push_back(CreOf("00SWDL01", true, 0, 1, 1, 1, flags, header, 0xCD, 1));
        }
    }

    // The wear and the record's fields across the fill bytes.
    for (const uint16_t wear : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 0xFFFF } }) {
        for (const uint32_t flags : { 0u, 1u, 8u, 0xFFFFFFFFu }) {
            inputs.push_back(CreOf("00SWDL01", true, wear, 1, 1, 1, flags, plain, 0xFF, 1));
        }
    }

    // The MISC07 roll on the upper-cased id (and the lower/mixed spellings
    // that reach it after the MakeUpper).
    for (const char* ref : { "MISC07", "misc07", "MiSc07" }) {
        for (const uint16_t useCount1 : { uint16_t { 0 }, uint16_t { 3 } }) {
            for (const uint16_t useCount2 : { uint16_t { 0 }, uint16_t { 5 }, uint16_t { 0xFFFF } }) {
                for (const unsigned int seed : { 1u, 2u }) {
                    inputs.push_back(
                        CreOf(ref, true, 0, useCount1, useCount2, 1, 0, plain, 0x00, seed));
                }
            }
        }
    }
    for (const unsigned int seed : { 1u, 2u }) {
        inputs.push_back(CreOf("00RtAvE1", true, 0, 3, 5, 1, 0, plain, 0x00, seed));
        inputs.push_back(CreOf("00rtave1", true, 0, 0, 5, 1, 0, plain, 0x00, seed));
    }

    // The Lore/GetAbilityCount reads: 0, 1 and several abilities.
    for (const uint16_t abilityCount : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 3 }, uint16_t { 0xFFFF } }) {
        inputs.push_back(CreOf("00SWDL01", true, 0, 1, 1, 1, 0, Header(abilityCount, 1, 5), 0x00, 1));
    }

    struct RefChoice {
        const char* name;
        bool present;
    };
    const RefChoice refs[] = { { "", true }, { "00SWDL01", true }, { "00swdl01", true }, { "00CHAN01", true },
        { "MISC07", true }, { "misc07", true }, { "No_DrOp", true }, { "00RtAvE1", true }, { "00RIITM", true },
        { "NOSUCH01", false } };
    const uint16_t headers[] = { 0, 1, 3, 0xFFFF };
    const uint16_t maxStacks[] = { 1, 2, 0xFFFF };
    uint64_t state = ctx.seed ^ 0x4E7B60ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const int extra = ctx.iterations < 80 ? ctx.iterations : 80;
    for (int n = 0; n < extra; ++n) {
        const RefChoice& ref = refs[next() % (sizeof(refs) / sizeof(refs[0]))];
        const uint8_t fills[] = { 0x00, 0xCD, 0xFF };
        const ItemHeader header = Header(headers[next() % 4], maxStacks[next() % 3], headers[next() % 4]);
        inputs.push_back(CreOf(ref.name, ref.present, static_cast<uint16_t>(next()),
            static_cast<uint16_t>(next()), static_cast<uint16_t>(next() % 8 == 0 ? 0 : next()),
            static_cast<uint16_t>(next()), next(), header, fills[next() % 3], next()));
    }

    for (const CreInput& in : inputs) {
        RunCreCtor(ctx, f, in);
    }
}

// ---------------------------------------------------------------------------
// CItem::CItem(CResRef, WORD, WORD, WORD, int, DWORD) (0x4E7E90)

struct ParamInput {
    std::string resRef;
    bool present = true;
    uint16_t use[3] = { 1, 1, 1 };
    uint32_t wear = 0;
    uint32_t flags = 0;
    ItemHeader header;
    uint8_t fill = 0x00;
    unsigned int seed = 1;
};

std::string ParamText(const ParamInput& in)
{
    return "CItem(CResRef, WORD, WORD, WORD, int, DWORD) from " + Quoted(in.resRef)
        + (in.present ? "" : " (not in the key table)") + ", counts " + UseCounts(in.use) + ", wear "
        + Hex(in.wear) + ", flags " + Hex(in.flags) + ", header abilities "
        + std::to_string(in.header.abilityCount) + " maxStackable " + std::to_string(in.header.maxStackable)
        + " lore " + std::to_string(in.header.loreValue) + ", storage " + Hex(in.fill) + ", srand("
        + std::to_string(in.seed) + ")";
}

void RunParamCtor(CaseContext& ctx, const Fixture& f, const ParamInput& in)
{
    ctx.SetInputs(ParamText(in));
    const std::string lookup = LookupKey(in.resRef, true, in.present);
    const std::vector<uint8_t> image = ItmImage(in.header);

    Fields originalFields;
    int originalNext = 0;
    ctx.CallOriginal([&] {
        uint8_t* res = BuildOriginalResource(image);
        InstallOriginalLookup(f, lookup, res);
        uint8_t name[8];
        NameBytes(name, in.resRef);
        uint32_t words[2];
        std::memcpy(words, name, 8);
        uint8_t* dest = OriginalFillBlock(kItemSize, in.fill);
        OriginalSrand(in.seed);
        reinterpret_cast<ParamCtorFn>(kParamCtor)(dest, nullptr, words[0], words[1], in.use[0], in.use[1],
            in.use[2], in.wear, in.flags);
        originalNext = OriginalRand();
        originalFields = OriginalItemFields(f, dest, Address(res));
    });

    CResItem* res = BuildOursResource(image);
    InstallOursLookup(f, lookup, res);
    uint8_t name[8];
    NameBytes(name, in.resRef);
    const CResRef resRef(name);
    auto* destStorage = static_cast<uint8_t*>(::operator new(sizeof(CItem)));
    std::memset(destStorage, in.fill, sizeof(CItem));
    iwd2r_srand(in.seed);
    auto* dest = new (destStorage) CItem(resRef, in.use[0], in.use[1], in.use[2], static_cast<int>(in.wear),
        in.flags); // leaked: its destructor reaches g_pChitin's resources
    const int oursNext = iwd2r_rand();

    ctx.CountInputs(1);
    CompareNextRand(ctx, originalNext, oursNext);
    CompareFields(ctx, originalFields, OursItemFields(dest, res));
}

ParamInput ParamOf(const char* resRef, bool present, uint32_t useCount1, uint32_t useCount2, uint32_t useCount3,
    uint32_t wear, uint32_t flags, const ItemHeader& header, uint8_t fill, unsigned int seed)
{
    ParamInput in;
    in.resRef = resRef;
    in.present = present;
    in.use[0] = static_cast<uint16_t>(useCount1);
    in.use[1] = static_cast<uint16_t>(useCount2);
    in.use[2] = static_cast<uint16_t>(useCount3);
    in.wear = wear;
    in.flags = flags;
    in.header = header;
    in.fill = fill;
    in.seed = seed;
    return in;
}

// 0x4E7E90: the CRE constructor's pipeline with the resref, counts, wear and
// flags as arguments (the wear arg is an int the body truncates to WORD).
void ParamConstructor(CaseContext& ctx)
{
    GlobalsRestore restore;
    Fixture f = MakeFixture(ctx);

    const ItemHeader plain = Header(0, 1, 0);
    const ItemHeader lore = Header(1, 1, 5);
    const ItemHeader stack = Header(3, 2, 0);
    const ItemHeader extreme = Header(0xFFFF, 0xFFFF, 0xFFFF);

    std::vector<ParamInput> inputs;
    for (const uint8_t fill : { uint8_t { 0x00 }, uint8_t { 0xCD }, uint8_t { 0xFF } }) {
        for (const char* ref : { "", "00SWDL01", "00CHAN01", "MISC07", "no_drop", "NOSUCH01", "00RIITM" }) {
            inputs.push_back(ParamOf(ref, std::string(ref) != "NOSUCH01", 1, 1, 1, 0, 0, plain, fill, 1));
        }
        inputs.push_back(ParamOf("00SWDL01", true, 0, 0, 0, 0xFFFF, 0xFFFFFFFFu, extreme, fill, 1));
    }

    // The stackable clamp against a non-stackable item, and the counts' 16-bit
    // edges.
    for (const UseCountSet& set : kUseCountSets) {
        for (const ItemHeader& header : { plain, stack, extreme }) {
            inputs.push_back(ParamOf("00SWDL01", true, set.use[0], set.use[1], set.use[2], 0, 0, header, 0x00, 1));
        }
    }

    // The flags/lore bits and the wear arg (0, the WORD edge, and values the
    // int arg truncates).
    for (const uint32_t flags : { 0u, 1u, 2u, 8u, 0xFFFFFFFFu }) {
        for (const ItemHeader& header : { plain, lore }) {
            inputs.push_back(ParamOf("00SWDL01", true, 1, 1, 1, 0, flags, header, 0xCD, 1));
        }
    }
    for (const uint32_t wear : { 0u, 1u, 0xFFFFu, 0x10000u, 0x10001u, 0xFFFFFFFFu }) {
        for (const uint32_t flags : { 0u, 1u, 8u, 0xFFFFFFFFu }) {
            inputs.push_back(ParamOf("00SWDL01", true, 1, 1, 1, wear, flags, plain, 0xFF, 1));
        }
    }

    // The MISC07 roll and the 00RTAVE1 branch, as in 0x4E7B60 (the CResRef
    // argument always upper-cases, so no lowercase spelling can reach them).
    for (const char* ref : { "MISC07", "00RTAVE1" }) {
        for (const uint16_t useCount1 : { uint16_t { 0 }, uint16_t { 3 } }) {
            for (const uint16_t useCount2 : { uint16_t { 0 }, uint16_t { 5 }, uint16_t { 0xFFFF } }) {
                for (const unsigned int seed : { 1u, 2u }) {
                    inputs.push_back(ParamOf(ref, true, useCount1, useCount2, 1, 0, 0, plain, 0x00, seed));
                }
            }
        }
    }

    // The ability count the inlined GetAbilityCount copies.
    for (const uint16_t abilityCount : { uint16_t { 0 }, uint16_t { 1 }, uint16_t { 3 }, uint16_t { 0xFFFF } }) {
        inputs.push_back(ParamOf("00SWDL01", true, 1, 1, 1, 0, 0, Header(abilityCount, 1, 5), 0x00, 1));
    }

    struct RefChoice {
        const char* name;
        bool present;
    };
    const RefChoice refs[] = { { "", true }, { "00SWDL01", true }, { "00CHAN01", true }, { "MISC07", true },
        { "no_drop", true }, { "00RTAVE1", true }, { "00RIITM", true }, { "NOSUCH01", false } };
    const uint16_t headers[] = { 0, 1, 3, 0xFFFF };
    const uint16_t maxStacks[] = { 1, 2, 0xFFFF };
    uint64_t state = ctx.seed ^ 0x4E7E90ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const int extra = ctx.iterations < 80 ? ctx.iterations : 80;
    for (int n = 0; n < extra; ++n) {
        const RefChoice& ref = refs[next() % (sizeof(refs) / sizeof(refs[0]))];
        const uint8_t fills[] = { 0x00, 0xCD, 0xFF };
        const ItemHeader header = Header(headers[next() % 4], maxStacks[next() % 3], headers[next() % 4]);
        inputs.push_back(ParamOf(ref.name, ref.present, static_cast<uint16_t>(next()),
            static_cast<uint16_t>(next() % 8 == 0 ? 0 : next()), static_cast<uint16_t>(next()), next(), next(),
            header, fills[next() % 3], next()));
    }

    for (const ParamInput& in : inputs) {
        RunParamCtor(ctx, f, in);
    }
}

} // namespace

ORACLE_CASE("item_ctors/copy_ctor", CopyConstructor);
ORACLE_CASE("item_ctors/cre_ctor", CreConstructor);
ORACLE_CASE("item_ctors/param_ctor", ParamConstructor);
