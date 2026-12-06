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

#include <array>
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
// --- 0x71BC60 CGameSprite::RemoveSpecialAbility -----------------------------
// __thiscall, `ret 4` at 0x71BE76: (const CResRef& cResInnateSpell). The
// resref is copied to a CString, then the game's master song lookup (+0x4C08),
// shapeshifts (+0x4C10) and innate list (+0x4C00) are searched in that ladder
// order; a hit is searched again for the id it removes from the sprite's
// m_songs (+0x4AA0), m_shapeshifts (+0x4ABC) or m_innateSpells (+0x4A84)
// through CGameSpriteSpellList::Remove (0x725B50: begin at +4, end at +8,
// 0x10-byte entries shifted down past the match, +0x10 adjusted by the
// smaller of the two counts). The tail builds a CAbilityId with item type 1
// and the resref as its resource and calls CheckQuickLists (0x71ABA0) with
// change -1; with m_bGlobal (+0x4C52) set it runs the quick-button arrays
// (weapons +0x342C, spells +0x360C, 0x3C bytes each, count +0x18, ability
// +0x1A, m_bDisabled +0x3A), whose tail reads g_pBaldurChitin's active engine
// (+0x3C4) and the game group (+0x3884). A fake engine whose vtable answers
// anything and a zeroed game keep that tail to two reads on both sides.
constexpr uintptr_t kRemoveChitin = 0x8CF6DC;
constexpr size_t kRemoveObjectGameOffset = 0x1C54;
constexpr size_t kRemoveActiveEngineOffset = 0x3C4;
constexpr size_t kRemoveGameBlockSize = 0x4C20;
constexpr size_t kRemoveGameInnateOffset = 0x4C00;
constexpr size_t kRemoveGameSongsOffset = 0x4C08;
constexpr size_t kRemoveGameShapeshiftsOffset = 0x4C10;
constexpr size_t kRemoveSpriteInnateOffset = 0x4A84;
constexpr size_t kRemoveSpriteSongsOffset = 0x4AA0;
constexpr size_t kRemoveSpriteShapeshiftsOffset = 0x4ABC;
constexpr size_t kRemoveListField10Offset = 0x10;
constexpr size_t kRemoveGlobalOffset = 0x4C52;
constexpr size_t kRemoveQuickWeaponsOffset = 0x342C;
constexpr size_t kRemoveQuickSpellsOffset = 0x360C;
constexpr size_t kRemoveButtonSize = 0x3C;
constexpr size_t kRemoveField3D3AOffset = 0x3D3A;
constexpr size_t kRemoveMaxListEntries = 4;
constexpr size_t kRemoveListSize = 0x1C;

using RemoveSpecialAbilityFn = void(__fastcall*)(void* self, void* edx, const void* cResInnateSpell);
constexpr uintptr_t kRemoveSpecialAbility = 0x71BC60;

