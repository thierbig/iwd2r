#include "CInfCursor.h"

#include "CBaldurChitin.h"
#include "CInfGame.h"
#include "CUIControlBase.h"
#include "CUtil.h"
#include "CVidInf.h"
#ifdef IWD2R_IWD2EE
#include "Iwd2eeUi.h"
#endif

// 0x596C10
CInfCursor::CInfCursor()
{
    m_bVisible = FALSE;
    field_9F2 = 0;
    field_9EE = 0;
    field_A02 = NULL;
    m_nDirection = 0;
    m_nState = 0;
    bAnimatingCustom = 0;
    m_nCurrentCursor = -1;
}

// 0x596CD0
CInfCursor::~CInfCursor()
{
}

// 0x596DB0
void CInfCursor::CursorUpdate(CVidMode* pVidMode)
{
    if (pVidMode == NULL) {
        return;
    }

    if (g_pBaldurChitin->field_1932) {
        return;
    }

    if (m_bVisible) {
        switch (m_nCurrentCursor) {
        case 0:
        case 2:
        case 4:
        case 6:
        case 8:
        case 10:
        case 12:
        case 14:
        case 16:
        case 18:
        case 20:
        case 22:
        case 24:
        case 26:
        case 28:
        case 30:
        case 32:
        case 34:
        case 36:
        case 38:
        case 40:
        case 42:
        case 44:
        case 46:
            if (m_nState) {
                m_vcCursors.SequenceSet(m_nCurrentCursor + 1);
            } else {
                m_vcCursors.SequenceSet(m_nCurrentCursor);
            }

            m_vcArrow.FrameAdvance();

            g_pBaldurChitin->m_bPointerUpdated = FALSE;
            break;
        case 100:
            // NOTE: Uninline.
            SetScrollArrowDirection();
            m_vcArrow.FrameAdvance();

            g_pBaldurChitin->m_bPointerUpdated = FALSE;
            break;
        case 101:
            m_vcToolTip.FrameAdvance();

            g_pBaldurChitin->m_bPointerUpdated = FALSE;
            break;
        case 102:
            if (m_vcCustom.pRes == NULL) {
                // __FILE__: C:\Projects\Icewind2\src\Baldur\InfCursor.cpp
                // __LINE__:
                UTIL_ASSERT(FALSE);
            }

            if (bAnimatingCustom) {
                m_vcCustom.FrameAdvance();
                g_pBaldurChitin->m_bPointerUpdated = FALSE;
            }

            break;
        default:
            pVidMode->SetPointer(NULL, FALSE, -1);
            break;
        }
    } else {
        pVidMode->SetPointer(NULL, FALSE, -1);
        pVidMode->m_bPointerEnabled = FALSE;
    }
}

// 0x596FF0
CVidCell* CInfCursor::GetCurrentCursor()
{
    switch (m_nCurrentCursor) {
    case 100:
        return &m_vcArrow;
    case 101:
        return &m_vcToolTip;
    case 102:
        return &m_vcCustom;
    }

    return &m_vcCursors;
}

// 0x597020
void CInfCursor::Initialize()
{
    // NOTE: Uninline.
    m_vcArrow.SetResRef(CResRef("CURSARW"), FALSE, TRUE, TRUE);

    // NOTE: Uninline.
    m_vcCursors.SetResRef(CResRef("CURSORS"), FALSE, TRUE, TRUE);

    // NOTE: Uninline.
    m_vcToolTip.SetResRef(CResRef("TOOLTIP"), FALSE, TRUE, TRUE);

    m_vcToolTip.Initialize();

    m_bVisible = TRUE;
}

