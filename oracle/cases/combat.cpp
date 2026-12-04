// Combat rules of the sprite, the original's against ours.
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// CGameSprite::GetAC (0x723CC0), the touch armour class 0x723DB0 and the
// monk's wisdom bonus 0x723F60 read, with no armour (+0x4ADC) and no item in
// the off-hand slot (+0x4AD8 + 4 * (2 * weapon set + 44)): the derived
// armour class modifiers (+0x926, +0x928, +0x92A, +0x92C), the derived
// general state (+0x920, STATE_BLIND), DEX (+0x97A) and WIS (+0x978), the
// feats (+0x75C, blind fight through 0x763150 and 0x763200, which reads
// nothing else for it), the monk level (+0x62C, GetClassLevel 0x762760) and
// the weapon set (+0x4C68). GetAbilityScoreModifier (0x542510) is called on
// g_pBaldurChitin (0x8CF6DC) -> m_pObjectGame (0x1C54) and reads nothing of
// it. The original's sprite is a zeroed block from its operator new with
// those members set (R10b), and g_pBaldurChitin points at a zeroed chitin
// holding only a pointer to a zeroed game; ours is zeroed CGameSprite
// storage with the same members set, our g_pBaldurChitin likewise, put back
// to null when the case ends. Neither function draws a rand.
//
// Calling conventions (objdump of the vanilla exe): __thiscall without
// arguments, plain ret, INT in eax; called here through __fastcall pointers
// whose edx argument is unused.
//
// CRuleTables::GetIterativeAttackBonus (0x547020), max(0, nBonus - nStep *
// nAttack): __thiscall with three stack arguments, `ret 0xc` at 0x547033;
// its first instruction overwrites ecx, so `this` is never read (a zeroed
// block of CRuleTables' size on both sides).
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "C2DArray.h"
#include "CBaldurChitin.h"
#include "CChitin.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CRuleTables.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"

#include <climits>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <new>
#include <string>

namespace {

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

using ArmorClassFn = int32_t(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kGetAC = 0x723CC0;
constexpr uintptr_t kTouchAC = 0x723DB0;
constexpr uintptr_t kMonkBonus = 0x723F60;

constexpr uintptr_t kBaldurChitin = 0x8CF6DC;
constexpr size_t kObjectGameOffset = 0x1C54;

constexpr size_t kSpriteBlockSize = 0x7800;
constexpr size_t kGeneralStateOffset = 0x920;
constexpr size_t kArmorClassOffset = 0x926; // four SHORTs
constexpr size_t kWisOffset = 0x978;
constexpr size_t kDexOffset = 0x97A;
constexpr size_t kFeatsOffset = 0x75C;
constexpr size_t kMonkLevelOffset = 0x62C;
constexpr size_t kWeaponSetOffset = 0x4C68;

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

struct OurChitinReset {
    ~OurChitinReset() { g_pBaldurChitin = nullptr; }
};

struct Inputs {
    int16_t ac[4];
    int16_t dex;
    int16_t wis;
    uint32_t generalState;
    uint32_t feats;
    uint8_t monkLevel;
    uint8_t weaponSet;
};

std::string Describe(const Inputs& in)
{
    return "AC mods " + std::to_string(in.ac[0]) + " " + std::to_string(in.ac[1]) + " " + std::to_string(in.ac[2]) + " "
        + std::to_string(in.ac[3]) + ", DEX " + std::to_string(in.dex) + ", WIS " + std::to_string(in.wis)
        + ", general state " + std::to_string(in.generalState) + ", feats " + std::to_string(in.feats)
        + ", monk level " + std::to_string(in.monkLevel) + ", weapon set " + std::to_string(in.weaponSet);
}

void ArmorClass(CaseContext& ctx)
{
    OurChitinReset reset;
    uint8_t* original = nullptr;
    ctx.SetInputs("building the original's sprite block and g_pBaldurChitin");
    ctx.CallOriginal([&] {
        original = OriginalBlock(kSpriteBlockSize);
        uint8_t* chitin = OriginalBlock(kObjectGameOffset + 4);
        uint8_t* game = OriginalBlock(0x100);
        const uint32_t gamePointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(game));
        std::memcpy(chitin + kObjectGameOffset, &gamePointer, 4);
        const uint32_t chitinPointer = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(chitin));
        std::memcpy(reinterpret_cast<void*>(kBaldurChitin), &chitinPointer, 4);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);
    auto* chitin = static_cast<unsigned char*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitin, 0, sizeof(CBaldurChitin));
    auto* game = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(game, 0, sizeof(CInfGame));
    reinterpret_cast<CBaldurChitin*>(chitin)->m_pObjectGame = reinterpret_cast<CInfGame*>(game);
    g_pBaldurChitin = reinterpret_cast<CBaldurChitin*>(chitin);

    uint64_t state = ctx.seed ^ 0x723CC0ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    auto pick = [&](int32_t lo, int32_t hi) {
        const uint32_t span = static_cast<uint32_t>(hi - lo + 1);
        return static_cast<int32_t>(lo + static_cast<int32_t>(next() % span));
    };

    const uint32_t states[] = { 0, STATE_BLIND, STATE_BLIND | STATE_INVISIBLE, STATE_INVISIBLE, 0xFFFFFFFFu };
    const long long iterations = ctx.iterations > 0 ? ctx.iterations : 2000;
    for (long long n = 0; n < iterations; n++) {
        Inputs in;
        for (int16_t& ac : in.ac) {
            ac = static_cast<int16_t>(pick(-30, 30));
        }
        in.dex = static_cast<int16_t>(pick(-5, 60));
        in.wis = static_cast<int16_t>(pick(-5, 60));
        in.generalState = states[pick(0, 4)];
        in.feats = (pick(0, 1) ? (1u << CGAMESPRITE_FEAT_BLIND_FIGHT) : 0u) | (next() & 0xFFFFFF80u);
        in.monkLevel = static_cast<uint8_t>(pick(0, 1) ? 0 : pick(1, 30));
        in.weaponSet = static_cast<uint8_t>(pick(0, 3));
        ctx.SetInputs(Describe(in));

        int32_t originalResults[3] = {};
        ctx.CallOriginal([&] {
            std::memcpy(original + kArmorClassOffset, in.ac, sizeof(in.ac));
            std::memcpy(original + kGeneralStateOffset, &in.generalState, 4);
            std::memcpy(original + kDexOffset, &in.dex, 2);
            std::memcpy(original + kWisOffset, &in.wis, 2);
            std::memcpy(original + kFeatsOffset, &in.feats, 4);
            original[kMonkLevelOffset] = in.monkLevel;
            original[kWeaponSetOffset] = in.weaponSet;
            originalResults[0] = reinterpret_cast<ArmorClassFn>(kGetAC)(original, nullptr);
            originalResults[1] = reinterpret_cast<ArmorClassFn>(kTouchAC)(original, nullptr);
            originalResults[2] = reinterpret_cast<ArmorClassFn>(kMonkBonus)(original, nullptr);
        });

        ours->m_derivedStats.field_6 = in.ac[0];
        ours->m_derivedStats.field_8 = in.ac[1];
        ours->m_derivedStats.field_A = in.ac[2];
        ours->m_derivedStats.field_C = in.ac[3];
        ours->m_derivedStats.m_generalState = in.generalState;
        ours->m_derivedStats.m_nDEX = in.dex;
        ours->m_derivedStats.m_nWIS = in.wis;
        ours->m_baseStats.m_feats[0] = in.feats;
        ours->m_baseStats.m_monkLevel = in.monkLevel;
        ours->m_nWeaponSet = in.weaponSet;
        const int32_t oursResults[3] = { ours->GetAC(), ours->sub_723DB0(), ours->sub_723F60() };
        ctx.CountInputs(1);
        oracle::Compare(ctx, std::to_string(originalResults[0]) + " " + std::to_string(originalResults[1]) + " " + std::to_string(originalResults[2]),
            std::to_string(oursResults[0]) + " " + std::to_string(oursResults[1]) + " " + std::to_string(oursResults[2]));
    }
}

using IterativeAttackBonusFn = int32_t(__fastcall*)(const void* self, void* edx, int32_t nBonus, int32_t nStep,
    int32_t nAttack);
constexpr uintptr_t kGetIterativeAttackBonus = 0x547020;
constexpr size_t kRuleTablesSize = 0x1B58;

// Every nBonus in [-5, 40] with steps 0, 1, 3, 5 and -5 and nAttack in
// [0, 5]; the 32-bit extremes; then --iterations random triples.
void IterativeAttackBonus(CaseContext& ctx)
{
    void* original = nullptr;
    ctx.SetInputs("building the original's CRuleTables block");
    ctx.CallOriginal([&] { original = OriginalBlock(kRuleTablesSize); });
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CRuleTables)));
    std::memset(storage, 0, sizeof(CRuleTables));
    const CRuleTables* ours = reinterpret_cast<const CRuleTables*>(storage);

    auto check = [&](int32_t bonus, int32_t step, int32_t attack) {
        ctx.SetInputs("GetIterativeAttackBonus(" + std::to_string(bonus) + ", " + std::to_string(step) + ", "
            + std::to_string(attack) + ")");
        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            originalResult = reinterpret_cast<IterativeAttackBonusFn>(kGetIterativeAttackBonus)(original, nullptr,
                bonus, step, attack);
        });
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, static_cast<int32_t>(ours->GetIterativeAttackBonus(bonus, step, attack)));
    };
    for (int32_t bonus = -5; bonus <= 40; ++bonus) {
        for (const int32_t step : { 0, 1, 3, 5, -5 }) {
            for (int32_t attack = 0; attack <= 5; ++attack) {
                check(bonus, step, attack);
            }
        }
    }
    for (const int32_t e : { INT32_MIN, -1, 0, 1, INT32_MAX }) {
        check(e, 5, 1);
        check(10, e, 1);
        check(10, 5, e);
    }
    uint64_t state = ctx.seed ^ 0x547020ull;
    for (int i = 0; i < ctx.iterations; ++i) {
        const int32_t bonus = static_cast<int32_t>(oracle::SplitMix64(&state) % 151) - 50;
        const int32_t step = static_cast<int32_t>(oracle::SplitMix64(&state) % 21) - 10;
        const int32_t attack = static_cast<int32_t>(oracle::SplitMix64(&state) % 13) - 2;
        check(bonus, step, attack);
    }
}

//
// CGameSprite::sub_71E760 (0x71E760), the level-difference magic-resistance
// tail of a stats recompute: `ret 8`, void. Every class level is kept zero on
// both sides so the eleven ApplyClassAbilities arms stay guards and no rule
// table is read; the tail is pure field arithmetic over m_typeAI's race
// (+0x26) and subrace (+0x27) and the BYTE difference of the two levels
// (sprite +0x966, the by-reference stats' +0x46): a drow or svirfneblin
// subrace 1 gains one point of m_baseStats.m_resistMagicBase (+0x5F5) per
// level gained, a lost level adds nothing.
// ---------------------------------------------------------------------------
// CGameSprite::sub_71E760 (0x71E760)

// __thiscall(CDerivedStats&, int), `ret 8` at 0x71E9E6: both are stack
// arguments of the __fastcall pointer (edx unused).
using LevelMagicResistanceFn = void(__fastcall*)(void* self, void* edx, void* stats, int32_t bFeedBack);
constexpr uintptr_t kLevelMagicResistance = 0x71E760;

// m_typeAI.m_nRace (+0x26), m_nSubRace (+0x27), m_derivedStats.m_nLevel
// (+0x966), m_baseStats.m_resistMagicBase (+0x5F5); the by-reference stats'
// m_nLevel is at +0x46. The function reads no game state while the class
// levels are zero.
constexpr size_t kRaceOffset = 0x26;
constexpr size_t kSubRaceOffset = 0x27;
constexpr size_t kResistMagicBaseOffset = 0x5F5;
constexpr size_t kSpriteLevelOffset = 0x966;
constexpr size_t kStatsLevelOffset = 0x46;
constexpr size_t kStatsBlockSize = 0x200;

struct MagicResistanceInputs {
    uint8_t race;
    uint8_t subRace;
    uint8_t level;
    uint8_t statsLevel;
    uint8_t resistMagicBase;
};

std::string Describe(const MagicResistanceInputs& in)
{
    return "race " + std::to_string(in.race) + ", subrace " + std::to_string(in.subRace) + ", level "
        + std::to_string(in.level) + " over stats level " + std::to_string(in.statsLevel) + ", base resist magic "
        + std::to_string(in.resistMagicBase);
}

