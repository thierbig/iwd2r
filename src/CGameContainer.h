#ifndef CGAMECONTAINER_H_
#define CGAMECONTAINER_H_

#include "CGameAIBase.h"
#include "CResRef.h"
#include "CVidCell.h"
#include "FileFormat.h"

#define STATICBUFFERSIZE_CGAMECONTAINER 4096

class CItem;

// pack(2): the exe keeps odd offsets exact (m_nPileVidCell at +0x862, the
// container's own SCRIPTNAME at +0x86C) and sizeof == 0x8EE with no tail pad.
#pragma pack(push, 2)
class CGameContainer : public CGameAIBase {
public:
    static const CResRef RESREF_AR6051;
    static BYTE STATICBUFFER[STATICBUFFERSIZE_CGAMECONTAINER];

    CGameContainer(CGameArea* pArea, CAreaFileContainer* pContainerObject, CAreaPoint* pPoints, WORD maxPts, CCreatureFileItem* pItems, DWORD maxItems);
    CGameContainer(CGameArea* pArea, const CRect& rBound);
    /* 0000 */ ~CGameContainer() override;
    /* 000C */ void AIUpdate() override;
    /* 0028 */ BOOLEAN CanSaveGame(STRREF& strError) override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
    /* 0030 */ void DebugDump(const CString& message, BOOLEAN bEchoToScreen) override;
    /* 0034 */ BOOL IsOver(const CPoint& pt) override;
    /* 0048 */ void RemoveFromArea() override;
    /* 004C */ void Render(CGameArea* pArea, CVidMode* pVidMode, INT nSurface) override;
    /* 0050 */ BOOLEAN DoAIUpdate(BOOLEAN active, LONG counter) override;
    /* 0058 */ void SetCursor(LONG nToolTip) override;
    /* 0040 */ void OnActionButton(const CPoint& pt) override;
    /* 0078 */ void AddEffect(CGameEffect* pEffect, BYTE list, BOOL noSave, BOOL immediateApply) override;
    /* 00B8 */ virtual void FillPoly(CGameArea* pArea, CVidMode* pVidMode, INT nSurface, DWORD dwColor);

    void CompressContainer();
    CItem* GetItem(SHORT nSlotNum);
    void SetItem(SHORT nSlotNum, CItem* pItem);
    void sub_480480(SHORT nSlotNum, CItem* pItem);
    BOOLEAN PlaceItemInBlankSlot(CItem* pItem, BOOLEAN bCompressContainer, SHORT nRecommendedSlotNum);
    void Marshal(CAreaFileContainer** pContainerObject);
    void MarshalMessage(BYTE** pData, DWORD* dwSize);
    void RefreshRenderPile();
    void OpenContainer(const CAIObjectType& user);
    void SetFlags(DWORD dwFlags);
    void SetTrapActivated(WORD active);
    void SetTrapDetected(WORD state);
    void SetDrawPoly(SHORT time);
    SHORT FindItemSlot(const CResRef& res);
    SHORT CountItem(const CResRef& res);
    SHORT CountItemExcept(CString sItem);
    SHORT DropInventoryEXExclude(CString sItem);
    void RemoveItem(SHORT nSlotNum);

    SHORT SpellHitEffect(CGameAIBase* pHitObject, const CPoint& ptTarget, LONG targetId,
        DWORD nType, LONG nHeight);

    void SetScriptRes(CString scriptRes);
    SHORT GetNumItems();