// 0x5972E0
void CInfCursor::SetCursor(INT nNewCursor, BOOLEAN bForce)
{
    CVidMode* pVidMode = g_pBaldurChitin->GetCurrentVideoMode();

    // NOTE: Uninline.
    SetGreyScale(FALSE);

    if (bForce || m_nCurrentCursor != nNewCursor) {
        switch (nNewCursor) {
        case 100:
            SetScrollArrowDirection();

            if (pVidMode->GetPointer() != &m_vcArrow) {
                if (pVidMode->GetPointer() == &m_vcToolTip) {
                    if (field_A02 != NULL) {
                        field_A02->ResetToolTip();
                        field_A02 = NULL;
                    }
                }

                m_vcArrow.FrameSet(0);
                pVidMode->SetPointer(&m_vcArrow, TRUE, -1);
                pVidMode->m_bPointerEnabled = TRUE;
                g_pBaldurChitin->m_bPointerUpdated = FALSE;
            }
            break;
        case 101:
            if (pVidMode->GetPointer() != &m_vcToolTip) {
                m_vcToolTip.field_5E2 = 3;
                m_vcToolTip.field_5DA = 0;
                m_vcToolTip.field_5DC = 0;

                CSize size1;
                m_vcToolTip.GetFrameSize(1, 0, size1, FALSE);

                CSize size2;
                m_vcToolTip.GetFrameSize(2, m_vcToolTip.field_5DC, size2, FALSE);

                // NOTE: The cast is exact: the exe halves both frame widths
                // (sar ecx,1 / sar edx,1) and stores the 16-bit sum in
                // field_5DE (SHORT).
                m_vcToolTip.field_5DE = static_cast<short>((size1.cx >> 1) + (size2.cx >> 1));
                m_vcToolTip.field_5E2 = 0;

                pVidMode->SetPointer(&m_vcToolTip, TRUE, -1);
                pVidMode->m_bPointerEnabled = TRUE;
                g_pBaldurChitin->m_bPointerUpdated = FALSE;
            }
            break;
        case 102:
            if (pVidMode->GetPointer() != &m_vcCustom) {
                if (pVidMode->GetPointer() == &m_vcToolTip) {
                    if (field_A02 != NULL) {
                        field_A02->ResetToolTip();
                        field_A02 = NULL;
                    }
                }

                pVidMode->SetPointer(&m_vcCustom, bAnimatingCustom, -1);
                g_pBaldurChitin->m_bPointerUpdated = FALSE;
            }
            break;
        default:
            if (pVidMode->GetPointer() != &m_vcCursors) {
                if (pVidMode->GetPointer() == &m_vcToolTip) {
                    if (field_A02 != NULL) {
                        field_A02->ResetToolTip();
                        field_A02 = NULL;
                    }
                }

                m_vcCursors.FrameSet(0);

                pVidMode->SetPointer(&m_vcCursors, 0, -1);
                pVidMode->m_bPointerEnabled = TRUE;
                g_pBaldurChitin->m_bPointerUpdated = FALSE;
            }
            break;
        }

        m_nCurrentCursor = nNewCursor;
    }
}

// 0x597610
void CInfCursor::SetGreyScale(BOOLEAN bGreyScale)
{
    if (bGreyScale) {
        // NOTE: Uninline.
        CVidCell* vc = GetCurrentCursor();
        vc->SetTintColor(RGB(180, 180, 180));

        g_pBaldurChitin->GetCurrentVideoMode()->m_dwCursorRenderFlags |= 0xA0000;
    } else {
        // NOTE: Uninline.
        CVidCell* vc = GetCurrentCursor();
        vc->SetTintColor(RGB(255, 255, 255));

        g_pBaldurChitin->GetCurrentVideoMode()->m_dwCursorRenderFlags &= ~0xA0000;
    }
}

// FIXME: `toolTipRef` should not be reference.
//
// 0x5976E0
void CInfCursor::SetToolTip(const STRREF& toolTipRef, CUIControlBase* pControl, const CString& sExtraText)
{
    if (toolTipRef != -1 || sExtraText != "") {
        m_vcToolTip.SetTextRef(toolTipRef, sExtraText);
        field_A02 = pControl;
        g_pBaldurChitin->GetObjectGame()->SetTempCursor(101);
    }
}

