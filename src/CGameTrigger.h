#ifndef CGAMETRIGGER_H_
#define CGAMETRIGGER_H_

#include "CGameAIBase.h"
#include "CResRef.h"
#include "FileFormat.h"

// The exe's CGameTrigger is packed to 2: its own tail starts at +0x598
// (m_triggerType, straight behind the 0x598 CGameAIBase base), m_rBounding
// at +0x59A (2 mod 4), m_dwFlags at +0x5D6 (the AddEffect gate reads
// [esi+0x5D6]), m_trapDetectionDifficulty/Activated/Detected at
// +0x60E/+0x612/+0x614 and m_drawPoly at +0x626 (field_628 follows on the
// exe's 2-boundary). Unpacked here m_rBounding rounded to +0x5A8 and the
// tail ran +0xE wide.
#pragma pack(push, 2)
class CGameTrigger : public CGameAIBase {
public:
    static const LONG RANGE_TRIGGER;
    static const LONG RANGE_EDGE;

    CGameTrigger(CGameArea* pArea, CAreaFileTriggerObject* pTriggerObject, CAreaPoint* pPoints, WORD maxPts);
    /* 0000 */ ~CGameTrigger() override;
    /* 000C */ void AIUpdate() override;
    /* 001C */ CPoint& GetPos() override;
    /* 0028 */ BOOLEAN CanSaveGame(STRREF& strError) override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
    /* 0030 */ void DebugDump(const CString& message, BOOLEAN bEchoToScreen) override;
    /* 0034 */ BOOL IsOver(const CPoint& pt) override;
    /* 0040 */ void OnActionButton(const CPoint& pt) override;
    /* 0048 */ void RemoveFromArea() override;
    /* 004C */ void Render(CGameArea* pArea, CVidMode* pVidMode, INT nSurface) override;
    /* 0050 */ BOOLEAN DoAIUpdate(BOOLEAN active, LONG counter) override;
    /* 0058 */ void SetCursor(LONG nToolTip) override;
    /* 0078 */ void AddEffect(CGameEffect* pEffect, BYTE list, BOOL noSave, BOOL immediateApply) override;
    /* 00B8 */ virtual BOOL IsOverActivate(const CPoint& pt);
    /* 00BC */ virtual void FillPoly(CGameArea* pArea, CVidMode* pVidMode, INT nSurface, DWORD dwColor);

    void Marshal(CAreaFileTriggerObject** pTriggerObject);
    void SetDrawPoly(SHORT time);
    BOOL sub_45B950();

    /* 0598 */ WORD m_triggerType;
    /* 059A */ CRect m_rBounding;
    /* 05AA */ DWORD m_cursorType;
    /* 05AE */ RESREF m_newArea;
    /* 05B6 */ SCRIPTNAME m_newEntryPoint;
    /* 05D6 */ DWORD m_dwFlags;
    /* 05DA */ STRREF m_description;
    /* 05DE */ CPoint* m_pPolygon;
    /* 05E2 */ WORD m_nPolygon;
    /* 05E4 */ WORD m_boundingRange;
    /* 05E6 */ RESREF m_scriptRes;
    /* 05EE */ SCRIPTNAME m_scriptName;
    /* 060E */ WORD m_trapDetectionDifficulty;
    /* 0610 */ WORD m_trapDisarmingDifficulty;
    /* 0612 */ WORD m_trapActivated;
    /* 0614 */ WORD m_trapDetected;
    /* 0616 */ CPoint m_posTrapOrigin;
    /* 061E */ CResRef m_keyType;
    /* 0626 */ SHORT m_drawPoly;
    /* 0628 */ CPoint field_628;
    /* 0630 */ CArray<CRect*> field_630;
    /* 0644 */ CAreaPoint* field_644;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || offsetof(CGameTrigger, m_triggerType) == 0x598,
    "m_triggerType sits at CGameTrigger+0x598 on 32-bit builds (CGameAIBase ends at 0x598)");
static_assert(sizeof(void*) != 4 || offsetof(CGameTrigger, m_dwFlags) == 0x5D6,
    "m_dwFlags sits at CGameTrigger+0x5D6 in the exe (the 0x4cd694 AddEffect gate)");
static_assert(sizeof(void*) != 4 || offsetof(CGameTrigger, m_trapDetected) == 0x614,
    "m_trapDetected sits at CGameTrigger+0x614 in the exe (0x4cd6a3)");
static_assert(sizeof(void*) != 4 || offsetof(CGameTrigger, m_drawPoly) == 0x626,
    "m_drawPoly sits at CGameTrigger+0x626 in the exe (0x4cd8fc)");
#pragma pack(pop)

#endif /* CGAMETRIGGER_H_ */
