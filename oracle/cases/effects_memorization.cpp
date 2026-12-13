// The two spell-memorization effect bodies, the original's against ours:
// CGameEffectSpellMemorizationMage::ApplyEffect (opcode 42, 0x4B1960) and
// CGameEffectSpellMemoizationCleric::ApplyEffect (opcode 62, 0x4B41A0).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixtures. Both bodies read three things: the sprite's AI type (the virtual
// GetAIType, vtable +0x10, whose CGameSprite member is +0x20 and whose
// CAIObjectType::m_nClassMask is +0x18), the sprite's *derived stats* grouped
// spell list through CDerivedStats::sub_447B00, and the game's spell table.
// The exe's 0x4B1960 prologue proves the shape (0x4B1981 calls [eax+0x10] on
// the sprite, 0x4B198b is `lea ecx,[esi+0x920]` for the 0x447B00 call at
// 0x4B199a; 447B00 itself is `lea eax,[esi+edi+0x5ac]` with the class index
// shifted left 8, and 0x5ca5d0 maps the class byte to that index). 0x4B41A0
// has the same prologue. The write side is CGameSprite::AddKnownSpell
// (0x724930), which finds the resref in the game's CSpellResRefList
// (CInfGame+0x4BF8: {CResRef* m_pList at +0, UINT m_nCount at +4}, found by
// 0x5ca160), then calls CGameSpriteSpellList::Add (0x725950) on
// sprite+0x4284+index*0x100+level*0x1C and raises the group's
// m_nHighestLevel (+0xFC) inline.
//
// CDerivedStats::sub_447B00 is called once, before the class checks, with the
// first class of the body (BARD for opcode 42, CLERIC for opcode 62); every
// class block walks the list it returns. The blocks after the first do not
// walk that list's contents: each assigns the sprite's *own* grouped list for
// its class over it (0x444D10's destination is the referenced list, and
// 0x7E78DE destroys the temporary the assignment uses) before walking, so a
// later block walks a copy of the sprite's spellbook for that class and
// leaves the derived-stats list overwritten. The old port read the
// decompile's "the result is unused" note as a dead copy; the cases pin the
// overwrite and the earlier body failed 13 of 14 mage inputs on it.
//
// The fixtures put different entries in each class's derived group so the
// single sub_447B00 result is observable, and pre-fill the sprite's own
// grouped lists to show the per-block overwrite.
//
// The original's sprite is a zeroed 0x7800 block from its operator new
// (0x7FC95B) with a fake vtable whose GetAIType slot answers sprite+0x20; its
// derived-stats groups live at +0x920+0x5AC+index*0x100, its own spell groups
// at +0x4284+index*0x100. Every level list's vector (begin +4, end +8,
// capacity +0xC) is hand-filled over a per-list buffer of eight entries
// allocated through the same operator new, so a push_back that stays inside
// the capacity never reallocates (every input stays under it); entry field_10
// is +0x10, the group's m_nHighestLevel +0xFC and the entry stride 0x10
// with the id at +0 and the memorised/served totals at +4/+8. Ours is zeroed
// CGameSprite storage with m_spells and m_derivedStats placement-constructed
// and filled through the ported vectors. The game is on both sides a block
// whose CSpellResRefList at CInfGame+0x4BF8 points at the same eight
// CResRefs, and g_pBaldurChitin (the original's 0x8CF6DC and ours) reaches it
// through m_pObjectGame (+0x1C54); ours is restored when the case ends. The
// runner restores the original's .data before every case.
//
// The effect object on both sides is a zeroed block with only the fields the
// bodies read set: m_effectAmount (+0x18), m_dwFlags (the per-level bit mask,
// +0x1C) and m_done (+0x110, which the bodies do not touch). Compared per
// input: the return, m_done, and every one of the seven read groups and seven
// target groups field by field (highest level, every level list's entries and
// field_10).
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CAIObjectType.h"
#include "CBaldurChitin.h"
#include "CDerivedStats.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CGameSpriteSpells.h"
#include "CInfGame.h"
#include "CResRef.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/registry.h"

#include <cstdint>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(
        reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

uint32_t Address(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

template <class T>
void Put(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(T));
}

template <class T>
T Get(const uint8_t* at)
{
    T value;
    std::memcpy(&value, at, sizeof(T));
    return value;
}