uint32_t AddressOf(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

template <class T>
T ReadAt(const uint8_t* at)
{
    T value;
    std::memcpy(&value, at, sizeof(T));
    return value;
}

// Every slot: GetSelectedCharacter is the only vtable call either side makes.
int __fastcall RemoveFakeSelectedCharacter(void*, void*)
{
    return 0x7FFF;
}

void* g_removeEngineVtable[0x40];

void* RemoveEngineVtable()
{
    static bool initialized = false;
    if (!initialized) {
        for (void*& slot : g_removeEngineVtable) {
            slot = reinterpret_cast<void*>(&RemoveFakeSelectedCharacter);
        }
        initialized = true;
    }
    return g_removeEngineVtable;
}

struct RemoveEntry {
    uint32_t id;
    uint32_t field4;
    uint32_t field8;
    uint32_t fieldC;
};

struct RemoveQuickButton {
    int16_t count = 0;
    int16_t itemType = -1;
    int16_t itemNum = -1;
    int16_t abilityNum = -1;
    CResRef res;
    uint8_t nClass = 0;
    uint8_t field1D = 0;
    int16_t field1E = 0;
};

struct RemoveInput {
    std::string label;
    std::vector<CResRef> gameInnate;
    std::vector<CResRef> gameSongs;
    std::vector<CResRef> gameShapeshifts;
    std::vector<RemoveEntry> spriteInnate;
    std::vector<RemoveEntry> spriteSongs;
    std::vector<RemoveEntry> spriteShapeshifts;
    CResRef query;
    bool global = false;
    std::array<RemoveQuickButton, 8> weapons {};
    std::array<RemoveQuickButton, 9> spells {};
};

struct RemoveFixture {
    uint8_t* originalSprite = nullptr;
    uint8_t* originalInnatePool = nullptr;
    uint8_t* originalSongsPool = nullptr;
    uint8_t* originalShapeshiftsPool = nullptr;
    uint8_t* originalGame = nullptr;
    CGameSprite* ours = nullptr;
    CInfGame* oursGame = nullptr;
};

RemoveFixture MakeRemoveFixture(CaseContext& ctx)
{
    RemoveFixture f;
    auto* spriteStorage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(spriteStorage, 0, sizeof(CGameSprite));
    f.ours = reinterpret_cast<CGameSprite*>(spriteStorage);
    new (&f.ours->m_innateSpells) CGameSpriteSpellList();
    new (&f.ours->m_songs) CGameSpriteSpellList();
    new (&f.ours->m_shapeshifts) CGameSpriteSpellList();

    auto* chitinStorage = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitinStorage, 0, sizeof(CBaldurChitin));
    auto* chitin = reinterpret_cast<CBaldurChitin*>(chitinStorage);
    auto* gameStorage = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(gameStorage, 0, sizeof(CInfGame));
    f.oursGame = reinterpret_cast<CInfGame*>(gameStorage);
    chitin->m_pObjectGame = f.oursGame;

    auto* engine = static_cast<uint8_t*>(::operator new(0x10));
    std::memset(engine, 0, 0x10);
    const uint32_t vtable = AddressOf(RemoveEngineVtable());
    const uint32_t enginePointer = AddressOf(engine);
    std::memcpy(engine, &vtable, 4);
    chitin->pActiveEngine = reinterpret_cast<CWarp*>(engine);

    g_pBaldurChitin = chitin;

    ctx.SetInputs("building both sides' sprites, game and g_pBaldurChitin");
    ctx.CallOriginal([&] {
        f.originalSprite = OriginalBlock(kSpriteBlockSize);
        f.originalInnatePool = OriginalBlock(kRemoveMaxListEntries * kEntrySize);
        f.originalSongsPool = OriginalBlock(kRemoveMaxListEntries * kEntrySize);
        f.originalShapeshiftsPool = OriginalBlock(kRemoveMaxListEntries * kEntrySize);
        f.originalGame = OriginalBlock(kRemoveGameBlockSize);
        uint8_t* originalChitin = OriginalBlock(kRemoveObjectGameOffset + 4);
        const uint32_t gamePointer = AddressOf(f.originalGame);
        std::memcpy(originalChitin + kRemoveObjectGameOffset, &gamePointer, 4);
        std::memcpy(originalChitin + kRemoveActiveEngineOffset, &enginePointer, 4);
        const uint32_t chitinPointer = AddressOf(originalChitin);
        std::memcpy(reinterpret_cast<void*>(kRemoveChitin), &chitinPointer, 4);
    });
    return f;
}

void FillOriginalRemoveList(uint8_t* list, uint8_t* pool, const std::vector<RemoveEntry>& entries)
{
    std::memset(list, 0, kRemoveListSize);
    std::memset(pool, 0, kRemoveMaxListEntries * kEntrySize);
    for (size_t i = 0; i < entries.size(); ++i) {
        std::memcpy(pool + i * kEntrySize, &entries[i], sizeof(RemoveEntry));
    }
    const uint32_t begin = AddressOf(pool);
    const uint32_t end = begin + static_cast<uint32_t>(entries.size() * kEntrySize);
    std::memcpy(list + kListBeginOffset, &begin, 4);
    std::memcpy(list + kListEndOffset, &end, 4);
}

