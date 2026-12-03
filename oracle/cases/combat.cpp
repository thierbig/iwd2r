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

} // namespace

ORACLE_CASE("combat/armor_class", ArmorClass);
ORACLE_CASE("rules/iterative_attack_bonus", IterativeAttackBonus);
ORACLE_CASE("combat/level_magic_resistance", LevelMagicResistance);