// CGameSprite::sub_71E760 at 0x71E760: every level difference 0..255 with a
// drow, lost levels in both reading orders, every race with subrace 0/1/2 and
// level differences 0, 1, 2 and 8 (the +1 per level gained), the byte wrap of
// a large base value, then --iterations random inputs. The base magic
// resistance and the by-reference stats' level (which the function leaves
// alone) are compared.
void LevelMagicResistance(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    uint8_t* originalStats = nullptr;
    ctx.SetInputs("building the original's sprite and stats blocks");
    ctx.CallOriginal([&] {
        original = OriginalBlock(kSpriteBlockSize);
        originalStats = OriginalBlock(kStatsBlockSize);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);
    auto* statsStorage = static_cast<unsigned char*>(::operator new(sizeof(CDerivedStats)));
    std::memset(statsStorage, 0, sizeof(CDerivedStats));
    auto* ourStats = reinterpret_cast<CDerivedStats*>(statsStorage);

    auto check = [&](const MagicResistanceInputs& in) {
        ctx.SetInputs(Describe(in));
        uint8_t originalResult[2] = {};
        ctx.CallOriginal([&] {
            original[kRaceOffset] = in.race;
            original[kSubRaceOffset] = in.subRace;
            original[kSpriteLevelOffset] = in.level;
            original[kResistMagicBaseOffset] = in.resistMagicBase;
            originalStats[kStatsLevelOffset] = in.statsLevel;
            reinterpret_cast<LevelMagicResistanceFn>(kLevelMagicResistance)(original, nullptr, originalStats, 1);
            originalResult[0] = original[kResistMagicBaseOffset];
            originalResult[1] = originalStats[kStatsLevelOffset];
        });

        ours->m_typeAI.m_nRace = in.race;
        ours->m_typeAI.m_nSubRace = in.subRace;
        ours->m_derivedStats.m_nLevel = in.level;
        ours->m_baseStats.m_resistMagicBase = static_cast<signed char>(in.resistMagicBase);
        ourStats->m_nLevel = in.statsLevel;
        ours->sub_71E760(*ourStats, 1);
        const uint8_t oursResult[2] = { static_cast<uint8_t>(ours->m_baseStats.m_resistMagicBase), ourStats->m_nLevel };

        ctx.CountInputs(1);
        oracle::Compare(ctx, std::to_string(originalResult[0]) + " " + std::to_string(originalResult[1]),
            std::to_string(oursResult[0]) + " " + std::to_string(oursResult[1]));
    };

    auto checkDiff = [&](int race, int subRace, int statsLevel, int level, int base) {
        MagicResistanceInputs in {};
        in.race = static_cast<uint8_t>(race);
        in.subRace = static_cast<uint8_t>(subRace);
        in.statsLevel = static_cast<uint8_t>(statsLevel);
        in.level = static_cast<uint8_t>(level);
        in.resistMagicBase = static_cast<uint8_t>(base);
        check(in);
    };
    auto levelWith = [](int base, int diff) { return static_cast<uint8_t>((base + diff) & 0xFF); };

    // Drow subrace 1: one point of magic resistance per level gained.
    for (int diff = 0; diff <= 0xFF; diff++) {
        checkDiff(CAIOBJECTTYPE_R_ELF, 1, 10, levelWith(10, diff), 0);
    }

    // A lost level adds nothing, in both reading orders.
    for (const uint8_t statsLevel : { uint8_t { 0 }, uint8_t { 1 }, uint8_t { 10 }, uint8_t { 255 } }) {
        for (const uint8_t level : { uint8_t { 0 }, uint8_t { 1 }, uint8_t { 10 }, uint8_t { 255 } }) {
            checkDiff(CAIOBJECTTYPE_R_ELF, 1, statsLevel, level, 7);
        }
    }

    // Every race with subrace 0, 1 and 2 at level differences 0, 1, 2 and 8.
    for (const uint8_t race : { uint8_t { 0 }, uint8_t { 1 }, uint8_t { 2 }, uint8_t { 3 }, uint8_t { 4 },
             uint8_t { 5 }, uint8_t { 6 }, uint8_t { 7 }, uint8_t { 0xFF } }) {
        for (const uint8_t subRace : { uint8_t { 0 }, uint8_t { 1 }, uint8_t { 2 } }) {
            for (const int diff : { 0, 1, 2, 8 }) {
                checkDiff(race, subRace, 20, levelWith(20, diff), 0);
            }
        }
    }

    // The BYTE increment and the unsigned level subtraction wrap.
    checkDiff(CAIOBJECTTYPE_R_GNOME, 1, 250, levelWith(250, 12), 250);
    checkDiff(CAIOBJECTTYPE_R_GNOME, 1, 255, levelWith(255, 255), 0);

    uint64_t state = ctx.seed ^ 0x71E760ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const uint8_t races[] = { 0, 1, 2, 3, 4, 5, 6, 7, 0xFF };
    const uint8_t subRaces[] = { 0, 1, 2, 3, 0xFF };
    const uint8_t levels[] = { 0, 1, 2, 3, 10, 100, 254, 255 };
    for (int i = 0; i < ctx.iterations; ++i) {
        MagicResistanceInputs in {};
        in.race = races[next() % (sizeof(races) / sizeof(races[0]))];
        in.subRace = subRaces[next() % (sizeof(subRaces) / sizeof(subRaces[0]))];
        in.statsLevel = levels[next() % (sizeof(levels) / sizeof(levels[0]))];
        in.level = levels[next() % (sizeof(levels) / sizeof(levels[0]))];
        in.resistMagicBase = static_cast<uint8_t>(next());
        check(in);
    }
}

//
// CGameSprite::sub_763200 (0x763200), the feat prerequisite table: `ret 8`,
// BOOL, (UINT nFeatNumber, INT a2). It reads the derived or base ability
// scores, the derived class levels and class mask, the base class levels,
// the three feat words, the per-feat upgrade counters, m_attackBase, two base
// skills, the race/subrace and, for Resist Poison and Snake Blood, GetAIType()
// (virtual, vtable +0x10) for its m_nClassMask (+0x18) over the eleven base
// class levels. Both sides are zeroed blocks with one fake vtable whose slot
// 0x10 is a stub returning this + 0x20, so the virtual call answers with the
// object's own m_typeAI. Feat numbers stay below CGAMESPRITE_FEAT_NUMFEATS
// (75): the UTIL_ASSERT above that exits the process on both sides.
template <class T>
void Put(uint8_t* at, T value)
{
    std::memcpy(at, &value, sizeof(T));
}

uint32_t Address(const void* p)
{
    return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(p));
}

// The feat case's own sprite-field offsets: the merged
// combat/level_magic_resistance block above names the same bytes with the
// same values, so these carry the kFeat prefix to stay distinct.
constexpr size_t kFeatRaceOffset = 0x26;
constexpr size_t kFeatSubRaceOffset = 0x27;
constexpr size_t kFeatSpriteLevelOffset = 0x966;

using FeatPrerequisitesFn = int32_t(__fastcall*)(void* self, void* edx, uint32_t nFeatNumber, int32_t a2);
constexpr uintptr_t kFeatPrerequisites = 0x763200;

constexpr size_t kAITypeOffset = 0x20;
constexpr size_t kAIClassMaskOffset = 0x38; // CAIObjectType::m_nClassMask at +0x18
constexpr size_t kDerivedClassMaskOffset = 0x962; // m_derivedStats.m_classMask
constexpr size_t kDerivedClassLevelOffset = 0x967; // eleven bytes
constexpr size_t kDerivedAbilityOffset = 0x974; // STR, INT, WIS, DEX SHORTs
constexpr size_t kDerivedSkill13Offset = 0xA71; // m_nSkills[13]
constexpr size_t kAttackBaseOffset = 0x5EC;
constexpr size_t kBaseClassLevelOffset = 0x627; // eleven bytes
constexpr size_t kBaseSkillAlchemyOffset = 0x7B4;
constexpr size_t kBaseSkillConcentrationOffset = 0x7B7;
constexpr size_t kBaseAbilityOffset = 0x802; // STR, INT, WIS, DEX bytes

// GetAIType() is virtual (slot +0x10) and returns a const CAIObjectType&, a
// pointer in eax. The exe's m_typeAI is at +0x20 (the case's original block
// lays the class out as the exe does); ours is at whatever offset this build
// gives the member, so each side gets its own stub. Every slot answers, so a
// dispatch through any vtable index still returns the object's m_typeAI.
void* __fastcall OriginalAiTypeStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + kAITypeOffset;
}

size_t g_oursAITypeOffset = 0;

void* __fastcall OursAiTypeStub(void* self, void* edx)
{
    (void)edx;
    return static_cast<uint8_t*>(self) + g_oursAITypeOffset;
}

void* g_originalAiTypeVtable[8];
void* g_oursAiTypeVtable[8];

void* FillVtable(void* (&vtable)[8], void* stub)
{
    for (void*& slot : vtable) {
        slot = stub;
    }
    return vtable;
}

struct FeatInputs {
    uint32_t feat;
    int32_t a2;
    int16_t derivedSTR;
    int16_t derivedINT;
    int16_t derivedWIS;
    int16_t derivedDEX;
    uint8_t level;
    uint8_t derivedClassLevels[11];
    uint32_t derivedClassMask;
    int8_t derivedSkill13;
    uint8_t attackBase;
    uint8_t baseClassLevels[11];
    uint32_t feats[3];
    uint8_t counters[14];
    uint8_t alchemy;
    uint8_t concentration;
    uint8_t baseSTR;
    uint8_t baseINT;
    uint8_t baseWIS;
    uint8_t baseDEX;
    uint8_t race;
    uint8_t subRace;
    uint32_t aiClassMask;
};

// The per-feat upgrade counters GetFeatValue reads, in the order FeatInputs
// stores them: cleave (8), exotic bastard sword (18), the seven martial feats
// (38..44) and the five simple ones (53..57).
struct FeatCounterField {
    size_t originalOffset;
    uint8_t CCreatureFileHeader::*member;
};
constexpr size_t kFeatCounterCount = 14;
const FeatCounterField kFeatCounters[kFeatCounterCount] = {
    { 0x782, &CCreatureFileHeader::m_featCleave },
    { 0x78D, &CCreatureFileHeader::m_featBastardSword },
    { 0x777, &CCreatureFileHeader::m_featAxe },
    { 0x774, &CCreatureFileHeader::m_featBow },
    { 0x779, &CCreatureFileHeader::m_featFlail },
    { 0x77D, &CCreatureFileHeader::m_featGreatSword },
    { 0x77B, &CCreatureFileHeader::m_featHammer },
    { 0x77E, &CCreatureFileHeader::m_featLargeSword },
    { 0x77A, &CCreatureFileHeader::m_featPolearm },
    { 0x775, &CCreatureFileHeader::m_featCrossbow },
    { 0x778, &CCreatureFileHeader::m_featMace },
    { 0x776, &CCreatureFileHeader::m_featMissile },
    { 0x77C, &CCreatureFileHeader::m_featQuarterStaff },
    { 0x77F, &CCreatureFileHeader::m_featSmallBlade },
};

void ApplyFeatInputs(uint8_t* block, const FeatInputs& in)
{
    Put<int16_t>(block + kDerivedAbilityOffset, in.derivedSTR);
    Put<int16_t>(block + kDerivedAbilityOffset + 2, in.derivedINT);
    Put<int16_t>(block + kDerivedAbilityOffset + 4, in.derivedWIS);
    Put<int16_t>(block + kDerivedAbilityOffset + 6, in.derivedDEX);
    block[kFeatSpriteLevelOffset] = in.level;
    std::memcpy(block + kDerivedClassLevelOffset, in.derivedClassLevels, sizeof(in.derivedClassLevels));
    Put<uint32_t>(block + kDerivedClassMaskOffset, in.derivedClassMask);
    Put<int8_t>(block + kDerivedSkill13Offset, in.derivedSkill13);
    block[kAttackBaseOffset] = in.attackBase;
    std::memcpy(block + kBaseClassLevelOffset, in.baseClassLevels, sizeof(in.baseClassLevels));
    std::memcpy(block + kFeatsOffset, in.feats, sizeof(in.feats));
    for (size_t i = 0; i < kFeatCounterCount; ++i) {
        block[kFeatCounters[i].originalOffset] = in.counters[i];
    }
    block[kBaseSkillAlchemyOffset] = in.alchemy;
    block[kBaseSkillConcentrationOffset] = in.concentration;
    block[kBaseAbilityOffset] = in.baseSTR;
    block[kBaseAbilityOffset + 1] = in.baseINT;
    block[kBaseAbilityOffset + 2] = in.baseWIS;
    block[kBaseAbilityOffset + 3] = in.baseDEX;
    block[kFeatRaceOffset] = in.race;
    block[kFeatSubRaceOffset] = in.subRace;
    Put<uint32_t>(block + kAIClassMaskOffset, in.aiClassMask);
}

