#include "CUIPanel.h"

#include "CBaldurChitin.h"
#include "CBaldurEngine.h"
#include "CInfGame.h"
#include "CUIControlBase.h"
#include "CUIManager.h"
#include "CUtil.h"
#include "CVidInf.h"
#include "CVidPoly.h"
#include "Iwd2eeUi.h"
#include "ScreenLayout.h"
#include "render/chapter_art.h"
#include "render/main_menu.h"
#include "render/portrait_art.h"
#include "render/speaker_portrait.h"
#include "render/ui_art.h"

#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#include "Iwd2eeUi.h"
#endif

// 0x4D2750
CUIPanel::CUIPanel(CUIManager* manager, UI_PANELHEADER* panelInfo)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\ChUI.cpp
    // __LINE__: 286
    UTIL_ASSERT(manager != NULL && panelInfo != NULL);

    m_pImeSuggestionsFont = NULL;
    m_pManager = manager;
    m_nID = panelInfo->nPanelID;

    if (manager->m_bDoubleSize) {
        m_ptOrigin.x = panelInfo->x * 2;
        m_ptOrigin.y = panelInfo->y * 2;
        m_ptBaseOrigin.x = panelInfo->x * 2;
        m_ptBaseOrigin.y = panelInfo->y * 2;
        m_size.cx = panelInfo->nWidth * 2;
        m_size.cy = panelInfo->nHeight * 2;
    } else {
        m_ptOrigin.x = panelInfo->x;
        m_ptOrigin.y = panelInfo->y;
        m_ptBaseOrigin.x = panelInfo->x;
        m_ptBaseOrigin.y = panelInfo->y;
        m_size.cx = panelInfo->nWidth;
        m_size.cy = panelInfo->nHeight;
    }

    m_bActive = TRUE;
    m_bEnabled = TRUE;
    m_wFlags = panelInfo->wFlags;
    m_nRenderCount = 0;
    m_bNeedAsyncUpdate = FALSE;
    m_bNeedMouseMove = FALSE;
    m_bInactiveRender = FALSE;
    field_112 = 0;

    SetRectEmpty(&m_rImeSuggestionsFrame);

    if (panelInfo->nType == 1) {
        m_mosBackground.SetResRef(CResRef(panelInfo->refMosaic), FALSE, TRUE);
        m_mosBackground.m_bDoubleSize = m_pManager->m_bDoubleSize;
    }
}

// 0x4D29A0
void CUIPanel::SetInactiveRender(BOOL bInactiveRender)
{
    m_bInactiveRender = bInactiveRender;

    POSITION pos = m_lControls.GetHeadPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetNext(pos);
        pControl->SetInactiveRender(bInactiveRender);
    }
}

// 0x4D29D0
void CUIPanel::SetEnabled(BOOL bEnabled)
{
    if (m_bEnabled != bEnabled) {
        m_bEnabled = bEnabled;

        // NOTE: Uninline.
        SetActive(bEnabled);

        // NOTE: Uninline.
        SetInactiveRender(bEnabled == FALSE);

        InvalidateRect(NULL);
    }

    if (bEnabled) {
        m_pManager->field_2E = (m_wFlags & 0x1) == 0;
    }
}

// 0x4D2A60
CUIPanel::~CUIPanel()
{
    POSITION pos = m_lControls.GetHeadPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetNext(pos);
        if (pControl != NULL) {
            delete pControl;
        }
    }

    m_lControls.RemoveAll();
}

// 0x4D2AE0
void CUIPanel::AddControl(UI_CONTROL* controlInfo)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\ChUI.cpp
    // __LINE__: 447
    UTIL_ASSERT(controlInfo != NULL);

    CUIControlBase* pControl = CUIControlBase::CreateControl(this, controlInfo);
    if (pControl != NULL) {
        m_lControls.AddTail(pControl);
    }
}

// 0x4D2B20
BOOL CUIPanel::RemoveControl(DWORD nID)
{
    // DEVIATION: the original takes no lock, though the main thread may be
    // drawing the panel (CUIManager::Render holds this one): the flag of a map
    // note is removed on the game thread, from a screen that is shown.
    CSingleLock renderLock(&(m_pManager->field_36), TRUE);

    POSITION pos = m_lControls.GetHeadPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetAt(pos);
        POSITION curr = pos;

        m_lControls.GetNext(pos);

        if (pControl->m_nID == nID) {
            if (m_pManager->m_pFocusedControl == pControl) {
                // NOTE: Uninline.
                m_pManager->KillCapture();
            }

            m_lControls.RemoveAt(curr);

            // NOTE: Not sure what the check is for.
            if (pControl != NULL) {
                delete pControl;
            }

            return TRUE;
        }
    }

    // 0x4d2b44 returns FALSE when no control matches (was TRUE).
    return FALSE;
}

