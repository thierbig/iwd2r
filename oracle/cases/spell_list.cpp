// The sprite spell lists' searches, the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// CGameSpriteSpellList::Find (0x725E70) walks the id array (begin at +4,
// end at +8, stride 0x10: CGameSpriteSpellListEntry::m_nID is the entry's
// first dword) comparing each entry with *pnID, counting the entries it
// walked past into *pnIndex. __thiscall with two pointer arguments,
// `ret 8`, BOOLEAN in al. The original's list is a zeroed block from its
// operator new with only the two array bounds set over a second block of
// entries; ours is placement-new storage the case fills through the ported
// vector. The boolean and the index it leaves are compared.
//
// CGameSprite::sub_727720 (0x727720, find_available_spell) is __thiscall
// with `ret 0x10`: (const CResRef& resRef, BYTE& nClass, DWORD&
// nSpecialization, BYTE& nLevel), the BOOLEAN in al. It looks the resref up
// in the game's list, then scans the class spell lists (seven groups of
// 0x100 at sprite+0x4284: nine 0x1C lists each, begin at +4, end at +8,
// 0x10-byte entries with the id at +0 and field_8 at +8, m_nHighestLevel at
// group+0xFC) from the class's spellcaster index up, and then the domain
// lists (sprite+0x4984, m_nHighestLevel at +0x4A80). A level window from
// nLevel (0 or > 9: all nine levels, else only level nLevel - 1), the
// class's m_nHighestLevel cap, the found entry's field_8 (0 ends that
// level's scan without a result), and a nonzero nSpecialization input
// (skips the class lists) decide the outcome; a class match reports
// GetSpellcasterClass(index), the level and a specialization of 0; a domain
// match reports class 3 (cleric), the level and m_baseStats.m_specialization
// (+0x80C).
//
// The two sprites are laid out by the case: the original's is a zeroed block
// from its operator new (0x7FC95B) whose spell lists point at 0x10-byte
// entries in a second block (one fixed slot per list, so an input just
// rewrites the bounds); ours is zeroed CGameSprite storage with m_spells and
// m_domainSpells placement-constructed and filled through the ported
// vectors. The game is on both sides a zeroed block whose
// CSpellResRefList at CInfGame+0x4BF8 points at the same four CResRefs, and
// g_pBaldurChitin (the original's 0x8CF6DC and ours) reaches it through
// m_pObjectGame (+0x1C54); ours is reset to null when the case ends. The
// runner restores the original's .data before every case.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CAIObjectType.h"
#include "CBaldurChitin.h"
#include "CGameSprite.h"
#include "CGameSpriteSpells.h"
#include "CInfGame.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <new>
#include <string>
#include <utility>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

// CGameSpriteSpellList::Find(const UINT& nID, UINT& nIndex) (0x725E70):
// __thiscall, both arguments by reference, `ret 8`, BOOLEAN in al.
using FindFn = uint8_t(__fastcall*)(const void* self, void* edx, const uint32_t* nID, uint32_t* nIndex);
constexpr uintptr_t kFind = 0x725E70;

constexpr size_t kEntrySize = 0x10; // CGameSpriteSpellListEntry

// One list of ids and one query on each side: the boolean and the index.
void CheckFind(CaseContext& ctx, CGameSpriteSpellList* ours, const uint32_t* ids, int count, uint32_t query)
{
    std::string text = "ids [";
    for (int i = 0; i < count; ++i) {
        text += (i ? " " : "") + std::to_string(ids[i]);
    }
    ctx.SetInputs(text + "], Find(" + std::to_string(query) + ")");

    uint8_t originalFound = 0;
    uint32_t originalIndex = 0;
    ctx.CallOriginal([&] {
        auto* self = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(0x1C));
        std::memset(self, 0, 0x1C);
        auto* entries = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(kEntrySize * count));
        std::memset(entries, 0, kEntrySize * count);
        for (int i = 0; i < count; ++i) {
            std::memcpy(entries + i * kEntrySize, &ids[i], 4);
        }
        const uint32_t begin = reinterpret_cast<uint32_t>(entries);
        const uint32_t end = begin + static_cast<uint32_t>(kEntrySize * count);
        std::memcpy(self + 4, &begin, 4);
        std::memcpy(self + 8, &end, 4);
        originalFound = reinterpret_cast<FindFn>(kFind)(self, nullptr, &query, &originalIndex);
    });

    ours->m_List.clear();
    for (int i = 0; i < count; ++i) {
        CGameSpriteSpellListEntry entry = {};
        entry.m_nID = ids[i];
        ours->m_List.push_back(entry);
    }
    uint32_t oursIndex = 0;
    const uint8_t oursFound = ours->Find(query, oursIndex);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalFound, oursFound);
    const std::string inputs = ctx.Inputs();
    ctx.SetInputs(inputs + ", the index left behind");
    oracle::Compare(ctx, originalIndex, oursIndex);
    ctx.SetInputs(inputs);
}