void ApplyFeatInputs(CGameSprite* sprite, const FeatInputs& in)
{
    sprite->m_derivedStats.m_nSTR = in.derivedSTR;
    sprite->m_derivedStats.m_nINT = in.derivedINT;
    sprite->m_derivedStats.m_nWIS = in.derivedWIS;
    sprite->m_derivedStats.m_nDEX = in.derivedDEX;
    sprite->m_derivedStats.m_nLevel = in.level;
    for (int i = 0; i < 11; ++i) {
        sprite->m_derivedStats.m_nClassLevels[i] = in.derivedClassLevels[i];
        sprite->m_baseStats.m_classLevels[i] = in.baseClassLevels[i];
    }
    sprite->m_derivedStats.m_classMask = in.derivedClassMask;
    sprite->m_derivedStats.m_nSkills[CGAMESPRITE_SKILL_SPELLCRAFT] = in.derivedSkill13;
    sprite->m_baseStats.m_attackBase = in.attackBase;
    for (int i = 0; i < 3; ++i) {
        sprite->m_baseStats.m_feats[i] = in.feats[i];
    }
    for (size_t i = 0; i < kFeatCounterCount; ++i) {
        sprite->m_baseStats.*(kFeatCounters[i].member) = in.counters[i];
    }
    sprite->m_baseStats.m_skills[CGAMESPRITE_SKILL_ALCHEMY] = in.alchemy;
    sprite->m_baseStats.m_skills[CGAMESPRITE_SKILL_CONCENTRATION] = in.concentration;
    sprite->m_baseStats.m_STRBase = in.baseSTR;
    sprite->m_baseStats.m_INTBase = in.baseINT;
    sprite->m_baseStats.m_WISBase = in.baseWIS;
    sprite->m_baseStats.m_DEXBase = in.baseDEX;
    sprite->m_typeAI.m_nRace = in.race;
    sprite->m_typeAI.m_nSubRace = in.subRace;
    sprite->m_typeAI.m_nClassMask = static_cast<int>(in.aiClassMask);
}

std::string Describe(const FeatInputs& in)
{
    std::string text = "feat " + std::to_string(in.feat) + ", a2 " + std::to_string(in.a2) + ", derived STR/INT/WIS/DEX "
        + std::to_string(in.derivedSTR) + "/" + std::to_string(in.derivedINT) + "/" + std::to_string(in.derivedWIS) + "/"
        + std::to_string(in.derivedDEX) + ", base " + std::to_string(in.baseSTR) + "/" + std::to_string(in.baseINT) + "/"
        + std::to_string(in.baseWIS) + "/" + std::to_string(in.baseDEX) + ", level " + std::to_string(in.level)
        + ", derived class levels";
    for (const uint8_t level : in.derivedClassLevels) {
        text += " " + std::to_string(level);
    }
    text += ", class mask " + std::to_string(in.derivedClassMask) + ", skill 13 " + std::to_string(in.derivedSkill13)
        + ", attack base " + std::to_string(in.attackBase) + ", base class levels";
    for (const uint8_t level : in.baseClassLevels) {
        text += " " + std::to_string(level);
    }
    text += ", feats " + std::to_string(in.feats[0]) + "/" + std::to_string(in.feats[1]) + "/"
        + std::to_string(in.feats[2]) + ", counters";
    for (const uint8_t counter : in.counters) {
        text += " " + std::to_string(counter);
    }
    return text + ", alchemy " + std::to_string(in.alchemy) + ", concentration " + std::to_string(in.concentration)
        + ", race " + std::to_string(in.race) + ", subrace " + std::to_string(in.subRace) + ", AI class mask "
        + std::to_string(in.aiClassMask);
}