constexpr uintptr_t kBaldurChitinGlobal = 0x8CF6DC;
constexpr size_t kObjectGameOffset = 0x1C54;
constexpr size_t kChitinBlockSize = 0x1C58;
constexpr size_t kGameBlockSize = 0x4C00;
constexpr size_t kGameSpellsOffset = 0x4BF8; // CInfGame::m_spells
constexpr size_t kSpriteBlockSize = 0x7800;
constexpr size_t kSpriteAITypeOffset = 0x20; // CGameObject::m_typeAI
constexpr size_t kAIClassMaskOffset = 0x18; // CAIObjectType::m_nClassMask
constexpr size_t kSpriteDerivedStatsOffset = 0x920;
constexpr size_t kDerivedSpellsOffset = 0x5AC; // CDerivedStats::m_spells
constexpr size_t kSpriteSpellsOffset = 0x4284; // CGameSprite::m_spells
constexpr size_t kGroupStride = 0x100;
constexpr size_t kLevelStride = 0x1C;
constexpr size_t kGroupHighestOffset = 0xFC;
constexpr size_t kListBeginOffset = 4;
constexpr size_t kListEndOffset = 8;
constexpr size_t kListCapacityOffset = 0xC;
constexpr size_t kListField10Offset = 0x10;
constexpr size_t kEntrySize = 0x10;
constexpr size_t kEntriesPerList = 8;
constexpr size_t kEffectAmountOffset = 0x18;
constexpr size_t kEffectDWFlagsOffset = 0x1C;
constexpr size_t kEffectDoneOffset = 0x110;
constexpr size_t kEffectBlockSize = 0x190;

constexpr UINT kNumClasses = CSPELLLIST_NUM_CLASSES; // 7
constexpr UINT kMaxLevels = CSPELLLIST_MAX_LEVELS; // 9
constexpr UINT kReadSet = 0; // CDerivedStats::m_spells
constexpr UINT kTargetSet = 1; // CGameSprite::m_spells
constexpr UINT kListSets = 2;

constexpr uintptr_t kMageApply = 0x4B1960;
constexpr uintptr_t kClericApply = 0x4B41A0;

// __thiscall in the exe: ecx is the effect, the sprite is the one stack
// argument and the callee pops it (`ret 4`), so __fastcall with the unused
// edx spells the same call.
using ApplyFn = int32_t(__fastcall*)(void* self, void* edx, void* sprite);

const size_t kVtableSlots = 0x80 / 4;
const size_t kVtableGetAIType = 0x10;

uintptr_t __fastcall NeutralStub(const void*, void*) { return 0; }

void* __fastcall OriginalAITypeStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + kSpriteAITypeOffset;
}

size_t g_oursAITypeOffset = 0;

void* __fastcall OursAITypeStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + g_oursAITypeOffset;
}

void* g_originalSpriteVtable[kVtableSlots];
void* g_oursSpriteVtable[kVtableSlots];

void BuildVtables()
{
    for (size_t slot = 0; slot < kVtableSlots; ++slot) {
        g_originalSpriteVtable[slot] = reinterpret_cast<void*>(&NeutralStub);
        g_oursSpriteVtable[slot] = reinterpret_cast<void*>(&NeutralStub);
    }
    g_originalSpriteVtable[kVtableGetAIType / 4] = reinterpret_cast<void*>(&OriginalAITypeStub);
    g_oursSpriteVtable[kVtableGetAIType / 4] = reinterpret_cast<void*>(&OursAITypeStub);
}

const char* const kClassNames[kNumClasses] = {
    "bard", "cleric", "druid", "paladin", "ranger", "sorcerer", "wizard"
};

// One spell-list entry as the case feeds it: the id (an index into the game's
// spell table) and the two counters the bodies read and AddKnownSpell adds to.
struct EntryInput {
    uint32_t id = 0;
    uint32_t field4 = 0;
    uint32_t field8 = 0;
    uint32_t fieldC = 0;
};

struct LevelInput {
    std::vector<EntryInput> entries;
    uint32_t field10 = 0;
};

struct GroupInput {
    uint32_t highest = 0;
    LevelInput levels[kMaxLevels];
};

struct SpellListsInput {
    GroupInput classes[kNumClasses];
};

struct EffectInput {
    SpellListsInput read;
    SpellListsInput target;
    uint32_t amount = 0;
    uint32_t dwFlags = 0;
    uint32_t done = 0;
    uint32_t classMask = 0;
};

EntryInput ReadEntry(uint32_t id, uint32_t field4)
{
    EntryInput entry;
    entry.id = id;
    entry.field4 = field4;
    return entry;
}

EntryInput TargetEntry(uint32_t id, uint32_t field4, uint32_t field8,
    uint32_t fieldC)
{
    EntryInput entry;
    entry.id = id;
    entry.field4 = field4;
    entry.field8 = field8;
    entry.fieldC = fieldC;
    return entry;
}

// The game's CSpellResRefList contents: eight resrefs so every id an input
// can name has a table entry (an out-of-range id trips the exe's assert).
constexpr UINT kGameSpellCount = 8;

struct SpellTable {
    CResRef entries[kGameSpellCount];

    SpellTable()
    {
        const char* const names[kGameSpellCount] = { "SPWI101", "SPWI202", "SPWI303",
            "SPWI404", "SPWI505", "SPWI606",
            "SPWI707", "SPWI808" };
        for (UINT i = 0; i < kGameSpellCount; ++i) {
            std::memcpy(&entries[i], CResRef(names[i]).GetResRef(), RESREF_SIZE);
        }
    }
};