// CGameSpriteSpellList::Find over empty, one- and three-entry lists with the
// query at the first, middle and last entry and past them.
void SpellListFind(CaseContext& ctx)
{
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSpriteSpellList)));
    std::memset(storage, 0, sizeof(CGameSpriteSpellList));
    auto* ours = new (storage) CGameSpriteSpellList();

    static const uint32_t kOne[] = { 100 };
    static const uint32_t kThree[] = { 100, 200, 300 };
    CheckFind(ctx, ours, kOne, 0, 999);
    for (const uint32_t query : { 100u, 999u }) {
        CheckFind(ctx, ours, kOne, 1, query);
    }
    for (const uint32_t query : { 100u, 200u, 300u, 999u }) {
        CheckFind(ctx, ours, kThree, 3, query);
    }
}

// --- the sprite and game fixtures of the spell-list lookups -----------------

// The original sprite's member offsets (CGameSprite.h's comments; the
// original inlines the list access, so these must be exact).
constexpr size_t kSpriteBlockSize = 0x7800;
constexpr size_t kSpellsOffset = 0x4284; // CGameSpriteSpells, seven 0x100 groups
constexpr size_t kDomainSpellsOffset = 0x4984; // CGameSpriteGroupedSpellList
constexpr size_t kSpecializationOffset = 0x80C; // m_baseStats.m_specialization
constexpr size_t kClassStride = 0x100;
constexpr size_t kLevelStride = 0x1C;
constexpr size_t kGroupHighestOffset = 0xFC;
constexpr size_t kListBeginOffset = 4; // the vector's begin inside the list
constexpr size_t kListEndOffset = 8;
constexpr size_t kEntryField8Offset = 8;

// One entry pool slot per list (7*9 class levels and 9 domain levels), each
// holding at most four entries.
constexpr UINT kNumClasses = CSPELLLIST_NUM_CLASSES;
constexpr UINT kMaxLevels = CSPELLLIST_MAX_LEVELS;
constexpr size_t kEntriesPerList = 4;
constexpr size_t kSlotSize = kEntrySize * kEntriesPerList;
constexpr size_t kClassLevels = kNumClasses * kMaxLevels;
constexpr size_t kPoolSize = (kClassLevels + kMaxLevels) * kSlotSize;

// g_pBaldurChitin (0x8CF6DC), CBaldurChitin::m_pObjectGame (+0x1C54) and
// CInfGame::m_spells (CInfGame.h).
constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kGameSpellsOffset = 0x4BF8;
constexpr size_t kGameBlockSize = 0x4C00;

struct Entry {
    uint32_t id;
    uint32_t field8;
};

// One grouped list: nine level lists and their m_nHighestLevel.
struct Group {
    uint32_t highest = 0;
    std::vector<Entry> levels[kMaxLevels];
};

struct SpriteSpells {
    Group classes[kNumClasses];
    Group domain;
    uint32_t specialization = 0;
};

// The game's CSpellResRefList contents: four resrefs, the query among them.
struct GameList {
    static constexpr UINT kCount = 4;
    CResRef entries[kCount];

    GameList()
    {
        const char* const names[kCount] = { "SPWI101", "SPWI202", "SPWI303", "SPWI404" };
        for (UINT i = 0; i < kCount; ++i) {
            std::memcpy(&entries[i], CResRef(names[i]).GetResRef(), RESREF_SIZE);
        }
    }
};

struct Fixture {
    uint8_t* originalSprite = nullptr;
    uint8_t* originalPool = nullptr;
    CGameSprite* ours = nullptr;
};

struct OurChitinReset {
    ~OurChitinReset() { g_pBaldurChitin = nullptr; }
};

// Both sides' sprites with the three spell-list members (ours) or their
// hand-laid-out counterparts (the original), and both g_pBaldurChitin
// pointing at a game whose CSpellResRefList holds game.
Fixture MakeFixture(CaseContext& ctx, const GameList& game)
{
    Fixture f;

    auto* spriteStorage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(spriteStorage, 0, sizeof(CGameSprite));
    f.ours = reinterpret_cast<CGameSprite*>(spriteStorage);
    new (&f.ours->m_spells) CGameSpriteSpells();
    new (&f.ours->m_domainSpells) CGameSpriteGroupedSpellList();

    auto* chitinStorage = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitinStorage, 0, sizeof(CBaldurChitin));
    auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage);
    auto* gameStorage = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(gameStorage, 0, sizeof(CInfGame));
    auto* oursGame = reinterpret_cast<CInfGame*>(gameStorage);
    oursGame->m_spells.m_pList = const_cast<CResRef*>(game.entries);
    oursGame->m_spells.m_nCount = GameList::kCount;
    chitin->m_pObjectGame = oursGame;
    g_pBaldurChitin = chitin;

    ctx.SetInputs("building both sides' sprites and g_pBaldurChitin");
    ctx.CallOriginal([&] {
        f.originalSprite = OriginalBlock(kSpriteBlockSize);
        f.originalPool = OriginalBlock(kPoolSize);

        uint8_t* originalGame = OriginalBlock(kGameBlockSize);
        const uint32_t listPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game.entries));
        const uint32_t listCount = GameList::kCount;
        std::memcpy(originalGame + kGameSpellsOffset, &listPointer, 4);
        std::memcpy(originalGame + kGameSpellsOffset + 4, &listCount, 4);

        uint8_t* originalChitin = OriginalBlock(kObjectGameOffset + 4);
        const uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalGame));
        std::memcpy(originalChitin + kObjectGameOffset, &gamePointer, 4);
        const uint32_t chitinPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalChitin));
        std::memcpy(reinterpret_cast<void*>(kBaldurChitin), &chitinPointer, 4);
    });

    return f;
}