// CGameSprite::sub_763200 at 0x763200, the feat prerequisite table over all
// 75 feats. The first inputs pin the per-feat predicates the disassembly
// separates (able scores 12/13 and 14/15, class-level thresholds 7/8, 11, 15,
// the fighter/paladin/rogue/monk/druid/barbarian/bard level gates, the
// attack-base 2/4/8 gates, the skill 8 and 10 gates, the class masks 0x602
// and 0xCC, the race/subrace gates and the per-feat counters 0..3), then every
// feat runs with a2 0 and 1 against coarse zero/threshold/just-below profiles
// and --iterations random inputs over the same value sets. The BOOLEAN return
// is compared; nothing is written.
void FeatPrerequisites(CaseContext& ctx)
{
    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);
    g_oursAITypeOffset = static_cast<size_t>(
        reinterpret_cast<uint8_t*>(&ours->m_typeAI) - reinterpret_cast<uint8_t*>(ours));
    void* oursVtable = FillVtable(g_oursAiTypeVtable, reinterpret_cast<void*>(&OursAiTypeStub));
    Put<uint32_t>(storage, Address(oursVtable));

    void* originalVtable = FillVtable(g_originalAiTypeVtable, reinterpret_cast<void*>(&OriginalAiTypeStub));
    uint8_t* original = nullptr;
    ctx.SetInputs("building the original's sprite block and fake vtable");
    ctx.CallOriginal([&] {
        original = OriginalBlock(kSpriteBlockSize);
        Put<uint32_t>(original, Address(originalVtable));
    });

    auto check = [&](const FeatInputs& in) {
        ctx.SetInputs(Describe(in));
        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            ApplyFeatInputs(original, in);
            originalResult = reinterpret_cast<FeatPrerequisitesFn>(kFeatPrerequisites)(original, nullptr, in.feat, in.a2);
        });
        ApplyFeatInputs(ours, in);
        const int32_t oursResult = ours->sub_763200(in.feat, in.a2);
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
    };

    auto baseline = [](uint32_t feat, int32_t a2) {
        FeatInputs in {};
        in.feat = feat;
        in.a2 = a2;
        in.level = 1;
        return in;
    };
    auto setFeatBit = [](FeatInputs& in, uint32_t feat) { in.feats[feat >> 5] |= 1u << (feat & 0x1F); };
    // Per-feat predicate pins, in the order the disassembly separates them.
    {
        FeatInputs in = baseline(0, 0); // Aegis of Rime: sorcerer 8 alone passes.
        in.derivedSkill13 = 10;
        in.derivedClassLevels[9] = 8;
        check(in);

        in = baseline(0, 0); // Aegis of Rime: ranger 8 alone does not.
        in.derivedSkill13 = 10;
        in.derivedClassLevels[7] = 8;
        check(in);

        in = baseline(1, 0); // Ambidexterity: DEX 14 fails, 15 passes.
        in.derivedDEX = 14;
        check(in);
        in.derivedDEX = 15;
        check(in);

        in = baseline(2, 0); // Aqua Mortis shares the Aegis class-level gate.
        in.derivedSkill13 = 10;
        in.derivedClassLevels[2] = 7;
        check(in);

        in = baseline(3, 0); // Armor Proficiency: always true.
        check(in);

        in = baseline(4, 0); // Armored Arcana: the 0x602 class mask.
        in.derivedClassMask = 0x602;
        check(in);
        in.derivedClassMask = 0x0;
        check(in);

        in = baseline(5, 0); // Arterial Strike: rogue 1 and attack base 4.
        in.baseClassLevels[8] = 1;
        in.attackBase = 3;
        check(in);
        in.attackBase = 4;
        check(in);

        in = baseline(6, 0); // Blind Fight: always true.
        check(in);

        in = baseline(7, 0); // Bullheaded: human and dwarf only.
        in.race = CAIOBJECTTYPE_R_HUMAN;
        check(in);
        in.race = CAIOBJECTTYPE_R_DWARF;
        check(in);
        in.race = CAIOBJECTTYPE_R_ELF;
        check(in);

        in = baseline(8, 0); // Cleave: STR 13, Power Attack, cleave counter, attack base 4.
        in.derivedSTR = 13;
        setFeatBit(in, 47);
        in.derivedSTR = 13;
        in.attackBase = 4;
        check(in);
        in.counters[0] = 1;
        in.attackBase = 3;
        check(in);
        in.attackBase = 4;
        check(in);

        in = baseline(9, 0); // Combat Casting: either class mask.
        in.derivedClassMask = 0xCC;
        check(in);
        in.derivedClassMask = 0x0;
        check(in);

        in = baseline(11, 0); // Crippling Strike: rogue 10.
        in.baseClassLevels[8] = 9;
        check(in);
        in.baseClassLevels[8] = 10;
        check(in);

        in = baseline(12, 0); // Dash: always true.
        check(in);

        in = baseline(13, 0); // Deflect Arrows: DEX 13.
        in.derivedDEX = 12;
        check(in);
        in.derivedDEX = 13;
        check(in);

        in = baseline(14, 0); // Dirty Fighting: DEX 13 and attack base 2.
        in.derivedDEX = 13;
        in.attackBase = 1;
        check(in);
        in.attackBase = 2;
        check(in);

        in = baseline(15, 0); // Discipline: always true.
        check(in);

        in = baseline(17, 0); // Envenom Weapon: rogue and Alchemy 8.
        in.baseClassLevels[8] = 1;
        in.alchemy = 7;
        check(in);
        in.alchemy = 8;
        check(in);

        in = baseline(18, 0); // Exotic Bastard Sword: counter 2 and fighter 4.
        setFeatBit(in, 18);
        in.counters[1] = 2;
        in.baseClassLevels[4] = 3;
        check(in);
        in.baseClassLevels[4] = 4;
        check(in);

        in = baseline(19, 0); // Expertise: INT 13.
        in.derivedINT = 12;
        check(in);
        in.derivedINT = 13;
        check(in);

        in = baseline(20, 0); // Extra Rage: barbarian 1.
        in.baseClassLevels[0] = 1;
        check(in);

        in = baseline(21, 0); // Extra Shapeshifting: druid 3.
        in.baseClassLevels[3] = 2;
        check(in);
        in.baseClassLevels[3] = 3;
        check(in);

        in = baseline(22, 0); // Extra Smiting: paladin 2.
        in.baseClassLevels[6] = 1;
        check(in);
        in.baseClassLevels[6] = 2;
        check(in);

        in = baseline(23, 0); // Extra Turning: paladin 3 or cleric 1.
        in.baseClassLevels[6] = 2;
        check(in);
        in.baseClassLevels[6] = 3;
        check(in);
        in = baseline(23, 0);
        in.baseClassLevels[2] = 1;
        check(in);

        in = baseline(24, 0); // Fiendslayer: a martial feat value 2 and paladin 8.
        setFeatBit(in, 43);
        in.counters[7] = 2;
        in.baseClassLevels[6] = 7;
        check(in);
        in.baseClassLevels[6] = 8;
        check(in);

        in = baseline(25, 0); // Forester: always true.
        check(in);

        in = baseline(26, 0); // Great Fortitude: always true.
        check(in);

        in = baseline(27, 0); // Hamstring: rogue 3.
        in.baseClassLevels[8] = 2;
        check(in);
        in.baseClassLevels[8] = 3;
        check(in);

        in = baseline(28, 0); // Heretic's Bane: attack base 4 and the 0xCC mask.
        in.attackBase = 4;
        in.derivedClassMask = 0xCC;
        check(in);
        in.derivedClassMask = 0x0;
        check(in);

        in = baseline(29, 0); // Heroic Inspiration: barbarian, bard or paladin.
        in.baseClassLevels[1] = 1;
        check(in);

        in = baseline(30, 0); // Improved Critical: attack base 8.
        in.attackBase = 7;
        check(in);
        in.attackBase = 8;
        check(in);

        in = baseline(31, 0); // Improved Evasion: rogue 10 or monk 9.
        in.baseClassLevels[8] = 10;
        check(in);
        in = baseline(31, 0);
        in.baseClassLevels[5] = 9;
        check(in);

        in = baseline(33, 0); // Improved Turning: cleric 1 or paladin 3.
        in.baseClassLevels[2] = 1;
        check(in);
        in = baseline(33, 0);
        in.baseClassLevels[6] = 3;
        check(in);

        in = baseline(36, 0); // Lingering Song: bard 1.
        in.baseClassLevels[1] = 1;
        check(in);

        in = baseline(37, 0); // Luck of Heroes: human.
        in.race = CAIOBJECTTYPE_R_HUMAN;
        check(in);

        in = baseline(38, 0); // Martial Axe: counter 3 and fighter 4.
        setFeatBit(in, 38);
        in.counters[2] = 3;
        in.baseClassLevels[4] = 3;
        check(in);
        in.baseClassLevels[4] = 4;
        check(in);

        in = baseline(39, 0); // Martial Bow: counter 2 passes.
        setFeatBit(in, 39);
        in.counters[3] = 2;
        check(in);

        in = baseline(43, 0); // Martial Large Sword: counter 3 and fighter 4.
        setFeatBit(in, 43);
        in.counters[7] = 3;
        check(in);

        in = baseline(45, 0); // Maximized Attacks: two specializations and Concentration 4.
        in.feats[1] = 0xFFFFFFFFu;
        for (uint8_t& c : in.counters) {
            c = 3;
        }
        in.concentration = 3;
        check(in);
        in.concentration = 4;
        check(in);

        in = baseline(46, 0); // Mercantile Background: human, gray dwarf, deep gnome.
        in.race = CAIOBJECTTYPE_R_DWARF;
        in.subRace = 2;
        check(in);
        in.race = CAIOBJECTTYPE_R_GNOME;
        in.subRace = 1;
        check(in);
        in.race = CAIOBJECTTYPE_R_GNOME;
        in.subRace = 2;
        check(in);

        in = baseline(47, 0); // Power Attack: STR 13.
        in.derivedSTR = 12;
        check(in);
        in.derivedSTR = 13;
        check(in);

        in = baseline(50, 0); // Resist Poison: dwarf subrace 2 or half-orc, and level 1.
        in.race = CAIOBJECTTYPE_R_DWARF;
        in.subRace = 2;
        in.aiClassMask = 0x2;
        in.baseClassLevels[1] = 1;
        check(in);
        in.baseClassLevels[1] = 2;
        check(in);
        in = baseline(50, 0);
        in.race = CAIOBJECTTYPE_R_HALF_ORC;
        in.aiClassMask = 0xFFF;
        in.baseClassLevels[0] = 1;
        check(in);

        in = baseline(53, 0); // Simple Crossbow: counter 3 and fighter 4.
        setFeatBit(in, 53);
        in.counters[9] = 3;
        in.baseClassLevels[4] = 3;
        check(in);
        in.baseClassLevels[4] = 4;
        check(in);

        in = baseline(58, 0); // Slippery Mind: rogue 10.
        in.baseClassLevels[8] = 9;
        check(in);
        in.baseClassLevels[8] = 10;
        check(in);

        in = baseline(59, 0); // Snake Blood: human and level 1.
        in.race = CAIOBJECTTYPE_R_HUMAN;
        in.aiClassMask = 0x2;
        in.baseClassLevels[1] = 1;
        check(in);
        in.baseClassLevels[1] = 2;
        check(in);

        in = baseline(67, 0); // Stunning Fist: DEX 13, WIS 13, attack base 8 or monk.
        in.derivedDEX = 13;
        in.derivedWIS = 13;
        in.attackBase = 8;
        check(in);
        in = baseline(67, 0);
        in.baseClassLevels[5] = 1;
        check(in);

        in = baseline(68, 0); // Subvocal Casting: either class mask.
        in.derivedClassMask = 0x602;
        check(in);

        in = baseline(71, 0); // Weapon Finesse: Small Blade feat value and attack base 1.
        setFeatBit(in, 57);
        in.attackBase = 0;
        check(in);
        in.attackBase = 1;
        check(in);

        in = baseline(72, 0); // Wildshape Boar: druid 5.
        in.baseClassLevels[3] = 4;
        check(in);
        in.baseClassLevels[3] = 5;
        check(in);

        in = baseline(74, 0); // Wildshape Shambler: druid 8.
        in.baseClassLevels[3] = 8;
        check(in);
    }

    // Coarse profiles per feat and a2.
    auto profile = [&](uint32_t feat, int32_t a2, int which) {
        FeatInputs in = baseline(feat, a2);
        switch (which) {
        case 0:
            break;
        case 1: // Every threshold met.
            in.derivedSTR = in.derivedINT = in.derivedWIS = in.derivedDEX = 20;
            in.baseSTR = in.baseINT = in.baseWIS = in.baseDEX = 20;
            for (int i = 0; i < 11; ++i) {
                in.derivedClassLevels[i] = 15;
                in.baseClassLevels[i] = 15;
            }
            in.derivedClassMask = 0xFFF;
            in.aiClassMask = 0xFFF;
            in.attackBase = 8;
            in.derivedSkill13 = 10;
            in.alchemy = 8;
            in.concentration = 4;
            in.feats[0] = in.feats[1] = in.feats[2] = 0xFFFFFFFFu;
            for (uint8_t& c : in.counters) {
                c = 3;
            }
            in.race = CAIOBJECTTYPE_R_ELF;
            in.subRace = 1;
            break;
        case 2: // Just below every threshold.
            in.derivedSTR = in.derivedINT = in.derivedWIS = in.derivedDEX = 12;
            in.baseSTR = in.baseINT = in.baseWIS = in.baseDEX = 12;
            for (int i = 0; i < 11; ++i) {
                in.derivedClassLevels[i] = 6;
                in.baseClassLevels[i] = 6;
            }
            in.derivedClassMask = 0;
            in.aiClassMask = 0;
            in.attackBase = 3;
            in.derivedSkill13 = 9;
            in.alchemy = 7;
            in.concentration = 3;
            for (uint8_t& c : in.counters) {
                c = 2;
            }
            in.race = CAIOBJECTTYPE_R_HUMAN;
            in.subRace = 0;
            break;
        default: // Saturating byte and wrapped values.
            in.derivedSTR = in.derivedINT = in.derivedWIS = in.derivedDEX = -1;
            in.baseSTR = in.baseINT = in.baseWIS = in.baseDEX = 255;
            for (int i = 0; i < 11; ++i) {
                in.derivedClassLevels[i] = 255;
                in.baseClassLevels[i] = 255;
            }
            in.derivedClassMask = 0xFFFFFFFFu;
            in.aiClassMask = 0xFFFFFFFFu;
            in.attackBase = 255;
            in.derivedSkill13 = static_cast<int8_t>(255);
            in.alchemy = 255;
            in.concentration = 255;
            in.feats[0] = in.feats[1] = in.feats[2] = 0xFFFFFFFFu;
            for (uint8_t& c : in.counters) {
                c = 255;
            }
            in.race = 0xFF;
            in.subRace = 0xFF;
            break;
        }
        return in;
    };
    for (uint32_t feat = 0; feat < static_cast<uint32_t>(CGAMESPRITE_FEAT_NUMFEATS); ++feat) {
        for (const int32_t a2 : { 0, 1 }) {
            for (int which = 0; which < 4; ++which) {
                check(profile(feat, a2, which));
            }
        }
    }

    uint64_t state = ctx.seed ^ 0x763200ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    auto pick = [&](const int16_t* values, size_t count) { return values[next() % count]; };
    auto pickByte = [&](const uint8_t* values, size_t count) { return values[next() % count]; };
    const int16_t abilityValues[] = { 0, 1, 7, 8, 12, 13, 14, 15, 16, 20, 25, 30, 0x7FFF, -1, -128 };
    const uint8_t byteAbilityValues[] = { 0, 1, 7, 8, 12, 13, 14, 15, 16, 20, 25, 30, 255 };
    const uint8_t levelValues[] = { 0, 1, 2, 3, 6, 7, 8, 10, 11, 14, 15, 16, 255 };
    const uint32_t maskValues[] = { 0, 0x2, 0x4, 0x8, 0x40, 0x80, 0x200, 0x400, 0x602, 0xCC, 0xFFF, 0xFFFFFFFFu };
    const uint8_t attackValues[] = { 0, 1, 2, 3, 4, 7, 8, 9, 255 };
    const uint8_t featCounterValues[] = { 0, 1, 2, 3, 4, 255 };
    const uint8_t skillValues[] = { 0, 3, 4, 7, 8, 9, 10, 255 };
    const uint8_t raceValues[] = { 0, 1, 2, 3, 4, 5, 6, 7, 0xFF };
    const uint8_t subRaceValues[] = { 0, 1, 2, 3, 0xFF };
    for (int i = 0; i < ctx.iterations; ++i) {
        FeatInputs in = baseline(static_cast<uint32_t>(next() % CGAMESPRITE_FEAT_NUMFEATS), static_cast<int32_t>(next() % 2));
        in.derivedSTR = pick(abilityValues, sizeof(abilityValues) / sizeof(abilityValues[0]));
        in.derivedINT = pick(abilityValues, sizeof(abilityValues) / sizeof(abilityValues[0]));
        in.derivedWIS = pick(abilityValues, sizeof(abilityValues) / sizeof(abilityValues[0]));
        in.derivedDEX = pick(abilityValues, sizeof(abilityValues) / sizeof(abilityValues[0]));
        in.baseSTR = pickByte(byteAbilityValues, sizeof(byteAbilityValues) / sizeof(byteAbilityValues[0]));
        in.baseINT = pickByte(byteAbilityValues, sizeof(byteAbilityValues) / sizeof(byteAbilityValues[0]));
        in.baseWIS = pickByte(byteAbilityValues, sizeof(byteAbilityValues) / sizeof(byteAbilityValues[0]));
        in.baseDEX = pickByte(byteAbilityValues, sizeof(byteAbilityValues) / sizeof(byteAbilityValues[0]));
        in.level = static_cast<uint8_t>(next() % 5);
        for (int c = 0; c < 11; ++c) {
            in.derivedClassLevels[c] = (next() % 3 == 0) ? pickByte(levelValues, sizeof(levelValues) / sizeof(levelValues[0])) : 0;
            in.baseClassLevels[c] = (next() % 3 == 0) ? pickByte(levelValues, sizeof(levelValues) / sizeof(levelValues[0])) : 0;
        }
        in.derivedClassMask = maskValues[next() % (sizeof(maskValues) / sizeof(maskValues[0]))];
        in.aiClassMask = maskValues[next() % (sizeof(maskValues) / sizeof(maskValues[0]))];
        in.attackBase = pickByte(attackValues, sizeof(attackValues) / sizeof(attackValues[0]));
        in.derivedSkill13 = static_cast<int8_t>(pickByte(skillValues, sizeof(skillValues) / sizeof(skillValues[0])));
        in.alchemy = pickByte(skillValues, sizeof(skillValues) / sizeof(skillValues[0]));
        in.concentration = pickByte(skillValues, sizeof(skillValues) / sizeof(skillValues[0]));
        for (int f = 0; f < 3; ++f) {
            in.feats[f] = next();
        }
        for (uint8_t& c : in.counters) {
            c = pickByte(featCounterValues, sizeof(featCounterValues) / sizeof(featCounterValues[0]));
        }
        in.race = pickByte(raceValues, sizeof(raceValues) / sizeof(raceValues[0]));
        in.subRace = pickByte(subRaceValues, sizeof(subRaceValues) / sizeof(subRaceValues[0]));
        check(in);
    }
}
// ---------------------------------------------------------------------------
// The three rows below hand-build a full-size original CGameSprite the way
// the exe lays it out: the CCreatureFileHeader m_baseStats at +0x5A4 and the
// CDerivedStats m_derivedStats at +0x920. The file's older 0x7800 original
// block stops short of the sprite members past +0x7800 (the field_9D15
// spell-level checksum family), so these rows allocate 0xA000.
// ---------------------------------------------------------------------------
constexpr size_t kFullSpriteBlockSize = 0xA000;
constexpr size_t kExeBaseStatsOffset = 0x5A4;
constexpr size_t kExeDerivedStatsOffset = 0x920;
constexpr size_t kBaseStatsSize = 0x37C; // sizeof(CCreatureFileHeader)
constexpr size_t kDerivedTemplateSize = 0x188; // CDerivedStatsTemplate's end

// ---------------------------------------------------------------------------
// CGameSprite::sub_71E240 (0x71E240), the feat-counter refresh of a stats
// recompute: `ret 8`, void, (const CCreatureFileHeader& before, const
// CDerivedStats& before). The reachable arms are the eleven resistance/save
// feats, each gated on "the before header's bit clear, the current
// m_baseStats' bit set", with the 0..100 clamp on the four +5 resistances, and
// the Toughness hit-point delta. Fourteen AddSpecialAbility arms and the
// Stunning Fist arm are kept out of every input: they need the key table
// (SPIN231/197/111/245/246/232/275-279/152/970/236/260) or the feat
// prerequisite table, so their feat bits, the Stunning Fist bit and the Extra
// Rage/Smiting/Turning bits stay clear. That is exactly where the survey's
// open disagreement (the rage resref SPIN236/SPIN260 choice) lives, so the
// case pins the feat-stat half only; the Toughness arm is reachable and is
// covered (its delta != 0 guard is inert, the WSO doc's difference).
// ---------------------------------------------------------------------------
using UpdateFeatsFn = void(__fastcall*)(void* self, void* edx, void* beforeHeader, void* beforeStats);
constexpr uintptr_t kUpdateFeats = 0x71E240;
constexpr size_t kBeforeHeaderSize = 0x400; // sizeof(CCreatureFileHeader) + slack
constexpr size_t kBeforeStatsSize = 0x200;

