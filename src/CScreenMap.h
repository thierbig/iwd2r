#ifndef CSCREENMAP_H_
#define CSCREENMAP_H_

#include "CBaldurEngine.h"
#include "CKeyInfo.h"
#include "CUIControlButton.h"
#include "CUIControlButton3State.h"
#include "CUIControlEditMultiLine.h"
#include "CVidFont.h"
#include "CVidMosaic.h"

#define CSCREENMAP_VIRTUAL_KEYS 90
#define CSCREENMAP_ERROR_BUTTONS 3

class CGameArea;
class CGameSprite;
class CUIPanel;
class CVidInf;

typedef struct MAP_CHAR_POSITIONS {
    CPoint ptPos;
    LONG id;
} MAP_CHAR_POSITIONS;

// The exe's CScreenMap is packed to 2 as well: its m_pVirtualKeys array
// starts at +0x106 (the shared GetVirtualKeys body 0x699610 is
// `lea eax, [ecx+0x106]; ret`) straight behind CBaldurEngine's +0x106 end,
// and CScreenMap::GetCtrlKey (0x6405A0) reads m_bCtrlKeyDown at +0x1374
// (`mov al, byte ptr [ecx+0x1374]`). +0x106 is 2 mod 4, so the align-4
// CKeyInfo array only lands there inside a pack(2) region; unpacked it went
// to +0x108 (and, with the old short CBaldurEngine, to +0x104), and the
// later members ran off with it.
#pragma pack(push, 2)
class CScreenMap : public CBaldurEngine {
public:
    CScreenMap();
    /* 0004 */ ~CScreenMap() override;
    /* 0014 */ void EngineActivated() override;
    /* 0018 */ void EngineDeactivated() override;
    /* 0024 */ void EngineGameInit() override;
    /* 0028 */ void EngineGameUninit() override;
    /* 0030 */ BOOL CheckSystemKeyCtrl() override;
    /* 0034 */ void SetSystemKeyCtrl(BOOLEAN bValue) override;
    /* 0038 */ BOOL GetCtrlKey() override;
    /* 003C */ BOOL CheckSystemKeyShift() override;
    /* 0040 */ void SetSystemKeyShift(BOOL bValue) override;
    /* 0044 */ BOOL GetShiftKey() override;
    /* 0050 */ BOOL CheckSystemKeyCapsLock() override;
    /* 0054 */ void SetSystemKeyCapsLock(BOOL bValue) override;
    /* 0058 */ BOOL GetCapsLockKey() override;
    /* 0060 */ BOOL CheckMouseMove() override;
    /* 0064 */ void OnMouseMove(CPoint pt) override;
    /* 0068 */ BOOL CheckMouseLButton() override;
    /* 006C */ void OnLButtonDblClk(CPoint pt) override;
    /* 0070 */ void OnLButtonDown(CPoint pt) override;
    /* 0074 */ void OnLButtonUp(CPoint pt) override;
    /* 0088 */ BOOL CheckMouseRButton() override;
    /* 0090 */ void OnRButtonDown(CPoint pt) override;
    /* 0094 */ void OnRButtonUp(CPoint pt) override;
    /* 00A0 */ SHORT GetNumVirtualKeys() override;
    /* 00A4 */ CKeyInfo* GetVirtualKeys() override;
    /* 00A8 */ BYTE* GetVirtualKeysFlags() override;
    /* 00AC */ void OnKeyDown(SHORT nKeysFlags) override;
    /* 00E0 */ void OnPortraitLClick(DWORD nPortrait) override;
    /* 00E4 */ void OnPortraitLDblClick(DWORD nPortrait) override;
    /* 00C0 */ void TimerAsynchronousUpdate() override;
    /* 00C4 */ void TimerSynchronousUpdate() override;
    /* 00F0 */ void OnRestButtonClick() override;
    /* 0104 */ void CancelEngine() override;

    void EnableMainPanel(BOOL bEnable);
    void UpdateMainPanel();
    CUIPanel* GetTopPopup();
    void ForgetArea(CGameArea* pArea);
    void ShowPopupPanel(DWORD dwPanelId, BOOL bShow);
    void EnablePopupPanel(DWORD dwPanelId, BOOL bEnable);
    void ResetPopupPanel(DWORD dwPanelId);
    void UpdatePopupPanel(DWORD dwPanelId);
    void SummonPopup(DWORD dwPopupId);
    void DismissPopup();
    void ResetErrorPanel(CUIPanel* pPanel);
    void ResetAreaNotePanel(CUIPanel* pPanel);
    void UpdateNoteText(STRREF strRef);
    void OnErrorButtonClick(INT nButton);
    void OnCancelButtonClick();
    void OnDoneButtonClick();

    // NOTE: Seen in `OnErrorButtonClick` assertion.
    INT GetNumErrorButtons() { return m_nNumErrorButtons; }

