#ifndef IWD2EESEAM_H_
#define IWD2EESEAM_H_

// IWD2EE seams (docs/iwd2ee.md). A seam is the one place where an iwd2r
// function does what IEex's patch does at an exe address: IEex writes a
// jump at EXE_ADDR (the Lua patch file and line in LUA_SITE, at IWD2EE
// 60de546) and iwd2r calls the same handler at the matching point of the
// recovered function.
//
// Every use sits in its own `#ifdef IWD2R_IWD2EE` ... `#endif` block with
// no #else, so the default (vanilla) build compiles none of it and the
// evidence check and structural parity see the function unchanged
// (tools/check_evidence.py without_iwd2ee):
//
//     #ifdef IWD2R_IWD2EE
//         IWD2EE_SEAM(0x73EA38, "IEex_Opcode_Patch.lua:18", iwd2ee::OnWeaponDamage(...));
//     #endif
//
// With the option ON, a seam is one load of g_iwd2eeActive and one branch;
// the call only runs once an IWD2EE install was found.

#ifdef IWD2R_IWD2EE

#include "BalDataTypes.h"

class CAITrigger;
class CButtonData;
class CCreatureFileHeader;
class CDerivedStats;
class CGameAIBase;
class CGameEffect;
class CGameObject;
class CGameSprite;
class CInfGame;
class CItem;
class CProjectile;

namespace iwd2ee {

// Set once at start-up (DetectInstall) when the game folder is an IWD2EE
// install and IWD2R_IWD2EE_LUA is not "off". Without it no Lua starts.
inline bool g_iwd2eeActive = false;

// The handlers, in ieex/engine_host.cpp.

// After the data folder is known: looks for IWD2EE's Lua in it.
void DetectInstall();
// The resource manager is up, the CInfGame not yet made: starts the sync
// Lua state and runs IEex_Extern_Stage0Startup and Stage1Startup.
void OnBeforeGameObject();
// CBaldurChitin::Init is done: IEex_Extern_Stage2Startup.
void OnInitDone();
// Before the game thread is created: makes the async Lua state.
void OnGameThreadCreate();
// The game thread's first act.
void OnGameThreadStart();
// Opcode 500's ApplyEffect: the async state's function named by m_res, with
// the effect and the creature.
void InvokeLua(CGameEffect* pEffect, CGameSprite* pSprite);

// The rules' handlers, in ieex/engine_rules.cpp. Each calls the Lua function
// IEex's patch calls at that address, or does what the patch's own x86 code
// does. A handler that answers does so for IWD2EE_SEAM_TEST: true when the
// engine's own next step must not run (the handler did it, or forbids it).

// The rules run (not IWD2R_IWD2EE_OPCODES=none).
bool RulesOn();
// Opcode 501: adds (nSign 1) or takes back (-1) m_effectAmount at the
// creature's offset m_dwFlags, m_special bytes wide.
void ModifyData(CGameEffect* pEffect, CGameSprite* pSprite, int nSign);
// Opcode 502: the function named by m_res sees every effect that is about to
// be added to the creature.
void ScreenEffects(CGameEffect* pEffect, CGameSprite* pSprite);
// true: the effect was refused and deleted.
bool RefuseEffect(CGameEffect* pEffect, CGameSprite* pSprite, BOOL bImmediateApply);
void ResolveEffect(CGameEffect* pEffect);
void OnWeaponDamage(CGameSprite* pSprite, CGameEffect* pDamage, CItem* pWeapon, CItem* pLauncher, BOOL bCritical, BOOL bLastSwing);
void PersistantEffectsBegin(CGameSprite* pSprite);
void PersistantEffectsEnd(CGameSprite* pSprite);
bool TimeStandsStill();
// CGameSprite::ProcessEffectList when the Lua asks for it, and whether the
// death it comes to there waits for the creature's area.
BOOL ProcessEffectListForLua(CGameSprite* pSprite);
bool DeathWaits(CGameSprite* pSprite);

void OnGameObjectAdded(LONG nObjectId);
void OnGameObjectBeingDeleted(LONG nObjectId);
void OnGameObjectsBeingCleaned();
void OnAfterConstructSprite(CGameSprite* pSprite);
void OnPostCreatureHandleEffects(CGameSprite* pSprite);
void OnPostCreatureProcessEffectList(CGameSprite* pSprite);
void OnConstructDerivedStats(CDerivedStats* pStats);
void OnReloadDerivedStats(CDerivedStats* pStats, CGameSprite* pSprite);
void OnCopyDerivedStats(CDerivedStats* pTo, const CDerivedStats* pFrom);
void OnDestructDerivedStats(CDerivedStats* pStats);

bool BypassSummonLimit(CGameEffect* pEffect, CGameSprite* pSummoner);
bool OnAddSummonToLimit(CGameEffect* pEffect, CGameSprite* pSummoner, CGameSprite* pSummoned);

// The creature's m_curAction has its new action: IEex's action hooks see it
// and may change it.
void OnSetCurrAction(CGameSprite* pSprite);

// IWD2EE's lines of Lua in scripts and dialogs (ieex/engine_script.cpp).
// true: the object's action was one, and is done.
bool RunsLuaAction(CGameAIBase* pAIBase);
// true: the trigger was one; *pResult is the line's answer.
bool AsksLuaTrigger(CGameAIBase* pAIBase, const CAITrigger& trigger, BOOL* pResult);
// In the text of a dialog a ')' or a blank inside quotes belongs to the
// parameter: where the first statement ends, and the line as the parser takes
// it (always true).
void FindClosingParen(const CString& sText, INT* pIndex);
bool StripScriptLine(CString* pLine);

// IEex's hooks in CProjectile::DecodeProjectile learn who asked for the
// projectile from the exe's stack: the return address and what the caller
// keeps there. A caller says the same just before its call: nReturn is the
// exe's return address; pOwner the object the Lua takes the caster from where
// DecodeProjectile's own argument is not it, pParent the projectile that
// makes this one.
void ProjectileCaller(DWORD nReturn, CGameObject* pOwner = nullptr, CGameObject* pParent = nullptr);
// While one lives, the next DecodeProjectile call makes what this creature's
// cast at a point would (sSpell "": its item's use), and the Lua changes
// nothing but that projectile.
class ProjectileProbe {
public:
    ProjectileProbe(CGameSprite* pSprite, const char* sSpell, BYTE nClass, BYTE nDomain, BYTE nLevel);
    ~ProjectileProbe();
    ProjectileProbe(const ProjectileProbe&) = delete;
    ProjectileProbe& operator=(const ProjectileProbe&) = delete;
};
// One DecodeProjectile call; they nest (a barrage decodes its missiles).
class ProjectileDecode {
public:
    ProjectileDecode() = default;
    ~ProjectileDecode();
    ProjectileDecode(const ProjectileDecode&) = delete;
    ProjectileDecode& operator=(const ProjectileDecode&) = delete;
    // At the function's entry; may change the type.
    void Begin(WORD* pType, CGameAIBase* pBase);
    // The projectile is made (nType: the type as Begin left it).
    void End(CProjectile* pProjectile, WORD nType);

private:
    void Call(const char* sFunction, CProjectile* pProjectile, WORD* pType);