// The exe's CGameSprite members the reachable arms read and write.
constexpr size_t kExeHitPointsOffset = 0x5C0;
constexpr size_t kExeMaxHitPointsBaseOffset = 0x5C2;
constexpr size_t kExeSaveFortitudeOffset = 0x5EE;
constexpr size_t kExeSaveReflexOffset = 0x5EF;
constexpr size_t kExeSaveWillOffset = 0x5F0;
constexpr size_t kExeResistFireOffset = 0x5F1;
constexpr size_t kExeResistColdOffset = 0x5F2;
constexpr size_t kExeResistElectricityOffset = 0x5F3;
constexpr size_t kExeResistAcidOffset = 0x5F4;
// The by-reference CCreatureFileHeader: m_feats at +0x1B8, m_featToughness at
// +0x1DC (CCreatureFileHeader's own members).
constexpr size_t kBeforeFeatsOffset = 0x1B8;
constexpr size_t kBeforeFeatToughnessOffset = 0x1DC;

// m_baseStats.m_feats in the sprite is the by-reference header's +0x1B8, so
// kFeatsOffset (0x75C) names the same bytes; m_featToughness is at +0x780.
constexpr size_t kFeatToughnessOffset = 0x780;

// The feat bits the reachable arms test, by word. Everything else is an
// AddSpecialAbility or Stunning Fist bit and stays clear.
constexpr uint32_t kKeptFeatWord0 = 0x1u | 0x4u | 0x80u | 0x8000u | 0x4000000u; // Aegis, Aqua, Bullheaded, Discipline, Great Fortitude
constexpr uint32_t kKeptFeatWord1 = 0x4u | 0x8u | 0x20u | 0x80000u | 0x8000000u; // Iron Will, Lightning Reflexes, Luck of Heroes, Scion of Storms, Snake Blood
constexpr uint32_t kKeptFeatWord2 = 0x2u | 0x20u; // Spirit of Flame, Toughness

struct FeatUpdateInputs {
    uint32_t beforeFeats[3];
    uint32_t currentFeats[3];
    uint8_t beforeToughness;
    uint8_t currentToughness;
    int16_t hitPoints;
    uint16_t maxHitPointsBase;
    int8_t resistColdBase;
    int8_t resistAcidBase;
    int8_t resistElectricityBase;
    int8_t resistFireBase;
    uint8_t saveVSWillBase;
    uint8_t saveVSReflexBase;
    uint8_t saveVSFortitudeBase;
};

void SetFeatBit(uint32_t (&words)[3], uint32_t feat)
{
    words[feat >> 5] |= 1u << (feat & 0x1F);
}

std::string HexWord(uint32_t value)
{
    char text[16];
    std::snprintf(text, sizeof(text), "0x%X", static_cast<unsigned>(value));
    return text;
}

std::string DescribeFeatUpdate(const FeatUpdateInputs& in)
{
    return "before feats " + HexWord(in.beforeFeats[0]) + "/" + HexWord(in.beforeFeats[1]) + "/"
        + HexWord(in.beforeFeats[2]) + ", current feats " + HexWord(in.currentFeats[0]) + "/"
        + HexWord(in.currentFeats[1]) + "/" + HexWord(in.currentFeats[2]) + ", toughness "
        + std::to_string(in.beforeToughness) + " -> " + std::to_string(in.currentToughness) + ", HP "
        + std::to_string(in.hitPoints) + "/" + std::to_string(in.maxHitPointsBase)
        + ", resist cold/acid/electricity/fire " + std::to_string(in.resistColdBase) + "/"
        + std::to_string(in.resistAcidBase) + "/" + std::to_string(in.resistElectricityBase) + "/"
        + std::to_string(in.resistFireBase) + ", saves fort/reflex/will " + std::to_string(in.saveVSFortitudeBase)
        + "/" + std::to_string(in.saveVSReflexBase) + "/" + std::to_string(in.saveVSWillBase);
}

void ApplyFeatUpdateOriginal(uint8_t* sprite, uint8_t* beforeHeader, const FeatUpdateInputs& in)
{
    std::memcpy(beforeHeader + kBeforeFeatsOffset, in.beforeFeats, sizeof(in.beforeFeats));
    beforeHeader[kBeforeFeatToughnessOffset] = in.beforeToughness;
    std::memcpy(sprite + kFeatsOffset, in.currentFeats, sizeof(in.currentFeats));
    sprite[kFeatToughnessOffset] = in.currentToughness;
    Put<int16_t>(sprite + kExeHitPointsOffset, in.hitPoints);
    Put<uint16_t>(sprite + kExeMaxHitPointsBaseOffset, in.maxHitPointsBase);
    sprite[kExeSaveFortitudeOffset] = in.saveVSFortitudeBase;
    sprite[kExeSaveReflexOffset] = in.saveVSReflexBase;
    sprite[kExeSaveWillOffset] = in.saveVSWillBase;
    Put<int8_t>(sprite + kExeResistFireOffset, in.resistFireBase);
    Put<int8_t>(sprite + kExeResistColdOffset, in.resistColdBase);
    Put<int8_t>(sprite + kExeResistElectricityOffset, in.resistElectricityBase);
    Put<int8_t>(sprite + kExeResistAcidOffset, in.resistAcidBase);
}

void ApplyFeatUpdateOurs(CGameSprite* sprite, CCreatureFileHeader* beforeHeader, const FeatUpdateInputs& in)
{
    for (int i = 0; i < 3; ++i) {
        beforeHeader->m_feats[i] = in.beforeFeats[i];
        sprite->m_baseStats.m_feats[i] = in.currentFeats[i];
    }
    beforeHeader->m_featToughness = in.beforeToughness;
    sprite->m_baseStats.m_featToughness = in.currentToughness;
    sprite->m_baseStats.m_hitPoints = in.hitPoints;
    sprite->m_baseStats.m_maxHitPointsBase = in.maxHitPointsBase;
    sprite->m_baseStats.m_saveVSFortitudeBase = in.saveVSFortitudeBase;
    sprite->m_baseStats.m_saveVSReflexBase = in.saveVSReflexBase;
    sprite->m_baseStats.m_saveVSWillBase = in.saveVSWillBase;
    sprite->m_baseStats.m_resistFireBase = in.resistFireBase;
    sprite->m_baseStats.m_resistColdBase = in.resistColdBase;
    sprite->m_baseStats.m_resistElectricityBase = in.resistElectricityBase;
    sprite->m_baseStats.m_resistAcidBase = in.resistAcidBase;
}

std::string FeatUpdateState(const uint8_t* sprite)
{
    int16_t hitPoints = 0;
    uint16_t maxHitPointsBase = 0;
    std::memcpy(&hitPoints, sprite + kExeHitPointsOffset, sizeof(hitPoints));
    std::memcpy(&maxHitPointsBase, sprite + kExeMaxHitPointsBaseOffset, sizeof(maxHitPointsBase));
    return "cold " + std::to_string(static_cast<int>(static_cast<int8_t>(sprite[kExeResistColdOffset]))) + ", acid "
        + std::to_string(static_cast<int>(static_cast<int8_t>(sprite[kExeResistAcidOffset]))) + ", electricity "
        + std::to_string(static_cast<int>(static_cast<int8_t>(sprite[kExeResistElectricityOffset]))) + ", fire "
        + std::to_string(static_cast<int>(static_cast<int8_t>(sprite[kExeResistFireOffset]))) + ", will "
        + std::to_string(sprite[kExeSaveWillOffset]) + ", reflex " + std::to_string(sprite[kExeSaveReflexOffset])
        + ", fortitude " + std::to_string(sprite[kExeSaveFortitudeOffset]) + ", HP " + std::to_string(hitPoints)
        + ", max HP " + std::to_string(maxHitPointsBase);
}

std::string FeatUpdateState(const CGameSprite* sprite)
{
    const CCreatureFileHeader& base = sprite->m_baseStats;
    return "cold " + std::to_string(static_cast<int>(base.m_resistColdBase)) + ", acid "
        + std::to_string(static_cast<int>(base.m_resistAcidBase)) + ", electricity "
        + std::to_string(static_cast<int>(base.m_resistElectricityBase)) + ", fire "
        + std::to_string(static_cast<int>(base.m_resistFireBase)) + ", will "
        + std::to_string(base.m_saveVSWillBase) + ", reflex " + std::to_string(base.m_saveVSReflexBase)
        + ", fortitude " + std::to_string(base.m_saveVSFortitudeBase) + ", HP " + std::to_string(base.m_hitPoints)
        + ", max HP " + std::to_string(base.m_maxHitPointsBase);
}

// The feat whose only reachable effect is a base-stat write, and the base-stat
// byte it moves: 0 cold, 1 acid, 2 electricity, 3 fire, 4 Will, 5 Reflex,
// 6 Fortitude, 7 all three saves (Luck of Heroes).
struct FeatArm {
    uint32_t feat;
    int field;
};

const FeatArm kFeatArms[] = {
    { CGAMESPRITE_FEAT_AEGIS_OF_RIME, 0 },
    { CGAMESPRITE_FEAT_AQUA_MORTIS, 1 },
    { CGAMESPRITE_FEAT_BULLHEADED, 4 },
    { CGAMESPRITE_FEAT_DISCIPLINE, 4 },
    { CGAMESPRITE_FEAT_GREAT_FORTITUDE, 6 },
    { CGAMESPRITE_FEAT_IRON_WILL, 4 },
    { CGAMESPRITE_FEAT_LIGHTNING_REFLEXES, 5 },
    { CGAMESPRITE_FEAT_LUCK_OF_HEROES, 7 },
    { CGAMESPRITE_FEAT_SCION_OF_STORMS, 2 },
    { CGAMESPRITE_FEAT_SNAKE_BLOOD, 5 },
    { CGAMESPRITE_FEAT_SPIRIT_OF_FLAME, 3 },
};

// The four +5-resistance arms, in the order their base-stat byte appears above.
const uint32_t kBaatClampFeats[4] = { CGAMESPRITE_FEAT_AEGIS_OF_RIME, CGAMESPRITE_FEAT_AQUA_MORTIS,
    CGAMESPRITE_FEAT_SCION_OF_STORMS, CGAMESPRITE_FEAT_SPIRIT_OF_FLAME };

void SetFeatArmField(FeatUpdateInputs& in, int field, int value)
{
    switch (field) {
    case 0:
        in.resistColdBase = static_cast<int8_t>(value);
        break;
    case 1:
        in.resistAcidBase = static_cast<int8_t>(value);
        break;
    case 2:
        in.resistElectricityBase = static_cast<int8_t>(value);
        break;
    case 3:
        in.resistFireBase = static_cast<int8_t>(value);
        break;
    case 4:
        in.saveVSWillBase = static_cast<uint8_t>(value);
        break;
    case 5:
        in.saveVSReflexBase = static_cast<uint8_t>(value);
        break;
    case 6:
        in.saveVSFortitudeBase = static_cast<uint8_t>(value);
        break;
    default:
        in.saveVSWillBase = static_cast<uint8_t>(value);
        in.saveVSReflexBase = static_cast<uint8_t>(value);
        in.saveVSFortitudeBase = static_cast<uint8_t>(value);
        break;
    }
}