struct Fixture {
    uint8_t* originalSprite = nullptr;
    uint8_t* originalGame = nullptr;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalEffect = nullptr;
    // One entry buffer per list: level data lives outside the sprite block so
    // AddKnownSpell's push_back stays inside the vector's capacity.
    uint8_t* originalBuffers[kListSets][kNumClasses][kMaxLevels] = {};
    CGameSprite* ours = nullptr;
    CInfGame* oursGame = nullptr;
    CBaldurChitin* oursChitin = nullptr;
    CGameEffect* oursEffect = nullptr;
};

struct GlobalsRestore {
    CBaldurChitin* baldurChitin = g_pBaldurChitin;
    ~GlobalsRestore() { g_pBaldurChitin = baldurChitin; }
};

uint8_t* OriginalGroup(uint8_t* sprite, UINT set, UINT classIndex)
{
    const size_t base = set == kReadSet
        ? kSpriteDerivedStatsOffset + kDerivedSpellsOffset
        : kSpriteSpellsOffset;
    return sprite + base + classIndex * kGroupStride;
}

CGameSpriteGroupedSpellList* OursGroup(CGameSprite* sprite, UINT set,
    UINT classIndex)
{
    CGameSpriteSpells& spells = set == kReadSet ? sprite->m_derivedStats.m_spells : sprite->m_spells;
    return &spells.m_spellsByClass[classIndex];
}

// Both sides' sprites, the game, the chitin blocks and the effect objects,
// with every list bound to its empty buffer so an input only rewrites values.
Fixture MakeFixture(CaseContext& ctx)
{
    Fixture f;
    BuildVtables();

    auto* spriteStorage = static_cast<uint8_t*>(::operator new(sizeof(CGameSprite)));
    std::memset(spriteStorage, 0, sizeof(CGameSprite));
    f.ours = reinterpret_cast<CGameSprite*>(spriteStorage);
    Put<uint32_t>(spriteStorage, Address(g_oursSpriteVtable));
    g_oursAITypeOffset = static_cast<size_t>(
        reinterpret_cast<uint8_t*>(&f.ours->m_typeAI) - spriteStorage);
    new (&f.ours->m_spells) CGameSpriteSpells();
    new (&f.ours->m_derivedStats) CDerivedStats();

    auto* effectStorage = static_cast<uint8_t*>(
        ::operator new(sizeof(CGameEffectSpellMemorizationMage)));
    std::memset(effectStorage, 0, sizeof(CGameEffectSpellMemorizationMage));
    f.oursEffect = reinterpret_cast<CGameEffect*>(effectStorage);

    auto* chitinStorage = static_cast<uint8_t*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitinStorage, 0, sizeof(CBaldurChitin));
    f.oursChitin = reinterpret_cast<CBaldurChitin*>(chitinStorage);
    auto* gameStorage = static_cast<uint8_t*>(::operator new(sizeof(CInfGame)));
    std::memset(gameStorage, 0, sizeof(CInfGame));
    f.oursGame = reinterpret_cast<CInfGame*>(gameStorage);
    f.oursChitin->m_pObjectGame = f.oursGame;
    g_pBaldurChitin = f.oursChitin;

    // Static: both blocks point into the table for the whole case, and a
    // function-local would die with this frame (the dangling bytes happened
    // to survive long enough to reach ours' Find with a garbage resref).
    static const SpellTable table;
    f.oursGame->m_spells.m_pList = const_cast<CResRef*>(table.entries);
    f.oursGame->m_spells.m_nCount = kGameSpellCount;

    ctx.SetInputs("building both sides' sprites, game, chitin and effect blocks");
    ctx.CallOriginal([&] {
        f.originalSprite = OriginalBlock(kSpriteBlockSize);
        f.originalEffect = OriginalBlock(kEffectBlockSize);
        f.originalGame = OriginalBlock(kGameBlockSize);
        f.originalChitin = OriginalBlock(kChitinBlockSize);

        Put<uint32_t>(f.originalSprite, Address(g_originalSpriteVtable));
        Put<uint32_t>(f.originalGame + kGameSpellsOffset, Address(table.entries));
        Put<uint32_t>(f.originalGame + kGameSpellsOffset + 4, kGameSpellCount);
        Put<uint32_t>(f.originalChitin + kObjectGameOffset,
            Address(f.originalGame));
        Put<uint32_t>(reinterpret_cast<uint8_t*>(kBaldurChitinGlobal),
            Address(f.originalChitin));

        for (UINT set = 0; set < kListSets; ++set) {
            for (UINT classIndex = 0; classIndex < kNumClasses; ++classIndex) {
                for (UINT level = 0; level < kMaxLevels; ++level) {
                    uint8_t* buffer = OriginalBlock(kEntriesPerList * kEntrySize);
                    f.originalBuffers[set][classIndex][level] = buffer;
                    uint8_t* list = OriginalGroup(f.originalSprite, set, classIndex) + level * kLevelStride;
                    const uint32_t begin = Address(buffer);
                    Put<uint32_t>(list + kListBeginOffset, begin);
                    Put<uint32_t>(list + kListEndOffset, begin);
                    Put<uint32_t>(
                        list + kListCapacityOffset,
                        begin + static_cast<uint32_t>(kEntriesPerList * kEntrySize));
                }
            }
        }
    });

    return f;
}