void FillOurRemoveList(CGameSpriteSpellList* list, const std::vector<RemoveEntry>& entries)
{
    list->m_List.clear();
    for (const RemoveEntry& input : entries) {
        CGameSpriteSpellListEntry entry = {};
        entry.m_nID = input.id;
        entry.field_4 = input.field4;
        entry.field_8 = input.field8;
        entry.field_C = input.fieldC;
        list->m_List.push_back(entry);
    }
}

void SetOriginalGameList(uint8_t* game, size_t offset, const std::vector<CResRef>& resRefs)
{
    const uint32_t pointer = resRefs.empty() ? 0 : AddressOf(resRefs.data());
    const uint32_t count = static_cast<uint32_t>(resRefs.size());
    std::memcpy(game + offset, &pointer, 4);
    std::memcpy(game + offset + 4, &count, 4);
}

void SetOurGameList(CSpellResRefList& list, const std::vector<CResRef>& resRefs)
{
    list.m_pList = resRefs.empty() ? nullptr : const_cast<CResRef*>(resRefs.data());
    list.m_nCount = static_cast<UINT>(resRefs.size());
}

// The original's CButtonData as its constructor leaves it, then this input's
// fields: m_name +0x08 and m_launcherName +0x14 are -1, the ability's
// itemType/itemNum/abilityNum +0x1A/+0x1C/+0x1E are -1, its resource +0x20 is
// empty and field_10/field_14/field_18 +0x2A/+0x2E/+0x32 are -1.
void WriteOriginalQuickButton(uint8_t* at, const RemoveQuickButton& input)
{
    std::memset(at, 0, kRemoveButtonSize);
    const int32_t minusOne = -1;
    const int16_t zero = 0;
    std::memcpy(at + 0x08, &minusOne, 4);
    std::memcpy(at + 0x14, &minusOne, 4);
    std::memcpy(at + 0x18, &input.count, 2);
    std::memcpy(at + 0x1A, &input.itemType, 2);
    std::memcpy(at + 0x1C, &input.itemNum, 2);
    std::memcpy(at + 0x1E, &input.abilityNum, 2);
    std::memcpy(at + 0x20, input.res.GetResRef(), 8);
    std::memcpy(at + 0x28, &zero, 2);
    std::memcpy(at + 0x2A, &minusOne, 4);
    std::memcpy(at + 0x2E, &minusOne, 4);
    std::memcpy(at + 0x32, &minusOne, 4);
    at[0x36] = input.nClass;
    at[0x37] = input.field1D;
    std::memcpy(at + 0x38, &input.field1E, 2);
    at[0x3A] = 0;
    at[0x3B] = 1;
}

void WriteOurQuickButton(CButtonData& at, const RemoveQuickButton& input)
{
    CButtonData button;
    button.m_count = input.count;
    button.m_abilityId.m_itemType = input.itemType;
    button.m_abilityId.m_itemNum = input.itemNum;
    button.m_abilityId.m_abilityNum = input.abilityNum;
    button.m_abilityId.m_res = input.res;
    button.m_abilityId.m_nClass = input.nClass;
    button.m_abilityId.field_1D = input.field1D;
    button.m_abilityId.field_1E = input.field1E;
    at = button;
}

void ApplyOurRemoveInput(RemoveFixture& f, const RemoveInput& input)
{
    FillOurRemoveList(&f.ours->m_innateSpells, input.spriteInnate);
    FillOurRemoveList(&f.ours->m_songs, input.spriteSongs);
    FillOurRemoveList(&f.ours->m_shapeshifts, input.spriteShapeshifts);
    f.ours->m_bGlobal = input.global ? TRUE : FALSE;
    for (size_t i = 0; i < input.weapons.size(); ++i) {
        WriteOurQuickButton(f.ours->m_quickWeapons[i], input.weapons[i]);
    }
    for (size_t i = 0; i < input.spells.size(); ++i) {
        WriteOurQuickButton(f.ours->m_quickSpells[i], input.spells[i]);
    }
    SetOurGameList(f.oursGame->m_innateSpells, input.gameInnate);
    SetOurGameList(f.oursGame->m_songs, input.gameSongs);
    SetOurGameList(f.oursGame->m_shapeshifts, input.gameShapeshifts);
}

