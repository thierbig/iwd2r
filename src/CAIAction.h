#ifndef CAIACTION_H_
#define CAIACTION_H_

#include "mfc.h"

#include "CAIObjectType.h"

#define CAIACTION_ATTACK 3
#define CAIACTION_LEAVEAREALUA 110
#define CAIACTION_212 212
#define CAIACTION_MOVEVIEWPOINTUNTILDONE 264

class CGameAIBase;

// The exe's CAIAction is packed to 2 and measures 0xD6: the three
// CAIObjectType members end at +0xB6 (2 mod 4), where m_specificID sits
// (the exe's 0x404D00 by-value 0xD6 action), then m_specificID2/3 at
// +0xBA/+0xBE, the two CStrings at +0xC2/+0xC6, m_dest at +0xCA and
// m_internalFlags at +0xD2. Unpacked here the align-4 LONGs rounded
// m_specificID to +0xB8 and the class to 0xD8, pushing every CGameAIBase
// member after m_curAction +2 (m_curAction exe +0x476).
#pragma pack(push, 2)
class CAIAction {
public:
    static const SHORT NO_ACTION;
    static const SHORT ATTACK;
    static const SHORT DIALOGUE;
    static const SHORT MOVETOPOINT;
    static const SHORT PICKPOCKETS;
    static const SHORT PROTECTPOINT;
    static const SHORT SPELL;
    static const SHORT USEITEM;
    static const SHORT CONTINUE;
    static const SHORT JUMPTOPOINT;
    static const SHORT WAIT;
    static const SHORT SMALLWAIT;
    static const SHORT FACE;
    static const SHORT RANDOMWALK;
    static const SHORT RANDOMWALKCONTINUOUS;
    static const SHORT LEADER;
    static const SHORT MOVETOPOINTNORECTICLE;
    static const SHORT LEAVEAREA;
    static const SHORT GROUPATTACK;
    static const SHORT SPELLPOINT;
    static const SHORT USEITEMPOINT;
    static const SHORT ATTACKNOSOUND;
    static const SHORT RANDOMFLY;
    static const SHORT SETTARGETFLY;
    static const SHORT ATTACKONEROUND;
    static const SHORT LEAVEAREALUA;
    static const SHORT FORCESPELL;
    static const SHORT FORCESPELLPOINT;
    static const SHORT STARTDIALOG;
    static const SHORT PLAYERDIALOG;
    static const SHORT APPLYSPELL;
    static const SHORT INCREMENTCHAPTER;
    static const SHORT MOVETOOBJECTFOLLOW;
    static const SHORT REALLYFORCESPELL;
    static const SHORT SPELLNODEC;
    static const SHORT SPELLPOINTNODEC;
    static const SHORT GIVEPARTYGOLD;
    static const SHORT ATTACKREEVALUATE;
    static const SHORT STARTDIALOGUENOSET;
    static const SHORT TIMEDMOVETOPOINT;
    static const SHORT BACKGROUND;

    static const CAIAction NULL_ACTION;

    CAIAction();
    CAIAction(SHORT actionID, const CAIObjectType& actee, LONG specificID, LONG specificID2, LONG specificID3);
    CAIAction(SHORT actionID, LONG specificID);
    CAIAction(SHORT actionID, const CPoint& dest, LONG specificID, LONG specificID2);
    CAIAction(SHORT actionID, const CString& name, CPoint pt, LONG specificID);
    CAIAction(SHORT actionID, const CAIObjectType& actee, const CString& name, LONG specificID, LONG specificID2);
    CAIAction(SHORT actionID, const CString& string1, CPoint pt, LONG specificID, LONG specificID2);
    CAIAction(const CAIAction& action);
    ~CAIAction();
    BOOL OfType(SHORT type) const;
    void Read(CString sData);
    void Decode(CGameAIBase* caller);
    CAIAction& operator=(const CAIAction& other);

    const CPoint& GetDest() const;
    SHORT GetActionID() const;
    CString GetString2() const;
    DWORD GetFlags() const;
    const CAIObjectType& GetActee2() const;
    LONG GetSpecifics() const;
    LONG GetSpecifics2() const;
    LONG GetSpecifics3() const;
    CString GetString1() const;

    void SetString2(CString sText);
    void SetString1(CString sText);

    /* 0000 */ SHORT m_actionID;
    /* 0002 */ CAIObjectType m_actorID;
    /* 003E */ CAIObjectType m_acteeID;
    /* 007A */ CAIObjectType m_acteeID2;
    /* 00B6 */ LONG m_specificID;
    /* 00BA */ LONG m_specificID2;
    /* 00BE */ LONG m_specificID3;
    /* 00C2 */ CString m_string1;
    /* 00C6 */ CString m_string2;
    /* 00CA */ CPoint m_dest;
    /* 00D2 */ DWORD m_internalFlags;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || sizeof(CAIAction) == 0xD6,
    "CAIAction must span 0xD6 on 32-bit builds (the exe passes it by value at 0xD6)");
static_assert(sizeof(void*) != 4 || offsetof(CAIAction, m_specificID) == 0xB6,
    "m_specificID sits at CAIAction+0xB6 in the exe (2 mod 4)");
static_assert(sizeof(void*) != 4 || offsetof(CAIAction, m_dest) == 0xCA,
    "m_dest sits at CAIAction+0xCA in the exe");
#pragma pack(pop)

#endif /* CAIACTION_H_ */