void FillOriginalGroup(uint8_t* group, const GroupInput& input,
    uint8_t* const buffers[kMaxLevels])
{
    Put<uint32_t>(group + kGroupHighestOffset, input.highest);
    for (UINT level = 0; level < kMaxLevels; ++level) {
        uint8_t* list = group + level * kLevelStride;
        uint8_t* buffer = buffers[level];
        std::memset(buffer, 0, kEntriesPerList * kEntrySize);

        const LevelInput& levelInput = input.levels[level];
        for (size_t i = 0; i < levelInput.entries.size(); ++i) {
            const EntryInput& entry = levelInput.entries[i];
            uint8_t* at = buffer + i * kEntrySize;
            Put<uint32_t>(at, entry.id);
            Put<uint32_t>(at + 4, entry.field4);
            Put<uint32_t>(at + 8, entry.field8);
            Put<uint32_t>(at + 12, entry.fieldC);
        }

        const uint32_t begin = Address(buffer);
        Put<uint32_t>(list + kListBeginOffset, begin);
        Put<uint32_t>(
            list + kListEndOffset,
            begin + static_cast<uint32_t>(levelInput.entries.size() * kEntrySize));
        Put<uint32_t>(list + kListCapacityOffset,
            begin + static_cast<uint32_t>(kEntriesPerList * kEntrySize));
        Put<uint32_t>(list + kListField10Offset, levelInput.field10);
    }
}

void FillOursGroup(CGameSpriteGroupedSpellList& group,
    const GroupInput& input)
{
    group.m_nHighestLevel = input.highest;
    for (UINT level = 0; level < kMaxLevels; ++level) {
        CGameSpriteSpellList& list = group.m_lists[level];
        const LevelInput& levelInput = input.levels[level];
        list.m_List.clear();
        for (const EntryInput& entry : levelInput.entries) {
            CGameSpriteSpellListEntry at = {};
            at.m_nID = entry.id;
            at.field_4 = entry.field4;
            at.field_8 = entry.field8;
            at.field_C = entry.fieldC;
            list.m_List.push_back(at);
        }
        list.field_10 = levelInput.field10;
    }
}

void FillLists(const Fixture& f, const EffectInput& input)
{
    for (UINT classIndex = 0; classIndex < kNumClasses; ++classIndex) {
        FillOriginalGroup(OriginalGroup(f.originalSprite, kReadSet, classIndex),
            input.read.classes[classIndex],
            f.originalBuffers[kReadSet][classIndex]);
        FillOursGroup(*OursGroup(f.ours, kReadSet, classIndex),
            input.read.classes[classIndex]);
        FillOriginalGroup(OriginalGroup(f.originalSprite, kTargetSet, classIndex),
            input.target.classes[classIndex],
            f.originalBuffers[kTargetSet][classIndex]);
        FillOursGroup(*OursGroup(f.ours, kTargetSet, classIndex),
            input.target.classes[classIndex]);
    }
}

std::string OriginalGroupText(const uint8_t* group)
{
    std::string text = "highest " + std::to_string(Get<uint32_t>(group + kGroupHighestOffset));
    for (UINT level = 0; level < kMaxLevels; ++level) {
        const uint8_t* list = group + level * kLevelStride;
        const uint32_t begin = Get<uint32_t>(list + kListBeginOffset);
        const uint32_t end = Get<uint32_t>(list + kListEndOffset);
        const uint32_t count = (end - begin) / kEntrySize;
        text += " L" + std::to_string(level) + " [" + std::to_string(count) + "]";
        for (uint32_t i = 0; i < count; ++i) {
            const auto* at = reinterpret_cast<const uint8_t*>(
                static_cast<uintptr_t>(begin + i * kEntrySize));
            text += " (" + std::to_string(Get<uint32_t>(at)) + "," + std::to_string(Get<uint32_t>(at + 4)) + "," + std::to_string(Get<uint32_t>(at + 8)) + "," + std::to_string(Get<uint32_t>(at + 12)) + ")";
        }
        text += " f10 " + std::to_string(Get<uint32_t>(list + kListField10Offset));
    }
    return text;
}

std::string OursGroupText(const CGameSpriteGroupedSpellList& group)
{
    std::string text = "highest " + std::to_string(static_cast<uint32_t>(group.m_nHighestLevel));
    for (UINT level = 0; level < kMaxLevels; ++level) {
        const CGameSpriteSpellList& list = group.m_lists[level];
        text += " L" + std::to_string(level) + " [" + std::to_string(list.m_List.size()) + "]";
        for (const CGameSpriteSpellListEntry& at : list.m_List) {
            text += " (" + std::to_string(at.m_nID) + "," + std::to_string(at.field_4) + "," + std::to_string(at.field_8) + "," + std::to_string(at.field_C) + ")";
        }
        text += " f10 " + std::to_string(list.field_10);
    }
    return text;
}