void ApplyOriginalRemoveInput(RemoveFixture& f, const RemoveInput& input)
{
    std::memset(f.originalSprite, 0, kSpriteBlockSize);
    FillOriginalRemoveList(f.originalSprite + kRemoveSpriteInnateOffset, f.originalInnatePool,
        input.spriteInnate);
    FillOriginalRemoveList(f.originalSprite + kRemoveSpriteSongsOffset, f.originalSongsPool, input.spriteSongs);
    FillOriginalRemoveList(f.originalSprite + kRemoveSpriteShapeshiftsOffset, f.originalShapeshiftsPool,
        input.spriteShapeshifts);
    if (input.global) {
        f.originalSprite[kRemoveGlobalOffset] = 1;
    }
    for (size_t i = 0; i < input.weapons.size(); ++i) {
        WriteOriginalQuickButton(f.originalSprite + kRemoveQuickWeaponsOffset + i * kRemoveButtonSize,
            input.weapons[i]);
    }
    for (size_t i = 0; i < input.spells.size(); ++i) {
        WriteOriginalQuickButton(f.originalSprite + kRemoveQuickSpellsOffset + i * kRemoveButtonSize,
            input.spells[i]);
    }
    SetOriginalGameList(f.originalGame, kRemoveGameInnateOffset, input.gameInnate);
    SetOriginalGameList(f.originalGame, kRemoveGameSongsOffset, input.gameSongs);
    SetOriginalGameList(f.originalGame, kRemoveGameShapeshiftsOffset, input.gameShapeshifts);
}

template <class T>
void CompareRemoveValue(CaseContext& ctx, const std::string& inputs, const std::string& what, const T& original,
    const T& ours)
{
    if (!(original == ours)) {
        ctx.SetInputs(inputs + ", " + what);
        oracle::Compare(ctx, original, ours);
    }
}

// The list's count, field_10 and every entry's four fields on both sides.
void CompareOriginalRemoveList(CaseContext& ctx, const uint8_t* originalList, const CGameSpriteSpellList& oursList,
    const std::string& name, const std::string& inputs)
{
    const uint32_t begin = ReadAt<uint32_t>(originalList + kListBeginOffset);
    const uint32_t end = ReadAt<uint32_t>(originalList + kListEndOffset);
    const size_t count = begin == 0 && end == 0 ? 0 : static_cast<size_t>(end - begin) / kEntrySize;

    CompareRemoveValue(ctx, inputs, name + " count", count, oursList.m_List.size());
    CompareRemoveValue(ctx, inputs, name + " field_10", ReadAt<uint32_t>(originalList + kRemoveListField10Offset),
        static_cast<uint32_t>(oursList.field_10));

    for (size_t i = 0; i < count; ++i) {
        RemoveEntry entry;
        std::memcpy(&entry, reinterpret_cast<const void*>(begin + i * kEntrySize), sizeof(entry));
        CGameSpriteSpellListEntry oursEntry = {};
        if (i < oursList.m_List.size()) {
            oursEntry = oursList.m_List[i];
        }
        const std::string prefix = name + " entry " + std::to_string(i) + " ";
        CompareRemoveValue(ctx, inputs, prefix + "id", entry.id, static_cast<uint32_t>(oursEntry.m_nID));
        CompareRemoveValue(ctx, inputs, prefix + "field_4", entry.field4,
            static_cast<uint32_t>(oursEntry.field_4));
        CompareRemoveValue(ctx, inputs, prefix + "field_8", entry.field8,
            static_cast<uint32_t>(oursEntry.field_8));
        CompareRemoveValue(ctx, inputs, prefix + "field_C", entry.fieldC,
            static_cast<uint32_t>(oursEntry.field_C));
    }
}