    DWORD m_nReturn = 0;
    WORD m_nAsked = 0;
    CGameObject* m_pOwner = nullptr;
    CGameObject* m_pParent = nullptr;
    CGameAIBase* m_pBase = nullptr;
    ProjectileDecode* m_pOuter = nullptr;
    bool m_bBegun = false;
};
// An effect is about to join a projectile's list.
void OnAddEffectToProjectile(CProjectile* pProjectile, CGameEffect* pEffect);
// An effect leaves a list, or is deleted, while the Lua may still hold its
// address (the exe's memory stays readable).
void OnRemoveEffect(POSITION pos);
void OnDeleteEffect(CGameEffect* pEffect);

// The number of feats: the engine's 75, or with IWD2EE's own behind them.
// IEex writes it into every loop and check over the feats.
extern UINT g_nFeats;

// CGameObject::VISIBLE_DELAY (0x84C50F): 7, with an install 1. Creatures look
// around every 2nd tick then, not every 8th (IEex_Render_Patch.lua:272).
extern BYTE g_nVisibleDelay;
constexpr UINT MAX_FEATS = 128; // the bits of four dwords
// IEex's functions in place of the engine's; false: the engine's own runs.
bool SetFeatCount(CGameSprite* pSprite, UINT nFeat, INT nCount);
bool GetFeatCount(CGameSprite* pSprite, UINT nFeat, INT* pCount);
bool GetFeatMaxPips(UINT nFeat, INT* pMax);
bool MeetsFeatRequirements(CGameSprite* pSprite, UINT nFeat, INT bUseBase, BOOL* pMeets);
bool FeatIncrementable(CGameSprite* pSprite, UINT nFeat, INT bCheckOnePip, BOOL* pIncrementable);
// Whether the record screen writes the feat's count behind its name.
bool FeatStringHasCount(UINT nFeat);
// A creature came back from the character screen: the feats it took give
// their spells.
void OnFeatsTaken(CGameSprite* pSprite, CCreatureFileHeader* pOldBaseStats, CDerivedStats* pOldDerivedStats);

// A line of the console that is no cheat is run as Lua.
bool RunConsoleLine(const CString& sLine);

bool CheckItemUsable(CGameSprite* pSprite, CItem* pItem, STRREF* pError, BOOL* pUsable);
bool CheckSwapItem(CGameSprite* pSprite, CItem* pItem, STRREF* pError, BOOL* pResult, BOOL* pDone);

bool SelectCustomToolbar(CInfGame* pGame, CGameSprite* pSprite);
void ClearActionbar(CGameSprite* pSprite);
void ResetActionbar(CGameSprite* pSprite);
bool RestrictActionbar(CGameSprite* pSprite, INT nButtonType);

// The four rules a player chooses at IWD2EE's installation (IEex_INI.lua),
// which IEex writes over numbers in the exe. The defaults are the exe's own.
struct InstallOptions {
    INT nLevelCap = 30;
    DWORD nXPCap = 528000;
    INT nSavedSkillPoints = 1; // -1: any number
    bool bNoLevelAdjustment = false;
    bool bNoFavoredClass = false;
    bool bDruidSummons = false;
    STRREF strOtherRace = static_cast<STRREF>(-1);
};
inline InstallOptions g_installOptions;

// A druid's spell turned into a summoning one with Shift, as a cleric's into
// a healing one: the spells are the column SPONCAST.2DA has for it.
constexpr INT kSummonColumn = 2;
bool IsDruidSummon(const CButtonData& button);

// The creatures of IWD2EE that can join the party. B3RACE.2DA has the name
// and the favoured class of the races that no character is made of; nothing
// changes for the others.
void GetOtherRace(BYTE nRace, STRREF* pName, INT* pClass);
// The action bar of a creature that joins, and its place among those that
// are saved with the party.
void PrepareJoin(CGameSprite* pSprite);
// A new character: the skill points or feats its race gets besides the
// original's, the animation in place of one IWD2EE does not use, and the
// effects of the feats chosen.
INT GetRacePoints(CGameSprite* pSprite, bool bFeats);
USHORT GetNewAnimation(USHORT nAnimation);
void OnCharacterMade(CGameSprite* pSprite);
// The tool tip's words for a creature's condition: IWD2EE's texts take them
// from tokens (hit points for a party with Deathwatch).
void SetConditionTexts();
// The spells on the creature under the pointer, for a party with Arcane
// Sight.
void ListActiveSpells();
// The slot of a party member's UseItem no longer has the item it was ordered
// with.
bool IsUsedItemGone(CGameSprite* pSprite);
// The effect of an item that is taken off, before it leaves the list.
void EndEquippedEffect(CGameSprite* pSprite, CGameEffect* pEffect);
// The class's look can be put on it.
constexpr bool IsCharacterAnimation(WORD nAnimation) { return nAnimation >= 0x6000 && nAnimation <= 0x6313; }

template <unsigned EXE_ADDR, unsigned SITE_SIZE>
inline bool SeamActive()
{
    static_assert(EXE_ADDR >= 0x400000 && EXE_ADDR < 0x900000, "IWD2EE_SEAM_TEST: exe address outside iwd2.exe .text");
    static_assert(SITE_SIZE > 1, "IWD2EE_SEAM_TEST: name the Lua site");
    return g_iwd2eeActive;
}

} // namespace iwd2ee