// 0x4D2B90
DWORD CUIPanel::TimerAsynchronousUpdate()
{
    DWORD nID = -1;

    if (m_bActive || m_bInactiveRender) {
        CPoint pt = g_pBaldurChitin->m_ptPointer - m_ptOrigin;

        POSITION pos = m_lControls.GetHeadPosition();
        while (pos != NULL) {
            CUIControlBase* pControl = m_lControls.GetNext(pos);
            // 0x4d2bf0 re-tests the PANEL's m_bActive inside the loop,
            // not pControl->m_bActive (ours read the control byte at
            // 0x817707); an inactive-render panel must not run the
            // active/tooltip branch regardless of control state.
            if (m_bActive
                && (g_pBaldurChitin->GetObjectGame()->GetOptions()->m_nTooltips != INT_MAX || m_pManager->field_76)
                && pControl->IsOver(pt)) {
                pControl->TimerAsynchronousUpdate(TRUE);
                nID = pControl->m_nID;
            } else if (pControl->m_bNeedAsyncUpdate) {
                BOOLEAN bInside = FALSE;
                if (pControl->IsOver(pt)) {
                    bInside = TRUE;
                }
                pControl->TimerAsynchronousUpdate(bInside);
            }
        }
    }

    return nID;
}

// 0x4D2CA0
CUIControlBase* CUIPanel::GetControl(DWORD nID)
{
    POSITION pos = m_lControls.GetHeadPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetNext(pos);
        if (pControl->m_nID == nID) {
            return pControl;
        }
    }

    return NULL;
}

// 0x4D2CC0
BOOL CUIPanel::IsOver(const CPoint& pt)
{
    CRect rect(m_ptOrigin, m_size);
    m_pManager->m_pWarp->NormalizePanelRect(m_nID, rect);
    return rect.PtInRect(pt);
}

// 0x4D2D20
BOOL CUIPanel::sub_4D2D20()
{
    if ((m_wFlags & 0x1) == 0) {
        return FALSE;
    }

    m_wFlags &= ~0x1;
    field_112 = TRUE;
    return TRUE;
}

// 0x4D2D50
BOOL CUIPanel::sub_4D2D50()
{
    if (!field_112) {
        return FALSE;
    }

    m_wFlags |= 0x1;
    field_112 = FALSE;

    return TRUE;
}

// 0x4D2D80
BOOL CUIPanel::OnLButtonDown(const CPoint& pt)
{
    if (!m_bActive) {
        return FALSE;
    }

    POSITION pos = m_lControls.GetTailPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetPrev(pos);
        if (pControl->IsOver(pt - m_ptOrigin)) {
            if (pControl->IsOverPixel(pt - m_ptOrigin)) {
                if (pControl->OnLButtonDown(pt - m_ptOrigin)) {
                    return TRUE;
                }
            }
        }
    }

    return FALSE;
}

// 0x4D2E60
BOOL CUIPanel::OnLButtonDblClk(const CPoint& pt)
{
#ifdef IWD2R_IWD2EE
    if (IWD2EE_SEAM_TEST(0x4D2E60, "IEex_Gui_Patch.lua:561", iwd2ee::DoubleClickIsClick(this))) {
        return OnLButtonDown(pt);
    }
#endif

    if (!m_bActive) {
        return FALSE;
    }

    POSITION pos = m_lControls.GetTailPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetPrev(pos);
        if (pControl->IsOver(pt - m_ptOrigin)) {
            if (pControl->IsOverPixel(pt - m_ptOrigin)) {
                if (pControl->OnLButtonDblClk(pt - m_ptOrigin)) {
                    return TRUE;
                }
            }
        }
    }

    return FALSE;
}

// 0x4D2F40
void CUIPanel::OnMouseMove(const CPoint& pt)
{
    if (!m_bActive) {
        return;
    }

    if (!m_bNeedMouseMove) {
        return;
    }

    POSITION pos = m_lControls.GetTailPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetPrev(pos);
        if (pControl->m_bNeedMouseMove) {
            if (pControl->IsOver(pt - m_ptOrigin)) {
                if (pControl->IsOverPixel(pt - m_ptOrigin)) {
                    pControl->OnMouseMove(pt - m_ptOrigin);
                    return;
                }
            }
        }
    }
}