std::string DescribeGroup(const char* name, const GroupInput& group)
{
    std::string text = std::string(name) + " highest " + std::to_string(group.highest);
    for (UINT level = 0; level < kMaxLevels; ++level) {
        const LevelInput& levelInput = group.levels[level];
        if (levelInput.entries.empty() && levelInput.field10 == 0) {
            continue;
        }
        text += " L" + std::to_string(level) + "{";
        for (size_t i = 0; i < levelInput.entries.size(); ++i) {
            const EntryInput& entry = levelInput.entries[i];
            text += (i ? " " : "") + std::to_string(entry.id) + ":" + std::to_string(entry.field4) + ":" + std::to_string(entry.field8) + ":" + std::to_string(entry.fieldC);
        }
        text += "} f10 " + std::to_string(levelInput.field10);
    }
    return text;
}

std::string Describe(const EffectInput& input)
{
    std::string text = "mask " + std::to_string(input.classMask) + ", amount " + std::to_string(input.amount) + ", flags " + std::to_string(input.dwFlags) + ", done " + std::to_string(input.done) + "; read";
    for (UINT i = 0; i < kNumClasses; ++i) {
        const GroupInput& group = input.read.classes[i];
        if (group.highest != 0 || !group.levels[0].entries.empty()) {
            text += " " + DescribeGroup(kClassNames[i], group);
        }
    }
    text += "; target";
    for (UINT i = 0; i < kNumClasses; ++i) {
        const GroupInput& group = input.target.classes[i];
        if (group.highest != 0 || !group.levels[0].entries.empty()) {
            text += " " + DescribeGroup(kClassNames[i], group);
        }
    }
    return text;
}

template <class T, class U>
void CompareField(CaseContext& ctx, const std::string& inputs,
    const std::string& field, const T& original, const U& ours)
{
    ctx.SetInputs(inputs + ", " + field);
    oracle::Compare(ctx, original, ours);
}

// Runs both sides on one input and compares the return, m_done and every
// group (the seven the body reads and the seven it writes).
void CheckEffect(CaseContext& ctx, Fixture& f, bool cleric,
    const EffectInput& input)
{
    const std::string inputs = (cleric ? "opcode 62" : "opcode 42") + std::string(", ") + Describe(input);
    ctx.SetInputs(inputs);
    FillLists(f, input);
    Put<uint32_t>(f.originalSprite + kSpriteAITypeOffset + kAIClassMaskOffset,
        input.classMask);
    Put<uint32_t>(f.originalEffect + kEffectAmountOffset, input.amount);
    Put<uint32_t>(f.originalEffect + kEffectDWFlagsOffset, input.dwFlags);
    Put<uint32_t>(f.originalEffect + kEffectDoneOffset, input.done);

    f.ours->m_typeAI.m_nClassMask = static_cast<int>(input.classMask);
    f.oursEffect->m_effectAmount = static_cast<LONG>(input.amount);
    f.oursEffect->m_dwFlags = input.dwFlags;
    f.oursEffect->m_done = static_cast<BOOL>(input.done);

    int32_t originalResult = 0;
    ctx.CallOriginal([&] {
        originalResult = reinterpret_cast<ApplyFn>(cleric ? kClericApply : kMageApply)(
            f.originalEffect, nullptr, f.originalSprite);
    });
    const uint32_t originalDone = Get<uint32_t>(f.originalEffect + kEffectDoneOffset);

    std::string originalRead[kNumClasses];
    std::string originalTarget[kNumClasses];
    for (UINT i = 0; i < kNumClasses; ++i) {
        originalRead[i] = OriginalGroupText(OriginalGroup(f.originalSprite, kReadSet, i));
        originalTarget[i] = OriginalGroupText(OriginalGroup(f.originalSprite, kTargetSet, i));
    }

    int32_t oursResult;
    if (cleric) {
        oursResult = static_cast<CGameEffectSpellMemoizationCleric*>(f.oursEffect)
                         ->CGameEffectSpellMemoizationCleric::ApplyEffect(f.ours);
    } else {
        oursResult = static_cast<CGameEffectSpellMemorizationMage*>(f.oursEffect)
                         ->CGameEffectSpellMemorizationMage::ApplyEffect(f.ours);
    }

    ctx.CountInputs(1);
    CompareField(ctx, inputs, "the return", originalResult, oursResult);
    CompareField(ctx, inputs, "m_done", originalDone,
        static_cast<uint32_t>(f.oursEffect->m_done));
    for (UINT i = 0; i < kNumClasses; ++i) {
        CompareField(ctx, inputs, std::string("read group ") + kClassNames[i],
            originalRead[i],
            OursGroupText(*OursGroup(f.ours, kReadSet, i)));
        CompareField(ctx, inputs, std::string("target group ") + kClassNames[i],
            originalTarget[i],
            OursGroupText(*OursGroup(f.ours, kTargetSet, i)));
    }
    ctx.SetInputs(inputs);
}