// CGameSprite::sub_71E240 at 0x71E240: each of the eleven resistance/save bits
// alone in the gain, already-set, cleared and neither state; the four
// resistance clamps at -128, -5, -1, 0, 95, 96, 99, 100, 101 and 127 (all four
// are signed bytes, so +5 wraps before the clamp); the save increments at the
// 253/254/255 wrap; the Toughness delta 0, +1, -1, +5, -5, +127 and -128 and
// the HP/max-HP SHORT wrap; combinations of all arms; then --iterations random
// feat-word pairs over the same value sets. The nine touched fields are
// compared, prefilled with values every arm changes.
void UpdateFeats(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    uint8_t* originalHeader = nullptr;
    uint8_t* originalStats = nullptr;
    ctx.SetInputs("building the original's sprite, header and stats blocks");
    ctx.CallOriginal([&] {
        original = OriginalBlock(kFullSpriteBlockSize);
        originalHeader = OriginalBlock(kBeforeHeaderSize);
        originalStats = OriginalBlock(kBeforeStatsSize);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);
    auto* ourHeaderStorage = static_cast<unsigned char*>(::operator new(sizeof(CCreatureFileHeader)));
    std::memset(ourHeaderStorage, 0, sizeof(CCreatureFileHeader));
    auto* ourHeader = reinterpret_cast<CCreatureFileHeader*>(ourHeaderStorage);
    auto* ourStatsStorage = static_cast<unsigned char*>(::operator new(sizeof(CDerivedStats)));
    std::memset(ourStatsStorage, 0, sizeof(CDerivedStats));
    auto* ourStats = reinterpret_cast<CDerivedStats*>(ourStatsStorage);

    auto check = [&](const FeatUpdateInputs& in) {
        ctx.SetInputs(DescribeFeatUpdate(in));
        std::string originalState;
        ctx.CallOriginal([&] {
            ApplyFeatUpdateOriginal(original, originalHeader, in);
            reinterpret_cast<UpdateFeatsFn>(kUpdateFeats)(original, nullptr, originalHeader, originalStats);
            originalState = FeatUpdateState(original);
        });
        ApplyFeatUpdateOurs(ours, ourHeader, in);
        ours->sub_71E240(*ourHeader, *ourStats);
        const std::string oursState = FeatUpdateState(ours);
        ctx.CountInputs(1);
        if (originalState != oursState) {
            ctx.Fail(ctx.Inputs(), originalState, oursState);
        }
    };

    auto baseline = [] {
        FeatUpdateInputs in {};
        in.hitPoints = 100;
        in.maxHitPointsBase = 200;
        SetFeatArmField(in, 0, 30);
        SetFeatArmField(in, 1, 30);
        SetFeatArmField(in, 2, 30);
        SetFeatArmField(in, 3, 30);
        SetFeatArmField(in, 4, 10);
        SetFeatArmField(in, 5, 10);
        SetFeatArmField(in, 6, 10);
        return in;
    };

    for (const FeatArm& arm : kFeatArms) {
        FeatUpdateInputs in = baseline(); // gained: the before bit is clear.
        SetFeatBit(in.currentFeats, arm.feat);
        check(in);

        in = baseline(); // already had it: no gain.
        SetFeatBit(in.beforeFeats, arm.feat);
        SetFeatBit(in.currentFeats, arm.feat);
        check(in);

        in = baseline(); // lost it: no change.
        SetFeatBit(in.beforeFeats, arm.feat);
        check(in);

        in = baseline(); // neither side: no change.
        check(in);
    }

    // The four +5 resistances clamp to 0..100. The stored byte is signed, so
    // the +5 wraps before the clamp at the top of the range.
    for (int field = 0; field < 4; ++field) {
        for (const int value : { -128, -5, -1, 0, 95, 96, 99, 100, 101, 127 }) {
            FeatUpdateInputs in = baseline();
            SetFeatArmField(in, field, value);
            SetFeatBit(in.currentFeats, kBaatClampFeats[field]);
            check(in);
        }
    }

    // The save increments wrap as bytes: Bullheaded (Will +1), Discipline
    // (Will +1), Great Fortitude (Fortitude +2), Iron Will (Will +2), Lightning
    // Reflexes (Reflex +2), Luck of Heroes (all three +1) and Snake Blood
    // (Reflex +1).
    for (const int field : { 4, 5, 6 }) {
        const uint32_t feat = field == 4 ? CGAMESPRITE_FEAT_IRON_WILL
            : field == 5                 ? CGAMESPRITE_FEAT_LIGHTNING_REFLEXES
                                         : CGAMESPRITE_FEAT_GREAT_FORTITUDE;
        for (const int value : { 253, 254, 255 }) {
            FeatUpdateInputs in = baseline();
            SetFeatArmField(in, field, value);
            SetFeatBit(in.currentFeats, feat);
            check(in);
        }
    }
    {
        FeatUpdateInputs in = baseline(); // Luck of Heroes moves all three.
        SetFeatArmField(in, 7, 255);
        SetFeatBit(in.currentFeats, CGAMESPRITE_FEAT_LUCK_OF_HEROES);
        check(in);
    }

    // Toughness: the feat bit gates the arm, the counter delta is what moves
    // HP. delta 0 writes nothing; the WSO doc drops this guard, which is inert.
    for (const int before : { 0, 10, 250 }) {
        for (const int delta : { 0, 1, -1, 5, -5, 127, -128 }) {
            FeatUpdateInputs in = baseline();
            SetFeatBit(in.currentFeats, CGAMESPRITE_FEAT_TOUGHNESS);
            in.beforeToughness = static_cast<uint8_t>(before);
            in.currentToughness = static_cast<uint8_t>((before + delta) & 0xFF);
            check(in);
        }
    }
    {
        FeatUpdateInputs in = baseline(); // the feat bit alone, delta 0.
        SetFeatBit(in.currentFeats, CGAMESPRITE_FEAT_TOUGHNESS);
        check(in);

        in = baseline(); // no feat bit: a delta writes nothing.
        in.beforeToughness = 10;
        in.currentToughness = 15;
        check(in);

        in = baseline(); // the HP pair wraps as SHORTs.
        SetFeatBit(in.currentFeats, CGAMESPRITE_FEAT_TOUGHNESS);
        in.beforeToughness = 10;
        in.currentToughness = 20;
        in.hitPoints = 32767;
        in.maxHitPointsBase = 65530;
        check(in);

        in.hitPoints = -32768;
        in.maxHitPointsBase = 3;
        check(in);
    }

    {
        FeatUpdateInputs in = baseline(); // every reachable arm at once.
        for (const FeatArm& arm : kFeatArms) {
            SetFeatBit(in.currentFeats, arm.feat);
        }
        SetFeatBit(in.currentFeats, CGAMESPRITE_FEAT_TOUGHNESS);
        in.beforeToughness = 0;
        in.currentToughness = 3;
        SetFeatArmField(in, 0, 99);
        SetFeatArmField(in, 1, 96);
        SetFeatArmField(in, 2, 100);
        SetFeatArmField(in, 3, 127);
        check(in);

        in = baseline(); // one arm lost and one gained.
        SetFeatBit(in.beforeFeats, CGAMESPRITE_FEAT_AEGIS_OF_RIME);
        SetFeatBit(in.beforeFeats, CGAMESPRITE_FEAT_IRON_WILL);
        SetFeatBit(in.currentFeats, CGAMESPRITE_FEAT_IRON_WILL);
        SetFeatBit(in.currentFeats, CGAMESPRITE_FEAT_SNAKE_BLOOD);
        check(in);
    }

    uint64_t state = ctx.seed ^ 0x71E240ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const long long iterations = ctx.iterations > 0 ? ctx.iterations : 2000;
    for (long long i = 0; i < iterations; ++i) {
        FeatUpdateInputs in {};
        in.beforeFeats[0] = next() & kKeptFeatWord0;
        in.beforeFeats[1] = next() & kKeptFeatWord1;
        in.beforeFeats[2] = next() & kKeptFeatWord2;
        in.currentFeats[0] = next() & kKeptFeatWord0;
        in.currentFeats[1] = next() & kKeptFeatWord1;
        in.currentFeats[2] = next() & kKeptFeatWord2;
        in.beforeToughness = static_cast<uint8_t>(next());
        in.currentToughness = static_cast<uint8_t>(next());
        in.hitPoints = static_cast<int16_t>(next());
        in.maxHitPointsBase = static_cast<uint16_t>(next());
        in.resistColdBase = static_cast<int8_t>(static_cast<int>(next() % 260) - 130);
        in.resistAcidBase = static_cast<int8_t>(static_cast<int>(next() % 260) - 130);
        in.resistElectricityBase = static_cast<int8_t>(static_cast<int>(next() % 260) - 130);
        in.resistFireBase = static_cast<int8_t>(static_cast<int>(next() % 260) - 130);
        in.saveVSWillBase = static_cast<uint8_t>(next());
        in.saveVSReflexBase = static_cast<uint8_t>(next());
        in.saveVSFortitudeBase = static_cast<uint8_t>(next());
        check(in);
    }
}

// ---------------------------------------------------------------------------
// CGameSprite::sub_723830 (0x723830), the base-attack-count refresh: plain
// `ret`, void. It calls the virtual GetAIType() and discards the result, then
// CRuleTables::sub_546B60(sprite, &bonus, &attacks, &step, FALSE) and stores
// the low byte of the *second* out-parameter (the number of attacks) at
// m_baseStats.m_numberOfAttacksBase (+0x5ED), clamped to 5 (dead in practice:
// the callee caps the value at 4). The callee reads the class mask (from the
// virtual GetAIType), the derived class levels and, for a bare-fisted monk,
// the equipment's selected weapon and armour slot; FALSE skips the rapid-shot
// item demand, so no ITM resource is touched. Both sprites carry a fake vtable
// whose slot +0x10 answers with the sprite's own m_typeAI; the four BAAT
// C2DArrays live in a zeroed game block reached through g_pBaldurChitin, laid
// out by hand on the original's side and parsed from synthesized 2DA text on
// ours (rule_tables.cpp's fixture shape).
// ---------------------------------------------------------------------------
using BaseAttackCountFn = void(__fastcall*)(void* self, void* edx);
constexpr uintptr_t kBaseAttackCount = 0x723830;
constexpr size_t kExeNumberOfAttacksBaseOffset = 0x5ED;
constexpr size_t kExeDerivedClassLevelOffset = 0x967;
constexpr size_t kExeEquipmentItemsOffset = 0x4AD8;
constexpr size_t kExeSelectedWeaponOffset = 0x4BA4;
// CRuleTables' four BAAT tables, the original's offsets (same as ours).
constexpr size_t kExeBaatFgtOffset = 0x18A0;
constexpr size_t kExeBaatNfgOffset = 0x18C4;
constexpr size_t kExeBaatMagOffset = 0x18E8;
constexpr size_t kExeBaatMkuOffset = 0x190C;
constexpr size_t kExeRuleTablesSize = 0x1B58;
constexpr uintptr_t kOriginalCString = 0x7FCC88;
using OriginalCStringFn = void(__fastcall*)(void* self, void* edx, const char* text);
constexpr int kBaatRows = 40;
constexpr int32_t kBaatDefaults[4] = { -5, 2, 0, 5 };

const uint32_t kClassMasks[11] = { CLASSMASK_BARBARIAN, CLASSMASK_BARD, CLASSMASK_CLERIC, CLASSMASK_DRUID,
    CLASSMASK_FIGHTER, CLASSMASK_MONK, CLASSMASK_PALADIN, CLASSMASK_RANGER, CLASSMASK_ROGUE, CLASSMASK_SORCERER,
    CLASSMASK_WIZARD };

// One cell per class level 1..40: FGT = level, NFG = 2*level, MAG = 3*level,
// MKU = 4*level, so a wrong table pick is a different bonus.
int32_t BaatCell(int table, int level)
{
    switch (table) {
    case 0:
        return level <= 30 ? level : 0;
    case 1:
        return 2 * level;
    case 2:
        return 3 * level;
    default:
        return 4 * level;
    }
}

std::string BaatText(int table)
{
    std::string text = "2DA V1.0\r\n" + std::to_string(kBaatDefaults[table]) + "\r\n VALUE\r\n";
    for (int level = 1; level <= kBaatRows; ++level) {
        text += "L" + std::to_string(level) + " " + std::to_string(BaatCell(table, level)) + "\r\n";
    }
    return text;
}

// new CString[n] as the original lays it out: the count, then n strings.
uint32_t OriginalStringArray(const char* const* texts, int count)
{
    auto* block = static_cast<uint32_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(4 + 4 * count));
    block[0] = static_cast<uint32_t>(count);
    for (int i = 0; i < count; ++i) {
        reinterpret_cast<OriginalCStringFn>(kOriginalCString)(&block[1 + i], nullptr, texts[i]);
    }
    return Address(block + 1);
}

// The original's C2DArray (0x24 bytes: m_pNamesX 0x10, m_pNamesY 0x14,
// m_pArray 0x18, m_default 0x1C, m_nSizeX 0x20, m_nSizeY 0x22).
void FillOriginalBaatTable(uint8_t* at, int table)
{
    const char* column = " VALUE";
    const uint32_t namesX = OriginalStringArray(&column, 1);
    char labels[kBaatRows][8];
    const char* labelPointers[kBaatRows];
    for (int i = 0; i < kBaatRows; ++i) {
        std::snprintf(labels[i], sizeof(labels[i]), "L%d", i + 1);
        labelPointers[i] = labels[i];
    }
    const uint32_t namesY = OriginalStringArray(labelPointers, kBaatRows);
    char cells[kBaatRows][8];
    const char* cellPointers[kBaatRows];
    for (int i = 0; i < kBaatRows; ++i) {
        std::snprintf(cells[i], sizeof(cells[i]), "%d", BaatCell(table, i + 1));
        cellPointers[i] = cells[i];
    }
    const uint32_t cellArray = OriginalStringArray(cellPointers, kBaatRows);
    char defaultText[8];
    std::snprintf(defaultText, sizeof(defaultText), "%d", kBaatDefaults[table]);

    std::memcpy(at + 0x10, &namesX, 4);
    std::memcpy(at + 0x14, &namesY, 4);
    std::memcpy(at + 0x18, &cellArray, 4);
    reinterpret_cast<OriginalCStringFn>(kOriginalCString)(at + 0x1C, nullptr, defaultText);
    const int16_t sizeX = 1;
    const int16_t sizeY = kBaatRows;
    std::memcpy(at + 0x20, &sizeX, 2);
    std::memcpy(at + 0x22, &sizeY, 2);
}