// FIXME: `nStrRef`, `nSecondaryStrRef`, and `nTertiaryStrRef` should not be reference.
//
// 0x597740
void CInfCursor::SetToolTip(const STRREF& nStrRef, CUIControlBase* pControl, SHORT nHotKeyIndex1, SHORT nHotKeyIndex2, CString sKey, const STRREF& nSecondaryStrRef, const STRREF& nTertiaryStrRef)
{
    if (nStrRef == -1) {
        return;
    }

    if (g_pBaldurChitin->GetObjectGame()->GetOptions()->m_bHotkeysOnToolTips) {
        char ch = '\0';
        STR_RES strRes;

        if (nHotKeyIndex1 != -1) {
            // NOTE: Uninline.
            char nKey = g_pBaldurChitin->GetObjectGame()->GetKeymap(nHotKeyIndex1);

            ch = g_pBaldurChitin->GetObjectGame()->sub_5A9780(nKey);

            if (ch != '\0' && ch != ' ') {
                sKey = CString(ch);
                if (g_pBaldurChitin->GetObjectGame()->m_pKeymapFlags[nHotKeyIndex1]) {
                    if (g_pBaldurChitin->GetTlkTable().Fetch(24638, strRes)) {
                        sKey = strRes.szText + sKey;
                    } else {
                        sKey = CString("CTRL-") + sKey;
                    }
                }
            }
        }

        if (nHotKeyIndex2 != -1 && (ch == '\0' || ch == ' ')) {
            // NOTE: Uninline.
            char nKey = g_pBaldurChitin->GetObjectGame()->GetKeymap(nHotKeyIndex2);

            if (nKey != '\0' && nKey != ' ') {
                sKey = CString(nKey);
                if (g_pBaldurChitin->GetObjectGame()->m_pKeymapFlags[nHotKeyIndex2]) {
                    if (g_pBaldurChitin->GetTlkTable().Fetch(24638, strRes)) {
                        sKey = strRes.szText + sKey;
                    } else {
                        sKey = CString("CTRL-") + sKey;
                    }
                }
            }
        }

#ifdef IWD2R_IWD2EE
        IWD2EE_SEAM(0x597740, "IEex_Gui_Patch.lua:1247", iwd2ee::NamesToolTipKey(nHotKeyIndex1, nHotKeyIndex2, sKey));
#endif
        if (sKey != "") {
            sKey = " (" + sKey + ")";
        }
    } else {
        sKey = "";
    }

    m_vcToolTip.SetTextRef(sKey, nStrRef, nSecondaryStrRef, nTertiaryStrRef);
    field_A02 = pControl;
    g_pBaldurChitin->GetObjectGame()->SetTempCursor(101);
}

// 0x597C50
INT CInfCursor::SetCustomCursor(CResRef customResRef, BOOLEAN bAnimating, INT nPointerNumber)
{
    INT nOldCursor = m_nCurrentCursor;

    GetCurrentCursor()->SetTintColor(RGB(255, 255, 255));
    g_pBaldurChitin->GetCurrentVideoMode()->m_dwCursorRenderFlags &= ~0xA0000;
    m_nCurrentCursor = 102;
    bAnimatingCustom = bAnimating;
    m_vcCustom.SequenceSet(0);

    if (g_pBaldurChitin->GetCurrentVideoMode()->GetPointer() != &m_vcCustom
        || m_vcCustom.GetResRef() != customResRef
        || g_pBaldurChitin->GetCurrentVideoMode()->GetPointerNumber() != nPointerNumber) {
        if (g_pBaldurChitin->GetCurrentVideoMode()->GetPointer() == &m_vcToolTip) {
            if (field_A02 != NULL) {
                field_A02->ResetToolTip();
                field_A02 = NULL;
            }
        }

        if (g_pBaldurChitin->GetCurrentVideoMode()->SetPointer(&m_vcCustom, customResRef, bAnimatingCustom, nPointerNumber)) {
            g_pBaldurChitin->m_bPointerUpdated = FALSE;
        } else {
            g_pBaldurChitin->GetCurrentVideoMode()->SetPointer(&m_vcCustom,
                CResRef("NOICON"),
                bAnimatingCustom,
                nPointerNumber);
            SetCursor(0, FALSE);
        }
    }

    return nOldCursor;
}

// NOTE: Inlined.
void CInfCursor::SetScrollArrowDirection()
{
    switch (m_nDirection) {
    case 0:
        m_vcArrow.SequenceSet(2);
        break;
    case 1:
        m_vcArrow.SequenceSet(1);
        break;
    case 2:
        m_vcArrow.SequenceSet(0);
        break;
    case 3:
        m_vcArrow.SequenceSet(7);
        break;
    case 4:
        m_vcArrow.SequenceSet(6);
        break;
    case 5:
        m_vcArrow.SequenceSet(5);
        break;
    case 6:
        m_vcArrow.SequenceSet(4);
        break;
    default:
        m_vcArrow.SequenceSet(3);
        break;
    }
}

// 0x597E20
CInfToolTip::CInfToolTip()
{
    field_5DA = 0;
    field_5DC = 0;
    field_5DE = 0;
    field_5E0 = 0;
    field_5E2 = 0;
    field_5E4 = 0;
    field_5E6 = 0;
    field_5E8 = 0;
    field_5EA = 0;
}

