// CGameSprite::sub_71E760 (0x71E760): the class-ability reapply pass. With
// every class level zeroed the eleven ApplyClassAbilities arms skip, so the
// observable part is the tail: drow (elf subrace 1) and svirfneblin (gnome
// subrace 1) gain one point of base magic resistance per level gained,
// nothing for other races or subraces, and nothing without a level gain.

#define NOMINMAX
#include <catch2/catch_test_macros.hpp>

#include "CDerivedStats.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CItem.h"
#include "CSpell.h"
#include "IcewindMisc.h"
#include "engine_world.h"

namespace {

using engine_world::DataDir;
using engine_world::FinishedCharacter;
using engine_world::FramePump;
using engine_world::NewGameInStartArea;
using engine_world::StartEngine;

// The standard prologue: one party member per process (CInfGame::NewGame
// asserts when a game is already standing) or a skip when the install or a
// finished character is missing.
CGameSprite* ProbeOrSkip()
{
    if (DataDir() == nullptr) {
        SKIP("[iwd2r-skip] IWD2_DATA unset");
    }
    std::string error;
    REQUIRE(StartEngine(error));
    INFO(error);
    static FramePump pump;
    struct Once {
        CGameSprite* pSprite = NULL;
        bool emptyChr = false;

        Once()
        {
            std::vector<BYTE> bytes = FinishedCharacter();
            if (bytes.empty()) {
                emptyChr = true;
                return;
            }
            pSprite = NewGameInStartArea(bytes);
        }
    };
    static Once once;
    if (once.emptyChr) {
        SKIP("[iwd2r-skip] no CHR V2.2 file in the Characters folder");
    }
    REQUIRE(once.pSprite != NULL);
    return once.pSprite;
}

// Zero every class level so the eleven arms skip ApplyClassAbilities (which
// reads the class-ability 2DAs), then level the sprite from nOldLevel to
// nNewLevel under the given race/subrace and return the magic-resistance
// delta of one sub_71E760 call.
int MagicResistDelta(BYTE nRace, BYTE nSubRace, BYTE nOldLevel, BYTE nNewLevel)
{
    CGameSprite* pSprite = ProbeOrSkip();
    for (INT i = 0; i < CAIOBJECT_CLASS_MAX; i++) {
        pSprite->m_derivedStats.m_nClassLevels[i] = 0;
    }

    CDerivedStats oldStats;
    oldStats.m_nLevel = nOldLevel;
    pSprite->m_derivedStats.m_nLevel = nNewLevel;
    pSprite->m_typeAI.m_nRace = nRace;
    pSprite->m_typeAI.m_nSubRace = nSubRace;

    BYTE nBefore = pSprite->m_baseStats.m_resistMagicBase;
    pSprite->sub_71E760(oldStats, TRUE);
    return pSprite->m_baseStats.m_resistMagicBase - nBefore;
}

// Drive ApplyClassAbilities (0x722D50) directly: zero every class level,
// raise nClass alone to nLevel, pin the cleric specialization, snapshot the
// base stats, grant nGained levels, and snapshot again. With nGained == 1
// the row walk covers exactly one row, so nLevelNumber (the listing's
// `edx`) equals nLevel. All expected values in the tests below come from
// the 0x722D50 listing, never from the port.
struct ClassAbilitiesProbe {
    CCreatureFileHeader before;
    CCreatureFileHeader after;
};

ClassAbilitiesProbe ProbeClassAbilities(BYTE nClass, BYTE nLevel, INT nGained, DWORD nSpecialization)
{
    CGameSprite* pSprite = ProbeOrSkip();
    for (INT i = 0; i < CAIOBJECT_CLASS_MAX; i++) {
        pSprite->m_derivedStats.m_nClassLevels[i] = 0;
    }
    pSprite->m_derivedStats.m_nClassLevels[nClass - 1] = nLevel;
    pSprite->m_baseStats.m_specialization = nSpecialization;

    ClassAbilitiesProbe probe;
    probe.before = pSprite->m_baseStats;
    pSprite->ApplyClassAbilities(nClass, nGained, FALSE);
    probe.after = pSprite->m_baseStats;
    return probe;
}

} // namespace