struct RemoveButtonView {
    int16_t count;
    int16_t itemType;
    int16_t itemNum;
    int16_t abilityNum;
    std::string res;
    uint8_t nClass;
    uint8_t field1D;
    int16_t field1E;
    uint8_t disabled;
};

RemoveButtonView OriginalButtonView(const uint8_t* at)
{
    RemoveButtonView view = {};
    view.count = ReadAt<int16_t>(at + 0x18);
    view.itemType = ReadAt<int16_t>(at + 0x1A);
    view.itemNum = ReadAt<int16_t>(at + 0x1C);
    view.abilityNum = ReadAt<int16_t>(at + 0x1E);
    view.res.assign(reinterpret_cast<const char*>(at + 0x20), 8);
    view.nClass = at[0x36];
    view.field1D = at[0x37];
    view.field1E = ReadAt<int16_t>(at + 0x38);
    view.disabled = at[0x3A];
    return view;
}

RemoveButtonView OurButtonView(const CButtonData& button)
{
    RemoveButtonView view = {};
    view.count = button.m_count;
    view.itemType = button.m_abilityId.m_itemType;
    view.itemNum = button.m_abilityId.m_itemNum;
    view.abilityNum = button.m_abilityId.m_abilityNum;
    view.res.assign(reinterpret_cast<const char*>(button.m_abilityId.m_res.GetResRef()), 8);
    view.nClass = button.m_abilityId.m_nClass;
    view.field1D = button.m_abilityId.field_1D;
    view.field1E = button.m_abilityId.field_1E;
    view.disabled = button.m_bDisabled;
    return view;
}

void CompareRemoveButton(CaseContext& ctx, const uint8_t* originalButton, const CButtonData& oursButton,
    const std::string& name, const std::string& inputs)
{
    const RemoveButtonView original = OriginalButtonView(originalButton);
    const RemoveButtonView ours = OurButtonView(oursButton);
    CompareRemoveValue(ctx, inputs, name + " count", original.count, ours.count);
    CompareRemoveValue(ctx, inputs, name + " disabled", original.disabled, ours.disabled);
    CompareRemoveValue(ctx, inputs, name + " item type", original.itemType, ours.itemType);
    CompareRemoveValue(ctx, inputs, name + " item number", original.itemNum, ours.itemNum);
    CompareRemoveValue(ctx, inputs, name + " ability number", original.abilityNum, ours.abilityNum);
    CompareRemoveValue(ctx, inputs, name + " resource", original.res, ours.res);
    CompareRemoveValue(ctx, inputs, name + " class", original.nClass, ours.nClass);
    CompareRemoveValue(ctx, inputs, name + " field_1D", original.field1D, ours.field1D);
    CompareRemoveValue(ctx, inputs, name + " field_1E", original.field1E, ours.field1E);
}

void CompareRemoveSpecialAbility(CaseContext& ctx, const RemoveFixture& f, const std::string& inputs)
{
    CompareOriginalRemoveList(ctx, f.originalSprite + kRemoveSpriteInnateOffset, f.ours->m_innateSpells,
        "innate", inputs);
    CompareOriginalRemoveList(ctx, f.originalSprite + kRemoveSpriteSongsOffset, f.ours->m_songs, "songs", inputs);
    CompareOriginalRemoveList(ctx, f.originalSprite + kRemoveSpriteShapeshiftsOffset, f.ours->m_shapeshifts,
        "shapeshifts", inputs);
    for (size_t i = 0; i < 8; ++i) {
        CompareRemoveButton(ctx, f.originalSprite + kRemoveQuickWeaponsOffset + i * kRemoveButtonSize,
            f.ours->m_quickWeapons[i], "quick weapon " + std::to_string(i), inputs);
    }
    for (size_t i = 0; i < 9; ++i) {
        CompareRemoveButton(ctx, f.originalSprite + kRemoveQuickSpellsOffset + i * kRemoveButtonSize,
            f.ours->m_quickSpells[i], "quick spell " + std::to_string(i), inputs);
    }
    for (size_t i = 0; i < 8; ++i) {
        CompareRemoveValue(ctx, inputs, "field_3D3A[" + std::to_string(i) + "]",
            static_cast<uint32_t>(f.originalSprite[kRemoveField3D3AOffset + i]),
            static_cast<uint32_t>(f.ours->field_3D3A[i]));
    }
}

