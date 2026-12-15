#ifndef CGAMEAIBASE_H_
#define CGAMEAIBASE_H_

#include "CAIAction.h"
#include "CAIObjectType.h"
#include "CGameObject.h"

class CAIResponse;
class CAIScript;
class CAITrigger;
class CGameDoor;
class CGameEffect;
class CGameSpawning;
class CGameSprite;
class CGameStatic;
class CGameTiledObject;
class CGameTimer;
class CGameTrigger;
class CItem;
class CResRef;
class CSpell;
class CVariable;

// The exe's CGameAIBase is packed to 2 and measures 0x598: m_lAttacker
// follows the 0x6E CGameObject base at +0x6E, the ten CAIObjectType
// members step by 0x3C with m_lAttackStyle at +0xAA (2 mod 4), the lists
// sit at +0x412/+0x42E/+0x44E, m_curAction at +0x476 (a 0xD6 CAIAction)
// and the last byte at +0x596. Unpacked here the align-4 LONGs after the
// CAIObjectType members rounded each step and CGameAIBase ran to 0x5A4.
#pragma pack(push, 2)
class CGameAIBase : public CGameObject {
public:
    // The codes `ExecuteAction` and the action handlers return (0x8485C4 to
    // 0x8485CE), which `DoAction` and `ProcessPendingTriggers` act on:
    //   ACTION_DONE (-1)          the action finished; the next one starts.
    //   ACTION_NORMAL (0)         still running; scripts are not consulted
    //                             (ProcessPendingTriggers returns at once).
    //   ACTION_INTERRUPTABLE (1)  still running; a pending interrupt
    //                             (m_interrupt) moves on to the next action.
    //   ACTION_NO_ACTION (2)      NoAction (the action id 0).
    //   ACTION_ERROR (-2)         the action failed or is unknown; the next
    //                             one starts.
    //   ACTION_STOPPED (-3)       stopped; the next one starts.
    static const SHORT ACTION_DONE;
    static const SHORT ACTION_INTERRUPTABLE;
    static const SHORT ACTION_NORMAL;
    static const SHORT ACTION_ERROR;
    static const SHORT ACTION_NO_ACTION;
    static const SHORT ACTION_STOPPED;

    static const BYTE EFFECT_LIST_TIMED;
    static const BYTE EFFECT_LIST_EQUIPED;

    static const CString DEAD_GLOBAL_PREFIX;
    static CAIAction m_aiAction;

    CGameAIBase();
    /* 0000 */ ~CGameAIBase() override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
    /* 0048 */ void RemoveFromArea() override;
    /* 0064 */ BOOL EvaluateStatusTrigger(const CAITrigger& trigger) override;
    /* 006C */ virtual void ClearActions(BOOL a1);
    /* 0070 */ virtual void SetTargetObject(CGameObject* pTarget);
    /* 0074 */ virtual void AddAction(const CAIAction& action);
    /* 0078 */ virtual void AddEffect(CGameEffect* pEffect, BYTE list, BOOL noSave, BOOL immediateApply);
    /* 007C */ virtual void ClearAI(BOOLEAN a1);
    /* 0080 */ virtual void DoAction();
    /* 0084 */ virtual SHORT ExecuteAction();
    /* 0088 */ virtual void InsertAction(const CAIAction& action);
    /* 008C */ virtual void ProcessAI();
    /* 0090 */ virtual void SetCurrAction(const CAIAction& action);
    /* 0094 */ virtual void SetScript(SHORT level, CAIScript* script);
    /* 0098 */ virtual SHORT GetVisualRange();
    /* 009C */ virtual const BYTE* GetVisibleTerrainTable();
    /* 00A0 */ virtual const BYTE* GetTerrainTable();
    /* 00A4 */ virtual BOOL GetTriggerSprite(CAITrigger& trigger, CGameSprite** ppSprite);
    /* 00A8 */ virtual SHORT GetHelpRange();
    /* 00AC */ virtual void ApplyTriggers();
    /* 00B0 */ virtual void AutoPause(DWORD type);
    /* 00B4 */ virtual BOOL GetCanSeeInvisible();

