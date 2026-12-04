// The eight stats-writing CGameEffect::ApplyEffect bodies, the original's
// against ours: opcode 1 CGameEffectAttackNo (0x4A52F0), 6 CGameEffectCHR
// (0x4A69E0), 18 CGameEffectHitPoints (0x4AE7C0), 21 CGameEffectLore
// (0x4AEF50), 22 CGameEffectLuck (0x4AF210), 30 CGameEffectResistFire
// (0x4B0200), 54 CGameEffectBaseAttackBonus (0x4B2D20) and 61
// CGameEffectSkillAlchemy (0x4AF0B0). Every body reads only its own effect
// fields and writes the sprite's base/derived/temp/bonus stats; none calls a
// virtual on the sprite (the only callees are CUtil::UtilAssert and, for
// HitPoints, CUtil::UtilRandInt).
//
// This file includes engine headers and so must not include <windows.h>: it
// reaches the original only through CallOriginal and fixed addresses.
//
// Fixture, shared by all eight: ours is a zeroed CGameSprite block (plain
// ::operator new storage, memset; a sprite constructor would need CRE
// resources) with the read fields set through their members, and the effect
// built by its own constructor from a zeroed ITEM_EFFECT with the members set
// afterwards. The original's sprite is a zeroed block from its operator new
// (0x7FC95B) with the same fields at the exe's raw offsets (base stats +0x5A4,
// derived stats +0x920, temp stats +0x1778, bonus stats +0x25D0), and its
// effect a zeroed 0x190 block with the read fields at the exe's CGameEffect
// offsets (m_effectAmount +0x18, m_dwFlags +0x1C, m_durationType +0x20,
// m_numDice +0x34, m_diceSize +0x38, m_secondaryType +0xCC, m_done +0x110,
// m_forceRepass +0x114). The writes are compared through our members and the
// original's offsets, never offset to offset.
//
// g_pChitin (0x8CF6D8) is a zeroed CChitin block on our side (the effect
// constructor's CSound member dereferences it) and a zeroed 0x4F44 original
// block on the original's: its CNetwork's service provider (+0x96E) is 0 =
// SERV_PROV_NULL, so InControl is TRUE. The Lore and SkillAlchemy inputs also
// seed the non-NULL, locally-controlled arms (provider +0x96E, local player id
// +0x104C, sprite m_remotePlayerID +0x62). HitPoints rolls its dice through
// CUtil::UtilRandInt, so both sides get the same srand seed per input.
#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4121 4201)
#endif
#include "CBaldurChitin.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "msvc_rand.h"
#ifdef _MSC_VER
#pragma warning(pop)
#endif

#include "oracle/runner/compare.h"
#include "oracle/runner/generators.h"
#include "oracle/runner/registry.h"
#include "vanilla_config.h"

#include <cstdint>
#include <cstring>
#include <new>
#include <string>
#include <vector>