void CheckRemoveSpecialAbility(CaseContext& ctx, RemoveFixture& f, const RemoveInput& input)
{
    ctx.SetInputs(input.label);
    ApplyOurRemoveInput(f, input);
    f.ours->RemoveSpecialAbility(input.query);
    ctx.CallOriginal([&] {
        ApplyOriginalRemoveInput(f, input);
        reinterpret_cast<RemoveSpecialAbilityFn>(kRemoveSpecialAbility)(f.originalSprite, nullptr, &input.query);
    });
    ctx.CountInputs(1);
    CompareRemoveSpecialAbility(ctx, f, ctx.Inputs());
}

RemoveInput MakeRemoveInput(const std::string& label, const CResRef& query,
    const std::vector<CResRef>& gameInnate, const std::vector<CResRef>& gameSongs,
    const std::vector<CResRef>& gameShapeshifts, const std::vector<RemoveEntry>& spriteInnate,
    const std::vector<RemoveEntry>& spriteSongs, const std::vector<RemoveEntry>& spriteShapeshifts)
{
    RemoveInput input;
    input.label = label;
    input.query = query;
    input.gameInnate = gameInnate;
    input.gameSongs = gameSongs;
    input.gameShapeshifts = gameShapeshifts;
    input.spriteInnate = spriteInnate;
    input.spriteSongs = spriteSongs;
    input.spriteShapeshifts = spriteShapeshifts;
    return input;
}

RemoveQuickButton MatchButton(const CResRef& res, int16_t count)
{
    RemoveQuickButton button;
    button.count = count;
    button.itemType = 1;
    button.res = res;
    return button;
}