// The two rows' bodies are the same shape; the class sets differ:
// opcode 42 walks BARD 2 / SORCERER 10 / WIZARD 11 off the BARD grouped list,
// opcode 62 walks CLERIC 3 / DRUID 4 / PALADIN 7 / RANGER 8 off the CLERIC
// one.
EffectInput EmptyInput()
{
    EffectInput input;
    return input;
}

void SpellMemorizationMageCase(CaseContext& ctx)
{
    GlobalsRestore restore;
    Fixture f = MakeFixture(ctx);

    // Nothing to walk: the derived list is empty and every class is a
    // caster, so the body does its prologue and returns without an add.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_BARD | CLASSMASK_SORCERER | CLASSMASK_WIZARD;
        in.dwFlags = 0xFF;
        in.amount = 1;
        CheckEffect(ctx, f, false, in);
    }

    // BARD only, levels 0..2: flags bit 0 and 2 on, bit 1 off. Level 0's
    // first entry has no memorised slot (field_4 == 0) and is skipped, the
    // second is added at level 0, the level-1 entry is gated off by its flag
    // bit, and the empty level-2 list is skipped even though its bit is on.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_BARD;
        in.dwFlags = 0x5;
        in.amount = 2;
        in.read.classes[0].highest = 3;
        in.read.classes[0].levels[0].entries = { ReadEntry(1, 0), ReadEntry(2, 2) };
        in.read.classes[0].levels[1].entries = { ReadEntry(3, 1) };
        CheckEffect(ctx, f, false, in);
    }

    // Same lists, the other level's bit: the level-1 entry is the one added.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_BARD;
        in.dwFlags = 0x2;
        in.amount = 2;
        in.read.classes[0].highest = 3;
        in.read.classes[0].levels[0].entries = { ReadEntry(1, 0), ReadEntry(2, 2) };
        in.read.classes[0].levels[1].entries = { ReadEntry(3, 1) };
        CheckEffect(ctx, f, false, in);
    }

    // No flag bit set at all: the list is walked but nothing is added.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_BARD;
        in.amount = 2;
        in.read.classes[0].highest = 3;
        in.read.classes[0].levels[0].entries = { ReadEntry(2, 2) };
        CheckEffect(ctx, f, false, in);
    }

    // SORCERER only. The read list is the BARD group (index 0) and the
    // SORCERER group holds a different id, so the reused list is pinned: the
    // sorcerer target gets id 2, never id 5.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_SORCERER;
        in.dwFlags = 0x1;
        in.amount = 3;
        in.read.classes[0].highest = 2;
        in.read.classes[0].levels[0].entries = { ReadEntry(2, 1) };
        in.read.classes[5].highest = 2;
        in.read.classes[5].levels[0].entries = { ReadEntry(5, 1) };
        CheckEffect(ctx, f, false, in);
    }

    // WIZARD only, same shape: the wizard target gets the BARD group's id.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_WIZARD;
        in.dwFlags = 0x1;
        in.amount = 4;
        in.read.classes[0].highest = 2;
        in.read.classes[0].levels[0].entries = { ReadEntry(2, 3) };
        in.read.classes[6].highest = 2;
        in.read.classes[6].levels[0].entries = { ReadEntry(6, 3) };
        CheckEffect(ctx, f, false, in);
    }

    // All three classes on one input: each of the three blocks walks the same
    // BARD list and writes its own target group, at two levels.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_BARD | CLASSMASK_SORCERER | CLASSMASK_WIZARD;
        in.dwFlags = 0x3;
        in.amount = 1;
        in.read.classes[0].highest = 2;
        in.read.classes[0].levels[0].entries = { ReadEntry(2, 1), ReadEntry(4, 1) };
        in.read.classes[0].levels[1].entries = { ReadEntry(3, 1) };
        CheckEffect(ctx, f, false, in);
    }

    // Merge into an existing target entry: field_4 and field_8 take the
    // amount, field_C is untouched and field_10 grows by the amount. The
    // cleric and wizard target groups hold entries that must not move.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_BARD;
        in.dwFlags = 0x1;
        in.amount = 2;
        in.read.classes[0].highest = 1;
        in.read.classes[0].levels[0].entries = { ReadEntry(2, 1) };
        in.target.classes[0].highest = 1;
        in.target.classes[0].levels[0].entries = { TargetEntry(2, 3, 1, 9) };
        in.target.classes[0].levels[0].field10 = 4;
        in.target.classes[1].highest = 1;
        in.target.classes[1].levels[0].entries = { TargetEntry(4, 7, 7, 7) };
        in.target.classes[6].highest = 1;
        in.target.classes[6].levels[0].entries = { TargetEntry(6, 5, 5, 5) };
        CheckEffect(ctx, f, false, in);
    }

    // A zero amount: a new entry lands with zero counters and field_10 does
    // not move (the exe adds the count only when it is non-zero).
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_BARD;
        in.dwFlags = 0x1;
        in.read.classes[0].highest = 1;
        in.read.classes[0].levels[0].entries = { ReadEntry(2, 1) };
        CheckEffect(ctx, f, false, in);
    }

    // The full level ladder: highest 9, all nine flag bits, entries at 0, 4
    // and 8, the last one the highest game-table id. The wizard target also
    // starts with a full level-0 list whose entries all stay.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_WIZARD;
        in.dwFlags = 0x1FF;
        in.amount = 100;
        in.read.classes[0].highest = 9;
        in.read.classes[0].levels[0].entries = { ReadEntry(0, 2) };
        in.read.classes[0].levels[4].entries = { ReadEntry(3, 2) };
        in.read.classes[0].levels[8].entries = { ReadEntry(7, 2) };
        in.target.classes[6].highest = 1;
        in.target.classes[6].levels[0].entries = { TargetEntry(0, 1, 1, 0),
            TargetEntry(1, 1, 1, 0) };
        in.target.classes[6].levels[0].field10 = 2;
        CheckEffect(ctx, f, false, in);
    }

    // The SORCERER block does not walk the derived list: the exe assigns the
    // sprite's own grouped list for the class over pSpells before walking
    // (0x444D10's destination), so a pre-filled sorcerer target is walked and
    // its counts grow while the derived BARD entry is ignored, and the
    // derived BARD group ends up holding a copy of the sorcerer list.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_SORCERER;
        in.dwFlags = 0x1;
        in.amount = 1;
        in.read.classes[0].highest = 1;
        in.read.classes[0].levels[0].entries = { ReadEntry(2, 1) };
        in.target.classes[5].highest = 1;
        in.target.classes[5].levels[0].entries = { TargetEntry(5, 2, 2, 0) };
        in.target.classes[5].levels[0].field10 = 2;
        CheckEffect(ctx, f, false, in);
    }

    // The WIZARD block's copy, with a two-entry wizard list.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_WIZARD;
        in.dwFlags = 0x3;
        in.amount = 1;
        in.read.classes[0].highest = 1;
        in.read.classes[0].levels[0].entries = { ReadEntry(2, 1) };
        in.target.classes[6].highest = 2;
        in.target.classes[6].levels[0].entries = { TargetEntry(6, 4, 4, 0) };
        in.target.classes[6].levels[1].entries = { TargetEntry(3, 1, 1, 0) };
        in.target.classes[6].levels[0].field10 = 4;
        in.target.classes[6].levels[1].field10 = 1;
        CheckEffect(ctx, f, false, in);
    }

    // A flag bit past m_nHighestLevel: levels above the list's highest are
    // never walked.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_BARD;
        in.dwFlags = 0x4;
        in.amount = 1;
        in.read.classes[0].highest = 2;
        in.read.classes[0].levels[2].entries = { ReadEntry(2, 1) };
        CheckEffect(ctx, f, false, in);
    }

    // A pre-set m_done stays as it was: neither body stores it.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_BARD;
        in.dwFlags = 0x1;
        in.amount = 1;
        in.done = 1;
        in.read.classes[0].highest = 1;
        in.read.classes[0].levels[0].entries = { ReadEntry(2, 1) };
        CheckEffect(ctx, f, false, in);
    }
}