namespace {

// ---------------------------------------------------------------------------
// Addresses and layout

using OriginalNewFn = void*(__cdecl*)(size_t);
constexpr uintptr_t kOriginalNew = 0x7FC95B;

// CGameEffectXxx::ApplyEffect(CGameSprite*): __thiscall with one stack
// argument (plain `ret 4`), the BOOL in eax; called through a __fastcall
// pointer whose edx argument is unused.
using ApplyEffectFn = int32_t(__fastcall*)(void* self, void* edx, void* sprite);

using SrandFn = void(__cdecl*)(unsigned int);

constexpr uintptr_t kChitinGlobal = 0x8CF6D8;

constexpr size_t kOriginalSpriteSize = 0xA000;
constexpr size_t kOriginalEffectSize = 0x190;
constexpr size_t kOriginalChitinSize = 0x4F44;

// CChitin::cNetwork (+0x952) -> CNetwork::m_nServiceProvider (+0x1C) and
// m_idLocalPlayer (+0x6FA).
constexpr size_t kChitinServiceProvider = 0x96E;
constexpr size_t kChitinLocalPlayer = 0x104C;

// CGameEffect object offsets. The CGameEffectBase subobject starts at +4
// (the vtable pointer occupies +0).
constexpr size_t kEffectAmount = 0x18;
constexpr size_t kEffectDwFlags = 0x1C;
constexpr size_t kEffectDurationType = 0x20;
constexpr size_t kEffectNumDice = 0x34;
constexpr size_t kEffectDiceSize = 0x38;
constexpr size_t kEffectSecondaryType = 0xCC;
constexpr size_t kEffectDone = 0x110;
constexpr size_t kEffectForceRepass = 0x114;

// CGameSprite object offsets in the original exe.
constexpr size_t kSpriteRemotePlayerID = 0x62;
constexpr size_t kBaseGeneralState = 0x5BC;
constexpr size_t kBaseHitPoints = 0x5C0;
constexpr size_t kBaseMaxHitPoints = 0x5C2;
constexpr size_t kBaseAttackBase = 0x5EC;
constexpr size_t kBaseNumberOfAttacks = 0x5ED;
constexpr size_t kBaseResistFire = 0x5F1;
constexpr size_t kBaseLuck = 0x603;
constexpr size_t kBaseSkills = 0x7B4;
constexpr size_t kBaseCHR = 0x807;
constexpr size_t kDerivedGeneralState = 0x920;
constexpr size_t kDerivedMaxHitPoints = 0x924;
constexpr size_t kDerivedTHAC0 = 0x938;
constexpr size_t kDerivedNumberOfAttacks = 0x93A;
constexpr size_t kDerivedResistFire = 0x942;
constexpr size_t kDerivedLuck = 0x95C;
constexpr size_t kDerivedCHR = 0x97E;
constexpr size_t kDerivedField13C = 0xA5C;
constexpr size_t kDerivedSkills = 0xA64;
constexpr size_t kTempGeneralState = 0x1778;
constexpr size_t kTempMaxHitPoints = 0x177C;
constexpr size_t kTempLuck = 0x17B4;
constexpr size_t kBonusResistFire = 0x25F2;
constexpr size_t kBonusLuck = 0x260C;
constexpr size_t kBonusCHR = 0x262E;
constexpr size_t kBonusSkills = 0x2714;
constexpr size_t kSendSpriteUpdate = 0x752E;

// ---------------------------------------------------------------------------
// Reading and writing the raw blocks

uint8_t* OriginalBlock(size_t size)
{
    auto* at = static_cast<uint8_t*>(reinterpret_cast<OriginalNewFn>(kOriginalNew)(size));
    std::memset(at, 0, size);
    return at;
}

template <class T>
T At(const uint8_t* at, size_t offset)
{
    T value;
    std::memcpy(&value, at + offset, sizeof(value));
    return value;
}

template <class T>
void Put(uint8_t* at, size_t offset, T value)
{
    std::memcpy(at + offset, &value, sizeof(value));
}

void PutGlobal(uintptr_t address, uint32_t value)
{
    std::memcpy(reinterpret_cast<void*>(address), &value, 4);
}

void OriginalSrand(unsigned int seed)
{
    reinterpret_cast<SrandFn>(static_cast<uintptr_t>(kVanillaSrand))(seed);
}

// ---------------------------------------------------------------------------
// Inputs

struct Stats {
    int baseGeneralState = 0;
    int baseHitPoints = 0;
    int baseMaxHitPoints = 0;
    int baseAttackBase = 0;
    int baseNumberOfAttacks = 0;
    int baseResistFire = 0;
    int baseLuck = 0;
    int baseSkills = 0;
    int baseCHR = 0;
    int derivedGeneralState = 0;
    int derivedMaxHitPoints = 0;
    int derivedTHAC0 = 0;
    int derivedNumberOfAttacks = 0;
    int derivedResistFire = 0;
    int derivedLuck = 0;
    int derivedCHR = 0;
    int derivedField13C = 0;
    int derivedSkills = 0;
    int tempGeneralState = 0;
    int tempMaxHitPoints = 0;
    int tempLuck = 0;
    int bonusResistFire = 0;
    int bonusLuck = 0;
    int bonusCHR = 0;
    int bonusSkills = 0;
    int remotePlayerID = 0;
};

struct EffectSeed {
    int amount = 0;
    uint32_t flags = 0;
    uint32_t durationType = 0;
    uint32_t numDice = 0;
    uint32_t diceSize = 0;
    uint32_t secondaryType = 0;
};

struct RowInput {
    Stats stats;
    EffectSeed effect;
    uint32_t randSeed = 1;
    int provider = 0; // CNetwork::SERV_PROV_NULL
    int localPlayerID = 0;
    std::string name;
};

void WriteOriginalSprite(uint8_t* at, const Stats& in, int skillIndex)
{
    Put<int32_t>(at, kBaseGeneralState, in.baseGeneralState);
    Put<int16_t>(at, kBaseHitPoints, static_cast<int16_t>(in.baseHitPoints));
    Put<uint16_t>(at, kBaseMaxHitPoints, static_cast<uint16_t>(in.baseMaxHitPoints));
    Put<uint8_t>(at, kBaseAttackBase, static_cast<uint8_t>(in.baseAttackBase));
    Put<uint8_t>(at, kBaseNumberOfAttacks, static_cast<uint8_t>(in.baseNumberOfAttacks));
    Put<int8_t>(at, kBaseResistFire, static_cast<int8_t>(in.baseResistFire));
    Put<int8_t>(at, kBaseLuck, static_cast<int8_t>(in.baseLuck));
    Put<uint8_t>(at, kBaseSkills + skillIndex, static_cast<uint8_t>(in.baseSkills));
    Put<uint8_t>(at, kBaseCHR, static_cast<uint8_t>(in.baseCHR));
    Put<int32_t>(at, kDerivedGeneralState, in.derivedGeneralState);
    Put<int16_t>(at, kDerivedMaxHitPoints, static_cast<int16_t>(in.derivedMaxHitPoints));
    Put<int16_t>(at, kDerivedTHAC0, static_cast<int16_t>(in.derivedTHAC0));
    Put<int16_t>(at, kDerivedNumberOfAttacks, static_cast<int16_t>(in.derivedNumberOfAttacks));
    Put<int16_t>(at, kDerivedResistFire, static_cast<int16_t>(in.derivedResistFire));
    Put<int16_t>(at, kDerivedLuck, static_cast<int16_t>(in.derivedLuck));
    Put<int16_t>(at, kDerivedCHR, static_cast<int16_t>(in.derivedCHR));
    Put<int32_t>(at, kDerivedField13C, in.derivedField13C);
    Put<int8_t>(at, kDerivedSkills + skillIndex, static_cast<int8_t>(in.derivedSkills));
    Put<int32_t>(at, kTempGeneralState, in.tempGeneralState);
    Put<int16_t>(at, kTempMaxHitPoints, static_cast<int16_t>(in.tempMaxHitPoints));
    Put<int16_t>(at, kTempLuck, static_cast<int16_t>(in.tempLuck));
    Put<int16_t>(at, kBonusResistFire, static_cast<int16_t>(in.bonusResistFire));
    Put<int16_t>(at, kBonusLuck, static_cast<int16_t>(in.bonusLuck));
    Put<int16_t>(at, kBonusCHR, static_cast<int16_t>(in.bonusCHR));
    Put<int8_t>(at, kBonusSkills + skillIndex, static_cast<int8_t>(in.bonusSkills));
    Put<int32_t>(at, kSpriteRemotePlayerID, in.remotePlayerID);
}

void WriteOurSprite(CGameSprite* sprite, const Stats& in, int skillIndex)
{
    sprite->m_baseStats.m_generalState = static_cast<DWORD>(in.baseGeneralState);
    sprite->m_baseStats.m_hitPoints = static_cast<SHORT>(in.baseHitPoints);
    sprite->m_baseStats.m_maxHitPointsBase = static_cast<WORD>(in.baseMaxHitPoints);
    sprite->m_baseStats.m_attackBase = static_cast<BYTE>(in.baseAttackBase);
    sprite->m_baseStats.m_numberOfAttacksBase = static_cast<BYTE>(in.baseNumberOfAttacks);
    sprite->m_baseStats.m_resistFireBase = static_cast<signed char>(in.baseResistFire);
    sprite->m_baseStats.m_luckBase = static_cast<signed char>(in.baseLuck);
    sprite->m_baseStats.m_skills[skillIndex] = static_cast<BYTE>(in.baseSkills);
    sprite->m_baseStats.m_CHRBase = static_cast<BYTE>(in.baseCHR);
    sprite->m_derivedStats.m_generalState = static_cast<DWORD>(in.derivedGeneralState);
    sprite->m_derivedStats.m_nMaxHitPoints = static_cast<SHORT>(in.derivedMaxHitPoints);
    sprite->m_derivedStats.m_nTHAC0 = static_cast<SHORT>(in.derivedTHAC0);
    sprite->m_derivedStats.m_nNumberOfAttacks = static_cast<SHORT>(in.derivedNumberOfAttacks);
    sprite->m_derivedStats.m_nResistFire = static_cast<SHORT>(in.derivedResistFire);
    sprite->m_derivedStats.m_nLuck = static_cast<SHORT>(in.derivedLuck);
    sprite->m_derivedStats.m_nCHR = static_cast<SHORT>(in.derivedCHR);
    sprite->m_derivedStats.field_13C = in.derivedField13C;
    sprite->m_derivedStats.m_nSkills[skillIndex] = static_cast<signed char>(in.derivedSkills);
    sprite->m_tempStats.m_generalState = static_cast<DWORD>(in.tempGeneralState);
    sprite->m_tempStats.m_nMaxHitPoints = static_cast<SHORT>(in.tempMaxHitPoints);
    sprite->m_tempStats.m_nLuck = static_cast<SHORT>(in.tempLuck);
    sprite->m_bonusStats.m_nResistFire = static_cast<SHORT>(in.bonusResistFire);
    sprite->m_bonusStats.m_nLuck = static_cast<SHORT>(in.bonusLuck);
    sprite->m_bonusStats.m_nCHR = static_cast<SHORT>(in.bonusCHR);
    sprite->m_bonusStats.m_nSkills[skillIndex] = static_cast<signed char>(in.bonusSkills);
    sprite->m_remotePlayerID = static_cast<DWORD>(in.remotePlayerID);
}

void WriteOriginalEffect(uint8_t* at, const EffectSeed& in)
{
    Put<int32_t>(at, kEffectAmount, in.amount);
    Put<uint32_t>(at, kEffectDwFlags, in.flags);
    Put<uint32_t>(at, kEffectDurationType, in.durationType);
    Put<uint32_t>(at, kEffectNumDice, in.numDice);
    Put<uint32_t>(at, kEffectDiceSize, in.diceSize);
    Put<uint32_t>(at, kEffectSecondaryType, in.secondaryType);
    Put<int32_t>(at, kEffectDone, 0);
    Put<int32_t>(at, kEffectForceRepass, 0);
}

// Builds our effect through its own constructor from a zeroed ITEM_EFFECT,
// then sets the fields its ApplyEffect reads (the constructors take
// usesDice = FALSE, so m_numDice/m_diceSize do not come from the ITEM_EFFECT).
template <class EffectT>
CGameEffect* MakeOurEffect(const EffectSeed& in)
{
    ITEM_EFFECT itemEffect = {};
    itemEffect.effectAmount = in.amount;
    itemEffect.dwFlags = in.flags;
    itemEffect.durationType = static_cast<WORD>(in.durationType);
    const CPoint origin;
    auto* effect = new EffectT(&itemEffect, origin, -1, origin);
    effect->m_effectAmount = in.amount;
    effect->m_dwFlags = in.flags;
    effect->m_durationType = in.durationType;
    effect->m_numDice = in.numDice;
    effect->m_diceSize = in.diceSize;
    effect->m_secondaryType = in.secondaryType;
    effect->m_done = FALSE;
    effect->m_forceRepass = FALSE;
    return effect;
}

// ---------------------------------------------------------------------------
// The per-input harness

struct Fixture {
    uint8_t* originalSprite = nullptr;
    uint8_t* originalEffect = nullptr;
    uint8_t* originalChitin = nullptr;
    CGameSprite* oursSprite = nullptr;
    CChitin* oursChitin = nullptr;
};

// Puts our g_pChitin back when the case ends, however it ends.
struct OurChitinReset {
    CChitin* saved = g_pChitin;
    ~OurChitinReset() { g_pChitin = saved; }
};

void SetUp(CaseContext& ctx, Fixture& fixture)
{
    ctx.SetInputs("allocating the original's sprite, effect and chitin blocks");
    ctx.CallOriginal([&] {
        fixture.originalSprite = OriginalBlock(kOriginalSpriteSize);
        fixture.originalEffect = OriginalBlock(kOriginalEffectSize);
        fixture.originalChitin = OriginalBlock(kOriginalChitinSize);
        PutGlobal(kChitinGlobal, static_cast<uint32_t>(reinterpret_cast<uintptr_t>(fixture.originalChitin)));
    });

    fixture.oursSprite = static_cast<CGameSprite*>(::operator new(sizeof(CGameSprite)));
    std::memset(fixture.oursSprite, 0, sizeof(CGameSprite));
    fixture.oursChitin = static_cast<CChitin*>(::operator new(sizeof(CChitin)));
    std::memset(fixture.oursChitin, 0, sizeof(CChitin));
    g_pChitin = fixture.oursChitin;
}

using CompareFieldsFn = void (*)(CaseContext& ctx, int skillIndex, const uint8_t* originalSprite,
    const uint8_t* originalEffect, const CGameSprite* oursSprite, const CGameEffect* oursEffect);

// Names a compared field in the failure record.
void CompareValue(CaseContext& ctx, const char* what, long long original, long long ours)
{
    const std::string saved = ctx.Inputs();
    ctx.SetInputs(saved + ", " + what);
    oracle::Compare(ctx, original, ours);
    ctx.SetInputs(saved);
}

template <class EffectT>
void RunRow(CaseContext& ctx, uintptr_t address, int skillIndex, const std::vector<RowInput>& inputs,
    CompareFieldsFn compare)
{
    OurChitinReset reset;
    Fixture fixture;
    SetUp(ctx, fixture);
    const ApplyEffectFn apply = reinterpret_cast<ApplyEffectFn>(address);

    for (size_t index = 0; index < inputs.size(); ++index) {
        const RowInput& in = inputs[index];
        ctx.SetInputs(in.name);

        std::memset(fixture.oursSprite, 0, sizeof(CGameSprite));
        WriteOurSprite(fixture.oursSprite, in.stats, skillIndex);
        fixture.oursChitin->cNetwork.m_nServiceProvider = in.provider;
        fixture.oursChitin->cNetwork.m_idLocalPlayer = in.localPlayerID;
        CGameEffect* oursEffect = MakeOurEffect<EffectT>(in.effect);
        iwd2r_srand(in.randSeed);
        const int32_t oursResult = oursEffect->ApplyEffect(fixture.oursSprite) ? 1 : 0;

        int32_t originalResult = 0;
        ctx.CallOriginal([&] {
            std::memset(fixture.originalSprite, 0, kOriginalSpriteSize);
            WriteOriginalSprite(fixture.originalSprite, in.stats, skillIndex);
            Put<int32_t>(fixture.originalChitin, kChitinServiceProvider, in.provider);
            Put<int32_t>(fixture.originalChitin, kChitinLocalPlayer, in.localPlayerID);
            OriginalSrand(in.randSeed);
            std::memset(fixture.originalEffect, 0, kOriginalEffectSize);
            WriteOriginalEffect(fixture.originalEffect, in.effect);
            originalResult = apply(fixture.originalEffect, nullptr, fixture.originalSprite);
        });

        ctx.CountInputs(1);
        if (!oracle::Compare(ctx, originalResult, oursResult)) {
            continue;
        }
        compare(ctx, skillIndex, fixture.originalSprite, fixture.originalEffect, fixture.oursSprite, oursEffect);
    }
}

// ---------------------------------------------------------------------------
// 0x4A52F0 CGameEffectAttackNo::ApplyEffect (opcode 1)

void CompareAttackNo(CaseContext& ctx, int, const uint8_t* originalSprite, const uint8_t* originalEffect,
    const CGameSprite* oursSprite, const CGameEffect* oursEffect)
{
    CompareValue(ctx, "base number of attacks", At<uint8_t>(originalSprite, kBaseNumberOfAttacks),
        oursSprite->m_baseStats.m_numberOfAttacksBase);
    CompareValue(ctx, "derived number of attacks", At<int16_t>(originalSprite, kDerivedNumberOfAttacks),
        oursSprite->m_derivedStats.m_nNumberOfAttacks);
    CompareValue(ctx, "m_done", At<int32_t>(originalEffect, kEffectDone), oursEffect->m_done);
    CompareValue(ctx, "m_forceRepass", At<int32_t>(originalEffect, kEffectForceRepass), oursEffect->m_forceRepass);
}

std::vector<RowInput> AttackNoInputs()
{
    std::vector<RowInput> inputs;
    auto add = [&](uint32_t flags, uint32_t durationType, int amount, int base, int derived) {
        RowInput in;
        in.effect.flags = flags;
        in.effect.durationType = durationType;
        in.effect.amount = amount;
        in.stats.baseNumberOfAttacks = base;
        in.stats.derivedNumberOfAttacks = derived;
        in.name = "flags " + std::to_string(flags) + ", duration type " + std::to_string(durationType)
            + ", amount " + std::to_string(amount) + ", base attacks " + std::to_string(base)
            + ", derived attacks " + std::to_string(derived);
        inputs.push_back(in);
    };

    // Mode 0 permanent: the base add with its <5 branch and its 5 clamp.
    for (const int base : { 0, 1, 2, 4, 5, 6, 7, 250, 255 }) {
        for (const int amount : { 0, 1, -1, 100, 250, -100 }) {
            add(0, 1, amount, base, 0);
        }
    }
    // The shared tail clamps both fields to 5.
    for (const int base : { 0, 4, 5, 6, 255 }) {
        for (const int derived : { 0, 1, 4, 5, 6, -1 }) {
            add(0, 1, 100, base, derived);
        }
    }
    // Mode 0 temporary: the derived add and its wrap.
    for (const int derived : { 0, 1, 4, 5, 6, 7, -1, 250 }) {
        for (const int amount : { 0, 1, -1, 100, 250, -100 }) {
            add(0, 0, amount, 0, derived);
        }
    }
    // Mode 1 permanent/temporary: set from the amount's low byte.
    for (const int amount : { 0, 1, 4, 5, 6, 40, 255, 256, -1, -100 }) {
        for (const int base : { 0, 4, 5, 6 }) {
            add(1, 1, amount, base, 0);
        }
    }
    for (const int amount : { 0, 1, 4, 5, 6, 255, 256, -1, -100 }) {
        for (const int derived : { 0, 1, 4, 5, 6, -1 }) {
            add(1, 0, amount, 0, derived);
        }
    }
    // Mode 2 permanent: the base < 6 and >= 6 arms plus the 5/1 clamps.
    for (const int base : { 0, 1, 2, 4, 5, 6, 7, 250, 255 }) {
        for (const int amount : { 0, 1, 50, 100, -1, -50, 250 }) {
            add(2, 1, amount, base, 0);
        }
    }
    // Mode 2 temporary: the quirk (derived compared with 6, base scaled).
    for (const int derived : { 0, 1, 5, 6, 7, -1, 250 }) {
        for (const int base : { 0, 1, 4, 5, 6, 250 }) {
            for (const int amount : { 0, 50, 100, -50 }) {
                add(2, 0, amount, base, derived);
            }
        }
    }
    return inputs;
}

void EffectAttackNo(CaseContext& ctx)
{
    RunRow<CGameEffectAttackNo>(ctx, 0x4A52F0, CGAMESPRITE_SKILL_ALCHEMY, AttackNoInputs(), &CompareAttackNo);
}

// ---------------------------------------------------------------------------
// 0x4A69E0 CGameEffectCHR::ApplyEffect (opcode 6)

void CompareCHR(CaseContext& ctx, int, const uint8_t* originalSprite, const uint8_t* originalEffect,
    const CGameSprite* oursSprite, const CGameEffect* oursEffect)
{
    CompareValue(ctx, "base CHR", At<uint8_t>(originalSprite, kBaseCHR), oursSprite->m_baseStats.m_CHRBase);
    CompareValue(ctx, "derived CHR", At<int16_t>(originalSprite, kDerivedCHR), oursSprite->m_derivedStats.m_nCHR);
    CompareValue(ctx, "bonus CHR", At<int16_t>(originalSprite, kBonusCHR), oursSprite->m_bonusStats.m_nCHR);
    CompareValue(ctx, "derived field_13C", At<int32_t>(originalSprite, kDerivedField13C),
        oursSprite->m_derivedStats.field_13C);
    CompareValue(ctx, "m_done", At<int32_t>(originalEffect, kEffectDone), oursEffect->m_done);
    CompareValue(ctx, "m_forceRepass", At<int32_t>(originalEffect, kEffectForceRepass), oursEffect->m_forceRepass);
}

std::vector<RowInput> CHRInputs()
{
    std::vector<RowInput> inputs;
    auto add = [&](uint32_t flags, uint32_t durationType, int amount, int base, int derived, int field13C,
                   int bonus) {
        RowInput in;
        in.effect.flags = flags;
        in.effect.durationType = durationType;
        in.effect.amount = amount;
        in.stats.baseCHR = base;
        in.stats.derivedCHR = derived;
        in.stats.derivedField13C = field13C;
        in.stats.bonusCHR = bonus;
        in.name = "flags " + std::to_string(flags) + ", duration type " + std::to_string(durationType)
            + ", amount " + std::to_string(amount) + ", base CHR " + std::to_string(base) + ", derived CHR "
            + std::to_string(derived) + ", field_13C " + std::to_string(field13C) + ", bonus CHR "
            + std::to_string(bonus);
        inputs.push_back(in);
    };

    // Mode 0 permanent: the 1..40 clamp on the base sum.
    for (const int base : { 0, 1, 20, 39, 40, 41, 127, 200, 255 }) {
        for (const int amount : { 0, 1, 6, 40, 100, -3, -10, -128, 127 }) {
            add(0, 1, amount, base, 0, 0, 0);
        }
    }
    // Mode 0 temporary: the non-cumulative excess over derived field_13C.
    for (const int base : { 0, 40, 127, 255 }) {
        for (const int field13C : { 0, 1, 6, -1, -10 }) {
            for (const int amount : { 0, 1, 6, 2, -3, -10, -128 }) {
                add(0, 0, amount, base, 0, field13C, 0);
            }
        }
    }
    // Mode 0 temporary with an existing bonus: the excess is added to it.
    for (const int bonus : { 0, 10, -10, 200 }) {
        for (const int field13C : { 0, 6 }) {
            add(0, 0, 10, 20, 0, field13C, bonus);
        }
    }
    // Mode 1 permanent: set the base, clamped to 1..40.
    for (const int amount : { 0, 1, 40, 41, -1, -100, 127, 255 }) {
        add(1, 1, amount, 0, 0, 0, 0);
    }
    // Mode 1 temporary: set the derived, clamped to 1..40.
    for (const int amount : { 0, 1, 40, 41, -1, -100, 127, 255 }) {
        for (const int base : { 0, 40, 255 }) {
            add(1, 0, amount, base, 0, 0, 0);
        }
    }
    // Mode 2 permanent and temporary: the base percentage, 1..40.
    for (const int base : { 0, 1, 40, 41, 100, 127, 200, 255 }) {
        for (const int amount : { 0, 1, 50, 100, -50, 250 }) {
            add(2, 1, amount, base, 0, 0, 0);
            add(2, 0, amount, base, 0, 0, 0);
        }
    }
    return inputs;
}

void EffectCHR(CaseContext& ctx)
{
    RunRow<CGameEffectCHR>(ctx, 0x4A69E0, CGAMESPRITE_SKILL_ALCHEMY, CHRInputs(), &CompareCHR);
}

// ---------------------------------------------------------------------------
// 0x4AE7C0 CGameEffectHitPoints::ApplyEffect (opcode 18)

void CompareHitPoints(CaseContext& ctx, int, const uint8_t* originalSprite, const uint8_t* originalEffect,
    const CGameSprite* oursSprite, const CGameEffect* oursEffect)
{
    CompareValue(ctx, "hit points", At<int16_t>(originalSprite, kBaseHitPoints), oursSprite->m_baseStats.m_hitPoints);
    CompareValue(ctx, "base maximum hit points", At<uint16_t>(originalSprite, kBaseMaxHitPoints),
        oursSprite->m_baseStats.m_maxHitPointsBase);
    CompareValue(ctx, "derived maximum hit points", At<int16_t>(originalSprite, kDerivedMaxHitPoints),
        oursSprite->m_derivedStats.m_nMaxHitPoints);
    CompareValue(ctx, "m_effectAmount", At<int32_t>(originalEffect, kEffectAmount), oursEffect->m_effectAmount);
    CompareValue(ctx, "m_done", At<int32_t>(originalEffect, kEffectDone), oursEffect->m_done);
    CompareValue(ctx, "m_forceRepass", At<int32_t>(originalEffect, kEffectForceRepass), oursEffect->m_forceRepass);
}

std::vector<RowInput> HitPointsInputs()
{
    std::vector<RowInput> inputs;
    auto add = [&](uint32_t flags, uint32_t durationType, int amount, uint32_t secondaryType, uint32_t numDice,
                   uint32_t diceSize, int hitPoints, int baseMax, int derivedMax, int tempMax, int tempState,
                   int tempLuck) {
        RowInput in;
        in.effect.flags = flags;
        in.effect.durationType = durationType;
        in.effect.amount = amount;
        in.effect.secondaryType = secondaryType;
        in.effect.numDice = numDice;
        in.effect.diceSize = diceSize;
        in.stats.baseHitPoints = hitPoints;
        in.stats.baseMaxHitPoints = baseMax;
        in.stats.derivedMaxHitPoints = derivedMax;
        in.stats.tempMaxHitPoints = tempMax;
        in.stats.tempGeneralState = tempState;
        in.stats.tempLuck = tempLuck;
        in.name = "flags " + std::to_string(flags) + ", duration type " + std::to_string(durationType)
            + ", amount " + std::to_string(amount) + ", secondary type " + std::to_string(secondaryType)
            + ", dice " + std::to_string(numDice) + "d" + std::to_string(diceSize) + ", hit points "
            + std::to_string(hitPoints) + ", base max " + std::to_string(baseMax) + ", derived max "
            + std::to_string(derivedMax) + ", temp max " + std::to_string(tempMax) + ", temp state "
            + std::to_string(tempState) + ", temp luck " + std::to_string(tempLuck);
        inputs.push_back(in);
    };

    // The dead-sprite early-out: hit points below 1 or a 0xF00/0xC0 state.
    for (const int hitPoints : { 0, -1, -100 }) {
        for (const int state : { 0, 0x100, 0xC0, 0xF00, 0xF00 | 0x100, -1 }) {
            add(0, 0, 10, 0, 0, 0, hitPoints, 10, 10, 10, state, 0);
        }
    }
    // Mode 0 add, permanent and temporary, with m_secondaryType.
    for (const int amount : { 0, 1, -1, 100, 255, -255 }) {
        for (const int hitPoints : { 1, 10, 100 }) {
            for (const uint32_t durationType : { 1u, 0u }) {
                for (const uint32_t secondaryType : { 0u, 1u }) {
                    add(0, durationType, amount, secondaryType, 0, 0, hitPoints, 10, 10, 10, 0, 0);
                }
            }
        }
    }
    // Modes 1 and 4 (set from the amount's low byte).
    for (const uint32_t flags : { 1u, 4u }) {
        for (const uint32_t durationType : { 1u, 0u }) {
            for (const int amount : { 0, 1, 255, 256, -1 }) {
                for (const int hitPoints : { 1, 10 }) {
                    add(flags, durationType, amount, 0, 0, 0, hitPoints, 10, 10, 10, 0, 0);
                }
            }
        }
    }
    // Mode 2 percentage: the gain over the temp stats' maximum heals.
    for (const uint32_t durationType : { 1u, 0u }) {
        for (const int baseMax : { 0, 1, 2, 10, 100, 255 }) {
            for (const int amount : { 0, 1, 50, 100, -1 }) {
                for (const int tempMax : { 0, 10 }) {
                    add(2, durationType, amount, 0, 0, 0, 10, baseMax, 10, tempMax, 0, 0);
                }
            }
        }
    }
    // Mode 3 adds to the maxima only.
    for (const uint32_t durationType : { 1u, 0u }) {
        for (const int amount : { 0, 1, -1, 100, 255 }) {
            add(3, durationType, amount, 0, 0, 0, 10, 10, 10, 10, 0, 0);
        }
    }
    // Mode 5 percentage of the maximum, without the heal.
    for (const uint32_t durationType : { 1u, 0u }) {
        for (const int baseMax : { 0, 1, 10, 100, 255 }) {
            for (const int amount : { 0, 1, 50, 100, -1 }) {
                add(5, durationType, amount, 0, 0, 0, 10, baseMax, 10, 10, 0, 0);
            }
        }
    }
    // The dice: UtilRandInt(diceSize, temp luck) + 1 per die, both sides seeded.
    uint32_t randSeed = 1;
    for (const uint32_t numDice : { 0u, 1u, 2u, 3u }) {
        for (const uint32_t diceSize : { 0u, 1u, 4u, 6u, 20u }) {
            for (const int tempLuck : { -5, 0, 5 }) {
                for (const int amount : { 0, 1 }) {
                    add(0, 0, amount, 1, numDice, diceSize, 50, 60, 60, 60, 0, tempLuck);
                    inputs.back().randSeed = randSeed++;
                    inputs.back().name += ", rand seed " + std::to_string(inputs.back().randSeed);
                }
            }
        }
    }
    return inputs;
}

void EffectHitPoints(CaseContext& ctx)
{
    RunRow<CGameEffectHitPoints>(ctx, 0x4AE7C0, CGAMESPRITE_SKILL_ALCHEMY, HitPointsInputs(), &CompareHitPoints);
}

// ---------------------------------------------------------------------------
// 0x4AEF50 CGameEffectLore::ApplyEffect (opcode 21) and
// 0x4AF0B0 CGameEffectSkillAlchemy::ApplyEffect (opcode 61): one body, two
// skill indices (8 Knowledge (Arcana) and 0 Alchemy).

void CompareSkill(CaseContext& ctx, int skillIndex, const uint8_t* originalSprite,
    const uint8_t* originalEffect, const CGameSprite* oursSprite, const CGameEffect* oursEffect)
{
    CompareValue(ctx, "base skill", At<uint8_t>(originalSprite, kBaseSkills + skillIndex),
        oursSprite->m_baseStats.m_skills[skillIndex]);
    CompareValue(ctx, "derived skill", At<int8_t>(originalSprite, kDerivedSkills + skillIndex),
        oursSprite->m_derivedStats.m_nSkills[skillIndex]);
    CompareValue(ctx, "bonus skill", At<int8_t>(originalSprite, kBonusSkills + skillIndex),
        oursSprite->m_bonusStats.m_nSkills[skillIndex]);
    CompareValue(ctx, "m_bSendSpriteUpdate", At<int32_t>(originalSprite, kSendSpriteUpdate),
        oursSprite->m_bSendSpriteUpdate);
    CompareValue(ctx, "m_done", At<int32_t>(originalEffect, kEffectDone), oursEffect->m_done);
    CompareValue(ctx, "m_forceRepass", At<int32_t>(originalEffect, kEffectForceRepass), oursEffect->m_forceRepass);
}

std::vector<RowInput> SkillInputs(int skillIndex)
{
    const std::string skillName = skillIndex == CGAMESPRITE_SKILL_KNOWLEDGE_ARCANA ? "knowledge arcana" : "alchemy";
    std::vector<RowInput> inputs;
    auto add = [&](uint32_t flags, uint32_t durationType, int amount, int base, int derived, int bonus,
                   int provider, int localPlayerID, int remotePlayerID) {
        RowInput in;
        in.effect.flags = flags;
        in.effect.durationType = durationType;
        in.effect.amount = amount;
        in.stats.baseSkills = base;
        in.stats.derivedSkills = derived;
        in.stats.bonusSkills = bonus;
        in.provider = provider;
        in.localPlayerID = localPlayerID;
        in.stats.remotePlayerID = remotePlayerID;
        in.name = skillName + ", flags " + std::to_string(flags) + ", duration type "
            + std::to_string(durationType) + ", amount " + std::to_string(amount) + ", base "
            + std::to_string(base) + ", derived " + std::to_string(derived) + ", bonus "
            + std::to_string(bonus) + ", provider " + std::to_string(provider) + ", local player "
            + std::to_string(localPlayerID) + ", remote player " + std::to_string(remotePlayerID);
        inputs.push_back(in);
    };

    // Mode 0 temporary: add to the bonus (char wrap and no clamp).
    for (const int bonus : { 0, 50, 100, -50, -128, 127 }) {
        for (const int amount : { 0, 1, -1, 100, 127, -128, -100 }) {
            add(0, 0, amount, 0, 0, bonus, 0, 0, 0);
        }
    }
    // Mode 0 permanent: the base add and the 0..100 clamp.
    for (const int base : { 0, 1, 50, 100, 127, 128, 200, 255 }) {
        for (const int amount : { 0, 1, -1, 100, 50, -128, 127, 255 }) {
            add(0, 1, amount, base, 0, 0, 0, 0, 0);
        }
    }
    // Mode 1 permanent/temporary: set the base or the derived, 0..100.
    for (const int amount : { 0, 1, 100, 101, -1, -128, 127, 255 }) {
        for (const int base : { 0, 255 }) {
            add(1, 1, amount, base, 0, 0, 0, 0, 0);
        }
        for (const int derived : { 0, 255 }) {
            add(1, 0, amount, 10, derived, 0, 0, 0, 0);
        }
    }
    // Mode 2 percentage of the base, permanent and temporary.
    for (const int base : { 0, 1, 50, 100, 127, -1, -128 }) {
        for (const int amount : { 0, 1, 50, 100, -50, 250 }) {
            add(2, 1, amount, base, 0, 0, 0, 0, 0);
            add(2, 0, amount, base, 0, 0, 0, 0, 0);
        }
    }
    // InControl FALSE: a non-NULL provider whose local player is not this
    // sprite's, so m_bSendSpriteUpdate stays clear.
    for (const int amount : { 50, 100 }) {
        add(0, 1, amount, 10, 0, 0, 1, 7, 8);
        add(1, 0, amount, 10, 0, 0, 2, 1, 2);
    }
    // InControl TRUE through the second operand: a non-NULL provider whose
    // local player is this sprite's.
    add(0, 1, 50, 10, 0, 0, 1, 7, 7);
    return inputs;
}

void EffectLore(CaseContext& ctx)
{
    RunRow<CGameEffectLore>(ctx, 0x4AEF50, CGAMESPRITE_SKILL_KNOWLEDGE_ARCANA,
        SkillInputs(CGAMESPRITE_SKILL_KNOWLEDGE_ARCANA), &CompareSkill);
}

void EffectSkillAlchemy(CaseContext& ctx)
{
    RunRow<CGameEffectSkillAlchemy>(ctx, 0x4AF0B0, CGAMESPRITE_SKILL_ALCHEMY,
        SkillInputs(CGAMESPRITE_SKILL_ALCHEMY), &CompareSkill);
}

// ---------------------------------------------------------------------------
// 0x4AF210 CGameEffectLuck::ApplyEffect (opcode 22)

void CompareLuck(CaseContext& ctx, int, const uint8_t* originalSprite, const uint8_t* originalEffect,
    const CGameSprite* oursSprite, const CGameEffect* oursEffect)
{
    CompareValue(ctx, "base luck", At<int8_t>(originalSprite, kBaseLuck), oursSprite->m_baseStats.m_luckBase);
    CompareValue(ctx, "derived luck", At<int16_t>(originalSprite, kDerivedLuck), oursSprite->m_derivedStats.m_nLuck);
    CompareValue(ctx, "bonus luck", At<int16_t>(originalSprite, kBonusLuck), oursSprite->m_bonusStats.m_nLuck);
    CompareValue(ctx, "m_done", At<int32_t>(originalEffect, kEffectDone), oursEffect->m_done);
    CompareValue(ctx, "m_forceRepass", At<int32_t>(originalEffect, kEffectForceRepass), oursEffect->m_forceRepass);
}

std::vector<RowInput> LuckInputs()
{
    std::vector<RowInput> inputs;
    auto add = [&](uint32_t flags, uint32_t durationType, int amount, int base, int derived, int bonus) {
        RowInput in;
        in.effect.flags = flags;
        in.effect.durationType = durationType;
        in.effect.amount = amount;
        in.stats.baseLuck = base;
        in.stats.derivedLuck = derived;
        in.stats.bonusLuck = bonus;
        in.name = "flags " + std::to_string(flags) + ", duration type " + std::to_string(durationType)
            + ", amount " + std::to_string(amount) + ", base luck " + std::to_string(base) + ", derived luck "
            + std::to_string(derived) + ", bonus luck " + std::to_string(bonus);
        inputs.push_back(in);
    };

    // Mode 0 permanent: the -20..20 clamp on the base sum.
    for (const int base : { -20, -21, -1, 0, 1, 20, 21, 127, -128 }) {
        for (const int amount : { 0, 1, -1, 20, 21, -20, -21, 100, 255, -128 }) {
            add(0, 1, amount, base, 0, 0);
        }
    }
    // Mode 0 temporary: the bonus add.
    for (const int bonus : { 0, -100, 100, 32767, -32768 }) {
        for (const int amount : { 0, 1, -1, 100, 250, -100 }) {
            add(0, 0, amount, 0, 0, bonus);
        }
    }
    // Mode 1 permanent: set the base from the amount's low byte.
    for (const int amount : { 0, 1, 20, 21, -1, -20, -21, 255, 256, -128 }) {
        add(1, 1, amount, 0, 0, 0);
    }
    // Mode 1 temporary: the unsigned-byte read quirk (a negative amount
    // becomes +20).
    for (const int amount : { 0, 1, 20, 21, 40, -1, -128, 127, 255, -100 }) {
        for (const int derived : { 0, 20, -1 }) {
            add(1, 0, amount, 0, derived, 0);
        }
    }
    // Mode 2 percentage of the base, permanent and temporary.
    for (const int base : { -20, -21, -1, 0, 1, 5, 20, 21, 127, -128 }) {
        for (const int amount : { 0, 1, 50, 100, -50, 250 }) {
            add(2, 1, amount, base, 0, 0);
            add(2, 0, amount, base, 0, 0);
        }
    }
    return inputs;
}

void EffectLuck(CaseContext& ctx)
{
    RunRow<CGameEffectLuck>(ctx, 0x4AF210, CGAMESPRITE_SKILL_ALCHEMY, LuckInputs(), &CompareLuck);
}

// ---------------------------------------------------------------------------
// 0x4B0200 CGameEffectResistFire::ApplyEffect (opcode 30)

void CompareResistFire(CaseContext& ctx, int, const uint8_t* originalSprite, const uint8_t* originalEffect,
    const CGameSprite* oursSprite, const CGameEffect* oursEffect)
{
    CompareValue(ctx, "base fire resistance", At<int8_t>(originalSprite, kBaseResistFire),
        oursSprite->m_baseStats.m_resistFireBase);
    CompareValue(ctx, "derived fire resistance", At<int16_t>(originalSprite, kDerivedResistFire),
        oursSprite->m_derivedStats.m_nResistFire);
    CompareValue(ctx, "bonus fire resistance", At<int16_t>(originalSprite, kBonusResistFire),
        oursSprite->m_bonusStats.m_nResistFire);
    CompareValue(ctx, "m_done", At<int32_t>(originalEffect, kEffectDone), oursEffect->m_done);
    CompareValue(ctx, "m_forceRepass", At<int32_t>(originalEffect, kEffectForceRepass), oursEffect->m_forceRepass);
}

std::vector<RowInput> ResistFireInputs()
{
    std::vector<RowInput> inputs;
    auto add = [&](uint32_t flags, uint32_t durationType, int amount, int base, int derived, int bonus) {
        RowInput in;
        in.effect.flags = flags;
        in.effect.durationType = durationType;
        in.effect.amount = amount;
        in.stats.baseResistFire = base;
        in.stats.derivedResistFire = derived;
        in.stats.bonusResistFire = bonus;
        in.name = "flags " + std::to_string(flags) + ", duration type " + std::to_string(durationType)
            + ", amount " + std::to_string(amount) + ", base resistance " + std::to_string(base)
            + ", derived resistance " + std::to_string(derived) + ", bonus resistance " + std::to_string(bonus);
        inputs.push_back(in);
    };

    // Mode 0 permanent: the 0..100 clamp on the base sum (a negative amount
    // is added as a BYTE, so it wraps).
    for (const int base : { 0, 1, 50, 99, 100, 101, 127, 200, 255, -1, -128 }) {
        for (const int amount : { 0, 1, -1, 100, -100, 50, 250, 127, -128 }) {
            add(0, 1, amount, base, 0, 0);
        }
    }
    // Mode 0 temporary: the bonus add as a SHORT (the row's fix).
    for (const int bonus : { 0, 100, -100, 32767, -32768 }) {
        for (const int amount : { 0, 1, -1, 100, -100, 250 }) {
            add(0, 0, amount, 0, 0, bonus);
        }
    }
    // Mode 1 permanent: set the base, 0..100.
    for (const int amount : { 0, 1, 100, 101, -1, -20, 127, 255, -128 }) {
        for (const int base : { 0, 255 }) {
            add(1, 1, amount, base, 0, 0);
        }
    }
    // Mode 1 temporary: the derived is set only when the amount is larger.
    for (const int derived : { 0, 1, -1, 50, 100, -100 }) {
        for (const int amount : { 0, 1, -1, 100, 50, 250, -128 }) {
            add(1, 0, amount, 0, derived, 0);
        }
    }
    // Mode 2 percentage of the base, permanent and temporary.
    for (const int base : { 0, 1, 50, 100, 127, 200, 255, -1, -128 }) {
        for (const int amount : { 0, 1, 50, 100, -50, 250, -100 }) {
            add(2, 1, amount, base, 0, 0);
            add(2, 0, amount, base, 0, 0);
        }
    }
    return inputs;
}

void EffectResistFire(CaseContext& ctx)
{
    RunRow<CGameEffectResistFire>(ctx, 0x4B0200, CGAMESPRITE_SKILL_ALCHEMY, ResistFireInputs(), &CompareResistFire);
}

// ---------------------------------------------------------------------------
// 0x4B2D20 CGameEffectBaseAttackBonus::ApplyEffect (opcode 54)

void CompareBaseAttackBonus(CaseContext& ctx, int, const uint8_t* originalSprite, const uint8_t* originalEffect,
    const CGameSprite* oursSprite, const CGameEffect* oursEffect)
{
    CompareValue(ctx, "base attack", At<uint8_t>(originalSprite, kBaseAttackBase), oursSprite->m_baseStats.m_attackBase);
    CompareValue(ctx, "derived THAC0", At<int16_t>(originalSprite, kDerivedTHAC0), oursSprite->m_derivedStats.m_nTHAC0);
    CompareValue(ctx, "m_done", At<int32_t>(originalEffect, kEffectDone), oursEffect->m_done);
    CompareValue(ctx, "m_forceRepass", At<int32_t>(originalEffect, kEffectForceRepass), oursEffect->m_forceRepass);
}

std::vector<RowInput> BaseAttackBonusInputs()
{
    std::vector<RowInput> inputs;
    auto add = [&](uint32_t flags, uint32_t durationType, int amount, int baseAttack, int thac0) {
        RowInput in;
        in.effect.flags = flags;
        in.effect.durationType = durationType;
        in.effect.amount = amount;
        in.stats.baseAttackBase = baseAttack;
        in.stats.derivedTHAC0 = thac0;
        in.name = "flags " + std::to_string(flags) + ", duration type " + std::to_string(durationType)
            + ", amount " + std::to_string(amount) + ", base attack " + std::to_string(baseAttack)
            + ", derived THAC0 " + std::to_string(thac0);
        inputs.push_back(in);
    };

    // Mode 0 permanent: the signed-char base read and the 1..40 clamp (the
    // WSO delta's bytes >= 128).
    for (const int baseAttack : { 0, 1, 20, 40, 41, 127, 128, 200, 255 }) {
        for (const int amount : { 0, 1, -1, 40, 41, -20, 100, 255 }) {
            add(0, 1, amount, baseAttack, 0);
        }
    }
    // Mode 0 temporary: the plain derived THAC0 add.
    for (const int thac0 : { 0, 1, -1, 100, 32767, -32768 }) {
        for (const int amount : { 0, 1, -1, 100, -100, 255, 256 }) {
            add(0, 0, amount, 0, thac0);
        }
    }
    // Mode 1 permanent: set the base, 1..40.
    for (const int amount : { 0, 1, 40, 41, -1, -100, 255, 256 }) {
        for (const int baseAttack : { 0, 40, 128 }) {
            add(1, 1, amount, baseAttack, 0);
        }
    }
    // Mode 1 temporary: set the derived, 1..40.
    for (const int amount : { 0, 1, 40, 41, -1, -100, 255, 256 }) {
        for (const int thac0 : { 0, -1, 100 }) {
            add(1, 0, amount, 0, thac0);
        }
    }
    // Mode 2 percentage of the base, permanent and temporary.
    for (const int baseAttack : { 0, 1, 40, 41, 127, 128, 255 }) {
        for (const int amount : { 0, 1, 50, 100, -50, 250, 255 }) {
            add(2, 1, amount, baseAttack, 0);
            add(2, 0, amount, baseAttack, 0);
        }
    }
    return inputs;
}

void EffectBaseAttackBonus(CaseContext& ctx)
{
    RunRow<CGameEffectBaseAttackBonus>(ctx, 0x4B2D20, CGAMESPRITE_SKILL_ALCHEMY, BaseAttackBonusInputs(),
        &CompareBaseAttackBonus);
}

} // namespace

ORACLE_CASE("effects_stats/4A52F0", EffectAttackNo);
ORACLE_CASE("effects_stats/4A69E0", EffectCHR);
ORACLE_CASE("effects_stats/4AE7C0", EffectHitPoints);
ORACLE_CASE("effects_stats/4AEF50", EffectLore);
ORACLE_CASE("effects_stats/4AF210", EffectLuck);
ORACLE_CASE("effects_stats/4B0200", EffectResistFire);
ORACLE_CASE("effects_stats/4B2D20", EffectBaseAttackBonus);
ORACLE_CASE("effects_stats/4AF0B0", EffectSkillAlchemy);