TEST_CASE("class abilities: drow gains magic resistance per level", "[sprite]")
{
    REQUIRE(MagicResistDelta(CAIOBJECTTYPE_R_ELF, 1, 10, 13) == 3);
}

TEST_CASE("class abilities: svirfneblin gains magic resistance per level", "[sprite]")
{
    REQUIRE(MagicResistDelta(CAIOBJECTTYPE_R_GNOME, 1, 4, 6) == 2);
}

TEST_CASE("class abilities: human gains none", "[sprite]")
{
    REQUIRE(MagicResistDelta(CAIOBJECTTYPE_R_HUMAN, 0, 10, 15) == 0);
}

TEST_CASE("class abilities: surface elf gains none", "[sprite]")
{
    REQUIRE(MagicResistDelta(CAIOBJECTTYPE_R_ELF, 2, 10, 15) == 0);
}

TEST_CASE("class abilities: no level gained gains none", "[sprite]")
{
    REQUIRE(MagicResistDelta(CAIOBJECTTYPE_R_ELF, 1, 10, 10) == 0);
    // A lost level subtracts nothing too (the original only loops a
    // positive diff).
    REQUIRE(MagicResistDelta(CAIOBJECTTYPE_R_ELF, 1, 10, 9) == 0);
}

// 0x722D50 barbarian arm: 0x7231fc skips nLevelNumber < 0xb, 0x723205
// requires (nLevelNumber - 0xb) % 3 == 0, and 0x723214-0x72327e add one to
// the eight base resistances (CCreatureFileHeader 0x4d-0x50 and 0x54-0x57).
TEST_CASE("class abilities: barbarian gains all eight base resistances at level 11", "[sprite]")
{
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_BARBARIAN, 11, 1, 0);
    REQUIRE(probe.after.m_resistFireBase - probe.before.m_resistFireBase == 1);
    REQUIRE(probe.after.m_resistColdBase - probe.before.m_resistColdBase == 1);
    REQUIRE(probe.after.m_resistElectricityBase - probe.before.m_resistElectricityBase == 1);
    REQUIRE(probe.after.m_resistAcidBase - probe.before.m_resistAcidBase == 1);
    REQUIRE(probe.after.m_resistSlashingBase - probe.before.m_resistSlashingBase == 1);
    REQUIRE(probe.after.m_resistCrushingBase - probe.before.m_resistCrushingBase == 1);
    REQUIRE(probe.after.m_resistPiercingBase - probe.before.m_resistPiercingBase == 1);
    REQUIRE(probe.after.m_resistMissileBase - probe.before.m_resistMissileBase == 1);
    // The barbarian arm never touches magic resistance.
    REQUIRE(probe.after.m_resistMagicBase == probe.before.m_resistMagicBase);
}

TEST_CASE("class abilities: barbarian gains none between the every-third levels", "[sprite]")
{
    // Level 12 fails the (nLevelNumber - 0xb) % 3 gate at 0x723212.
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_BARBARIAN, 12, 1, 0);
    REQUIRE(probe.after.m_resistFireBase == probe.before.m_resistFireBase);
    REQUIRE(probe.after.m_resistColdBase == probe.before.m_resistColdBase);
    REQUIRE(probe.after.m_resistElectricityBase == probe.before.m_resistElectricityBase);
    REQUIRE(probe.after.m_resistAcidBase == probe.before.m_resistAcidBase);
    REQUIRE(probe.after.m_resistSlashingBase == probe.before.m_resistSlashingBase);
    REQUIRE(probe.after.m_resistCrushingBase == probe.before.m_resistCrushingBase);
    REQUIRE(probe.after.m_resistPiercingBase == probe.before.m_resistPiercingBase);
    REQUIRE(probe.after.m_resistMissileBase == probe.before.m_resistMissileBase);
}