// 0x597EE0
void CInfToolTip::Initialize()
{
    SequenceSet(0);
    field_5E2 = 2;

    m_font.SetResRef(CResRef("TOOLFONT"), FALSE, TRUE);
    m_font.SetColor(RGB(255, 255, 255), RGB(14, 14, 14), TRUE);
    field_5E4 = 256;
    field_5DA = 0;
    field_5DC = 0;

    CSize size1;
    GetFrameSize(1, 0, size1, FALSE);

    CSize size2;
    GetFrameSize(2, 0, size2, FALSE);

    // NOTE: The cast is exact: the exe halves both frame widths (sar ecx,1 /
    // sar edx,1) and stores the 16-bit sum; field_5DE/5E0 are SHORT
    // (0x597F7B/0x597F7D/0x597F88).
    field_5DE = static_cast<short>((size2.cx / 2) + (size1.cx / 2));
    field_5E0 = field_5DE;

    field_5E8 = GetSequenceLength(1, FALSE);
    field_5E6 = 0;
    field_5EA = GetSequenceLength(2, FALSE);
}

// 0x597FD0
BOOL CInfToolTip::FrameAdvance()
{
    CSize frameSize1;
    CSize frameSize2;

    switch (field_5E2) {
    case 0:
        field_5DA++;
        if (field_5DA >= field_5E8) {
            field_5DA = 0;
        }

        field_5DC++;
        if (field_5DC >= field_5EA) {
            field_5DC = 0;
        }

        field_5DE += 8;

        GetFrameSize(1, field_5DA, frameSize1, FALSE);
        GetFrameSize(2, field_5DC, frameSize2, FALSE);

        field_5DE = field_5E6 + static_cast<SHORT>(frameSize1.cx / 2 + frameSize2.cx / 2);
        field_5E2 = 2;
        break;
    case 1:
        field_5DA--;
        if (field_5DA < 0) {
            field_5DA = 0;
        }

        field_5DC--;
        if (field_5DC < 0) {
            field_5DC = 0;
        }

        field_5DE--;

        GetFrameSize(1, field_5DA, frameSize1, FALSE);
        GetFrameSize(2, field_5DC, frameSize2, FALSE);

        if (field_5DE <= frameSize1.cx / 2 + frameSize2.cx / 2) {
            field_5E2 = 3;
        }
        break;
    case 2:
        GetFrameSize(1, field_5DA, frameSize1, FALSE);
        GetFrameSize(2, field_5DC, frameSize2, FALSE);

        field_5DE = field_5E6 + static_cast<SHORT>(frameSize1.cx / 2 + frameSize2.cx / 2);
        break;
    case 3:
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfCursor.cpp
        // __LINE__: 884
        UTIL_ASSERT(FALSE);
    }

    return TRUE;
}

// 0x5981D0
BOOL CInfToolTip::GetFrame()
{
    // NOTE: Original code is slightly different. There is some inlining, not
    // sure which.
    BAMHEADER* pHeader = pRes->m_bCacheHeader
        ? pRes->m_pBamHeaderCopy
        : pRes->m_pBamHeader;

    SHORT nSequences = pHeader->nSequences;
    if (nSequences == 0) {
        nSequences = 256;
    }

    if (m_nCurrentSequence >= nSequences) {
        m_nCurrentSequence = 0;
    }

    SHORT nFrames = pRes->m_pSequences[m_nCurrentSequence].nFrames;
    if (m_nCurrentFrame >= nFrames) {
        if (field_C8 != 0) {
            m_nCurrentFrame = 0;
        } else {
            m_nCurrentFrame = nFrames - 1;
        }
    }

    if (m_nCurrentFrame < 0) {
        if (field_C8 != 0) {
            m_nCurrentFrame = nFrames - 1;
        } else {
            m_nCurrentFrame = 0;
        }
    }

    m_pFrame = pRes->GetFrame(m_nCurrentSequence, m_nCurrentFrame, m_bDoubleSize);

    return m_pFrame != NULL;
}

