#include "CUIControlLabel.h"

#include "CBaldurChitin.h"
#include "CUIManager.h"
#include "CUIPanel.h"
#include "CUtil.h"
#include "CVidInf.h"

// 0x84C97C
const WORD CUIControlLabel::TYPE_WORD_WRAP = 0x100;

// 0x4E4000
CUIControlLabel::CUIControlLabel(CUIPanel* pPanel, UI_CONTROL_LABEL* pControlInfo)
    : CUIControlBase(pPanel, &(pControlInfo->base), 1)
{
    STR_RES strRes;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\ChUIControls.cpp
    // __LINE__: 7620
    UTIL_ASSERT(pPanel != NULL && pControlInfo != NULL);

    m_nRenderCount = 0;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\ChUIControls.cpp
    // __LINE__: 7625
    UTIL_ASSERT(pControlInfo->refTextFont[0] != 0);

    m_cVidFont.SetResRef(CResRef(pControlInfo->refTextFont), m_pPanel->m_pManager->m_bDoubleSize, FALSE);

    if ((pControlInfo->nTextFlags & 0x1) != 0) {
        m_cVidFont.SetColor(pControlInfo->nForegroundColor, pControlInfo->nBackgroundColor, FALSE);
    }

    m_nFontHeight = m_cVidFont.GetFontHeight(FALSE);
    m_bNeedAsyncUpdate = FALSE;

    m_nTextFlags = pControlInfo->nTextFlags;
    m_nTextFlags |= 0x100;

    if ((m_nTextFlags & (0x10 | 0x8)) == 0) {
        m_nTextFlags |= 0x4;
    }

    g_pBaldurChitin->GetTlkTable().Fetch(pControlInfo->nText, strRes);

    SHORT nLineHeight = m_cVidFont.GetFontHeight(FALSE);
    if (nLineHeight > m_size.cy) {
        nLineHeight = m_size.cy;
    }

    m_nMaxLines = m_size.cy / nLineHeight;

    m_pText = new CString[m_nMaxLines];

    // __FILE__: C:\Projects\Icewind2\src\Baldur\ChUIControls.cpp
    // __LINE__: 7620
    UTIL_ASSERT(m_pText != NULL);

    // NOTE: Uninline.
    SetText(strRes.szText);
}

// 0x4E42A0
CUIControlLabel::~CUIControlLabel()
{
    if (m_pText != NULL) {
        delete[] m_pText;
    }
}

// 0x4E4330
void CUIControlLabel::InvalidateRect()
{
    if (m_bActive || m_bInactiveRender) {
        CSingleLock lock(&(m_pPanel->m_pManager->field_56), FALSE);
        lock.Lock(INFINITE);

        m_nRenderCount = CUIManager::RENDER_COUNT;

        lock.Unlock();
    }
}

// 0x4E43C0
BOOL CUIControlLabel::NeedRender()
{
    return (m_bActive || m_bInactiveRender) && m_nRenderCount > 0;
}

// 0x4E43E0
BOOL CUIControlLabel::Render(BOOL bForce)
{
    CVidInf* pVidInf = static_cast<CVidInf*>(g_pBaldurChitin->GetCurrentVideoMode());

    if (!m_bActive && !m_bInactiveRender) {
        return FALSE;
    }

    if (m_nRenderCount == 0 && !bForce) {
        return FALSE;
    }

    if (m_nRenderCount != 0) {
        CSingleLock lock(&(m_pPanel->m_pManager->field_56), FALSE);
        lock.Lock(INFINITE);
        m_nRenderCount--;
        lock.Unlock();
    }

    CRect rFrame(m_pPanel->m_ptOrigin + m_ptOrigin, m_size);

    CRect rDirtyFrame;
    rDirtyFrame.IntersectRect(rFrame, m_rDirty);

    if (!pVidInf->BKLock(rDirtyFrame)) {
        return FALSE;
    }

    CPoint pt = rFrame.TopLeft() - rDirtyFrame.TopLeft();

    CRect rClip = rDirtyFrame;
    rClip.OffsetRect(-rDirtyFrame.left, -rDirtyFrame.top);

    m_cVidFont.pRes->Demand();

    SHORT nFontHeight = m_cVidFont.GetFontHeight(TRUE);

    // NOTE: A copy; see CUITextLines.
    CUITextLines cText(m_pText, m_nTextLines);

    if ((m_nTextFlags & 0x20) == 0) {
        if ((m_nTextFlags & 0x80) != 0) {
            pt.y += m_size.cy - nFontHeight * cText.GetCount();
        } else {
            pt.y += m_size.cy / 2 - nFontHeight * cText.GetCount() / 2;
        }
    }

    SHORT nBaseLineHeight = m_cVidFont.GetBaseLineHeight(TRUE);

    // DEVIATION: exe 0x4e45be/0x4e45c0 - with no horizontal flag (0x8/0x10/0x4)
    // set, the exe's `x` is uninitialized: it reloads the dword spilled at
    // 0x4e457d from GetFontHeight's SHORT return (undefined high word; emu
    // x = 0xcccc1234 for GetFontHeight ret 4660) and draws there. We do not
    // reproduce that UB: draw at nFontHeight, the exe's deterministic low word.
    int x = nFontHeight;
    if ((m_nTextFlags & 0x8) != 0) {
        x = pt.x;
    }

    for (SHORT nLine = 0; nLine < cText.GetCount(); nLine++) {
        if ((m_nTextFlags & 0x10) != 0) {
            // FIXME: Calculating string length twice.
            x = pt.x + max(m_size.cx - m_cVidFont.GetStringLength(cText[nLine], TRUE), 0);
        } else if ((m_nTextFlags & 0x4) != 0) {
            // FIXME: Calculating string length twice.
            x = pt.x + max(m_size.cx / 2 - m_cVidFont.GetStringLength(cText[nLine], TRUE) / 2, 0);
        }

        pVidInf->BKTextOut(&m_cVidFont,
            cText[nLine],
            x,
            pt.y + nBaseLineHeight,
            rClip,
            0,
            TRUE);

        pt.y += nFontHeight;
    }

    m_cVidFont.pRes->Release();
    pVidInf->BKUnlock();

    return TRUE;
}

// 0x4E46F0
void CUIControlLabel::SetText(const CString& sString)
{
    BYTE nMaxLines = (m_nTextFlags & 0x100) != 0 ? m_nMaxLines : 1;
    CUITextLines::Split(&m_cVidFont, sString, m_size.cx, nMaxLines, m_pText, m_nTextLines);
    InvalidateRect();
}

// 0x4E4780
void CUIControlLabel::SetForegroundColor(COLORREF rgbColor)
{
    if ((m_nTextFlags & 0x1) != 0) {
        if (m_cVidFont.m_rgbForegroundColor != rgbColor) {
            m_cVidFont.SetColor(rgbColor, m_cVidFont.m_rgbBackgroundColor, FALSE);
            InvalidateRect();
        }
    }
}

// 0x77BC60
CString CUIControlLabel::GetText()
{
    return *m_pText;
}