void SpellMemoizationClericCase(CaseContext& ctx)
{
    GlobalsRestore restore;
    Fixture f = MakeFixture(ctx);

    // Every divine caster is present with nothing to walk.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_CLERIC | CLASSMASK_DRUID | CLASSMASK_PALADIN | CLASSMASK_RANGER;
        in.dwFlags = 0xFF;
        in.amount = 1;
        CheckEffect(ctx, f, true, in);
    }

    // CLERIC only, levels 0..2, flags 0b101: the level-0 skip and add, the
    // gated level 1, the empty level 2.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_CLERIC;
        in.dwFlags = 0x5;
        in.amount = 2;
        in.read.classes[1].highest = 3;
        in.read.classes[1].levels[0].entries = { ReadEntry(1, 0), ReadEntry(2, 2) };
        in.read.classes[1].levels[1].entries = { ReadEntry(3, 1) };
        CheckEffect(ctx, f, true, in);
    }

    // DRUID only: the read list is the CLERIC group (index 1) and the DRUID
    // group holds another id, so the reused list is pinned (druid target gets
    // id 2, not id 5).
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_DRUID;
        in.dwFlags = 0x1;
        in.amount = 3;
        in.read.classes[1].highest = 2;
        in.read.classes[1].levels[0].entries = { ReadEntry(2, 1) };
        in.read.classes[2].highest = 2;
        in.read.classes[2].levels[0].entries = { ReadEntry(5, 1) };
        CheckEffect(ctx, f, true, in);
    }

    // PALADIN only, same reuse check.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_PALADIN;
        in.dwFlags = 0x1;
        in.amount = 4;
        in.read.classes[1].highest = 2;
        in.read.classes[1].levels[0].entries = { ReadEntry(2, 3) };
        in.read.classes[3].highest = 2;
        in.read.classes[3].levels[0].entries = { ReadEntry(6, 3) };
        CheckEffect(ctx, f, true, in);
    }

    // RANGER only, same reuse check.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_RANGER;
        in.dwFlags = 0x1;
        in.amount = 5;
        in.read.classes[1].highest = 2;
        in.read.classes[1].levels[0].entries = { ReadEntry(2, 1) };
        in.read.classes[4].highest = 2;
        in.read.classes[4].levels[0].entries = { ReadEntry(7, 1) };
        CheckEffect(ctx, f, true, in);
    }

    // All four classes on one input: four blocks, four target groups, two
    // levels each.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_CLERIC | CLASSMASK_DRUID | CLASSMASK_PALADIN | CLASSMASK_RANGER;
        in.dwFlags = 0x3;
        in.amount = 1;
        in.read.classes[1].highest = 2;
        in.read.classes[1].levels[0].entries = { ReadEntry(2, 1), ReadEntry(4, 1) };
        in.read.classes[1].levels[1].entries = { ReadEntry(3, 1) };
        CheckEffect(ctx, f, true, in);
    }

    // Merge into a pre-existing DRUID target entry; the other divine targets
    // stay empty and the arcane ones hold entries that must not move.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_DRUID;
        in.dwFlags = 0x1;
        in.amount = 2;
        in.read.classes[1].highest = 1;
        in.read.classes[1].levels[0].entries = { ReadEntry(2, 1) };
        in.target.classes[2].highest = 1;
        in.target.classes[2].levels[0].entries = { TargetEntry(2, 3, 1, 9) };
        in.target.classes[2].levels[0].field10 = 4;
        in.target.classes[0].highest = 1;
        in.target.classes[0].levels[0].entries = { TargetEntry(1, 2, 2, 2) };
        in.target.classes[6].highest = 1;
        in.target.classes[6].levels[0].entries = { TargetEntry(6, 5, 5, 5) };
        CheckEffect(ctx, f, true, in);
    }

    // Zero amount.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_CLERIC;
        in.dwFlags = 0x1;
        in.read.classes[1].highest = 1;
        in.read.classes[1].levels[0].entries = { ReadEntry(2, 1) };
        CheckEffect(ctx, f, true, in);
    }

    // Full ladder, all nine flag bits, entries at 0, 4 and 8 with the highest
    // table id; the paladin target starts with two level-0 entries.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_RANGER;
        in.dwFlags = 0x1FF;
        in.amount = 100;
        in.read.classes[1].highest = 9;
        in.read.classes[1].levels[0].entries = { ReadEntry(0, 2) };
        in.read.classes[1].levels[4].entries = { ReadEntry(3, 2) };
        in.read.classes[1].levels[8].entries = { ReadEntry(7, 2) };
        in.target.classes[3].highest = 1;
        in.target.classes[3].levels[0].entries = { TargetEntry(0, 1, 1, 0),
            TargetEntry(1, 1, 1, 0) };
        in.target.classes[3].levels[0].field10 = 2;
        CheckEffect(ctx, f, true, in);
    }

    // The PALADIN and RANGER blocks walk the sprite's own lists, as the mage
    // body's second and third blocks do: a pre-filled ranger target is walked
    // and its counts grow while the derived CLERIC entry is ignored.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_RANGER;
        in.dwFlags = 0x1;
        in.amount = 1;
        in.read.classes[1].highest = 1;
        in.read.classes[1].levels[0].entries = { ReadEntry(2, 1) };
        in.target.classes[4].highest = 1;
        in.target.classes[4].levels[0].entries = { TargetEntry(7, 2, 2, 0) };
        in.target.classes[4].levels[0].field10 = 2;
        CheckEffect(ctx, f, true, in);
    }

    // The PALADIN block's copy, with a two-entry paladin list.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_PALADIN;
        in.dwFlags = 0x3;
        in.amount = 1;
        in.read.classes[1].highest = 1;
        in.read.classes[1].levels[0].entries = { ReadEntry(2, 1) };
        in.target.classes[3].highest = 2;
        in.target.classes[3].levels[0].entries = { TargetEntry(6, 4, 4, 0) };
        in.target.classes[3].levels[1].entries = { TargetEntry(3, 1, 1, 0) };
        in.target.classes[3].levels[0].field10 = 4;
        in.target.classes[3].levels[1].field10 = 1;
        CheckEffect(ctx, f, true, in);
    }

    // A flag bit past m_nHighestLevel.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_CLERIC;
        in.dwFlags = 0x4;
        in.amount = 1;
        in.read.classes[1].highest = 2;
        in.read.classes[1].levels[2].entries = { ReadEntry(2, 1) };
        CheckEffect(ctx, f, true, in);
    }

    // m_done survives, as for opcode 42.
    {
        EffectInput in = EmptyInput();
        in.classMask = CLASSMASK_CLERIC;
        in.dwFlags = 0x1;
        in.amount = 1;
        in.done = 1;
        in.read.classes[1].highest = 1;
        in.read.classes[1].levels[0].entries = { ReadEntry(2, 1) };
        CheckEffect(ctx, f, true, in);
    }
}

} // namespace

ORACLE_CASE("effects_memorization/spell_memorization_mage",
    SpellMemorizationMageCase);
ORACLE_CASE("effects_memorization/spell_memoization_cleric",
    SpellMemoizationClericCase);