#define IWD2EE_SEAM(EXE_ADDR, LUA_SITE, ...)                          \
    do {                                                              \
        static_assert((EXE_ADDR) >= 0x400000 && (EXE_ADDR) < 0x900000, \
            "IWD2EE_SEAM: exe address outside iwd2.exe .text");       \
        static_assert(sizeof(LUA_SITE) > 1,                           \
            "IWD2EE_SEAM: name the Lua site");                        \
        if (::iwd2ee::g_iwd2eeActive) {                               \
            __VA_ARGS__;                                              \
        }                                                             \
    } while (0)

// The result-changing sibling: an expression, false without an install. It
// stands in front of the engine's own statement, whose lines stay as they
// are:
//
//     #ifdef IWD2R_IWD2EE
//         if (IWD2EE_SEAM_TEST(0x5B9D20, "IEex_Creature_Patch.lua:412", iwd2ee::...)) {
//             return bIwd2eeUsable;
//         }
//     #endif
#define IWD2EE_SEAM_TEST(EXE_ADDR, LUA_SITE, ...) \
    (::iwd2ee::SeamActive<(EXE_ADDR), sizeof(LUA_SITE)>() && (__VA_ARGS__))

#endif // IWD2R_IWD2EE

#endif // IWD2EESEAM_H_