// Fills one list on both sides: the original's bounds (begin at +4, end at
// +8) over the input's entries in a fixed pool slot, ours through the
// vector. An empty list gets begin == end, so it is scanned as empty.
void FillList(Fixture& f, uint8_t* originalList, size_t slot, const std::vector<Entry>& entries,
    CGameSpriteSpellList* oursList)
{
    uint8_t* at = f.originalPool + slot * kSlotSize;
    for (size_t i = 0; i < entries.size(); ++i) {
        uint8_t* entry = at + i * kEntrySize;
        std::memset(entry, 0, kEntrySize);
        std::memcpy(entry, &entries[i].id, 4);
        std::memcpy(entry + kEntryField8Offset, &entries[i].field8, 4);
    }
    const uint32_t begin = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(at));
    const uint32_t end = begin + static_cast<uint32_t>(entries.size() * kEntrySize);
    std::memcpy(originalList + kListBeginOffset, &begin, 4);
    std::memcpy(originalList + kListEndOffset, &end, 4);

    oursList->m_List.clear();
    for (const Entry& input : entries) {
        CGameSpriteSpellListEntry entry = {};
        entry.m_nID = input.id;
        entry.field_8 = input.field8;
        oursList->m_List.push_back(entry);
    }
}

// Sets every list of both sprites from spells.
void FillSpells(Fixture& f, const SpriteSpells& spells)
{
    for (UINT nClass = 0; nClass < kNumClasses; ++nClass) {
        const Group& group = spells.classes[nClass];
        const size_t groupOffset = kSpellsOffset + nClass * kClassStride;
        std::memcpy(f.originalSprite + groupOffset + kGroupHighestOffset, &group.highest, 4);
        f.ours->m_spells.m_spellsByClass[nClass].m_nHighestLevel = group.highest;
        for (UINT nLevel = 0; nLevel < kMaxLevels; ++nLevel) {
            FillList(f, f.originalSprite + groupOffset + nLevel * kLevelStride,
                nClass * kMaxLevels + nLevel, group.levels[nLevel],
                &f.ours->m_spells.m_spellsByClass[nClass].m_lists[nLevel]);
        }
    }

    std::memcpy(f.originalSprite + kDomainSpellsOffset + kGroupHighestOffset, &spells.domain.highest, 4);
    f.ours->m_domainSpells.m_nHighestLevel = spells.domain.highest;
    for (UINT nLevel = 0; nLevel < kMaxLevels; ++nLevel) {
        FillList(f, f.originalSprite + kDomainSpellsOffset + nLevel * kLevelStride, kClassLevels + nLevel,
            spells.domain.levels[nLevel], &f.ours->m_domainSpells.m_lists[nLevel]);
    }

    std::memcpy(f.originalSprite + kSpecializationOffset, &spells.specialization, 4);
    f.ours->m_baseStats.m_specialization = spells.specialization;
}

// --- 0x727720 CGameSprite::sub_727720 --------------------------------------

using FindAvailableSpellFn = uint8_t(__fastcall*)(const void* self, void* edx, const CResRef* resRef,
    uint8_t* nClass, uint32_t* nSpecialization, uint8_t* nLevel);
constexpr uintptr_t kFindAvailableSpell = 0x727720;

void CheckFindAvailableSpell(CaseContext& ctx, Fixture& f, const CResRef& query, const SpriteSpells& spells,
    uint8_t nClassInput, uint32_t nSpecializationInput, uint8_t nLevelInput, const std::string& label)
{
    ctx.SetInputs(label + ": nClass " + std::to_string(nClassInput) + ", specialization "
        + std::to_string(nSpecializationInput) + ", nLevel " + std::to_string(nLevelInput));
    FillSpells(f, spells);

    uint8_t originalClass = 0xAB;
    uint32_t originalSpecialization = 0xDEADBEEF;
    uint8_t originalLevel = 0xCD;
    uint8_t originalResult = 0;
    ctx.CallOriginal([&] {
        originalResult = reinterpret_cast<FindAvailableSpellFn>(kFindAvailableSpell)(f.originalSprite, nullptr,
            &query, &originalClass, &originalSpecialization, &originalLevel);
    });

    BYTE oursClass = 0xAB;
    DWORD oursSpecialization = 0xDEADBEEF;
    BYTE oursLevel = 0xCD;
    const BOOL oursResult = f.ours->sub_727720(query, oursClass, oursSpecialization, oursLevel);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, oursResult);
    const std::string inputs = ctx.Inputs();
    ctx.SetInputs(inputs + ", nClass");
    oracle::Compare(ctx, originalClass, static_cast<uint8_t>(oursClass));
    ctx.SetInputs(inputs + ", nSpecialization");
    oracle::Compare(ctx, originalSpecialization, static_cast<uint32_t>(oursSpecialization));
    ctx.SetInputs(inputs + ", nLevel");
    oracle::Compare(ctx, originalLevel, static_cast<uint8_t>(oursLevel));
    ctx.SetInputs(inputs);
}