TEST_CASE("class abilities: barbarian accumulates one gain per qualifying level", "[sprite]")
{
    // The full walk from level 1 (nLevelsGained 14) qualifies at levels 11
    // and 14, so each of the eight gains two.
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_BARBARIAN, 14, 14, 0);
    REQUIRE(probe.after.m_resistFireBase - probe.before.m_resistFireBase == 2);
    REQUIRE(probe.after.m_resistColdBase - probe.before.m_resistColdBase == 2);
    REQUIRE(probe.after.m_resistElectricityBase - probe.before.m_resistElectricityBase == 2);
    REQUIRE(probe.after.m_resistAcidBase - probe.before.m_resistAcidBase == 2);
    REQUIRE(probe.after.m_resistSlashingBase - probe.before.m_resistSlashingBase == 2);
    REQUIRE(probe.after.m_resistCrushingBase - probe.before.m_resistCrushingBase == 2);
    REQUIRE(probe.after.m_resistPiercingBase - probe.before.m_resistPiercingBase == 2);
    REQUIRE(probe.after.m_resistMissileBase - probe.before.m_resistMissileBase == 2);
}

// 0x722D50 monk arm: 0x72315f adds 0x17 to the base magic resistance
// (CCreatureFileHeader 0x51) at nLevelNumber 0xd, 0x72316e-0x723176 add one
// per level above 0xd, and 0x72317e-0x723190 bump the WORD at
// CCreatureFileHeader 0x3e on every fifth level.
TEST_CASE("class abilities: monk adds 23 magic resistance at level 13", "[sprite]")
{
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_MONK, 13, 1, 0);
    REQUIRE(probe.after.m_resistMagicBase - probe.before.m_resistMagicBase == 23);
    // 13 % 5 != 0, so the fifth-level counter stays.
    REQUIRE(probe.after.field_3E == probe.before.field_3E);
}

TEST_CASE("class abilities: monk adds one magic resistance per level above 13", "[sprite]")
{
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_MONK, 14, 1, 0);
    REQUIRE(probe.after.m_resistMagicBase - probe.before.m_resistMagicBase == 1);
    REQUIRE(probe.after.field_3E == probe.before.field_3E);
}

TEST_CASE("class abilities: monk below the resistance levels gains none", "[sprite]")
{
    // Level 12 misses every monk arm: no 0x17, no +1, and 12 % 5 != 0.
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_MONK, 12, 1, 0);
    REQUIRE(probe.after.m_resistMagicBase == probe.before.m_resistMagicBase);
    REQUIRE(probe.after.field_3E == probe.before.field_3E);
}

TEST_CASE("class abilities: monk every fifth level bumps field 0x3e", "[sprite]")
{
    // Level 10: no magic resistance, but 10 % 5 == 0 increments the WORD
    // the listing shows at [ebp+0x5e2].
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_MONK, 10, 1, 0);
    REQUIRE(probe.after.m_resistMagicBase == probe.before.m_resistMagicBase);
    REQUIRE(probe.after.field_3E - probe.before.field_3E == 1);
}

// 0x722D50 monk feat arms: 0x7230e8-0x723104 set feat 0xd at level 2 and
// 0x723117-0x723136 set feat 0x1f at level 9, each followed by the
// feat-bonus pass 0x71e240.
TEST_CASE("class abilities: monk gains deflect arrows at level 2", "[sprite]")
{
    CGameSprite* pSprite = ProbeOrSkip();
    // The fixture character may already know the feat; clear it so the
    // grant is observable.
    pSprite->SetFeatValue(CGAMESPRITE_FEAT_DEFLECT_ARROWS, FALSE);
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_MONK, 2, 1, 0);
    REQUIRE((probe.before.m_feats[0] & (1 << CGAMESPRITE_FEAT_DEFLECT_ARROWS)) == 0);
    REQUIRE((probe.after.m_feats[0] & (1 << CGAMESPRITE_FEAT_DEFLECT_ARROWS)) != 0);
}

TEST_CASE("class abilities: monk gains improved evasion at level 9", "[sprite]")
{
    CGameSprite* pSprite = ProbeOrSkip();
    pSprite->SetFeatValue(CGAMESPRITE_FEAT_IMPROVED_EVASION, FALSE);
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_MONK, 9, 1, 0);
    REQUIRE((probe.before.m_feats[0] & (1 << CGAMESPRITE_FEAT_IMPROVED_EVASION)) == 0);
    REQUIRE((probe.after.m_feats[0] & (1 << CGAMESPRITE_FEAT_IMPROVED_EVASION)) != 0);
}