// 0x4D3020
BOOL CUIPanel::OnRButtonDown(const CPoint& pt)
{
    if (!m_bActive) {
        return FALSE;
    }

    POSITION pos = m_lControls.GetTailPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetPrev(pos);
        if (pControl->IsOver(pt - m_ptOrigin)) {
            if (pControl->IsOverPixel(pt - m_ptOrigin)) {
                if (pControl->OnRButtonDown(pt - m_ptOrigin)) {
                    return TRUE;
                }
            }
        }
    }

    return FALSE;
}

// 0x4D3100
void CUIPanel::Render()
{
    CRect rDirty(0, 0, 0, 0);

    if (!m_bActive && !m_bInactiveRender) {
        return;
    }

    CRect v2 = m_pManager->field_9A;
    v2.OffsetRect(-m_ptOrigin);

    CRect v3;
    v3.IntersectRect(v2, CRect(0, 0, m_size.cx, m_size.cy));

    m_pManager->m_pWarp->NormalizePanelRect(m_nID, v3);

    CRect v4;
    if (m_nRenderCount == 0) {
        v4 = v3;
    } else {
        v4.UnionRect(m_rDirty, v3);
    }

    if (v4.IsRectEmpty()) {
        rDirty.SetRectEmpty();
    } else {
        CRect rTemp = v4;
        rTemp.OffsetRect(m_ptOrigin);
        rDirty = rTemp;
    }

    POSITION pos = m_lControls.GetHeadPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetNext(pos);
        if (pControl->NeedRender()) {
            CRect rControl(m_ptOrigin + pControl->m_ptOrigin, pControl->m_size);
            m_pManager->m_pWarp->NormalizePanelRect(m_nID, rControl);
            if (!rControl.IsRectEmpty()) {
                if (rDirty.IsRectEmpty()) {
                    rDirty = rControl;
                } else {
                    rDirty.UnionRect(rDirty, rControl);
                }
            }
        }
    }

    if (!rDirty.IsRectEmpty()) {
        CRect rMosaic = rDirty;
        rMosaic.OffsetRect(-m_ptOrigin);

        if (m_nRenderCount != 0) {
            CSingleLock lock(&(m_pManager->field_56), FALSE);
            lock.Lock(INFINITE);
            m_nRenderCount--;
            lock.Unlock();
        }

#ifdef IWD2R_IWD2EE
        BYTE nGamma = 0;
        IWD2EE_SEAM(0x4D3435, "IEex_Gui_Patch.lua:960", nGamma = iwd2ee::TakeGamma(*this));
#endif
        // iwd2r: the stone border panels (-5..-2) tile their mosaic over
        // margins wider than it at sizes the original did not have.
        // DEVIATION: our own start screen (render/main_menu.h) has its picture.
        if (!render::main_menu::Draw(*this, rDirty) && !iwd2r::RenderBorderMosaic(m_mosBackground, static_cast<int>(m_nID), CVIDINF_SURFACE_BACK, rDirty, 0x1, FALSE)) {
            m_mosBackground.Render(CVIDINF_SURFACE_BACK,
                m_ptOrigin.x,
                m_ptOrigin.y,
                rMosaic,
                rDirty,
                0x1,
                FALSE);
        }
#ifdef IWD2R_IWD2EE
        IWD2EE_SEAM(0x4D3435, "IEex_Gui_Patch.lua:960", iwd2ee::GiveGamma(*this, nGamma));
#endif
        render::chapter_art::Draw(this, rDirty);
        // DEVIATION: the HD pack's portraits (render/portrait_art.h); nothing
        // without a pack.
        render::portrait_art::Covered(rDirty);
        // DEVIATION: the portrait of who speaks, for mods that bring one
        // (render/speaker_portrait.h).
        render::speaker_portrait::Draw(this, rDirty);

        POSITION pos = m_lControls.GetHeadPosition();
        while (pos != NULL) {
            CUIControlBase* pControl = m_lControls.GetNext(pos);
            CRect rControl(m_ptOrigin + pControl->m_ptOrigin, pControl->m_size);

            CRect rDirtyControl;
            if (rDirtyControl.IntersectRect(rDirty, rControl)) {
                pControl->m_rDirty = rDirtyControl;
                pControl->Render(TRUE);
            }
        }

        if (!m_bEnabled) {
            RenderDither(rDirty);
        }
    }

    if (m_bEnabled) {
        if (!m_rImeSuggestionsFrame.IsRectNull()) {
            CRect r;
            r.IntersectRect(m_rImeSuggestionsFrame, CRect(m_ptOrigin, m_size));
            g_pChitin->cImm.sub_7C3140(m_rImeSuggestionsFrame, r, m_pImeSuggestionsFont, FALSE);
        }
    }
}