// 0x5982C0
BOOL CInfToolTip::Render(INT nSurface, int x, int y, const CRect& rClip, CVidPoly* pClipPoly, int nPolys, DWORD dwFlags, int nTransVal)
{
    CVidInf* pVidInf = static_cast<CVidInf*>(g_pBaldurChitin->GetCurrentVideoMode());

    CSize size2;
    // exe 0x5982ea/0x5982f5: the flag BYTE is ebx=0 (FALSE) -- Demand then
    // goes through its not-demanded path instead of skipping when the bam
    // copy is already resident.  ours had TRUE; port-fixed this row.
    GetFrameSize(2, field_5DC, size2, FALSE);

    CSize size1;
    GetFrameSize(1, field_5DA, size1, FALSE);

    LONG nWidth1 = size1.cx / 2;
    LONG nWidth2 = size2.cx / 2;

    SequenceSet(0);
    FrameSet(0);

    if (pRes->Demand() == NULL) {
        return FALSE;
    }

    RealizePalette(dwFlags);

    CSize frameSize;
    GetCurrentFrameSize(frameSize, TRUE);

    CRect rFXRect(0, 0, nWidth1 + nWidth2 + field_5E0, size2.cy);
    CRect rFXClip(0, 0, 0, 0);
    DWORD dwRenderFlags = dwFlags | 0x100 | 0x1;

    pVidInf->FXPrep(rFXRect, dwRenderFlags, CPoint(0, 0), CPoint(0, 0), rFXClip);

    if (!pVidInf->FXLock(rFXRect, dwRenderFlags)) {
        pRes->Release();
        return FALSE;
    }

    CPoint ptCenter;
    GetCurrentCenterPoint(ptCenter, TRUE);

    rFXClip.left = nWidth1;
    rFXClip.top = 0;
    rFXClip.right = rFXRect.Width() - nWidth2;
    rFXClip.bottom = rFXRect.Height();
    if (!pVidInf->FXRender(this, ptCenter.x - ((rFXRect.left + frameSize.cx - rFXRect.right) >> 1), ptCenter.y, rFXClip, TRUE, dwRenderFlags)) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfCursor.cpp
        // __LINE__: 1068
        UTIL_ASSERT(FALSE);
    }

    rFXClip.left = size1.cx;
    rFXClip.top = 0;
    rFXClip.right = rFXRect.Width() - size2.cx;
    rFXClip.bottom = rFXRect.Height();
    RenderText(pVidInf, size1.cx, 0, rFXClip, dwRenderFlags, static_cast<SHORT>(field_5E4 - size2.cx - size1.cx));

    RealizePalette(dwRenderFlags);
    GetCurrentCenterPoint(ptCenter, TRUE);

    // exe 0x598513..0x598559 and 0x598565..0x59859e: the lower bound first, then
    // the upper one; the height is taken whole, without the centre (0x598584).
    INT nDestX = min(max(x - field_5E0 / 2, rClip.left), rClip.right - field_5E0 - nWidth2 - nWidth1);
    INT nDestY = min(max(y - ptCenter.y, rClip.top), rClip.bottom - frameSize.cy);

    SequenceSet(2);
    FrameSet(field_5DC);
    GetCurrentCenterPoint(ptCenter, TRUE);

    rFXClip.left = 0;
    rFXClip.top = 0;
    rFXClip.right = rFXRect.Width();
    rFXClip.bottom = rFXRect.Height();
    if (!pVidInf->FXRender(this, ptCenter.x + nWidth1 + field_5E0 - nWidth2, ptCenter.y, rFXClip, TRUE, dwRenderFlags)) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfCursor.cpp
        // __LINE__: 1111
        UTIL_ASSERT(FALSE);
    }

    SequenceSet(1);
    FrameSet(field_5DA);
    GetCurrentCenterPoint(ptCenter, TRUE);

    rFXClip.left = 0;
    rFXClip.top = 0;
    rFXClip.right = rFXRect.Width();
    rFXClip.bottom = rFXRect.Height();
    if (!pVidInf->FXRender(this, ptCenter.x, ptCenter.y, rFXClip, TRUE, dwRenderFlags)) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\InfCursor.cpp
        // __LINE__: 1132
        UTIL_ASSERT(FALSE);
    }

    pVidInf->FXUnlock(dwRenderFlags, NULL, CPoint(0, 0));
    pVidInf->FXBltToBack(rFXRect, nDestX, nDestY, 0, 0, rClip, dwRenderFlags);

    pRes->Release();
    return TRUE;
}

// DEVIATION: the exe has no lock around the tooltip's text. The AI thread sets
// it (CGameSprite::SetCharacterToolTip) while the main thread draws it, and
// assigning a CString frees the old characters. A new text is built apart and
// moved in, and the drawing works on a copy; nothing else is locked meanwhile.
static CCriticalSection s_toolTipTextLock;