// 0x722D50 cleric arm: 0x72319c-0x7231b5 require
// (m_specialization & 0xff8000) == 0x400000 (a cleric of Mask) and
// nLevelNumber == 1, then 0x7231d0-0x7231ea set feat 6 and run the
// feat-bonus pass.
TEST_CASE("class abilities: cleric of Mask gains blind fight at level 1", "[sprite]")
{
    CGameSprite* pSprite = ProbeOrSkip();
    pSprite->SetFeatValue(CGAMESPRITE_FEAT_BLIND_FIGHT, FALSE);
    ClassAbilitiesProbe probe = ProbeClassAbilities(CAIOBJECTTYPE_C_CLERIC, 1, 1, SPECMASK_CLERIC_MASK);
    REQUIRE((probe.before.m_feats[0] & (1 << CGAMESPRITE_FEAT_BLIND_FIGHT)) == 0);
    REQUIRE((probe.after.m_feats[0] & (1 << CGAMESPRITE_FEAT_BLIND_FIGHT)) != 0);
}

// CResSpell::Parse (0x401BD0). The exe stops the game at a spell file that is
// no "SPL V2.0". Mods made for the older games name such files in the tables
// that ApplyClassAbilities reads ("AP_CDTAPALS").
TEST_CASE("class abilities: a spell file of an older version does nothing", "[sprite][spell]")
{
    CGameSprite* pSprite = ProbeOrSkip();

    // A power of the game, with an ability and effects.
    const BYTE resRef[] = "SPIN152";
    CSpell spell((CResRef("SPIN152")));
    REQUIRE(spell.pRes != NULL);
    BYTE* pData = reinterpret_cast<BYTE*>(spell.pRes->Demand());
    REQUIRE(pData != NULL);
    REQUIRE(spell.GetAbilityCount() > 0);

    pData[5] = '1';
    pData[6] = ' ';
    pData[7] = ' ';
    spell.pRes->m_bParsed = FALSE;

    CHECK(IcewindMisc::GetSpellResrefEffects(pSprite, resRef, 1).empty());
    CHECK(spell.GetAbilityCount() == 0);
    CHECK(spell.GetAbility(0) == NULL);
    CHECK(spell.GetAbilityEffect(0, 0, pSprite, 0, 0, 0) == NULL);
    CHECK(spell.GetCastingEffectNo() == 0);
    // Casters with such a spell: SetCurrAction, Spell and SpellPoint stop the
    // game at one that is no wizard's, priest's or innate spell.
    CHECK(spell.GetCasterType() == 1);
    CHECK(spell.GetLevel() == 1);
    CHECK(spell.GetGenericName() == static_cast<STRREF>(-1));

    pData[5] = '2';
    pData[6] = '.';
    pData[7] = '0';
    spell.pRes->m_bParsed = FALSE;
    std::list<CGameEffect*> effects = IcewindMisc::GetSpellResrefEffects(pSprite, resRef, 1);
    CHECK(!effects.empty());
    for (CGameEffect* pEffect : effects) {
        delete pEffect;
    }
    spell.pRes->Release();
}