void SpellListFindAvailableSpell(CaseContext& ctx)
{
    OurChitinReset reset;
    const GameList game;
    const CResRef query("SPWI202"); // game index 1
    const CResRef absent("SPWI999"); // not in the game's list
    Fixture f = MakeFixture(ctx, game);

    const uint32_t nID = 1;
    const uint32_t otherID = 3;
    const uint32_t specialization = 0x00030000;

    auto check = [&](const SpriteSpells& s, uint8_t nClassInput, uint32_t nSpecializationInput,
                     uint8_t nLevelInput, const std::string& label) {
        CheckFindAvailableSpell(ctx, f, query, s, nClassInput, nSpecializationInput, nLevelInput, label);
    };
    auto domainOnly = [&](uint32_t nLevel, uint32_t field8) {
        SpriteSpells s;
        s.domain.highest = kMaxLevels;
        s.domain.levels[nLevel].push_back({ nID, field8 });
        s.specialization = specialization;
        return s;
    };
    auto classOnly = [&](uint32_t nClass, uint32_t nLevel, uint32_t field8) {
        SpriteSpells s;
        s.classes[nClass].highest = kMaxLevels;
        s.classes[nClass].levels[nLevel].push_back({ nID, field8 });
        return s;
    };

    // The resref lookup: absent from the game's list, then present but in no
    // sprite list.
    CheckFindAvailableSpell(ctx, f, absent, SpriteSpells(), 0, 0, 0, "the resref absent from the game list");
    check(SpriteSpells(), 0, 0, 0, "present in the game list but in no sprite list");

    // A class match reports GetSpellcasterClass(index), the level and 0.
    for (uint32_t nClass = 0; nClass < kNumClasses; ++nClass) {
        check(classOnly(nClass, 2, 1), 0, 0, 0, "class " + std::to_string(nClass) + " level 2 field_8 1");
    }
    // The found entry's field_8: 0 ends the level's scan without a result, a
    // positive value reports; a later class still wins after a 0.
    check(classOnly(0, 2, 0), 0, 0, 0, "class 0 level 2 field_8 0");
    check(classOnly(0, 2, 2), 0, 0, 0, "class 0 level 2 field_8 2");
    {
        SpriteSpells s;
        s.classes[0].highest = kMaxLevels;
        s.classes[0].levels[2].push_back({ otherID, 1 });
        s.classes[0].levels[2].push_back({ nID, 1 });
        check(s, 0, 0, 0, "class 0 level 2 at entry index 1");
    }
    {
        SpriteSpells s;
        s.classes[1].highest = kMaxLevels;
        s.classes[1].levels[0].push_back({ nID, 0 });
        s.classes[4].highest = kMaxLevels;
        s.classes[4].levels[1].push_back({ nID, 1 });
        check(s, 0, 0, 0, "class 1 field_8 0, class 4 field_8 1");
    }
    {
        SpriteSpells s;
        s.classes[1].highest = kMaxLevels;
        s.classes[1].levels[0].push_back({ nID, 1 });
        s.classes[4].highest = kMaxLevels;
        s.classes[4].levels[1].push_back({ nID, 1 });
        check(s, 0, 0, 0, "classes 1 and 4 hold the id, index order wins");
    }

    // The class's m_nHighestLevel caps the level walk; nLevel limits it to one
    // level (nLevel - 1) or leaves all nine.
    {
        SpriteSpells s = classOnly(0, 4, 1);
        s.classes[0].highest = 4;
        check(s, 0, 0, 0, "class 0 level 4 above m_nHighestLevel 4");
    }
    {
        SpriteSpells s = classOnly(0, 4, 1);
        s.classes[0].highest = 5;
        check(s, 0, 0, 0, "class 0 level 4 at m_nHighestLevel 5");
    }
    {
        SpriteSpells s = classOnly(6, 8, 1);
        s.classes[6].highest = 9;
        check(s, 0, 0, 9, "class 6 level 8 with nLevel 9");
    }
    {
        SpriteSpells s = classOnly(6, 8, 1);
        s.classes[6].highest = 10;
        check(s, 0, 0, 10, "class 6 level 8 with nLevel 10 and m_nHighestLevel 10");
    }
    check(classOnly(0, 0, 1), 0, 0, 1, "class 0 level 0 with nLevel 1");
    check(classOnly(0, 4, 1), 0, 0, 4, "class 0 level 4 with nLevel 4 (level 3 only)");
    check(classOnly(0, 3, 1), 0, 0, 4, "class 0 level 3 with nLevel 4");
    check(classOnly(0, 2, 1), 0, 0, 8, "class 0 level 2 with nLevel 8");
    check(classOnly(0, 0, 1), 0, 0, 0, "class 0 level 0 with nLevel 0");

    // The class index start: nClass 1..11 goes through GetSpellcasterIndex
    // (only the seven spellcasting classes are valid there), 0 and 12+ start
    // at index 0.
    check(classOnly(0, 2, 1), 11, 0, 0, "class 0 match, start index from wizard");
    check(classOnly(6, 2, 1), 11, 0, 0, "class 6 match, start index from wizard");
    check(classOnly(6, 2, 1), 12, 0, 0, "class 6 match, nClass outside the class range");
    check(classOnly(6, 2, 1), 255, 0, 0, "class 6 match, nClass 255");
    check(classOnly(3, 2, 1), 3, 0, 0, "class 3 match, start index from cleric");
    check(classOnly(0, 2, 1), 3, 0, 0, "class 0 match below the cleric start index");
    check(classOnly(4, 2, 1), 8, 0, 0, "class 4 match at the ranger start index");
    check(classOnly(0, 2, 1), 0, 1, 0, "class match with a nonzero specialization input");

    // The domain lists: class 3 (cleric), the level, and
    // m_baseStats.m_specialization.
    check(domainOnly(0, 1), 0, 0, 0, "domain level 0 field_8 1");
    check(domainOnly(5, 1), 0, 0, 0, "domain level 5 field_8 1");
    check(domainOnly(8, 1), 0, 0, 9, "domain level 8 with nLevel 9");
    check(domainOnly(3, 0), 0, 0, 0, "domain level 3 field_8 0");
    {
        SpriteSpells s = domainOnly(4, 1);
        s.domain.levels[3].push_back({ nID, 0 });
        check(s, 0, 0, 0, "domain level 3 field_8 0 then level 4 field_8 1");
    }
    {
        SpriteSpells s = domainOnly(5, 1);
        s.domain.highest = 4;
        check(s, 0, 0, 0, "domain level 5 above m_nHighestLevel 4");
    }
    check(domainOnly(4, 1), 0, 0, 5, "domain level 4 with nLevel 5");
    check(domainOnly(4, 1), 0, 0, 4, "domain level 4 with nLevel 4 (level 3 only)");
    check(domainOnly(2, 1), 0, 1, 0, "domain match with a nonzero specialization input");
    {
        SpriteSpells s = domainOnly(0, 1);
        s.domain.levels[0].push_back({ otherID, 1 });
        std::swap(s.domain.levels[0][0], s.domain.levels[0][1]);
        check(s, 0, 0, 0, "domain level 0 at entry index 1");
    }
    {
        SpriteSpells s = domainOnly(0, 1);
        s.specialization = 0xFFFFFFFFu;
        check(s, 0, 0, 0, "domain match with m_baseStats.m_specialization all ones");
    }

    // The class lists come before the domain lists and a found class stops the
    // domain walk.
    {
        SpriteSpells s = domainOnly(0, 1);
        s.classes[2].highest = kMaxLevels;
        s.classes[2].levels[0].push_back({ nID, 1 });
        check(s, 0, 0, 0, "class 2 and domain level 0 both hold the id");
    }
    {
        SpriteSpells s = domainOnly(3, 1);
        s.classes[6].highest = kMaxLevels;
        s.classes[6].levels[2].push_back({ nID, 1 });
        check(s, 0, 0, 0, "class 6 level 2 and domain level 3 both hold the id");
    }
}