    /* 0598 */ CRect m_rBounding;
    /* 05A8 */ CPoint* m_pPolygon;
    /* 05AC */ WORD m_nPolygon;
    /* 05AE */ CTypedPtrList<CPtrList, CItem*> m_lstItems;
    /* 05CA */ WORD m_containerType;
    /* 05CC */ CPoint m_ptWalkToUse;
    /* 05D4 */ CVidCell m_pileVidCell[3];
    /* 0862 */ BYTE m_nPileVidCell;
    /* 0863 */ BOOLEAN m_bDeleteMe;
    /* 0864 */ RESREF m_scriptRes;
    /* 086C */ SCRIPTNAME m_scriptName;
    /* 088C */ WORD m_lockDifficulty;
    /* 088E */ DWORD m_dwFlags;
    /* 0892 */ WORD m_trapDetectionDifficulty;
    /* 0894 */ WORD m_trapRemovalDifficulty;
    /* 0896 */ WORD m_trapActivated;
    /* 0898 */ WORD m_trapDetected;
    /* 089A */ CPoint m_posTrapOrigin;
    /* 08A2 */ WORD m_triggerRange;
    /* 08A4 */ SCRIPTNAME m_ownedBy;
    /* 08C4 */ CResRef m_keyType;
    /* 08CC */ DWORD m_breakDifficulty;
    /* 08D0 */ SHORT m_drawPoly;
    /* 08D2 */ int field_8D2;
    /* 08D6 */ CArray<CRect*> field_8D6;
    /* 08EA */ CAreaPoint* field_8EA;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
// The exe stores the container's own script name at +0x86C, not CGameAIBase's
// +0x554 copy: the ARE-file ctor strncpy's into [esi+0x86C] at 0x47C21C and the
// rect ctor rep-stosd zeroes it at 0x47CA0B; both Marshal paths read it back
// ([ebx+0x86C] at 0x480B3D, [ebp+0x86C] at 0x480EAC). sizeof is 0x8EE
// (`push 0x8ee` at the 0x43017C operator-new site); m_nPileVidCell byte at
// +0x862 sits against m_lockDifficulty's +0x88C (paired store at 0x47C9B0).
static_assert(sizeof(void*) != 4 || sizeof(CGameContainer) == 0x8EE,
    "CGameContainer must span 0x8EE on 32-bit builds (exe `push 0x8ee` at 0x43017C)");
static_assert(sizeof(void*) != 4 || offsetof(CGameContainer, m_lstItems) == 0x5AE,
    "m_lstItems sits at CGameContainer+0x5AE in the exe (lea at 0x47BFCA)");
static_assert(sizeof(void*) != 4 || offsetof(CGameContainer, m_ptWalkToUse) == 0x5CC,
    "m_ptWalkToUse sits at CGameContainer+0x5CC in the exe (lea at 0x47C5B0)");
static_assert(sizeof(void*) != 4 || offsetof(CGameContainer, m_nPileVidCell) == 0x862,
    "m_nPileVidCell sits at CGameContainer+0x862 in the exe (byte store at 0x47C9B0)");
static_assert(sizeof(void*) != 4 || offsetof(CGameContainer, m_scriptName) == 0x86C,
    "m_scriptName sits at CGameContainer+0x86C in the exe (strncpy at 0x47C21C)");
static_assert(sizeof(void*) != 4 || offsetof(CGameContainer, m_lockDifficulty) == 0x88C,
    "m_lockDifficulty sits at CGameContainer+0x88C in the exe (word store at 0x47C9B0)");
static_assert(sizeof(void*) != 4 || offsetof(CGameContainer, m_triggerRange) == 0x8A2,
    "m_triggerRange sits at CGameContainer+0x8A2 in the exe (word stores at 0x47C2E1, 0x47C9E5)");
static_assert(sizeof(void*) != 4 || offsetof(CGameContainer, m_drawPoly) == 0x8D0,
    "m_drawPoly sits at CGameContainer+0x8D0 in the exe (word stores at 0x47C31E, 0x47CA2E)");
static_assert(sizeof(void*) != 4 || offsetof(CGameContainer, field_8D6) == 0x8D6,
    "field_8D6 sits at CGameContainer+0x8D6 in the exe (lea at 0x47C020, 0x47C783, 0x47C906)");
static_assert(sizeof(void*) != 4 || offsetof(CGameContainer, field_8EA) == 0x8EA,
    "field_8EA sits at CGameContainer+0x8EA in the exe (store at 0x47C7A7)");
#pragma pack(pop)

#endif /* CGAMECONTAINER_H_ */