// CResItem::Parse (0x4016F0): the same for an item file.
TEST_CASE("items: an item file of an older version does nothing", "[sprite][item]")
{
    CGameSprite* pSprite = ProbeOrSkip();

    // A shield with equipped effects, a price and a weight.
    CItem item(CResRef("00SHLD87"), 0, 0, 0, 0, 0x1);
    REQUIRE(item.pRes != NULL);
    BYTE* pData = reinterpret_cast<BYTE*>(item.pRes->Demand());
    REQUIRE(pData != NULL);
    REQUIRE(item.pRes->GetEquipedEffectNo() > 0);

    pData[5] = '1';
    pData[6] = ' ';
    pData[7] = ' ';
    item.pRes->m_bParsed = FALSE;

    CItem copy(item);
    CHECK(copy.GetAbilityCount() == 0);
    CHECK(copy.GetAbility(0) == NULL);
    CHECK(copy.GetMaxStackable() == 1);
    CHECK(copy.GetMaxUsageCount(0) == 0);
    CHECK(copy.GetUsageCount(0) == 0);
    CHECK(copy.GetBaseValue() == 0);
    CHECK(copy.GetWeight() == 0);
    CHECK(copy.GetItemType() == 0);
    CHECK(copy.GetItemIcon() == "");
    CHECK(copy.GetGenericName() == static_cast<STRREF>(-1));
    CHECK(copy.GetDescription() == static_cast<STRREF>(-1));

    // In the pack of someone who puts it on and off.
    const INT nEffects = pSprite->m_equipedEffectList.GetCount();
    copy.Equip(pSprite, 0, FALSE);
    CHECK(pSprite->m_equipedEffectList.GetCount() == nEffects);
    copy.Unequip(pSprite, 0, FALSE, FALSE);

    pData[5] = '2';
    pData[6] = '.';
    pData[7] = '0';
    item.pRes->m_bParsed = FALSE;
    CHECK(item.GetBaseValue() > 0);
    item.pRes->Release();
}

// CGameSprite::GetQuickWeapon (0x71D4B0): the exe takes the first of the fists'
// buttons without asking whether there is one (0x71D78C, 0x71D927).
TEST_CASE("items: fists of an older version give no weapon button", "[sprite][item]")
{
    CGameSprite* pSprite = ProbeOrSkip();
    CItem* pFists = pSprite->m_equipment.m_items[10];
    REQUIRE(pFists != NULL);
    REQUIRE(pFists->pRes != NULL);
    BYTE* pData = reinterpret_cast<BYTE*>(pFists->pRes->Demand());
    REQUIRE(pData != NULL);
    pData[5] = '1';
    pFists->pRes->m_bParsed = FALSE;

    for (int nShield = 0; nShield < 2; nShield++) {
        INFO("with a shield " << nShield);
        CItem shield(CResRef("00SHLD87"), 0, 0, 0, 0, 0x1);
        CItem* pOld = pSprite->m_equipment.m_items[44];
        pSprite->m_equipment.m_items[44] = nShield ? &shield : NULL;
        pSprite->m_quickWeapons[0].m_abilityId.m_itemNum = -1;

        CButtonData button;
        pSprite->GetQuickWeapon(0, button);
        CHECK(button.m_abilityId.m_itemNum == -1);

        pSprite->m_equipment.m_items[44] = pOld;
    }

    pData[5] = '2';
    pFists->pRes->m_bParsed = FALSE;
    CButtonData button;
    CItem* pOld = pSprite->m_equipment.m_items[44];
    pSprite->m_equipment.m_items[44] = NULL;
    pSprite->GetQuickWeapon(0, button);
    CHECK(button.m_abilityId.m_itemNum == 10);
    pSprite->m_equipment.m_items[44] = pOld;
    pFists->pRes->Release();
}

// CGameSprite::GetRacialFavoredClass (0x764590): the exe stops at a race it
// does not know, on the first award of experience to a member of that race.
TEST_CASE("sprite: a race the game does not know has its highest class as the favored one", "[sprite][rules]")
{
    CGameSprite* pSprite = ProbeOrSkip();
    BYTE nRace = pSprite->m_typeAI.m_nRace;
    BYTE nSubRace = pSprite->m_typeAI.m_nSubRace;
    pSprite->m_typeAI.m_nSubRace = 0;

    pSprite->m_typeAI.m_nRace = CAIOBJECTTYPE_R_HUMAN;
    INT nPenalty = pSprite->GetMulticlassingPenalty();

    pSprite->m_typeAI.m_nRace = 60;
    DWORD nSpecialization = 1;
    INT nClass = pSprite->GetRacialFavoredClass(nSpecialization);
    CHECK(nClass >= CAIOBJECTTYPE_C_BARBARIAN);
    CHECK(nClass <= CAIOBJECT_CLASS_MAX);
    CHECK(nSpecialization == 0);
    CHECK(pSprite->GetMulticlassingPenalty() == nPenalty);

    pSprite->m_typeAI.m_nRace = nRace;
    pSprite->m_typeAI.m_nSubRace = nSubRace;
}
