#include "CProjectile850F9C.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CParticle.h"
#include "CUtil.h"
#include "render/smooth_motion.h"

// 0x57CAC0
CProjectile850F9C::CProjectile850F9C(const CString& sAnimation, const CString& sSound, BYTE nLoops, BYTE nDelay, const IcewindCVisualEffect& visualEffect)
{
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    field_326 = 0;
    field_32A = 0;
    field_32B = 0;

    m_glow.SetResRef(CResRef(sAnimation), FALSE, TRUE, TRUE);
    m_glow.FrameSet(0);

    m_sound.Stop();
    m_sound.SetResRef(CResRef(sSound), TRUE, TRUE);
    if (m_sound.m_nLooping == 0) {
        m_sound.SetFireForget(TRUE);
    }
    m_sound.SetChannel(4, reinterpret_cast<DWORD_PTR>(m_pArea));
    m_fireSoundRef = sSound;

    m_nLoops = nLoops;
    if (m_nLoops > m_glow.GetSequenceLength(2, FALSE)) {
        m_glow.SequenceSet(0);
        m_nLoops -= m_glow.GetSequenceLength(2, FALSE);
    } else {
        m_glow.SequenceSet(2);
        m_nLoops = 0;
    }

    m_nDelay = nDelay;
    m_bHasHeight = TRUE;
    m_visualEffect = visualEffect;
}

// 0x57CE80
CProjectile850F9C::~CProjectile850F9C()
{
}

// 0x57CEE0
void CProjectile850F9C::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // NOTE: As in CProjectileSingleTarget::AIUpdate, the time stop caster is
    // compared with the projectile's own id.
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_nDelay > 0) {
        m_nDelay--;
        return;
    }

    if (m_nLoops > 0) {
        m_nLoops--;
        if (m_glow.IsEndOfSequence(FALSE)) {
            m_glow.SequenceSet(1);
            m_glow.FrameSet(0);
        } else {
            m_glow.FrameAdvance();
        }
    } else {
        if (m_glow.m_nCurrentSequence != 2) {
            m_glow.SequenceSet(2);
            m_glow.FrameSet(0);
        } else {
            if (m_glow.IsEndOfSequence(FALSE)) {
                OnArrival();
                return;
            }

            m_glow.FrameAdvance();
        }
    }

    m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
}

// 0x57CFB0
void CProjectile850F9C::Render(CGameArea* pArea, CVidMode* pVidMode, int a3)
{
    // DEVIATION: Smooth Motion, drawn where it glides.
    const auto [m_pos, m_posZ] = render::smooth_motion::Drawn(*this);
    (void)pArea;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\IcewindCProjectiles.cpp
    // __LINE__: 821
    UTIL_ASSERT(pVidMode != NULL);

    // Hidden while the caster's delay counts down (AIUpdate decrements it).
    if (m_nDelay > 0) {
        return;
    }

    if (!m_pArea->m_visibility.IsTileVisible(m_pArea->m_visibility.PointToTile(m_pos))) {
        return;
    }

    CInfinity* pInfinity = &(m_pArea->m_cInfinity);

    CRect rView;
    rView.left = pInfinity->nCurrentX;
    rView.top = pInfinity->nCurrentY;
    rView.right = pInfinity->rViewPort.right - pInfinity->rViewPort.left + rView.left;
    rView.bottom = pInfinity->rViewPort.bottom - pInfinity->rViewPort.top + rView.top;

    CPoint ptPos;
    ptPos.x = m_pos.x;
    ptPos.y = m_pArea->GetHeightOffset(m_pos, m_listType) + m_pos.y - m_posZ;

    CPoint ptReference;
    CSize frameSize;
    m_glow.GetCurrentCenterPoint(ptReference, FALSE);
    m_glow.GetCurrentFrameSize(frameSize, FALSE);

    CRect rFx(0, 0, frameSize.cx, frameSize.cy);

    CRect rBounds;
    rBounds.left = ptPos.x - ptReference.x;
    rBounds.top = ptPos.y - ptReference.y;
    rBounds.right = rFx.right - rFx.left + rBounds.left;
    rBounds.bottom = rFx.bottom - rFx.top + rBounds.top;

    CRect rVisible;
    rVisible.IntersectRect(rBounds, rView);
    if (rVisible.IsRectEmpty()) {
        return;
    }

    // NOTE: The original picks the FX-prep flag from the visual-effect
    // descriptor: COPYFROMBACK when it carries flags, CLEARFILL otherwise.
    DWORD dwFlags = m_visualEffect.m_dwFlags != 0 ? CInfinity::FXPREP_COPYFROMBACK : CInfinity::FXPREP_CLEARFILL;

    pInfinity->FXPrep(rFx, dwFlags, a3, ptPos, ptReference);
    if (!pInfinity->FXLock(rFx, dwFlags)) {
        return;
    }

    pInfinity->FXRender(&m_glow,
        ptReference.x,
        ptReference.y,
        m_visualEffect.m_dwFlags,
        m_visualEffect.m_nTransValue);

    pInfinity->FXRenderClippingPolys(ptPos.x, ptPos.y, 0, ptReference, rBounds, FALSE, dwFlags);
    pInfinity->FXUnlock(dwFlags, NULL, CPoint(0, 0));
    pInfinity->FXBltFrom(a3, rFx, ptPos.x, ptPos.y, ptReference.x, ptReference.y, m_visualEffect.m_dwFlags | 1);
}

// 0x57D230
void CProjectile850F9C::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    (void)targetPos;
    (void)nType;

    m_sourceId = source;
    m_targetId = target;
    m_pArea = pArea;

    CGameObject* pTarget;

    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(target,
        CGameObjectArray::THREAD_ASYNCH,
        &pTarget,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        // NOTE: The original returns without deleting the projectile.
        return;
    }

    CPoint ptTarget = pTarget->GetPos();

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    CPoint ptStart;
    GetSourcePosition(m_sourceId, ptStart, TRUE);

    m_sound.Play(ptStart.x, ptStart.y, 0, FALSE);

    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id, this, INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        delete this;
        return;
    }

    CGameObject::AddToArea(pArea, ptStart, nHeight, CGameObject::LIST_FRONT);

    m_posExactX = ptStart.x << CParticle::RESOLUTION_INC;
    m_targetPos.x = ptTarget.x;
    m_posExactY = ((ptStart.y << CParticle::RESOLUTION_INC) * 4) / 3;
    m_targetPos.y = ptTarget.y;

    DeliverEffects();
}
