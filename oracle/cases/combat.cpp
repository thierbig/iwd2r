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
#include "CBaldurChitin.h"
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
} // namespace

ORACLE_CASE("combat/armor_class", ArmorClass);
ORACLE_CASE("rules/iterative_attack_bonus", IterativeAttackBonus);
ORACLE_CASE("combat/level_magic_resistance", LevelMagicResistance);
ORACLE_CASE("combat/feat_prerequisites", FeatPrerequisites);