    BYTE GetReaction(CGameSprite* pSprite);
    void CheckTimers(LONG cycles);
    void ClearTriggers();
    BOOL CheckAppropriateTarget(CSpell* pSpell, CGameAIBase* pTarget);
    BOOL PartyHasItem(const CResRef& resRef);
    void ApplyEffectToParty(CGameEffect* pEffect);
    SHORT MoveView(CPoint dest, int speed);
    SHORT MoveViewPoint();
    SHORT MoveViewObject(CGameObject* target);
    SHORT MoveCursor(CPoint dest, SHORT speed);
    SHORT ClickLButton(CPoint pt);
    SHORT ClickLButtonPoint();
    SHORT ClickLButtonObject(CGameObject* target);
    SHORT DoubleClickLButton(CPoint pt);
    SHORT DoubleClickLButtonPoint();
    SHORT DoubleClickLButtonObject(CGameObject* target);
    SHORT ClickRButton(CPoint pt);
    SHORT ClickRButtonPoint();
    SHORT ClickRButtonObject(CGameObject* target);
    SHORT DoubleClickRButton(CPoint pt);
    SHORT DoubleClickRButtonPoint();
    SHORT DoubleClickRButtonObject(CGameObject* target);
    SHORT MoveCursorPoint();
    SHORT ChangeAIScript();
    SHORT StartTimer();
    SHORT SendTrigger(CGameAIBase* sprite);
    SHORT Wait();
    SHORT SmallWait();
    SHORT Shout();
    SHORT CreateCreature();
    SHORT CreateCreatureObject(CGameObject* pTarget);
    void PutItemGround(CItem* pItem);
    SHORT CreateItem();
    SHORT TakePartyItem();
    SHORT TakeItemListParty();
    SHORT ClearActions(CGameObject* target);
    BOOL PlaceItem(CItem* item, BOOL deny, BOOL drop, DWORD count, BOOL feedback);
    SHORT GiveItemCreate(CGameObject* pTarget);
    SHORT TakePartyGold();
    SHORT GivePartyGold();
    SHORT GivePartyGoldGlobal();
    SHORT GiveOrder(CGameAIBase* sprite);
    SHORT DisplayString(CGameAIBase* sprite);
    SHORT AddexperiencePartyGlobal();
    SHORT StartMovie();
    SHORT RevealAreaOnMap();
    SHORT ChangeTileState(CGameTiledObject* target);
    SHORT TriggerActivation(CGameTrigger* target);
    SHORT StartMusic();
    SHORT SetMusic();
    SHORT LeaveAreaLUAPanic();
    SHORT WaitAnimation(CGameSprite* pTarget);
    SHORT FinalSave();
    SHORT Unlock(CGameAIBase* pObject);
    SHORT MoveGlobal(CGameSprite* pSprite);
    SHORT Lock(CGameAIBase* pObject);
    SHORT DestroyItem();
    SHORT DetectSecretDoor(CGameDoor* target);
    SHORT FadeToColor();
    SHORT FadeFromColor();
    SHORT sub_467970();
    SHORT SpawnPtActivate(CGameSpawning* target);
    SHORT SpawnPtDeactivate(CGameSpawning* target);
    SHORT SpawnPtSpawn(CGameSpawning* target);
    SHORT StaticStart(CGameStatic* target, BOOL bStart);
    BOOL SeeTarget(CGameObject* pTarget, BOOL bSeeDead);
    SHORT PlaySound(LONG x, LONG y, BOOL bPoint);
    SHORT SetGlobal();
    SHORT IncrementGlobal();
    SHORT BitGlobal();
    SHORT GlobalBitGlobal();
    SHORT SetGlobalTimer();
    SHORT StartCutScene();
    SHORT ClearAllActions();
    SHORT IncrementChapter();
    SHORT MultiPlayerSync();
    SHORT OpenDoor(CGameDoor* pDoor);
    SHORT CloseDoor(CGameDoor* pDoor);
    CGameObject* GetTargetShareType(BYTE type);
    CGameObject* GetTargetShareAIType(const CAIObjectType& typeAI, BYTE type);
    CGameObject* sub_45C290();

    SCRIPTNAME& GetScriptName();
    void SetTrigger(const CAITrigger& trigger);

    void SetDefaultScript(CAIScript* script);
    void ResetCurrResponse();
    CAIAction& GetNextAction(CAIAction& action);
    void InsertResponse(CAIResponse& response, BOOL checkCurrentResponse, BOOL clearActions);
    void ProcessPendingTriggers();

