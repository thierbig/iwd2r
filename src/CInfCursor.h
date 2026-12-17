#ifndef CINFCURSOR_H_
#define CINFCURSOR_H_

#include "BalDataTypes.h"
#include "CSound.h"
#include "CVidCell.h"
#include "CVidFont.h"

class CUIControlBase;
class CVidInf;
class CVidMode;

class CInfToolTip : public CVidCell {
public:
    CInfToolTip();
    /* 0000 */ BOOL FrameAdvance() override;
    /* 0008 */ BOOL Render(INT nSurface, int x, int y, const CRect& rClip, CVidPoly* pClipPoly, int nPolys, DWORD dwFlags, int nTransVal) override;
    /* 0010 */ void StoreBackground(INT x, INT y, const CRect& rClip, CRect& rStorage, BOOLEAN bNumbered) override;
    /* 0014 */ void StoreBackground(INT nFrom, INT nTo, INT x, INT y, const CRect& rClip, CRect& rStorage, BOOLEAN bNumbered) override;

    void Initialize();

    // NOTE: This function is not override of parent's `GetFrame`. I'm not sure
    // if it's a bug or it is intentional.
    BOOL GetFrame();
    void RenderText(CVidInf* pVidInf, INT x, int a4, const CRect& rFXClip, DWORD dwFlags, SHORT nMaxWidth);
    void SetTextRef(const STRREF& textRef, const CString& sExtra);
    void SetTextRef(CString sExtra, const STRREF& textRef1, const STRREF& textRef2, const STRREF& textRef3);

    /* 00DA */ CVidFont m_font;
    /* 05DA */ short field_5DA;
    /* 05DC */ short field_5DC;
    /* 05DE */ short field_5DE;
    /* 05E0 */ short field_5E0;
    /* 05E2 */ short field_5E2;
    /* 05E4 */ short field_5E4;
    /* 05E6 */ short field_5E6;
    /* 05E8 */ short field_5E8;
    /* 05EA */ short field_5EA;
    /* 05EC */ CString field_5EC[2];
    /* 05F4 */ CSound field_5F4;
};

// pack(2) in the exe: two CResCells (0x82 each) at +0x4 and +0x86, the
// cursor cells from +0x108, field_9EE at +0x9EE (ctor 0x596C10).
#pragma pack(push, 2)
class CInfCursor {
public:
    CInfCursor();
    ~CInfCursor();
    void CursorUpdate(CVidMode* pVidMode);
    CVidCell* GetCurrentCursor();
    void Initialize();
    void SetCursor(INT nNewCursor, BOOLEAN bForce);
    void SetGreyScale(BOOLEAN bGreyScale);
    void SetToolTip(const STRREF& toolTipRef, CUIControlBase* pControl, const CString& sExtraText);
    void SetToolTip(const STRREF& nStrRef, CUIControlBase* pControl, SHORT nHotKeyIndex1, SHORT nHotKeyIndex2, CString sKey, const STRREF& nSecondaryStrRef, const STRREF& nTertiaryStrRef);
    INT SetCustomCursor(CResRef customResRef, BOOLEAN bAnimating, INT nPointerNumber);
    void SetScrollArrowDirection();

    /* 0000 */ BOOL m_bVisible;
    // Two CResCells the exe builds at +0x4 and +0x86 (ctor 0x596C31,
    // 0x596C42) and destroys last (dtor 0x596D78, 0x596D88); no recovered
    // code reads them yet.
    /* 0004 */ CResCell field_4;
    /* 0086 */ CResCell field_86;
    /* 0108 */ CVidCell m_vcCursors;
    /* 01E2 */ CVidCell m_vcArrow;
    /* 02BC */ CVidCell m_vcCustom;
    /* 0396 */ CInfToolTip m_vcToolTip;
    /* 09EE */ int field_9EE;
    /* 09F2 */ int field_9F2;
    /* 09F6 */ INT m_nCurrentCursor;
    /* 09FA */ INT m_nDirection;
    /* 09FE */ INT m_nState;
    /* 0A02 */ CUIControlBase* field_A02;
    /* 0A06 */ BOOLEAN bAnimatingCustom;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CInfCursor, field_4) == 0x4,
    "the ctor builds a CResCell at +0x4 (0x596C2A)");
static_assert(sizeof(void*) != 4 || offsetof(CInfCursor, field_86) == 0x86,
    "the ctor builds a CResCell at +0x86 (0x596C38)");
static_assert(sizeof(void*) != 4 || offsetof(CInfCursor, m_vcCursors) == 0x108,
    "the ctor builds m_vcCursors at +0x108 (0x596C47)");
static_assert(sizeof(void*) != 4 || offsetof(CInfCursor, m_vcToolTip) == 0x396,
    "the ctor builds m_vcToolTip at +0x396 (0x596C77)");
static_assert(sizeof(void*) != 4 || offsetof(CInfCursor, field_9EE) == 0x9EE,
    "the ctor clears field_9EE at +0x9EE (0x596C93)");
static_assert(sizeof(void*) != 4 || offsetof(CInfCursor, m_nCurrentCursor) == 0x9F6,
    "the ctor stores -1 in m_nCurrentCursor at +0x9F6 (0x596CB1)");
static_assert(sizeof(void*) != 4 || offsetof(CInfCursor, field_A02) == 0xA02,
    "the ctor clears field_A02 at +0xA02 (0x596C99)");
static_assert(sizeof(void*) != 4 || offsetof(CInfCursor, bAnimatingCustom) == 0xA06,
    "the ctor clears bAnimatingCustom at +0xA06 (0x596CAB)");
static_assert(sizeof(void*) != 4 || sizeof(CInfCursor) == 0xA08,
    "CBaldurChitin allocates the cursor at 0xA08 bytes (0x4238F4)");
#pragma pack(pop)

#endif /* CINFCURSOR_H_ */