// 0x598770
void CInfToolTip::RenderText(CVidInf* pVidInf, INT x, int a4, const CRect& rFXClip, DWORD dwFlags, SHORT nMaxWidth)
{
    // The text is copied once: the AI thread replaces it while this runs.
    CString lines[2];
    {
        CSingleLock lock(&s_toolTipTextLock, TRUE);
        lines[0] = field_5EC[0];
        lines[1] = field_5EC[1];
    }

    int index;
    CString sLine;
    LONG nWidth = rFXClip.Width();

    if (m_font.GetRes()->Demand() == NULL) {
        return;
    }

    for (index = 0; index < 2; index++) {
        if (lines[index] == "") {
            break;
        }
    }

    INT y = m_font.GetBaseLineHeight(TRUE) + (rFXClip.Height() - index * m_font.GetFontHeight(TRUE)) / 2;
    for (index = 0; index < 2; index++) {
        if (lines[index] == "") {
            break;
        }

        sLine = lines[index];

        // FIXME: Calls `GetStringLength` two times.
        pVidInf->FXTextOut(&m_font,
            sLine,
            x + nWidth / 2 - min(m_font.GetStringLength(sLine, TRUE), nMaxWidth) / 2,
            y,
            rFXClip,
            dwFlags,
            TRUE);

        y += m_font.GetFontHeight(TRUE);
    }

    m_font.GetRes()->Release();
}

// 0x598940
void CInfToolTip::SetTextRef(const STRREF& textRef, const CString& sExtra)
{
    STR_RES strRes;
    BYTE nLine;
    BYTE nLines;
    CString lines[2];

    field_5E6 = 0;

    CSize size1;
    GetFrameSize(1, field_5DA, size1, FALSE); // exe pushes 0 (0x5989b6)

    CSize size2;
    GetFrameSize(2, field_5DC, size2, FALSE); // exe pushes 0 (0x5989d0)

    WORD nMaxWidth = static_cast<WORD>(field_5E4 - size2.cx - size1.cx);

    m_font.GetRes()->Demand();

    if (sExtra != "") {
        if (textRef != -1 && g_pBaldurChitin->GetTlkTable().Fetch(textRef, strRes)) {
            lines[0] = strRes.szText;
            CUtil::TrimRight(lines[0]);
            // The fetched line lands in lines[0]; the exe increments the
            // split count (mov bl,al 0x598b89 + inc bl 0x598c66), so the
            // measured span covers lines[0..ret].
            // exe passes the full nMaxWidth here -- push ebx at 0x598b78
            // (ebx = nMaxWidth: movsx [esi+0x5E4] 0x5989e1 minus size1/size2
            // 0x5989f6-f8, saved for the final clamp at [esp+0x14] 0x5989fa);
            // the other three SplitString lanes do subtract 8
            // (0x598a9f/0x598bb9/0x598c37).
            nLines = static_cast<BYTE>(CUtil::SplitString(&m_font,
                sExtra,
                nMaxWidth,
                1,
                &(lines[1]),
                FALSE,
                TRUE,
                TRUE,
                -1) + 1);
        } else {
            int pos = CUtil::Find(sExtra, '\n', 0);
            if (pos != -1) {
                lines[0] = sExtra.Left(pos);
                CUtil::TrimRight(lines[0]);
                // Same +1 as the Fetch lane: the exe falls through into
                // the inc bl at 0x598c66 (count = ret + 1); only the
                // pos == -1 lane (0x598bcd) and the strRes lane keep ret.
                nLines = static_cast<BYTE>(CUtil::SplitString(&m_font,
                    sExtra.Mid(pos + 1),
                    nMaxWidth - 8,
                    1,
                    &(lines[1]),
                    FALSE,
                    TRUE,
                    TRUE,
                    -1) + 1);
            } else {
                nLines = CUtil::SplitString(&m_font,
                    sExtra.Mid(pos + 1),
                    nMaxWidth - 8,
                    2,
                    lines,
                    FALSE,
                    TRUE,
                    TRUE,
                    -1);
            }
        }

        if (nLines > 0) {
            CUtil::TrimRight(lines[nLines - 1]);
            for (nLine = 0; nLine < nLines; nLine++) {
                SHORT nLineWidth = static_cast<SHORT>(
                    m_font.GetStringLength(lines[nLine], TRUE));
                if (nLineWidth > field_5E6) {
                    field_5E6 = nLineWidth;
                }
            }
        }

        m_font.GetRes()->Release();

        field_5E6 = min(field_5E6 + 8, nMaxWidth);
    } else {
        if (textRef != -1 && g_pBaldurChitin->GetTlkTable().Fetch(textRef, strRes)) {
            nLines = CUtil::SplitString(&m_font,
                strRes.szText,
                nMaxWidth - 8,
                2,
                lines,
                FALSE,
                TRUE,
                TRUE,
                -1);
            if (nLines > 0) {
                CUtil::TrimRight(lines[nLines - 1]);
                for (nLine = 0; nLine < nLines; nLine++) {
                    SHORT nLineWidth = static_cast<SHORT>(
                        m_font.GetStringLength(lines[nLine], TRUE));
                    if (nLineWidth > field_5E6) {
                        field_5E6 = nLineWidth;
                    }
                }
            }

            m_font.GetRes()->Release();

            field_5E6 = min(field_5E6 + 8, nMaxWidth);
        } else {
            m_font.GetRes()->Release();
        }
    }

    // DEVIATION: the exe has no lock here -- ours serializes the tooltip
    // text swap under s_toolTipTextLock and copies from local lines[]
    // where the exe splits directly into field_5EC (0x598d07 ret 8).
    CSingleLock lock(&s_toolTipTextLock, TRUE);
    field_5EC[0] = lines[0];
    field_5EC[1] = lines[1];
}