// --- 0x7256B0 CGameSprite::sub_7256B0 --------------------------------------
//
// CGameSprite::sub_7256B0 (0x7256B0, has_domain_spell) is __thiscall with
// `ret 0xc`: (const CResRef& resRef, const UINT& nLevel, BOOLEAN a3), the
// BOOLEAN in al. It finds the resref's id in the game's CSpellResRefList
// (CInfGame+0x4BF8, a POD m_pList of eight-byte CResRefs plus m_nCount) and
// then walks the sprite's domain spell lists. The level window is the
// original's known quirk: for nLevel < 9 the start level is nLevel and the
// end level is `nLevel - 1`, so levels 1..8 make the unsigned start >= end
// guard skip the loop and only nLevel 0 (end 0xFFFFFFFF) or nLevel >= 9
// (default window 0..9) iterate. The loop walks the domain lists at
// successive levels from the start level (the list pointer advances by
// 0x1C per iteration) and, when a3 == TRUE, checks that same level list's
// found entry field_8.
//
// This case keeps its own DomainSpell-prefixed fixture because, unlike the
// shared one above, it also fills the innate list (a fourth pool slot) to pin
// that the a3 check reads the found domain level's entry and not the innate
// list's. The original's sprite is a zeroed block from its operator new
// (0x7FC95B) whose spell lists point at 0x10-byte entries in a second block
// (one fixed slot per list, so an input just rewrites the bounds); ours is
// zeroed CGameSprite storage with m_spells, m_domainSpells and m_innateSpells
// placement-constructed and filled through the ported vectors. The game is on
// both sides a zeroed block whose CSpellResRefList at CInfGame+0x4BF8 points
// at the same four CResRefs, and g_pBaldurChitin (the original's 0x8CF6DC and
// ours) reaches it through m_pObjectGame (+0x1C54); ours is reset to null when
// the case ends. The runner restores the original's .data before every case.
// --- the 0x7256B0 case's fixture: the sprite, the game and the innate list --

// The original sprite's member offsets, the same layout as the shared fixture
// above (CGameSprite.h's comments; the original inlines the list access, so
// these must be exact); the entry pool adds the innate list's slot.
constexpr size_t kDomainSpellSpriteBlockSize = 0x7800;
constexpr size_t kDomainSpellSpellsOffset = 0x4284; // CGameSpriteSpells, seven 0x100 groups
constexpr size_t kDomainSpellDomainSpellsOffset = 0x4984; // CGameSpriteGroupedSpellList
constexpr size_t kDomainSpellInnateSpellsOffset = 0x4A84; // CGameSpriteSpellList
constexpr size_t kDomainSpellClassStride = 0x100;
constexpr size_t kDomainSpellLevelStride = 0x1C;
constexpr size_t kDomainSpellGroupHighestOffset = 0xFC;
constexpr size_t kDomainSpellListBeginOffset = 4; // the vector's begin inside the list
constexpr size_t kDomainSpellListEndOffset = 8;
constexpr size_t kDomainSpellEntryField8Offset = 8;

