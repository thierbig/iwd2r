#ifndef CUIMANAGER_H_
#define CUIMANAGER_H_

#include "mfc.h"

#include "BalDataTypes.h"
#include "CResRef.h"

class CUIControlBase;
class CUIPanel;
class CWarp;

// The exe's CUIManager is packed to 2: its ctor (0x4D39B0) and fInit
// (0x4D3B80) store field_2E as a DWORD (`mov dword [esi+0x2e], eax` with
// eax=1; fInit `mov dword [esi+0x2e], ebp`) and field_2D as a byte
// (`mov byte [esi+0x2d], 1`), field_32 a DWORD at +0x32 (`mov dword
// [esi+0x32], -1`), the two critical sections at +0x36/+0x56 (`lea edi,
// [esi+0x36]`/`[esi+0x56]`, 2 mod 4), the three CRects at +0x7A/+0x8A/
// +0x9A, m_bDoubleSize at +0xAA (`mov dword [esi+0xaa], edx`) and
// m_lPanels at +0xAE (`lea ecx, [esi+0xae]`, CPtrList_Construct with
// blockSize 10, vtable 0x84C914). Unpacked here, field_32 landed at +0x30
// and everything after it ran 2 bytes low, so sizeof was 0xC8 against the
// exe's 0xCA and CBaldurEngine's m_pCurrentScrollBar followed it.
#pragma pack(push, 2)
class CUIManager {
public:
    static const BYTE MOUSELBUTTON;
    static const BYTE MOUSERBUTTON;
    static const BYTE KEYBOARD;

    CUIManager();
    ~CUIManager();
    void fInit(CWarp* pWarp, CResRef cResRef, BOOL bDoubleSize);
    void fUninit();
    void AddPanel(UI_PANELHEADER* panelInfo);
    void ReorderPanelAfter(DWORD nID1, DWORD nID2);
    void TimerAsynchronousUpdate();
    CUIPanel* GetPanel(DWORD nID);
    void SetCapture(CUIControlBase* pControl, BYTE nType);
    void ClearTooltip();
    void OnMouseMove(CPoint pt);
    void OnLButtonDown(CPoint pt);
    void OnLButtonUp(CPoint pt);
    void OnLButtonDblClk(CPoint pt);
    void OnRButtonDown(CPoint pt);
    void OnRButtonUp(CPoint pt);
    BOOL OnKeyDown(SHORT nKey);
    void Render();
    void InvalidateRect(const CRect* rect);
    void InvalidateCursorRect(const CRect& rect);
    void ForceToolTip();
    void ShiftPanels(const CPoint& pt);
    void KillCapture();

    static BYTE RENDER_COUNT;

    /* 0000 */ BOOL m_bHidden;
    /* 0004 */ BOOL m_bInitialized;
    /* 0008 */ CResRef m_cResRef;
    /* 0010 */ CWarp* m_pWarp; // #guess
    /* 0014 */ CUIControlBase* m_pFocusedControl; // #guess
    /* 0018 */ int field_18;
    /* 001C */ int field_1C;
    /* 0020 */ int field_20;
    /* 0024 */ int field_24;
    /* 0028 */ int field_28;
    /* 002C */ unsigned char m_nCaptureType;
    /* 002D */ unsigned char field_2D;
    /* 002E */ DWORD field_2E;
    /* 0032 */ int field_32;
    /* 0036 */ CCriticalSection field_36;
    /* 0056 */ CCriticalSection field_56;
    /* 0076 */ int field_76;
    /* 007A */ CRect field_7A;
    /* 008A */ CRect field_8A;
    /* 009A */ CRect field_9A;
    /* 00AA */ BOOL m_bDoubleSize;
    /* 00AE */ CTypedPtrList<CPtrList, CUIPanel*> m_lPanels; // #guess
};
#pragma pack(pop)

// Layout pins (32-bit builds only), the same pattern as CChitin.h: the exe's
// size and the offsets its own stores prove (ctor 0x4D39B0, fInit 0x4D3B80).
static_assert(sizeof(void*) != 4 || sizeof(CUIManager) == 0xCA,
    "CUIManager must span 0xCA on 32-bit builds (m_lPanels ends at +0xCA)");
static_assert(sizeof(void*) != 4 || offsetof(CUIManager, field_36) == 0x36,
    "field_36 (CCriticalSection) sits at CUIManager+0x36 in the exe (lea at 0x4d39d8)");
static_assert(sizeof(void*) != 4 || offsetof(CUIManager, field_56) == 0x56,
    "field_56 (CCriticalSection) sits at CUIManager+0x56 in the exe (lea at 0x4d39f7)");
static_assert(sizeof(void*) != 4 || offsetof(CUIManager, m_lPanels) == 0xAE,
    "m_lPanels sits at CUIManager+0xAE in the exe (lea at 0x4d3a12)");

#endif /* CUIMANAGER_H_ */