void RemoveSpecialAbilityCase(CaseContext& ctx)
{
    OurChitinReset reset;
    RemoveFixture f = MakeRemoveFixture(ctx);

    const CResRef songRes("SPIN201");
    const CResRef shapeRes("SPIN301");
    const CResRef innateRes("SPIN401");
    const CResRef bothRes("SPIN999");
    const CResRef absentRes("SPIN000");
    const CResRef emptyRes;

    const std::vector<CResRef> gameInnate = { innateRes, bothRes, emptyRes };
    const std::vector<CResRef> gameSongs = { songRes, bothRes };
    const std::vector<CResRef> gameShapeshifts = { shapeRes, bothRes };

    const std::vector<RemoveEntry> innateEntries = { { 0, 10, 20, 30 }, { 1, 11, 21, 31 }, { 2, 12, 22, 32 } };
    const std::vector<RemoveEntry> songEntries = { { 0, 1, 2, 3 }, { 1, 4, 5, 6 } };
    const std::vector<RemoveEntry> shapeEntries = { { 0, 7, 8, 9 }, { 1, 10, 11, 12 } };
    const std::vector<RemoveEntry> noEntries;

    auto check = [&](const RemoveInput& input) { CheckRemoveSpecialAbility(ctx, f, input); };
    auto base = [&](const std::string& label, const CResRef& query) {
        return MakeRemoveInput(label, query, gameInnate, gameSongs, gameShapeshifts, innateEntries, songEntries,
            shapeEntries);
    };

    // The three arms alone: the id in that arm's game list and in the sprite
    // list is removed, the other two lists keep their entries.
    check(base("resref in the songs", songRes));
    check(base("resref in the shapeshifts", shapeRes));
    check(base("resref in the innate list", innateRes));

    // The ladder order: present in all three, the songs win; present in the
    // shapeshifts and innate, the shapeshifts win; the empty resref in the
    // innate list only (the empty entries in the other game lists do not
    // match because those lists have none).
    check(base("resref in all three game lists", bothRes));
    {
        RemoveInput input = MakeRemoveInput("resref in the shapeshifts and innate", bothRes, gameInnate,
            gameSongs, { bothRes }, innateEntries, noEntries, shapeEntries);
        check(input);
        RemoveInput innateOnly = MakeRemoveInput("resref in the innate list only", bothRes,
            { bothRes }, {}, {}, innateEntries, noEntries, noEntries);
        check(innateOnly);
    }
    check(base("the empty resref", emptyRes));

    // No match at all, and a match whose id the sprite list does not hold.
    check(base("resref in no game list", absentRes));
    {
        RemoveInput input = MakeRemoveInput("songs hit but the sprite has no such id", songRes, gameInnate,
            gameSongs, gameShapeshifts, innateEntries, { { 5, 1, 2, 3 } }, shapeEntries);
        check(input);
        // The songs hit stops the ladder, so the shapeshifts hit is not
        // reached even though its sprite id is there.
        RemoveInput ladder = MakeRemoveInput("songs hit without the id, shapeshifts hit with it", bothRes,
            gameInnate, gameSongs, { bothRes }, innateEntries, { { 5, 1, 2, 3 } }, shapeEntries);
        check(ladder);
    }

    // Empty and full sprite lists, a repeated id, and the fields around the
    // removed entry.
    {
        RemoveInput input = MakeRemoveInput("empty sprite lists", songRes, gameInnate, gameSongs,
            gameShapeshifts, noEntries, noEntries, noEntries);
        check(input);
        RemoveInput repeated = MakeRemoveInput("the id twice in the songs", songRes, gameInnate, gameSongs,
            gameShapeshifts, { { 0, 1, 2, 3 } }, { { 0, 4, 5, 6 }, { 0, 7, 8, 9 }, { 1, 10, 11, 12 } },
            { { 0, 13, 14, 15 } });
        check(repeated);
        RemoveInput full = MakeRemoveInput("four entries, the match in the middle", innateRes, gameInnate,
            gameSongs, gameShapeshifts, { { 3, 1, 2, 3 }, { 0, 4, 5, 6 }, { 2, 7, 8, 9 }, { 1, 10, 11, 12 } },
            songEntries, shapeEntries);
        check(full);
    }

    // The quick buttons: m_bGlobal set reaches the button arrays; a matching
    // quick weapon loses its one use (cleared), a quick spell is greyed out
    // with a count of 0, and a button that does not match is left alone.
    {
        RemoveInput plain = base("global, no matching button", songRes);
        plain.global = true;
        check(plain);

        RemoveInput input = base("global, a matching quick weapon with one use", songRes);
        input.global = true;
        input.weapons[0] = MatchButton(songRes, 1);
        check(input);

        RemoveInput twoUses = base("global, a matching quick weapon with two uses", songRes);
        twoUses.global = true;
        twoUses.weapons[0] = MatchButton(songRes, 2);
        check(twoUses);

        RemoveInput none = base("global, a matching quick weapon with no uses", songRes);
        none.global = true;
        none.weapons[3] = MatchButton(songRes, 0);
        check(none);

        RemoveInput twice = base("global, two matching quick weapons", songRes);
        twice.global = true;
        twice.weapons[0] = MatchButton(songRes, 1);
        twice.weapons[5] = MatchButton(songRes, 2);
        check(twice);

        RemoveInput spell = base("global, a matching quick spell with one use", songRes);
        spell.global = true;
        spell.spells[2] = MatchButton(songRes, 1);
        check(spell);

        RemoveInput spellTwo = base("global, a matching quick spell with two uses", songRes);
        spellTwo.global = true;
        spellTwo.spells[2] = MatchButton(songRes, 2);
        check(spellTwo);

        RemoveInput spellNone = base("global, a matching quick spell with no uses", songRes);
        spellNone.global = true;
        spellNone.spells[0] = MatchButton(songRes, 0);
        check(spellNone);

        RemoveInput spells = base("global, two matching quick spells", songRes);
        spells.global = true;
        spells.spells[2] = MatchButton(songRes, 1);
        spells.spells[8] = MatchButton(songRes, 2);
        check(spells);

        RemoveInput both = base("global, a matching weapon and spell", songRes);
        both.global = true;
        both.weapons[0] = MatchButton(songRes, 1);
        both.spells[2] = MatchButton(songRes, 1);
        check(both);

        RemoveInput other = base("global, the buttons hold another resref", shapeRes);
        other.global = true;
        other.weapons[0] = MatchButton(songRes, 1);
        other.spells[2] = MatchButton(songRes, 2);
        check(other);

        RemoveInput mixed = base("global, a matching and a different button", songRes);
        mixed.global = true;
        mixed.weapons[1] = MatchButton(songRes, 1);
        mixed.weapons[2] = MatchButton(absentRes, 3);
        {
            RemoveQuickButton otherType;
            otherType.count = 4;
            otherType.itemType = 2;
            mixed.weapons[4] = otherType;
        }
        mixed.spells[4] = MatchButton(songRes, 1);
        mixed.spells[5] = MatchButton(absentRes, 2);
        check(mixed);
    }

    // --iterations random inputs (400 at most) over the same fixtures.
    uint64_t state = ctx.seed ^ 0x71BC60ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const int randomInputs = ctx.iterations < 400 ? ctx.iterations : 400;
    const std::vector<CResRef> resPool = { songRes, shapeRes, innateRes, bothRes, absentRes, emptyRes };
    for (int i = 0; i < randomInputs; ++i) {
        RemoveInput input;
        input.label = "random input " + std::to_string(i);
        input.query = resPool[next() % resPool.size()];
        const size_t innateCount = next() % 4;
        for (size_t e = 0; e < innateCount; ++e) {
            input.gameInnate.push_back(resPool[next() % resPool.size()]);
        }
        const size_t songsCount = next() % 3;
        for (size_t e = 0; e < songsCount; ++e) {
            input.gameSongs.push_back(resPool[next() % resPool.size()]);
        }
        const size_t shapeshiftsCount = next() % 3;
        for (size_t e = 0; e < shapeshiftsCount; ++e) {
            input.gameShapeshifts.push_back(resPool[next() % resPool.size()]);
        }
        const size_t innateEntriesCount = next() % (kRemoveMaxListEntries + 1);
        for (size_t e = 0; e < innateEntriesCount; ++e) {
            input.spriteInnate.push_back(
                { next() % 4, next() % 100, next() % 100, next() % 100 });
        }
        const size_t songsEntriesCount = next() % (kRemoveMaxListEntries + 1);
        for (size_t e = 0; e < songsEntriesCount; ++e) {
            input.spriteSongs.push_back({ next() % 4, next() % 100, next() % 100, next() % 100 });
        }
        const size_t shapeshiftsEntriesCount = next() % (kRemoveMaxListEntries + 1);
        for (size_t e = 0; e < shapeshiftsEntriesCount; ++e) {
            input.spriteShapeshifts.push_back(
                { next() % 4, next() % 100, next() % 100, next() % 100 });
        }
        input.global = next() % 2 == 0;
        if (input.global) {
            for (size_t b = 0; b < input.weapons.size(); ++b) {
                if (next() % 3 == 0) {
                    input.weapons[b] = MatchButton(input.query, static_cast<int16_t>(next() % 3));
                } else if (next() % 3 == 0) {
                    input.weapons[b] = MatchButton(absentRes, static_cast<int16_t>(next() % 3));
                }
            }
            for (size_t b = 0; b < input.spells.size(); ++b) {
                if (next() % 3 == 0) {
                    input.spells[b] = MatchButton(input.query, static_cast<int16_t>(next() % 3));
                } else if (next() % 3 == 0) {
                    input.spells[b] = MatchButton(absentRes, static_cast<int16_t>(next() % 3));
                }
            }
        }
        check(input);
    }
}

} // namespace

ORACLE_CASE("spell_list-725E70", SpellListFind);
ORACLE_CASE("spell_list-727720", SpellListFindAvailableSpell);
ORACLE_CASE("spell_list-7256B0", SpellListHasDomainSpell);
ORACLE_CASE("spell_list/remove_special_ability", RemoveSpecialAbilityCase);