// One entry pool slot per list (7*9 class levels, 9 domain levels, the innate
// list), each holding at most four entries.
constexpr UINT kDomainSpellNumClasses = CSPELLLIST_NUM_CLASSES;
constexpr UINT kDomainSpellMaxLevels = CSPELLLIST_MAX_LEVELS;
constexpr size_t kDomainSpellEntriesPerList = 4;
constexpr size_t kDomainSpellSlotSize = kEntrySize * kDomainSpellEntriesPerList;
constexpr size_t kDomainSpellClassLevels = kDomainSpellNumClasses * kDomainSpellMaxLevels;
constexpr size_t kDomainSpellInnateSlot = kDomainSpellClassLevels + kDomainSpellMaxLevels;
constexpr size_t kDomainSpellPoolSize = (kDomainSpellInnateSlot + 1) * kDomainSpellSlotSize;

// g_pBaldurChitin (0x8CF6DC), CBaldurChitin::m_pObjectGame (+0x1C54) and
// CInfGame::m_spells (CInfGame.h).
constexpr uintptr_t kDomainSpellBaldurChitin = 0x8CF6DC;
constexpr size_t kDomainSpellObjectGameOffset = 0x1C54;
constexpr size_t kDomainSpellGameSpellsOffset = 0x4BF8;
constexpr size_t kDomainSpellGameBlockSize = 0x4C00;

struct DomainSpellEntry {
    uint32_t id;
    uint32_t field8;
};

// One grouped list: nine level lists and their m_nHighestLevel.
struct DomainSpellGroup {
    uint32_t highest = 0;
    std::vector<DomainSpellEntry> levels[kDomainSpellMaxLevels];
};

struct DomainSpellSpriteSpells {
    DomainSpellGroup classes[kDomainSpellNumClasses];
    DomainSpellGroup domain;
    std::vector<DomainSpellEntry> innate;
};

// The game's CSpellResRefList contents: four resrefs, the query among them.
struct DomainSpellGameList {
    static constexpr UINT kCount = 4;
    CResRef entries[kCount];

    DomainSpellGameList()
    {
        const char* const names[kCount] = { "SPWI101", "SPWI202", "SPWI303", "SPWI404" };
        for (UINT i = 0; i < kCount; ++i) {
            std::memcpy(&entries[i], CResRef(names[i]).GetResRef(), RESREF_SIZE);
        }
    }
};

struct DomainSpellFixture {
    uint8_t* originalSprite = nullptr;
    uint8_t* originalPool = nullptr;
    CGameSprite* ours = nullptr;
};

struct DomainSpellChitinReset {
    ~DomainSpellChitinReset() { g_pBaldurChitin = nullptr; }
};

// Both sides' sprites with the three spell-list members (ours) or their
// hand-laid-out counterparts (the original), and both g_pBaldurChitin
// pointing at a game whose CSpellResRefList holds game.
DomainSpellFixture MakeDomainSpellFixture(CaseContext& ctx, const DomainSpellGameList& game)
{
    DomainSpellFixture f;

    auto* spriteStorage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(spriteStorage, 0, sizeof(CGameSprite));
    f.ours = reinterpret_cast<CGameSprite*>(spriteStorage);
    new (&f.ours->m_spells) CGameSpriteSpells();
    new (&f.ours->m_domainSpells) CGameSpriteGroupedSpellList();
    new (&f.ours->m_innateSpells) CGameSpriteSpellList();

    auto* chitinStorage = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitinStorage, 0, sizeof(CBaldurChitin));
    auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage);
    auto* gameStorage = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(gameStorage, 0, sizeof(CInfGame));
    auto* oursGame = reinterpret_cast<CInfGame*>(gameStorage);
    oursGame->m_spells.m_pList = const_cast<CResRef*>(game.entries);
    oursGame->m_spells.m_nCount = DomainSpellGameList::kCount;
    chitin->m_pObjectGame = oursGame;
    g_pBaldurChitin = chitin;

    ctx.SetInputs("building both sides' sprites and g_pBaldurChitin");
    ctx.CallOriginal([&] {
        f.originalSprite = OriginalBlock(kDomainSpellSpriteBlockSize);
        f.originalPool = OriginalBlock(kDomainSpellPoolSize);

        uint8_t* originalGame = OriginalBlock(kDomainSpellGameBlockSize);
        const uint32_t listPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game.entries));
        const uint32_t listCount = DomainSpellGameList::kCount;
        std::memcpy(originalGame + kDomainSpellGameSpellsOffset, &listPointer, 4);
        std::memcpy(originalGame + kDomainSpellGameSpellsOffset + 4, &listCount, 4);

        uint8_t* originalChitin = OriginalBlock(kDomainSpellObjectGameOffset + 4);
        const uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalGame));
        std::memcpy(originalChitin + kDomainSpellObjectGameOffset, &gamePointer, 4);
        const uint32_t chitinPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(originalChitin));
        std::memcpy(reinterpret_cast<void*>(kDomainSpellBaldurChitin), &chitinPointer, 4);
    });

    return f;
}