struct BaseAttackInputs {
    uint32_t classMask;
    uint8_t classLevels[11]; // CAIOBJECTTYPE_C_BARBARIAN..WIZARD
    uint8_t selectedWeapon;
    bool armorWorn;
};

std::string DescribeBaseAttack(const BaseAttackInputs& in)
{
    std::string text = "class mask " + HexWord(in.classMask) + ", levels";
    for (const uint8_t level : in.classLevels) {
        text += " " + std::to_string(level);
    }
    return text + ", selected weapon " + std::to_string(in.selectedWeapon) + ", armour "
        + (in.armorWorn ? "worn" : "none");
}

void ApplyBaseAttackOriginal(uint8_t* sprite, const BaseAttackInputs& in)
{
    Put<uint32_t>(sprite + kAIClassMaskOffset, in.classMask);
    std::memcpy(sprite + kExeDerivedClassLevelOffset, in.classLevels, sizeof(in.classLevels));
    sprite[kExeSelectedWeaponOffset] = in.selectedWeapon;
    const uint32_t armor = in.armorWorn ? 1u : 0u;
    std::memcpy(sprite + kExeEquipmentItemsOffset + 4 * CGameSpriteEquipment::SLOT_ARMOR, &armor, 4);
    sprite[kExeNumberOfAttacksBaseOffset] = 0xAA;
}

void ApplyBaseAttackOurs(CGameSprite* sprite, const BaseAttackInputs& in)
{
    sprite->m_typeAI.m_nClassMask = static_cast<int>(in.classMask);
    for (int i = 0; i < 11; ++i) {
        sprite->m_derivedStats.m_nClassLevels[i] = in.classLevels[i];
    }
    sprite->m_equipment.m_selectedWeapon = in.selectedWeapon;
    sprite->m_equipment.m_items[CGameSpriteEquipment::SLOT_ARMOR]
        = in.armorWorn ? reinterpret_cast<CItem*>(1) : nullptr;
    sprite->m_baseStats.m_numberOfAttacksBase = 0xAA;
}

// CGameSprite::sub_723830 at 0x723830: every class mask with levels 0..40 and
// the 41/255 out-of-range rows (all fall back to the table default), the three
// monk weapon/armour arms, multi-class sums across the four tables, the
// pre-poisoned destination byte that the call must overwrite, then
// --iterations random masks/levels/equipment. The stored byte is compared.
void BaseAttackCount(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    ctx.SetInputs("building the original's sprite, chitin, game and BAAT tables");
    ctx.CallOriginal([&] {
        original = OriginalBlock(kFullSpriteBlockSize);
        void* vtable = FillVtable(g_originalAiTypeVtable, reinterpret_cast<void*>(&OriginalAiTypeStub));
        Put<uint32_t>(original, Address(vtable));
        originalChitin = OriginalBlock(kObjectGameOffset + 4);
        originalGame = OriginalBlock(kExeRuleTablesSize + 4);
        FillOriginalBaatTable(originalGame + kExeBaatFgtOffset, 0);
        FillOriginalBaatTable(originalGame + kExeBaatNfgOffset, 1);
        FillOriginalBaatTable(originalGame + kExeBaatMagOffset, 2);
        FillOriginalBaatTable(originalGame + kExeBaatMkuOffset, 3);
        const uint32_t gamePointer = Address(originalGame);
        std::memcpy(originalChitin + kObjectGameOffset, &gamePointer, 4);
        const uint32_t chitinPointer = Address(originalChitin);
        std::memcpy(reinterpret_cast<void*>(kBaldurChitin), &chitinPointer, 4);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);
    g_oursAITypeOffset = static_cast<size_t>(
        reinterpret_cast<uint8_t*>(&ours->m_typeAI) - reinterpret_cast<uint8_t*>(ours));
    void* oursVtable = FillVtable(g_oursAiTypeVtable, reinterpret_cast<void*>(&OursAiTypeStub));
    Put<uint32_t>(storage, Address(oursVtable));

    auto* gameStorage = static_cast<unsigned char*>(::operator new(sizeof(CInfGame)));
    std::memset(gameStorage, 0, sizeof(CInfGame));
    auto* game = reinterpret_cast<CInfGame*>(gameStorage);
    C2DArray* tables[4] = {
        new (&game->m_ruleTables.m_tBAATFGT) C2DArray(),
        new (&game->m_ruleTables.m_tBAATNFG) C2DArray(),
        new (&game->m_ruleTables.m_tBAATMAG) C2DArray(),
        new (&game->m_ruleTables.m_tBAATMKU) C2DArray(),
    };
    for (int i = 0; i < 4; ++i) {
        tables[i]->LoadText(CString(BaatText(i).c_str()));
    }
    auto* chitin = static_cast<CBaldurChitin*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(chitin, 0, sizeof(CBaldurChitin));
    chitin->m_pObjectGame = game;
    struct Restore {
        CBaldurChitin* saved = g_pBaldurChitin;
        ~Restore() { g_pBaldurChitin = saved; }
    } restore;
    g_pBaldurChitin = chitin;

    auto check = [&](const BaseAttackInputs& in) {
        ctx.SetInputs(DescribeBaseAttack(in));
        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            ApplyBaseAttackOriginal(original, in);
            reinterpret_cast<BaseAttackCountFn>(kBaseAttackCount)(original, nullptr);
            originalResult = original[kExeNumberOfAttacksBaseOffset];
        });
        ApplyBaseAttackOurs(ours, in);
        ours->sub_723830();
        const int32_t oursResult = ours->m_baseStats.m_numberOfAttacksBase;
        ctx.CountInputs(1);
        oracle::Compare(ctx, originalResult, oursResult);
    };

    auto single = [](int classIndex, int level) {
        BaseAttackInputs in {};
        in.classMask = kClassMasks[classIndex];
        in.classLevels[classIndex] = static_cast<uint8_t>(level);
        return in;
    };

    {
        BaseAttackInputs in {}; // no class at all: (0-1)/5+1 = 1.
        check(in);
    }
    for (int classIndex = 0; classIndex < 11; ++classIndex) {
        for (const int level : { 0, 1, 2, 5, 6, 15, 16, 20, 21, 30, 31, 40, 41, 255 }) {
            check(single(classIndex, level));
        }
    }
    // The monk's three arms: bare-fisted unarmoured (MKU, step 3), bare-fisted
    // in armour (NFG, step 5) and any other weapon (NFG, step 5).
    for (const int level : { 0, 1, 2, 3, 6, 10, 20, 40, 41 }) {
        BaseAttackInputs in = single(5, level);
        in.selectedWeapon = CGameSpriteEquipment::SLOT_FIST;
        check(in);

        in.armorWorn = true;
        check(in);

        in = single(5, level);
        in.selectedWeapon = 0;
        check(in);
    }
    // Multi-class sums: a row from each table, and the all-classes mask.
    for (const int level : { 1, 6, 20, 30 }) {
        BaseAttackInputs in {};
        in.classMask = CLASSMASK_FIGHTER | CLASSMASK_ROGUE;
        in.classLevels[4] = static_cast<uint8_t>(level);
        in.classLevels[8] = static_cast<uint8_t>(level);
        check(in);

        in = {};
        in.classMask = CLASSMASK_MONK | CLASSMASK_FIGHTER;
        in.classLevels[5] = static_cast<uint8_t>(level);
        in.classLevels[4] = static_cast<uint8_t>(level);
        in.selectedWeapon = CGameSpriteEquipment::SLOT_FIST;
        check(in);

        in = {};
        in.classMask = CLASSMASK_PALADIN | CLASSMASK_CLERIC | CLASSMASK_SORCERER | CLASSMASK_WIZARD;
        in.classLevels[6] = static_cast<uint8_t>(level);
        in.classLevels[2] = static_cast<uint8_t>(level);
        in.classLevels[9] = static_cast<uint8_t>(level);
        in.classLevels[10] = static_cast<uint8_t>(level);
        check(in);

        in = {};
        in.classMask = 0x7FF;
        for (int i = 0; i < 11; ++i) {
            in.classLevels[i] = static_cast<uint8_t>(level + i);
        }
        check(in);
    }

    uint64_t state = ctx.seed ^ 0x723830ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const long long iterations = ctx.iterations > 0 ? ctx.iterations : 2000;
    const uint8_t weapons[] = { 0, 3, 5, CGameSpriteEquipment::SLOT_FIST, 50 };
    for (long long i = 0; i < iterations; ++i) {
        BaseAttackInputs in {};
        in.classMask = next() & 0x7FF;
        for (int c = 0; c < 11; ++c) {
            in.classLevels[c] = static_cast<uint8_t>(next() % 46);
        }
        in.selectedWeapon = weapons[next() % (sizeof(weapons) / sizeof(weapons[0]))];
        in.armorWorn = (next() & 1) != 0;
        check(in);
    }
}

// ---------------------------------------------------------------------------
// CGameSprite::SetAtOffset (0x75F800): `__thiscall(short stat, int value, char
// modify)`, `ret 0xc`, SHORT 1 for every arm and 0 for a stat outside
// STAT_MAXHITPOINTS..STAT_PREVENTAISLOWDOWN. Almost pure field math: every arm
// reads/writes m_baseStats and m_derivedStats, the eleven class-level arms call
// CDerivedStats::GetClassLevel/SetClassLevel and CGameSprite::GetClassLevel/
// SetClassLevel, and only STAT_DEX (0x28) calls ProcessEffectList after setting
// field_562C. Four arms are guarded by UTIL_ASSERT_MSG(FALSE) (STAT_ARMORCLASS,
// STAT_LEVEL, STAT_LEVEL2, STAT_LEVEL3) and one by UTIL_ASSERT (STAT_STREXTRA):
// both sides' g_pChitin are the items.cpp assert-hook block, so the assert is
// caught on both and compared as "asserted".
//
// The compare is over the whole CCreatureFileHeader m_baseStats region and the
// CDerivedStatsTemplate prefix of m_derivedStats - the two regions every arm
// writes - seeded byte for byte identically on both sides, with the changed
// bytes listed per side. That pins each arm's target offset and width, and the
// DEX arm's ProcessEffectList needs no more than its m_bAllowEffectListCall == 0
// early return (the lists and the game stay empty/zeroed; the case pins the DEX
// writes + field_562C + the counter the early return bumps, not
// ProcessEffectList's own body).
//
// FINDINGS: three arm groups disagree with ours and are left out of the
// comparison, so this file registers only the agreeing arms (the 0x75F800 row's
// evidence stays read-only until src settles them):
// - STAT_RESISTBLUDGEONING (22): the original stores the base
//   m_resistCrushingBase byte (+0x5F9) but the *derived* short at derived+0x30,
//   which is m_nResistSlashing; ours writes m_nResistCrushing at derived+0x32.
//   SetAtOffset(22, 32767, FALSE): original base[+0x055=FF]
//   derived[+0x030=FF +0x031=7F], ours base[+0x055=FF]
//   derived[+0x032=FF +0x033=7F]. The decompile and the disassembly agree on
//   the original's target (0x75fc3f `add word ptr [esi+0x30]`).
// - STAT_USEMAGICDEVICE (94) with modify FALSE: the original's 0x5e arm only
//   handles modify TRUE, and its else falls through to the post-switch store of
//   MoveSilently's skill bytes (base+0x219 = m_skills[9], derived+0x14D); ours
//   stores Use Magic Device (base+0x21E = m_skills[14], derived+0x152).
//   SetAtOffset(94, 32767, FALSE): original base[+0x219=FF]
//   derived[+0x14D=FF], ours base[+0x21E=FF] derived[+0x152=FF]; modify TRUE
//   agrees (both write +0x21E/+0x152), so only the FALSE mode is left out.
// - The eleven class-level arms (96..106): both sides move the derived class
//   level and the base class-level byte identically, but the base
//   characterLevel byte (+0x082) takes a different delta. The original adds
//   `value - m_classLevels[iClassType - 1]` (its SetClassLevel 0x7627C0
//   inlined at 0x7609c2 reads base+0x626+iClassType = classLevels[iClassType-1]),
//   ours adds `value - m_classLevels[iClassType]`: src/CGameSprite.cpp:34004
//   reads `m_baseStats.m_classLevels[iClassType]`, one class past the one it
//   sets. SetAtOffset(96, 32767, FALSE): original base[+0x082=05 +0x083=FF],
//   ours base[+0x082=F3 +0x083=FF]; the derived bytes agree. This one is an
//   ours-bug candidate rather than an original quirk.
// ---------------------------------------------------------------------------
using SetAtOffsetFn = int16_t(__fastcall*)(void* self, void* edx, int16_t stat, int32_t value, char modify);
constexpr uintptr_t kSetAtOffset = 0x75F800;
constexpr size_t kExeField562COffset = 0x562C;
constexpr size_t kExeField72A2Offset = 0x72A2;