    /* 0106 */ CKeyInfo m_pVirtualKeys[CSCREENMAP_VIRTUAL_KEYS];
    /* 03D6 */ BYTE m_pVirtualKeysFlags[CSCREENMAP_VIRTUAL_KEYS];
    /* 0430 */ CTypedPtrList<CPtrList, CUIPanel*> m_lPopupStack;
    /* 044C */ SHORT m_nLastPicked;
    /* 044E */ INT m_nErrorState;
    /* 0452 */ STRREF m_dwErrorTextId;
    /* 0456 */ INT m_nNumErrorButtons;
    /* 045A */ STRREF m_strErrorButtonText[CSCREENMAP_ERROR_BUTTONS];
    /* 0466 */ BOOLEAN m_bSelectWorldOnUp;
    /* 0468 */ CVidFont m_preLoadFontRealms;
    /* 0968 */ CVidFont m_preLoadFontTool;
    /* 0E68 */ CVidFont m_preLoadFontStnSml;
    /* 1368 */ STRREF m_noteStrRef;
    /* 136C */ BOOL m_bShiftKeyDown;
    /* 1370 */ BOOL m_bCapsLockKeyOn;
    /* 1374 */ BOOL m_bCtrlKeyDown;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || sizeof(CScreenMap) == 0x1378,
    "CScreenMap must span 0x1378 on 32-bit builds (m_bCtrlKeyDown ends at +0x1378)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenMap, m_pVirtualKeys) == 0x106,
    "m_pVirtualKeys sits at CScreenMap+0x106 in the exe (0x699610)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenMap, m_pVirtualKeysFlags) == 0x3D6,
    "m_pVirtualKeysFlags sits at CScreenMap+0x3D6 (the array is 90 x 8)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenMap, m_lPopupStack) == 0x430,
    "m_lPopupStack sits at CScreenMap+0x430");
static_assert(sizeof(void*) != 4 || offsetof(CScreenMap, m_bCtrlKeyDown) == 0x1374,
    "m_bCtrlKeyDown sits at CScreenMap+0x1374 in the exe (0x6405a2)");
#pragma pack(pop)

