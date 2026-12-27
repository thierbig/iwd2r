#ifndef CGAMEOBJECT_H_
#define CGAMEOBJECT_H_

#include "BalDataTypes.h"
#include "CAIObjectType.h"

class CAITrigger;
class CGameArea;
class CVidMode;

#define CGAMEOBJECT_LIST_FRONT 0
#define CGAMEOBJECT_LIST_BACK 1
#define CGAMEOBJECT_LIST_FLIGHT 2

#define CGAMEOBJECT_VISIBLE_DELAY 7
#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#undef CGAMEOBJECT_VISIBLE_DELAY
#define CGAMEOBJECT_VISIBLE_DELAY (::iwd2ee::g_nVisibleDelay)
#endif

// The exe's CGameObject is packed to 2 and measures 0x6E: m_pos sits at
// +0x06 (2 mod 4), m_posZ at +0x0E, m_typeAI at +0x20 (2 mod 4, the
// receiver of the AddEffect sprite lookup at 0x4cd7e3 `lea ecx,[esi+0x20]`)
// and m_id at +0x5C. Unpacked here the align-4 CPoint rounded m_pos to +8
// and the whole tail ran +4 (m_typeAI 0x24, m_id 0x60), the divergence
// #246 B2 measured in the 0x4CD650 full-detected-chain set. Every derived
// object that reads a CGameObject field at its exe offset lands here, so
// the base joins the pack(2) family.
#pragma pack(push, 2)
class CGameObject {
public:
    static const BYTE TYPE_NONE;
    static const BYTE TYPE_AIBASE;
    static const BYTE TYPE_CONTAINER;
    static const BYTE TYPE_DOOR;
    static const BYTE TYPE_OBJECT_MARKER;
    static const BYTE TYPE_SOUND;
    static const BYTE TYPE_SPAWNING;
    static const BYTE TYPE_SPRITE;
    static const BYTE TYPE_STATIC;
    static const BYTE TYPE_TRIGGER;
    static const BYTE TYPE_TILED_OBJECT;
    static const BYTE TYPE_TEXT;
    static const BYTE LIST_FRONT;
    static const BYTE LIST_BACK;
    static const BYTE LIST_FLIGHT;
    static const BYTE
#ifdef IWD2R_IWD2EE
        &
#endif
            VISIBLE_DELAY;
    static const BYTE CHUNK_DURATION;
    static const BYTE AI_SPEED_NORMAL;
    static const BYTE AI_SPEED_SLOWED;
    static const BYTE AI_SPEED_HASTED;
    static const BYTE DEFAULT_VISIBLE_TERRAIN_TABLE[16];
    static const BYTE DEFAULT_TERRAIN_TABLE[16];

    CGameObject();
    /* 0000 */ virtual ~CGameObject();
    /* 0004 */ virtual BYTE GetObjectType();
    /* 0008 */ virtual void AddToArea(CGameArea* pNewArea, const CPoint& pos, LONG posZ, BYTE listType);
    /* 000C */ virtual void AIUpdate();
    /* 0010 */ virtual const CAIObjectType& GetAIType();
    /* 0014 */ virtual LONG GetTargetId();
    /* 0018 */ virtual void GetNextWaypoint(CPoint* pt);
    /* 001C */ virtual CPoint& GetPos();
    /* 0020 */ virtual POSITION GetVertListPos();
    /* 0024 */ virtual BYTE GetVertListType();
    /* 0028 */ virtual BOOLEAN CanSaveGame(STRREF& strError);
    /* 002C */ virtual BOOLEAN CompressTime(DWORD deltaTime);
    /* 0030 */ virtual void DebugDump(const CString& a1, BOOLEAN a2);
    /* 0034 */ virtual BOOL IsOver(const CPoint& pt);
    /* 0038 */ virtual BOOL DoesIntersect(CRect r);
    /* 003C */ virtual BOOL OnSearchMap();
    /* 0040 */ virtual void OnActionButton(const CPoint& pt);
    /* 0044 */ virtual void OnFormationButton(const CPoint& pt);
    /* 0048 */ virtual void RemoveFromArea();
    /* 004C */ virtual void Render(CGameArea* pArea, CVidMode* pVidMode, int a3);
    /* 0050 */ virtual BOOLEAN DoAIUpdate(BOOLEAN active, LONG counter);
    /* 0054 */ virtual void SetAIType(const CAIObjectType& type, int a2);
    /* 0058 */ virtual void SetCursor(LONG nToolTip);
    /* 005C */ virtual void SetTarget(CPoint pt, BOOL a2);
    /* 0060 */ virtual void SetVertListPos(POSITION posVertList);
    /* 0064 */ virtual BOOL EvaluateStatusTrigger(const CAITrigger& trigger);
    /* 0068 */ virtual BOOLEAN IsProjectile();

    void FloatText(STRREF strRef, int a2, int a3);

    SHORT TransferInventory(CGameObject* pReceiver);

    CGameArea* GetArea();
    LONG GetId();
    BOOLEAN InControl();

    /* 0004 */ BYTE m_objectType;
    /* 0006 */ CPoint m_pos;
    /* 000E */ LONG m_posZ;
    /* 0012 */ CGameArea* m_pArea;
    /* 0016 */ POSITION m_posVertList;
    /* 001A */ BYTE m_listType;
    /* 001C */ int field_1C;
    /* 0020 */ CAIObjectType m_typeAI;
    /* 005C */ LONG m_id;
    /* 0060 */ SHORT m_canBeSeen;
    /* 0062 */ DWORD m_remotePlayerID;
    /* 0066 */ LONG m_remoteObjectID;
    /* 006A */ BYTE m_AISpeed;
    /* 006B */ unsigned char field_6B;
    /* 006C */ BYTE m_AIInhibitor;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || sizeof(CGameObject) == 0x6E,
    "CGameObject must span 0x6E on 32-bit builds (CGameAIBase::m_lAttacker follows at +0x6E)");
static_assert(sizeof(void*) != 4 || offsetof(CGameObject, m_typeAI) == 0x20,
    "m_typeAI sits at CGameObject+0x20 in the exe (the 0x4cd7e3 sprite-lookup receiver)");
static_assert(sizeof(void*) != 4 || offsetof(CGameObject, m_id) == 0x5C,
    "m_id sits at CGameObject+0x5C in the exe (the 0x4cd704 message caller/target)");
#pragma pack(pop)

#endif /* CGAMEOBJECT_H_ */