// 0x4D3610
void CUIPanel::RenderDither(const CRect& rClip)
{
    if (m_pManager->field_2E) {
        // DEVIATION: an even shade over the HD pack's art (render/ui_art.h).
        if (render::ui_art::Shade(rClip, render::main_menu::Draws(*this))) {
            return;
        }
        if (g_pBaldurChitin->cVideo.Is3dAccelerated()) {
            VERTEX_DESC verts[4];
            verts[0].fX = static_cast<float>(rClip.left);
            verts[0].fY = static_cast<float>(rClip.top);
            verts[0].color.fRed = 0.0f;
            verts[0].color.fGreen = 0.0f;
            verts[0].color.fBlue = 0.0f;
            verts[0].color.fAlpha = 0.5f;
            verts[1].fX = static_cast<float>(rClip.left);
            verts[1].fY = static_cast<float>(rClip.bottom);
            verts[1].color.fRed = 0.0f;
            verts[1].color.fGreen = 0.0f;
            verts[1].color.fBlue = 0.0f;
            verts[1].color.fAlpha = 0.5f;
            verts[2].fX = static_cast<float>(rClip.right);
            verts[2].fY = static_cast<float>(rClip.bottom);
            verts[2].color.fRed = 0.0f;
            verts[2].color.fGreen = 0.0f;
            verts[2].color.fBlue = 0.0f;
            verts[2].color.fAlpha = 0.5f;
            verts[3].fX = static_cast<float>(rClip.right);
            verts[3].fY = static_cast<float>(rClip.top);
            verts[3].color.fRed = 0.0f;
            verts[3].color.fGreen = 0.0f;
            verts[3].color.fBlue = 0.0f;
            verts[3].color.fAlpha = 0.5f;
            CVidMode::RenderQuad(verts, 4);
        } else {
            CVidInf* pVidInf = static_cast<CVidInf*>(g_pBaldurChitin->GetCurrentVideoMode());
            CRect rBack(rClip);
            if (pVidInf->BKLock(rBack)) {
                CVIDPOLY_VERTEX verts[4];
                verts[0].x = static_cast<WORD>(rClip.left);
                verts[0].y = static_cast<WORD>(rClip.top);
                verts[1].x = static_cast<WORD>(rClip.left);
                verts[1].y = static_cast<WORD>(rClip.bottom);
                verts[2].x = static_cast<WORD>(rClip.right);
                verts[2].y = static_cast<WORD>(rClip.bottom);
                verts[3].x = static_cast<WORD>(rClip.right);
                verts[3].y = static_cast<WORD>(rClip.top);

                CVidPoly poly;
                poly.SetPoly(verts, 4);
                pVidInf->BKRenderConvexPoly(&poly,
                    rClip,
                    RGB(0, 0, 0) | (0xFF << 24),
                    0x2,
                    rClip.TopLeft());
                pVidInf->BKUnlock();
            }
        }
    }
}

// 0x4D3810
void CUIPanel::InvalidateRect(const CRect* pRect)
{
    if (m_bActive || m_bInactiveRender) {
        CRect r;
        if (pRect != NULL) {
            r.IntersectRect(pRect, CRect(m_ptOrigin, m_size));
            if (r.IsRectEmpty()) {
                return;
            }
        }

        if (m_nRenderCount == 0) {
            m_rDirty.SetRect(0, 0, 0, 0);
        }

        CSingleLock lock(&(m_pManager->field_56), FALSE);
        lock.Lock(INFINITE);
        m_nRenderCount = CUIManager::RENDER_COUNT;
        lock.Unlock();

        if (pRect != NULL) {
            r.OffsetRect(-m_ptOrigin);
            m_rDirty.UnionRect(m_rDirty, r);
        } else {
            m_rDirty.SetRect(0, 0, m_size.cx, m_size.cy);
        }

        if (m_pManager != NULL) {
            m_pManager->m_pWarp->NormalizePanelRect(m_nID, m_rDirty);
        }
    }
}

// 0x4D3980
void CUIPanel::SetActive(BOOL bActive)
{
    m_bActive = bActive;

    POSITION pos = m_lControls.GetHeadPosition();
    while (pos != NULL) {
        CUIControlBase* pControl = m_lControls.GetNext(pos);
        pControl->SetActive(bActive);
    }
}

// 0x5FF320
void CUIPanel::SetBackgroundResRef(CResRef cNewResRef, BOOL bDoubleSize)
{
    m_mosBackground.SetResRef(cNewResRef, TRUE, TRUE);
    m_mosBackground.m_bDoubleSize = bDoubleSize;
}

// 0x68BFD0
void CUIPanel::OffsetPosFromOriginal(const CPoint& pt)
{
    m_ptOrigin.x = m_ptBaseOrigin.x + pt.x;
    m_ptOrigin.y = m_ptBaseOrigin.y + pt.y;
}