class CUIControlButtonMapWorld : public CUIControlButton {
public:
    CUIControlButtonMapWorld(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonMapWorld() override;
    void OnLButtonClick(CPoint pt) override;
};

// The exe's CUIControlButtonMapAreaMap is packed to 2, the same family as
// CUIControlBase/CUIControlButton: its ctor (0x6428D0) constructs m_vmMap
// with `lea edi, [esi+0x666]` and m_critSect with `lea ebp, [esi+0x73a]`
// (both 2 mod 4), zeroes m_pArea with `mov dword [esi+0x71a]`, installs the
// field_7BE list's vtable with `mov dword [esi+0x7be], 0x856598` (also 2 mod
// 4), writes m_nCharInArea with `mov word [esi+0x7b6]`, m_nUserNoteId = 10
// with `mov dword [esi+0x7b8], 0xa` and field_7BC with `mov byte
// [esi+0x7bc]`. CGameAreaNotes::DeleteANote sets that byte through the
// control (`mov byte ptr [ecx+0x7bc], 1` at 0x47BE50), and sub_642C90 reads
// field_71E back (`mov al, byte ptr [edi+0x71e]` at 0x642C96). Unpacked, the
// align-4 members rounded every one of those up: m_vmMap to +0x668 and
// field_7BC to +0x7C4, the 8-byte divergence the map-control finding
// reported.
#pragma pack(push, 2)
class CUIControlButtonMapAreaMap : public CUIControlButton {
public:
    CUIControlButtonMapAreaMap(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    /* 0000 */ ~CUIControlButtonMapAreaMap() override;
    /* 0014 */ void OnMouseMove(CPoint pt) override;
    /* 0018 */ BOOL OnLButtonDown(CPoint pt) override;
    /* 001C */ void OnLButtonUp(CPoint pt) override;
    /* 0030 */ void TimerAsynchronousUpdate(BOOLEAN bInside) override;
    /* 0050 */ void InvalidateRect() override;
    /* 0058 */ BOOL Render(BOOL bForce) override;
    /* 0064 */ BOOL NeedRender() override;
    /* 0068 */ void OnLButtonClick(CPoint pt) override;
    /* 0070 */ void OnRButtonClick(CPoint pt) override;

    BOOLEAN sub_642C90(CGameSprite* pSprite, const CPoint& pt);
    CPoint ConvertScreenToWorldCoords(CPoint pt);
    void CenterViewPort(const CPoint& pt);
    void SetRenderCharacter(SHORT nPortrait, WORD nVisualRange);
    BOOL RenderCharactersOnly(const CPoint& pt);
    void RenderCharacters(const CRect& rClip);
    BOOL RenderFogOfWar(CVidInf* pVidInf, const CPoint& pt, const CRect& rClip);
    void InvalidateNotes();
    void RenderViewRect(CVidInf* pVidInf, const CRect& r1, const CRect& r2);
    void SetMap(CGameArea* pArea);
    void GetStartPosition(CPoint& pt);
    void SetActiveNotes(BOOL bActive);
    void AddNote(DWORD id);
    void RemoveNote(DWORD id);

    /* 0666 */ CVidMosaic m_vmMap;
    /* 071A */ CGameArea* m_pArea;
    /* 071E */ BOOLEAN field_71E;
    /* 071F */ BOOLEAN field_71F;
    /* 0720 */ BOOLEAN field_720;
    /* 0722 */ LONG field_722;
    /* 0726 */ LONG field_726;
    /* 072A */ CRect field_72A;
    /* 073A */ CCriticalSection m_critSect;
    /* 075A */ BYTE field_75A;
    /* 075B */ unsigned char field_75B;
    /* 075C */ CPoint field_75C;
    /* 0764 */ CPoint field_764;
    /* 076C */ unsigned char field_76C;
    /* 076E */ MAP_CHAR_POSITIONS m_charPositions[6];
    /* 07B6 */ USHORT m_nCharInArea;
    /* 07B8 */ DWORD m_nUserNoteId;
    /* 07BC */ BOOLEAN field_7BC;
    /* 07BE */ CList<DWORD> field_7BE;
    /* 07DA */ unsigned char field_7DA;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || sizeof(CUIControlButtonMapAreaMap) == 0x7DC,
    "CUIControlButtonMapAreaMap must span 0x7DC on 32-bit builds (field_7DA ends at +0x7DB)");
static_assert(sizeof(void*) != 4 || offsetof(CUIControlButtonMapAreaMap, m_vmMap) == 0x666,
    "m_vmMap sits at +0x666 in the exe (the ctor's lea at 0x642916)");
static_assert(sizeof(void*) != 4 || offsetof(CUIControlButtonMapAreaMap, m_pArea) == 0x71A,
    "m_pArea sits at +0x71A in the exe (0x642a8a)");
static_assert(sizeof(void*) != 4 || offsetof(CUIControlButtonMapAreaMap, m_critSect) == 0x73A,
    "m_critSect sits at +0x73A in the exe (the ctor's lea at 0x642927)");
static_assert(sizeof(void*) != 4 || offsetof(CUIControlButtonMapAreaMap, m_charPositions) == 0x76E,
    "m_charPositions sits at +0x76E (the entries are 12 bytes, ending at +0x7B6)");
static_assert(sizeof(void*) != 4 || offsetof(CUIControlButtonMapAreaMap, m_nUserNoteId) == 0x7B8,
    "m_nUserNoteId sits at +0x7B8 in the exe (0x642acf)");
static_assert(sizeof(void*) != 4 || offsetof(CUIControlButtonMapAreaMap, field_7BC) == 0x7BC,
    "field_7BC sits at +0x7BC in the exe (0x64299e and DeleteANote's 0x47be50)");
#pragma pack(pop)

class CUIControlButtonMapError : public CUIControlButton {
public:
    CUIControlButtonMapError(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonMapError() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonMapNoteDone : public CUIControlButton {
public:
    CUIControlButtonMapNoteDone(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonMapNoteDone() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonMapNoteCancel : public CUIControlButton {
public:
    CUIControlButtonMapNoteCancel(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonMapNoteCancel() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonMapNoteDelete : public CUIControlButton {
public:
    CUIControlButtonMapNoteDelete(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonMapNoteDelete() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlEditMultiLineMapNote : public CUIControlEditMultiLine {
public:
    CUIControlEditMultiLineMapNote(CUIPanel* panel, UI_CONTROL_EDIT* controlInfo);
    ~CUIControlEditMultiLineMapNote();
    void OnEditReturn(CString sText) override;
};

class CUIControlButtonMapShowNotes : public CUIControlButton3State {
public:
    CUIControlButtonMapShowNotes(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonMapShowNotes() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonMapNote : public CUIControlButton {
public:
    CUIControlButtonMapNote(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonMapNote() override;
    void OnMouseMove(CPoint pt) override;
    BOOL Render(BOOL bForce) override;
    void SetInactiveRender(BOOL bInactiveRender) override;
    void OnRButtonClick(CPoint pt) override;

    /* 0666 */ unsigned char field_666;
    /* 0667 */ unsigned char fiedl_667;
    /* 0668 */ int field_668;
    /* 066C */ CResRef m_areaResRef;
    /* 0674 */ CPoint m_ptWorld;
};

class CUIControlButtonMapNoteFlagChoice : public CUIControlButton3State {
public:
    CUIControlButtonMapNoteFlagChoice(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonMapNoteFlagChoice() override;
    BOOL OnLButtonDown(CPoint pt) override;
    BOOL Render(BOOL bForce) override;
    void OnLButtonClick(CPoint pt) override;

    /* 066E */ BOOL field_66E;
};

#endif /* CSCREENMAP_H_ */