// Fills one list on both sides: the original's bounds (begin at +4, end at
// +8) over the input's entries in a fixed pool slot, ours through the
// vector. An empty list gets begin == end, so it is scanned as empty.
void FillDomainSpellList(DomainSpellFixture& f, uint8_t* originalList, size_t slot,
    const std::vector<DomainSpellEntry>& entries, CGameSpriteSpellList* oursList)
{
    uint8_t* at = f.originalPool + slot * kDomainSpellSlotSize;
    for (size_t i = 0; i < entries.size(); ++i) {
        uint8_t* entry = at + i * kEntrySize;
        std::memset(entry, 0, kEntrySize);
        std::memcpy(entry, &entries[i].id, 4);
        std::memcpy(entry + kDomainSpellEntryField8Offset, &entries[i].field8, 4);
    }
    const uint32_t begin = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(at));
    const uint32_t end = begin + static_cast<uint32_t>(entries.size() * kEntrySize);
    std::memcpy(originalList + kDomainSpellListBeginOffset, &begin, 4);
    std::memcpy(originalList + kDomainSpellListEndOffset, &end, 4);

    oursList->m_List.clear();
    for (const DomainSpellEntry& input : entries) {
        CGameSpriteSpellListEntry entry = {};
        entry.m_nID = input.id;
        entry.field_8 = input.field8;
        oursList->m_List.push_back(entry);
    }
}

// Sets every list of both sprites from spells.
void FillDomainSpellSpells(DomainSpellFixture& f, const DomainSpellSpriteSpells& spells)
{
    for (UINT nClass = 0; nClass < kDomainSpellNumClasses; ++nClass) {
        const DomainSpellGroup& group = spells.classes[nClass];
        const size_t groupOffset = kDomainSpellSpellsOffset + nClass * kDomainSpellClassStride;
        std::memcpy(f.originalSprite + groupOffset + kDomainSpellGroupHighestOffset, &group.highest, 4);
        f.ours->m_spells.m_spellsByClass[nClass].m_nHighestLevel = group.highest;
        for (UINT nLevel = 0; nLevel < kDomainSpellMaxLevels; ++nLevel) {
            FillDomainSpellList(f, f.originalSprite + groupOffset + nLevel * kDomainSpellLevelStride,
                nClass * kDomainSpellMaxLevels + nLevel, group.levels[nLevel],
                &f.ours->m_spells.m_spellsByClass[nClass].m_lists[nLevel]);
        }
    }

    std::memcpy(f.originalSprite + kDomainSpellDomainSpellsOffset + kDomainSpellGroupHighestOffset,
        &spells.domain.highest, 4);
    f.ours->m_domainSpells.m_nHighestLevel = spells.domain.highest;
    for (UINT nLevel = 0; nLevel < kDomainSpellMaxLevels; ++nLevel) {
        FillDomainSpellList(f,
            f.originalSprite + kDomainSpellDomainSpellsOffset + nLevel * kDomainSpellLevelStride,
            kDomainSpellClassLevels + nLevel, spells.domain.levels[nLevel],
            &f.ours->m_domainSpells.m_lists[nLevel]);
    }

    FillDomainSpellList(f, f.originalSprite + kDomainSpellInnateSpellsOffset, kDomainSpellInnateSlot,
        spells.innate, &f.ours->m_innateSpells);
}

using HasDomainSpellFn = uint8_t(__fastcall*)(const void* self, void* edx, const CResRef* resRef,
    const uint32_t* nLevel, uint8_t a3);
constexpr uintptr_t kHasDomainSpell = 0x7256B0;

void CheckHasDomainSpell(CaseContext& ctx, DomainSpellFixture& f, const CResRef& query,
    const DomainSpellSpriteSpells& spells, uint32_t nLevel, uint8_t a3, const std::string& label)
{
    ctx.SetInputs("has_domain_spell(nLevel " + std::to_string(nLevel) + ", a3 " + std::to_string(a3) + ", "
        + label + ")");
    FillDomainSpellSpells(f, spells);

    uint8_t originalResult = 0;
    ctx.CallOriginal([&] {
        originalResult = reinterpret_cast<HasDomainSpellFn>(kHasDomainSpell)(f.originalSprite, nullptr, &query,
            &nLevel, a3);
    });
    const BOOLEAN oursResult = f.ours->sub_7256B0(query, nLevel, a3);

    ctx.CountInputs(1);
    oracle::Compare(ctx, originalResult, oursResult);
}