    void sub_481890(CRect* r, CArray<CRect*>& ary);
    void DecodeSpell(LONG nSpellId, CString& sResRef);
    SHORT ApplySpell(CGameObject* pTarget);
    SHORT FireSpell(const CResRef& resRef, CGameObject* target);
    SHORT FireSpellPoint(const CResRef& resRef, const CPoint& ptTarget);
    SHORT ForceSpell(CGameAIBase* target);
    SHORT ForceSpellPoint();
    static CVariable* GetGlobalVariable(const CString& sScope, const CString& sName, int a3);
    void sub_4530F0(const CAIObjectType& type);
    void sub_453110(const CAIObjectType& type);
    void SetLastActionReturn(SHORT returnValue);
    int sub_45B6D0();
    void sub_45B6E0(const CAIObjectType& type);

    /* 006E */ CAIObjectType m_lAttacker;
    /* 00AA */ LONG m_lAttackStyle;
    /* 00AE */ CAIObjectType m_lOrderedBy;
    /* 00EA */ CAIObjectType field_EA;
    /* 0126 */ CAIObjectType field_126;
    /* 0162 */ CAIObjectType field_162;
    /* 019E */ CAIObjectType m_lHitter;
    /* 01DA */ CAIObjectType m_lHelp;
    /* 0216 */ CAIObjectType m_lTrigger;
    /* 0252 */ CAIObjectType m_lSeen;
    /* 028E */ CAIObjectType m_lTalkedTo;
    /* 02CA */ CAIObjectType m_lHeard;
    /* 0306 */ CAIObjectType field_306;
    /* 0342 */ CAIObjectType field_342;
    /* 037E */ CAIObjectType field_37E;
    /* 03BA */ CAIObjectType field_3BA;
    /* 03F6 */ CAIScript* m_overrideScript;
    /* 03FA */ CAIScript* m_special1Script;
    /* 03FE */ CAIScript* m_teamScript;
    /* 0402 */ CAIScript* m_special2Script;
    /* 0406 */ CAIScript* m_combatScript;
    /* 040A */ CAIScript* m_special3Script;
    /* 040E */ CAIScript* m_movementScript;
    /* 0412 */ CTypedPtrList<CPtrList, CAIAction*> m_queuedActions;
    /* 042E */ CTypedPtrList<CPtrList, CAITrigger*> m_pendingTriggers;
    /* 044A */ int field_44A;
    /* 044E */ CTypedPtrList<CPtrList, CGameTimer*> m_timers;
    /* 046A */ SHORT m_curResponseNum;
    /* 046C */ SHORT m_curResponseSetNum;
    /* 046E */ SHORT m_curScriptNum;
    /* 0470 */ BOOL m_interrupt;
    /* 0474 */ SHORT m_actionCount;
    /* 0476 */ CAIAction m_curAction;
    /* 054C */ int field_54C;
    /* 0550 */ short field_550;
    /* 0552 */ short field_552;
    /* 0554 */ SCRIPTNAME m_scriptName;
    /* 0574 */ BOOL m_inCutScene;
    /* 0578 */ BOOL m_firstCall;
    /* 057C */ BOOL m_forceActionPick;
    /* 0580 */ int field_580;
    /* 0584 */ LONG m_randValue;
    /* 0588 */ int field_588;
    /* 058C */ int field_58C;
    /* 0590 */ BYTE m_reactionRoll;
    /* 0592 */ SHORT m_nLastActionReturn;
    /* 0594 */ unsigned char field_594;
    /* 0595 */ unsigned char field_595;
    /* 0596 */ unsigned char field_596;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || sizeof(CGameAIBase) == 0x598,
    "CGameAIBase must span 0x598 on 32-bit builds (CGameTrigger::m_triggerType follows at +0x598)");
static_assert(sizeof(void*) != 4 || offsetof(CGameAIBase, m_lAttacker) == 0x6E,
    "m_lAttacker sits at CGameAIBase+0x6E in the exe (2 mod 4)");
static_assert(sizeof(void*) != 4 || offsetof(CGameAIBase, m_curAction) == 0x476,
    "m_curAction sits at CGameAIBase+0x476 in the exe");
#pragma pack(pop)

class CGameAIArea : public CGameAIBase {
public:
    CGameAIArea();
    /* 0000 */ ~CGameAIArea() override;
    /* 0028 */ BOOLEAN CanSaveGame(STRREF& strError) override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
};

class CGameAIGame : public CGameAIBase {
public:
    CGameAIGame();
    /* 0000 */ ~CGameAIGame() override;
    /* 0028 */ BOOLEAN CanSaveGame(STRREF& strError) override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
};

#endif /* CGAMEAIBASE_H_ */