// 0x598D30
void CInfToolTip::SetTextRef(CString sExtra, const STRREF& textRef1, const STRREF& textRef2, const STRREF& textRef3)
{
    STR_RES strRes1;
    STR_RES strRes2;
    CString lines[2];

    if (textRef1 != -1) {
        field_5E6 = 0;

        CSize size1;
        // exe pushes BYTE 0 for both trailing flags (0x598e0b, 0x598e25)
        GetFrameSize(1, field_5DA, size1, FALSE);

        CSize size2;
        GetFrameSize(2, field_5DC, size2, FALSE);

        WORD nMaxWidth = static_cast<WORD>(field_5E4 - size2.cx - size1.cx);

        m_font.GetRes()->Demand();

        if (g_pBaldurChitin->GetTlkTable().Fetch(textRef1, strRes1)) {
            if (textRef2 != -1) {
                if (g_pBaldurChitin->GetTlkTable().Fetch(textRef2, strRes2)) {
                    strRes1.szText = strRes2.szText + strRes1.szText;
                }
            }

            if (textRef3 != -1) {
                if (g_pBaldurChitin->GetTlkTable().Fetch(textRef3, strRes2)) {
                    strRes1.szText = strRes1.szText + strRes2.szText;
                }
            }

            strRes1.szText = strRes1.szText + sExtra;

            BYTE nLines = CUtil::SplitString(&m_font,
                strRes1.szText,
                nMaxWidth - 8,
                2,
                lines,
                FALSE,
                TRUE,
                TRUE,
                -1);
            if (nLines > 0) {
                CUtil::TrimRight(lines[nLines - 1]);
                for (BYTE nLine = 0; nLine < nLines; nLine++) {
                    // exe compares then writes conditionally (0x59902e cmp ax /
                    // 0x599035 jle / 0x599037 mov [esi+0x5e6]) -- the max() macro
                    // would evaluate GetStringLength twice per winning iteration
                    // and store field_5E6 unconditionally every iteration
                    SHORT w = static_cast<SHORT>(m_font.GetStringLength(lines[nLine], TRUE));
                    if (w > field_5E6) {
                        field_5E6 = w;
                    }
                }
            }

            m_font.GetRes()->Release();
            field_5E6 = min(field_5E6 + 8, nMaxWidth);
        } else {
            // exe releases the font on the failed textRef1 fetch too
            // (0x598E71 load, 0x598E77 call).
            m_font.GetRes()->Release();
        }

        // DEVIATION: the exe has no lock; it empties field_5EC before the
        // fetch (0x598DF0-0x598E00) and splits straight into it. Ours works
        // on lines[] and swaps the text under the lock, so a failed fetch
        // leaves the tooltip empty in both.
        CSingleLock lock(&s_toolTipTextLock, TRUE);
        field_5EC[0] = lines[0];
        field_5EC[1] = lines[1];
    }
}