// The quirk inputs the original's level window allows: nLevel 0 only in the
// found-at-level-0 form (any other nLevel 0 loops 0..0xFFFFFFFF), nLevel 1..8
// never enters the loop, nLevel 9 and above sweep levels 0..8.
//
// FINDING, fixed: the original walks the domain lists at successive levels
// from the start level (0x725727-0x725730 builds the first level's list as
// this+0x4988+0x1C*start, and the loop tail at 0x725818-0x725822 does
// `add $0x1c, %esi` before comparing the running level to the end level; the
// decompile shows the same `piVar4 += 7` dwords) and, for a3 == TRUE, checks
// the found domain level entry's field_8 (0x7257b6-0x725815, the
// CGameSpriteSpellList::Get inlined on that same level's list). Before the
// fix the body searched only the start level on every iteration and read
// m_innateSpells.CheckF8, so 12 of the 27 inputs failed on the rig; the
// inputs that put the id at a level other than the start level (nLevel 9
// with the id at domain level 3, 5 or 8, and nLevel 10, 11, 100 and
// 0xFFFFFFFF with the id at level 2), or that give the domain and innate
// entries different field_8, are the ones that pin the two shapes.
void SpellListHasDomainSpell(CaseContext& ctx)
{
    DomainSpellChitinReset reset;
    const DomainSpellGameList game;
    const CResRef query("SPWI101"); // game index 0
    DomainSpellFixture f = MakeDomainSpellFixture(ctx, game);

    const uint32_t nID = 0;
    const uint32_t otherID = 2;

    // The original's window: nLevel 9 and above sweeps levels 0..8.
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ nID, 1 });
        CheckHasDomainSpell(ctx, f, query, s, 9, FALSE, "the id at domain level 0");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ otherID, 1 });
        s.domain.levels[3].push_back({ nID, 1 });
        CheckHasDomainSpell(ctx, f, query, s, 9, FALSE,
            "the id at domain level 3 only (the original's successive-level walk)");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[5].push_back({ nID, 0 });
        CheckHasDomainSpell(ctx, f, query, s, 9, FALSE, "the id at domain level 5 only, field_8 0");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[8].push_back({ nID, 0 });
        CheckHasDomainSpell(ctx, f, query, s, 9, FALSE, "the id at domain level 8 only, field_8 0");
    }
    {
        DomainSpellSpriteSpells s;
        CheckHasDomainSpell(ctx, f, query, s, 9, FALSE, "absent from the sprite's lists");
    }
    for (uint32_t nLevel = 10; nLevel <= 11; ++nLevel) {
        DomainSpellSpriteSpells s;
        s.domain.levels[2].push_back({ nID, 1 });
        CheckHasDomainSpell(ctx, f, query, s, nLevel, FALSE, "nLevel above the nine levels");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[2].push_back({ nID, 1 });
        CheckHasDomainSpell(ctx, f, query, s, 100, FALSE, "nLevel 100");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[2].push_back({ nID, 1 });
        CheckHasDomainSpell(ctx, f, query, s, 0xFFFFFFFFu, FALSE, "nLevel 0xFFFFFFFF");
    }

    // Levels 1..8: the original's nLevel - 1 end level makes the loop body
    // unreachable, so the result is FALSE whatever the lists hold.
    for (uint32_t nLevel = 1; nLevel < kDomainSpellMaxLevels; ++nLevel) {
        DomainSpellSpriteSpells s;
        s.domain.levels[nLevel].push_back({ nID, 1 });
        CheckHasDomainSpell(ctx, f, query, s, nLevel, FALSE, "the id at the start level, unreachable window");
    }

    // nLevel 0: only the found-at-level-0 form terminates (the end level
    // wraps to 0xFFFFFFFF); a3 FALSE skips the field_8 check.
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ nID, 0 });
        CheckHasDomainSpell(ctx, f, query, s, 0, FALSE, "the id at domain level 0, field_8 0");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ nID, 7 });
        CheckHasDomainSpell(ctx, f, query, s, 0, FALSE, "the id at domain level 0, field_8 7");
    }

    // a3 is compared with TRUE, so only 1 checks field_8; 2 and 0 do not.
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ nID, 0 });
        CheckHasDomainSpell(ctx, f, query, s, 9, 2, "a3 2 with field_8 0");
    }

    // a3 TRUE: both read the found domain level entry's field_8; the innate
    // list holds the same id at the same index to show it is not the source.
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ nID, 1 });
        s.innate.push_back({ nID, 1 });
        CheckHasDomainSpell(ctx, f, query, s, 9, TRUE, "domain and innate field_8 1");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ nID, 0 });
        s.innate.push_back({ nID, 0 });
        CheckHasDomainSpell(ctx, f, query, s, 9, TRUE, "domain and innate field_8 0");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ nID, 1 });
        s.innate.push_back({ nID, 0 });
        CheckHasDomainSpell(ctx, f, query, s, 9, TRUE, "domain field_8 1, innate field_8 0");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ nID, 0 });
        s.innate.push_back({ nID, 1 });
        CheckHasDomainSpell(ctx, f, query, s, 9, TRUE, "domain field_8 0, innate field_8 1");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[2].push_back({ nID, 1 });
        s.innate.push_back({ nID, 0 });
        CheckHasDomainSpell(ctx, f, query, s, 9, TRUE, "the id at domain level 2 only, innate field_8 0");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ otherID, 1 });
        s.domain.levels[0].push_back({ nID, 1 });
        s.innate.push_back({ otherID, 0 });
        s.innate.push_back({ nID, 0 });
        CheckHasDomainSpell(ctx, f, query, s, 9, TRUE, "domain level 0 index 1 field_8 1, innate index 0/1");
    }
    {
        DomainSpellSpriteSpells s;
        s.domain.levels[0].push_back({ otherID, 1 });
        s.domain.levels[0].push_back({ nID, 0 });
        s.innate.push_back({ otherID, 0 });
        s.innate.push_back({ nID, 1 });
        CheckHasDomainSpell(ctx, f, query, s, 9, TRUE, "domain index 1 field_8 0, innate index 1 field_8 1");
    }
}
} // namespace

ORACLE_CASE("spell_list-725E70", SpellListFind);
ORACLE_CASE("spell_list-727720", SpellListFindAvailableSpell);
ORACLE_CASE("spell_list-7256B0", SpellListHasDomainSpell);