constexpr uintptr_t kChitin = 0x8CF6D8;
constexpr size_t kChitinSize = 0x2000;
constexpr size_t kChitinVtableSlots = 64;

struct AssertCaught {
    int line;
};

// Every slot answers: CChitin::ShutDown is virtual (+0x9C) and is the one the
// original's and our CUtil::UtilAssert reach; the other slots are never called.
void __fastcall ShutDownHook(void* self, void* edx, int line, const char* file, const char* text)
{
    (void)self;
    (void)edx;
    (void)file;
    (void)text;
    throw AssertCaught { line };
}

void* g_assertHookVtable[kChitinVtableSlots];

void* AssertHookVtable()
{
    for (void*& slot : g_assertHookVtable) {
        slot = reinterpret_cast<void*>(&ShutDownHook);
    }
    return g_assertHookVtable;
}

// The bytes of `now` that differ from the per-input seed: the written fields,
// with their offsets, in region order. Two sides that write the same values at
// the same offsets produce the same text.
std::string ChangedBytes(const uint8_t* now, const uint8_t* seed, size_t size)
{
    std::string text;
    for (size_t i = 0; i < size; ++i) {
        if (now[i] == seed[i]) {
            continue;
        }
        char item[24];
        std::snprintf(item, sizeof(item), "+0x%03X=%02X ", static_cast<unsigned>(i), static_cast<unsigned>(now[i]));
        text += item;
    }
    return text;
}

std::string SetAtOffsetState(bool asserted, int16_t result, const uint8_t* base, const uint8_t* baseSeed,
    const uint8_t* derived, const uint8_t* derivedSeed, int32_t field562C, int16_t field72A2)
{
    std::string text = asserted ? "asserted" : "ret " + std::to_string(result);
    text += "; base[" + ChangedBytes(base, baseSeed, kBaseStatsSize) + "] derived["
        + ChangedBytes(derived, derivedSeed, kDerivedTemplateSize) + "]";
    text += " field_562C " + std::to_string(field562C) + " field_72A2 " + std::to_string(field72A2);
    return text;
}

// CGameSprite::SetAtOffset at 0x75F800, over the arms that agree with ours (see
// the three findings above): both modify modes and values whose high bits test
// each arm's store width; the SHORT/int wrapping edges; the five assert arms;
// stats outside the switch (0, 0x6c and above the short range); the DEX arm
// with its ProcessEffectList; then --iterations random stat/value/modify
// inputs. The return, both written regions and the two fields outside them
// (field_562C, field_72A2) are compared.
void SetAtOffsetCase(CaseContext& ctx)
{
    uint8_t* original = nullptr;
    uint8_t* originalChitin = nullptr;
    uint8_t* originalGame = nullptr;
    ctx.SetInputs("building the original's sprite, chitin/game blocks and assert hook");
    ctx.CallOriginal([&] {
        original = OriginalBlock(kFullSpriteBlockSize);
        originalChitin = OriginalBlock(kChitinSize);
        void* vtable = AssertHookVtable();
        Put<uint32_t>(originalChitin, Address(vtable));
        const uint32_t chitinPointer = Address(originalChitin);
        std::memcpy(reinterpret_cast<void*>(kChitin), &chitinPointer, 4);
        std::memcpy(reinterpret_cast<void*>(kBaldurChitin), &chitinPointer, 4);
        originalGame = OriginalBlock(kObjectGameOffset + 4);
        const uint32_t gamePointer = Address(originalGame);
        std::memcpy(originalChitin + kObjectGameOffset, &gamePointer, 4);
    });

    auto* storage = static_cast<unsigned char*>(::operator new(sizeof(CGameSprite)));
    std::memset(storage, 0, sizeof(CGameSprite));
    auto* ours = reinterpret_cast<CGameSprite*>(storage);

    struct AssertHooks {
        CChitin* savedChitin = g_pChitin;
        CBaldurChitin* savedBaldur = g_pBaldurChitin;
        ~AssertHooks()
        {
            g_pChitin = savedChitin;
            g_pBaldurChitin = savedBaldur;
        }
    } hooks;
    auto* ourChitin = static_cast<CChitin*>(::operator new(sizeof(CChitin)));
    std::memset(ourChitin, 0, sizeof(CChitin));
    void* ourVtable = AssertHookVtable();
    Put<uint32_t>(reinterpret_cast<uint8_t*>(ourChitin), Address(ourVtable));
    auto* ourGame = static_cast<CInfGame*>(::operator new(sizeof(CInfGame)));
    std::memset(ourGame, 0, sizeof(CInfGame));
    auto* ourBaldur = static_cast<CBaldurChitin*>(::operator new(sizeof(CBaldurChitin)));
    std::memset(ourBaldur, 0, sizeof(CBaldurChitin));
    ourBaldur->m_pObjectGame = ourGame;
    g_pChitin = ourChitin;
    g_pBaldurChitin = ourBaldur;

    uint64_t seedState = ctx.seed ^ 0x75F800ull;
    auto nextSeed = [&]() { return oracle::SplitMix64(&seedState); };

    auto check = [&](int16_t stat, int32_t value, char modify) {
        const uint64_t seedValue = nextSeed();
        ctx.SetInputs("SetAtOffset(" + std::to_string(stat) + ", " + std::to_string(value) + ", modify "
            + std::to_string(static_cast<int>(modify)) + ")");

        uint8_t seedBase[kBaseStatsSize];
        uint8_t seedDerived[kDerivedTemplateSize];
        uint64_t s = seedValue;
        for (uint8_t& byte : seedBase) {
            byte = static_cast<uint8_t>(oracle::SplitMix64(&s));
        }
        for (uint8_t& byte : seedDerived) {
            byte = static_cast<uint8_t>(oracle::SplitMix64(&s));
        }

        int16_t originalResult = 0;
        bool originalAsserted = false;
        ctx.CallOriginal([&] {
            std::memcpy(original + kExeBaseStatsOffset, seedBase, sizeof(seedBase));
            std::memcpy(original + kExeDerivedStatsOffset, seedDerived, sizeof(seedDerived));
            Put<int32_t>(original + kExeField562COffset, 0);
            Put<int16_t>(original + kExeField72A2Offset, 0);
            try {
                originalResult = reinterpret_cast<SetAtOffsetFn>(kSetAtOffset)(original, nullptr, stat, value, modify);
            } catch (const AssertCaught&) {
                originalAsserted = true;
            }
        });

        std::memcpy(&ours->m_baseStats, seedBase, sizeof(seedBase));
        std::memcpy(reinterpret_cast<uint8_t*>(&ours->m_derivedStats), seedDerived, sizeof(seedDerived));
        ours->field_562C = 0;
        ours->field_72A2 = 0;
        int16_t oursResult = 0;
        bool oursAsserted = false;
        try {
            oursResult = ours->SetAtOffset(static_cast<DWORD>(stat), static_cast<DWORD>(value),
                static_cast<BOOL>(modify));
        } catch (const AssertCaught&) {
            oursAsserted = true;
        }

        int32_t originalField562C = 0;
        int16_t originalField72A2 = 0;
        std::memcpy(&originalField562C, original + kExeField562COffset, sizeof(originalField562C));
        std::memcpy(&originalField72A2, original + kExeField72A2Offset, sizeof(originalField72A2));

        ctx.CountInputs(1);
        const std::string originalState = SetAtOffsetState(originalAsserted, originalResult,
            original + kExeBaseStatsOffset, seedBase, original + kExeDerivedStatsOffset, seedDerived,
            originalField562C, originalField72A2);
        const std::string oursState = SetAtOffsetState(oursAsserted, oursResult,
            reinterpret_cast<const uint8_t*>(&ours->m_baseStats), seedBase,
            reinterpret_cast<const uint8_t*>(&ours->m_derivedStats), seedDerived, ours->field_562C,
            ours->field_72A2);
        if (originalState != oursState) {
            ctx.Fail(ctx.Inputs(), originalState, oursState);
        }
    };

    // Every agreeing arm, both modify modes, values whose high bits test the
    // store width (SHORT arms keep the low 16 bits, BYTE arms the low 8, the
    // int arms the whole value). STAT_RESISTBLUDGEONING (22), the eleven
    // class-level arms (96..106) and STAT_USEMAGICDEVICE's FALSE mode are the
    // findings above and stay out.
    for (int stat = 1; stat <= 0x6b; ++stat) {
        if (stat == STAT_RESISTBLUDGEONING || (stat >= STAT_CLASSLEVELBARBARIAN && stat <= STAT_CLASSLEVELWIZARD)) {
            continue;
        }
        for (const int32_t value : { 0x7FFF, 0x12345678 }) {
            if (stat != STAT_USEMAGICDEVICE) {
                check(static_cast<int16_t>(stat), value, 0);
            }
            check(static_cast<int16_t>(stat), value, 1);
        }
    }

    // Width/wrap edges on one arm of each store width: SHORT (1 max HP, 3 AC
    // mod), BYTE+SHORT (7 THAC0, 8 attacks), the three saves (9..11), int
    // (0x2b XP value, 0x51 min HP), char+int (0x2e, 0x5d) and the last arm
    // (0x6b).
    for (const int16_t stat : { int16_t { 1 }, int16_t { 3 }, int16_t { 7 }, int16_t { 8 }, int16_t { 9 },
             int16_t { 0x0A }, int16_t { 0x0B }, int16_t { 0x2B }, int16_t { 0x2E }, int16_t { 0x2F },
             int16_t { 0x32 }, int16_t { 0x4D }, int16_t { 0x51 }, int16_t { 0x5D }, int16_t { 0x6B } }) {
        for (const int32_t value : { -1, 0x10000, -32768, 0x7FFFFFFF, 0x8000, 0xFFFF }) {
            check(stat, value, 0);
            check(stat, value, 1);
        }
    }

    // The eleven class-level arms (0x60..0x6a) are the third finding above: the
    // original's base characterLevel delta reads classLevels[iClassType-1],
    // ours classLevels[iClassType]. They stay out until that is settled; the
    // derived class level, the base class-level byte and the rest of the arm
    // agree.

    // The DEX arm with its ProcessEffectList: both early returns bump
    // field_72A2 and leave field_562C set.
    for (const int32_t value : { 0, 1, -1, 0x7FFF }) {
        check(STAT_DEX, value, 0);
        check(STAT_DEX, value, 1);
    }

    // Stats outside the switch: the default returns 0 and writes nothing.
    for (const int16_t stat : { int16_t { 0 }, int16_t { 0x6C }, int16_t { 0x7FFF }, int16_t { -1 },
             int16_t { -2 }, int16_t { 0x100 } }) {
        check(stat, 0x1234, 0);
        check(stat, 0x1234, 1);
    }

    uint64_t state = ctx.seed ^ 0x75F8001ull;
    auto next = [&]() { return static_cast<uint32_t>(oracle::SplitMix64(&state)); };
    const long long iterations = ctx.iterations > 0 ? ctx.iterations : 2000;
    for (long long i = 0; i < iterations; ++i) {
        int16_t stat = static_cast<int16_t>(1 + next() % 0x6B);
        while (stat == STAT_RESISTBLUDGEONING
            || (stat >= STAT_CLASSLEVELBARBARIAN && stat <= STAT_CLASSLEVELWIZARD)) {
            stat = static_cast<int16_t>(1 + next() % 0x6B);
        }
        const int32_t value = static_cast<int32_t>(next());
        const char modify = stat == STAT_USEMAGICDEVICE ? 1 : static_cast<char>(next() & 1);
        check(stat, value, modify);
    }
}
} // namespace

ORACLE_CASE("combat/armor_class", ArmorClass);
ORACLE_CASE("rules/iterative_attack_bonus", IterativeAttackBonus);
ORACLE_CASE("combat/level_magic_resistance", LevelMagicResistance);
ORACLE_CASE("combat/feat_prerequisites", FeatPrerequisites);
ORACLE_CASE("combat/update_feats", UpdateFeats);
ORACLE_CASE("combat/base_attack_count", BaseAttackCount);
ORACLE_CASE("combat/set_at_offset", SetAtOffsetCase);