// 0x5990F0
void CInfToolTip::StoreBackground(INT nFrom, INT nTo, INT x, INT y, const CRect& rClip, CRect& rStorage, BOOLEAN bNumbered)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfCursor.cpp
    // __LINE__: 1471
    UTIL_ASSERT(pRes != NULL);

    m_nCurrentSequence = 0;
    m_nCurrentFrame = 0;

    if (pRes->Demand() == NULL) {
        // NOTE: rStorage is not nullified like in the overload below.
        return;
    }

    // NOTE: Static dispatch.
    if (!GetFrame()) {
        pRes->Release();
        return;
    }

    CSize size2;
    GetFrameSize(2, field_5DC, size2, TRUE);

    CSize size1;
    GetFrameSize(1, field_5DA, size1, TRUE);

    field_5E0 = field_5DE;

    // Both exe overloads halve BOTH frame widths once and reuse the sum:
    // 5-arg: sar ecx,1 0x59943C / sar edx,1 0x59943E / add edx,ecx
    // 0x599442 -> middle term sub ecx,edx 0x599459, right term add eax,edx
    // 0x5994BC.  7-arg twin: sar 0x5991ab/0x5991ad, add ecx,edx 0x5991af,
    // middle term 0x5991da+0x5991e0.  Only the 5-arg one also takes half the left
    // end off x (0x599440); this one does not (0x5991c1), like Render (0x598517).
    rStorage.left = max(min(max(x - field_5DE / 2, rClip.left),
                            rClip.right - field_5DE - size1.cx / 2
                                - size2.cx / 2),
        rClip.left);
    rStorage.top = max(min(max(y - m_pFrame->nCenterY, rClip.top),
                           rClip.bottom - m_pFrame->nHeight),
        rClip.top);
    rStorage.right = rStorage.left + size1.cx / 2 + size2.cx / 2 + field_5E0;
    rStorage.bottom = rStorage.top + m_pFrame->nHeight;

    if (rStorage.left < rClip.left) {
        rStorage.left = rClip.left;
    }

    if (rStorage.top < rClip.top) {
        rStorage.top = rClip.top;
    }

    if (rStorage.right >= rClip.right) {
        rStorage.right = rClip.right;
    }

    if (rStorage.bottom >= rClip.bottom) {
        rStorage.bottom = rClip.bottom;
    }

    do {
        HRESULT hr = g_pChitin->cVideo.cVidBlitter.BltFast(g_pChitin->GetCurrentVideoMode()->pSurfaces[nTo],
            0,
            0,
            g_pChitin->GetCurrentVideoMode()->pSurfaces[nFrom],
            &rStorage,
            DDBLTFAST_WAIT);
        g_pChitin->GetCurrentVideoMode()->CheckResults(hr);
        if (hr != DDERR_SURFACELOST && hr != DDERR_WASSTILLDRAWING) {
            break;
        }
    } while (!g_pChitin->field_1932);

    pRes->Release();
    m_pFrame = NULL;
}

// 0x599360
void CInfToolTip::StoreBackground(INT x, INT y, const CRect& rClip, CRect& rStorage, BOOLEAN bNumbered)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\InfCursor.cpp
    // __LINE__: 1560
    UTIL_ASSERT(pRes != NULL);

    m_nCurrentSequence = 0;
    m_nCurrentFrame = 0;

    if (pRes->Demand() == NULL) {
        rStorage.SetRect(0, 0, 0, 0);
        return;
    }

    // NOTE: Static dispatch.
    if (!GetFrame()) {
        pRes->Release();
        return;
    }

    CSize size2;
    GetFrameSize(2, field_5DC, size2, TRUE);

    CSize size1;
    GetFrameSize(1, field_5DA, size1, TRUE);

    field_5E0 = field_5DE;

    // Both exe overloads halve BOTH frame widths once and reuse the sum:
    // 5-arg: sar ecx,1 0x59943C / sar edx,1 0x59943E / add edx,ecx
    // 0x599442 -> middle term sub ecx,edx 0x599459, right term add eax,edx
    // 0x5994BC.  7-arg twin: sar 0x5991ab/0x5991ad, add ecx,edx 0x5991af,
    // middle term 0x5991da+0x5991e0.
    rStorage.left = max(min(max(x - field_5DE / 2 - size1.cx / 2, rClip.left),
                            rClip.right - field_5DE - size1.cx / 2
                                - size2.cx / 2),
        rClip.left);
    rStorage.top = max(min(max(y - m_pFrame->nCenterY, rClip.top),
                           rClip.bottom - m_pFrame->nHeight),
        rClip.top);
    rStorage.right = rStorage.left + size1.cx / 2 + size2.cx / 2 + field_5E0;
    rStorage.bottom = rStorage.top + m_pFrame->nHeight;

    if (rStorage.left < rClip.left) {
        rStorage.left = rClip.left;
    }

    if (rStorage.top < rClip.top) {
        rStorage.top = rClip.top;
    }

    if (rStorage.right >= rClip.right) {
        rStorage.right = rClip.right;
    }

    if (rStorage.bottom >= rClip.bottom) {
        rStorage.bottom = rClip.bottom;
    }

    pRes->Release();
    m_pFrame = NULL;
}
