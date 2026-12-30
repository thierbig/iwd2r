#include "CProjectileBAM.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CGameChunk.h"
#include "CGameEffect.h"
#include "CGameObject84D624.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CInfinity.h"
#include "CMessage.h"
#include "CParticle.h"
#include "CPathSearch.h"
#include "CUtil.h"
#include "CVisualEffect.h"

#include <math.h>
#include <new>
#include "render/smooth_motion.h"
#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#endif

// 0x52AD60
CProjectileBAM::CProjectileBAM(CResRef resRef)
    : m_palette(CVidPalette::TYPE_RANGE)
{
    field_1CA = 0;
    field_1CE = 0;
    m_speed = 20;
    m_posExactX = 0;
    m_deltaX = 0;
    m_targetPos.x = 0;
    m_driftX = 0;
    m_randomMinX = 0;
    m_randomMaxX = 0;
    m_sourceId = 0;
    m_posExactY = 0;
    m_deltaY = 0;
    m_targetPos.y = 0;
    m_driftY = 0;
    m_randomMinY = 0;
    m_randomMaxY = 0;
    m_targetId = 0;
    m_nStartHeight = 0;
    m_bLimitedLifetime = FALSE;
    m_nLifetime = 0x7FFF;
    m_animation = new CVidCell(resRef, FALSE);
    m_shadow = NULL;
    field_1D4 = 0;
    field_1C6 = 0;
    field_1DE = TRUE;
    field_E6 = 0x20000;
    field_1DA = 0;
    field_29C = 0;
    // NOTE: The original copies the 16 bytes at 0x8A8154, a copy of the
    // visible terrain table's defaults (CGameObject 0x84C514), not
    // DEFAULT_TERRAIN_TABLE: a square with a creature on it (entry 8) is
    // passable to projectiles.
    memcpy(m_terrainTable, CGameObject::DEFAULT_VISIBLE_TERRAIN_TABLE, sizeof(m_terrainTable));
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x52B030
CProjectileBAM::~CProjectileBAM()
{
    if (m_animation != NULL) {
        delete m_animation;
    }

    if (m_shadow != NULL) {
        delete m_shadow;
    }
}

// 0x52B900
void CProjectileBAM::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // NOTE: As in CProjectileSingleTarget::AIUpdate (the same code), the
    // time stop caster is compared with the projectile's own id.
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    m_animation->FrameAdvance();

    if (m_targetPos.x / 16 == m_pos.x / 16 && m_targetPos.y / 12 == m_pos.y / 12) {
        OnArrival();
        return;
    }

    LONG nDistance = (m_targetPos.y - m_pos.y) * (m_targetPos.y - m_pos.y) * 16 / 9
        + (m_targetPos.x - m_pos.x) * (m_targetPos.x - m_pos.x);
    LONG nStep = m_speed + 1;
    if (nDistance <= nStep * nStep) {
        OnArrival();
        return;
    }

    if (m_nStartDistance == 0) {
        OnArrival();
        return;
    }

    if (m_nLifetime-- == 0) {
        RemoveSelf();
        return;
    }

    if (m_targetId != CGameObjectArray::INVALID_INDEX) {
        CGameObject* pTarget;

        BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            RemoveSelf();
            return;
        }

        if (m_pArea != pTarget->GetArea()) {
            LONG nTargetId = m_targetId;
            RemoveSelf();
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nTargetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            return;
        }

        CPoint ptTarget = pTarget->GetPos();

        if (!m_bTrackTargetHeight) {
            SHORT nHeight = static_cast<SHORT>(m_nStartHeight * nDistance / m_nStartDistance);
            m_posZ += nHeight - m_nCurrentHeight;
            m_nCurrentHeight = nHeight;
        } else {
            if (pTarget->GetObjectType() == CGameObject::TYPE_SPRITE) {
                CGameSprite* pSprite;

                do {
                    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
                        CGameObjectArray::THREAD_ASYNCH,
                        reinterpret_cast<CGameObject**>(&pSprite),
                        INFINITE);
                } while (rc == CGameObjectArray::SHARED);

                if (rc == CGameObjectArray::SUCCESS) {
                    CRect rFx;
                    CPoint ptReference;
                    pSprite->GetAnimation()->CalculateFxRect(rFx, ptReference, pSprite->m_posZ);

                    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
                        CGameObjectArray::THREAD_ASYNCH,
                        INFINITE);

                    LONG posZ = m_posZ;
                    if (posZ != (rFx.bottom - rFx.top) >> 1) {
                        // NOTE: The original steps the height towards the
                        // middle of the target and then stores the old height
                        // back (0x578DC2-0x578DDA), so the height never
                        // changes.
                        if (m_nStartHeight < 0) {
                            m_posZ = posZ + 1;
                        } else {
                            m_posZ = posZ - 1;
                        }
                        m_posZ = posZ;
                    }
                }
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);

        UpdateBasedOnTargetPoint(ptTarget.x, ptTarget.y);
    } else {
        UpdateBasedOnTargetPoint(m_targetPos.x, m_targetPos.y);
    }

    if (m_bSparkle) {
        // A puff of sparkles at the projectile.
        CGameObject84D624* pSparkle = new CGameObject84D624(m_nSparkleColour,
            CGameObject84D624::TYPE_SPARKLE,
            CGameObject84D624::EXPLOSION_PUFFS);
        pSparkle->AddToArea(m_pArea, m_pos, m_posZ, CGameObject::LIST_FRONT);
    }

    m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
}

// 0x52B190
void CProjectileBAM::Render(CGameArea* pArea, CVidMode* pVidMode, int a3)
{
    // DEVIATION: Smooth Motion, drawn where it glides.
    const auto [m_pos, m_posZ] = render::smooth_motion::Drawn(*this);
    (void)pArea;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CProjectile.cpp
    // __LINE__: 4190
    UTIL_ASSERT(pVidMode != NULL);

    CRect rBounds(0, 0, 0, 0);
    COLORREF rgbTint = RGB(CVidPalette::NO_TINT, CVidPalette::NO_TINT, CVidPalette::NO_TINT);

    DWORD dwFlags = GetField_E6();
    if (field_1C6) {
        dwFlags |= 0x200;
    }

    if (!m_pArea->m_visibility.IsTileVisible(m_pArea->m_visibility.PointToTile(m_pos))) {
        return;
    }

    CPoint ptGrid(m_pos.x / CPathSearch::GRID_SQUARE_SIZEX, m_pos.y / CPathSearch::GRID_SQUARE_SIZEY);
    if (m_pArea->m_search.GetMobileCost(ptGrid, m_terrainTable, 3, TRUE) == CPathSearch::COST_IMPASSABLE) {
        return;
    }

    if (!field_1DE) {
        return;
    }

    if (field_1BE) {
        dwFlags |= 0x10000;
    }

    if (field_1D4) {
        dwFlags |= 0x4;
    }

    if (field_1D8 > 1) {
        SetSequenceDirection(NULL);
    }

    CInfinity* pInfinity = &(m_pArea->m_cInfinity);

    CRect rView;
    rView.left = pInfinity->nCurrentX;
    rView.top = pInfinity->nCurrentY;
    rView.right = pInfinity->rViewPort.right - pInfinity->rViewPort.left + rView.left;
    rView.bottom = pInfinity->rViewPort.bottom - pInfinity->rViewPort.top + rView.top;

    CRect rFx;
    CPoint ptReference;
    CalculateFxRect(rFx, ptReference, NULL);

    CPoint ptPos;
    LONG nHeight;
    ptPos.x = m_pos.x;
    if (!field_1C6 && !field_1D4) {
        ptPos.y = m_pos.y - m_posZ;
        nHeight = 0;
    } else {
        ptPos.y = m_pos.y;
        nHeight = m_posZ;
    }

    if (field_1C2) {
        ptPos.y += m_pArea->GetHeightOffset(m_pos, m_listType);
    }

    // Mirrored left to right past north, upside down between west and
    // east.
    if (field_1DA > CGameSprite::DIR_N) {
        rBounds.left = ptReference.x - rFx.right + ptPos.x + rFx.left;
    } else {
        rBounds.left = ptPos.x - ptReference.x;
    }

    if (field_1DA > CGameSprite::DIR_W && field_1DA < CGameSprite::DIR_E) {
        if (!field_1C6 && !field_1D4) {
            rBounds.top = rFx.top - rFx.bottom + ptReference.y + ptPos.y;
        } else {
            ptReference.y = rFx.bottom - rFx.top - ptReference.y;
            rBounds.top = ptPos.y - m_posZ - ptReference.y;
        }
        nHeight = -nHeight;
    } else {
        rBounds.top = ptPos.y - ptReference.y;
    }

    rBounds.right = rFx.right - rFx.left + rBounds.left;
    rBounds.bottom = rFx.bottom - rFx.top + rBounds.top;

    if (!rView.IntersectRect(rBounds, rView)) {
        return;
    }

    if (field_1BE || field_1C6) {
        rgbTint = m_pArea->GetTintColor(ptPos, m_listType);
    }

    if (field_1DA > CGameSprite::DIR_N) {
        dwFlags |= CInfinity::MIRROR_FX;
    }

    if (field_1DA > CGameSprite::DIR_W && field_1DA < CGameSprite::DIR_E) {
        dwFlags |= CInfinity::MIRROR_FX_UPDOWN;
    }

    dwFlags |= CInfinity::FXPREP_COPYFROMBACK;

    pInfinity->FXPrep(rFx, dwFlags, a3, ptPos, ptReference);
    if (!pInfinity->FXLock(rFx, dwFlags)) {
        return;
    }

    if (field_1BE) {
        m_animation->SetTintColor(rgbTint);
    }

    if (field_1D4) {
        pInfinity->FXRender(m_shadow, ptReference.x, ptReference.y, dwFlags, 0);
    }

    if (field_29C) {
        field_1E2.GetRes()->Demand();
        m_animation->SetPalette(field_1E2.GetRes()->GetColorTable(),
            field_1E2.GetRes()->GetColorCount(),
            CVidPalette::TYPE_RESOURCE);
        pInfinity->FXRender(m_animation, ptReference.x, ptReference.y - nHeight, dwFlags, 128);
        field_1E2.GetRes()->Release();
    } else {
        pInfinity->FXRender(m_animation, ptReference.x, ptReference.y - nHeight, dwFlags, 128);
    }

    pInfinity->FXRenderClippingPolys(ptPos.x, ptPos.y, 0, ptReference, rBounds, FALSE, dwFlags);
    pInfinity->FXUnlock(dwFlags, NULL, CPoint(0, 0));
    pInfinity->FXBltFrom(a3, rFx, ptPos.x, ptPos.y, ptReference.x, ptReference.y, dwFlags);
}

// 0x52B6B0
void CProjectileBAM::CalculateFxRect(CRect& rFx, CPoint& ptReference, CVidCell* pVidCell)
{
    CPoint ptCenter;
    CPoint ptShadowCenter;
    CSize frameSize;

    if (pVidCell == NULL) {
        pVidCell = m_animation;
    }

    if (!field_1C6) {
        if (!field_1D4) {
            pVidCell->GetCurrentCenterPoint(ptReference, FALSE);
            pVidCell->GetCurrentFrameSize(frameSize, FALSE);
            rFx.SetRect(0, 0, frameSize.cx, frameSize.cy);
        }
    }

    // With a shadow: the frame and the shadow's frame on one reference
    // point, the frame raised by the height.
    if (field_1D4) {
        pVidCell->GetCurrentCenterPoint(ptCenter, FALSE);
        ptCenter.y += m_posZ;
        m_shadow->GetCurrentCenterPoint(ptShadowCenter, FALSE);

        ptReference = ptCenter;
        if (ptReference.x < ptShadowCenter.x) {
            ptReference.x = ptShadowCenter.x;
        }
        if (ptReference.y < ptShadowCenter.y) {
            ptReference.y = ptShadowCenter.y;
        }

        pVidCell->GetCurrentFrameSize(frameSize, FALSE);
        frameSize.cx += ptReference.x - ptCenter.x;
        frameSize.cy += ptReference.y - ptCenter.y;
        rFx.SetRect(0, 0, frameSize.cx, frameSize.cy);

        m_shadow->GetCurrentFrameSize(frameSize, FALSE);
        frameSize.cx += ptReference.x - ptShadowCenter.x;
        frameSize.cy += ptReference.y - ptShadowCenter.y;
        if (frameSize.cx > rFx.right) {
            rFx.right = frameSize.cx;
        }
        if (frameSize.cy > rFx.bottom) {
            rFx.bottom = frameSize.cy;
        }
    }

    // With field_1C6: the frame, flipped upside down between west and
    // east, raised by the height, and the rectangle of field_1CA by
    // field_1CE around the reference point.
    if (field_1C6) {
        pVidCell->GetCurrentCenterPoint(ptCenter, FALSE);
        pVidCell->GetCurrentFrameSize(frameSize, FALSE);
        if (field_1DA > CGameSprite::DIR_W && field_1DA < CGameSprite::DIR_E) {
            ptCenter.y = frameSize.cy - ptCenter.y;
        }
        ptCenter.y += m_posZ;

        ptReference = ptCenter;
        if (ptReference.x < static_cast<LONG>(field_1CA)) {
            ptReference.x = field_1CA;
        }
        if (ptReference.y < static_cast<LONG>(field_1CE)) {
            ptReference.y = field_1CE;
        }

        frameSize.cx += ptReference.x - ptCenter.x;
        frameSize.cy += ptReference.y - ptCenter.y;
        rFx.SetRect(0, 0, frameSize.cx, frameSize.cy);

        LONG nRight = ptReference.x - field_1CA + field_1CA * 2;
        LONG nBottom = ptReference.y - field_1CE + field_1CE * 2;
        if (nRight > rFx.right) {
            rFx.right = nRight;
        }
        if (nBottom > rFx.bottom) {
            rFx.bottom = nBottom;
        }
    }
}

// 0x52C8C0
void CProjectileBAM::SetSequenceDirection(CVidCell* pVidCell)
{
    if (pVidCell == NULL) {
        pVidCell = m_animation;
    }

    if (field_1D8 == 1) {
        return;
    }

    // 0x52c8ea: `cmp word ptr [edi+0x1da], ax` -- a raw 16-bit compare, so
    // a negative m_nDirection whose low word equals field_1DA still hits the
    // early out. field_1DA is SHORT (the exe reads it signed everywhere:
    // 0x52b3ae/0x52b3b5 and siblings), so this is that 16-bit compare.
    if (field_1DA == m_nDirection) {
        return;
    }

    if (field_1D8 == 16) {
        switch (m_nDirection) {
        case 0:
        case 8:
            pVidCell->SequenceSet(0);
            break;
        case 1:
        case 7:
        case 9:
        case 15:
            pVidCell->SequenceSet(1);
            break;
        case 2:
        case 6:
        case 10:
        case 14:
            pVidCell->SequenceSet(2);
            break;
        case 3:
        case 5:
        case 11:
        case 13:
            pVidCell->SequenceSet(3);
            break;
        case 4:
        case 12:
            pVidCell->SequenceSet(4);
            break;
        default:
            // __FILE__/__LINE__ literal per the exe assert arm at
            // 0x52C943-0x52C954 (pushes 0x1342/"FALSE"/file, jmp 0x52C98B
            // into the shared `call 0x780C00`).
            CUtil::UtilAssert(0x1342,
                "C:\\Projects\\Icewind2\\src\\Baldur\\CProjectile.cpp",
                "FALSE", NULL);
            break;
        }
    } else if (field_1D8 == 8) {
        switch ((m_nDirection / 2) * 2) {
        case 0:
        case 8:
            pVidCell->SequenceSet(0);
            break;
        case 2:
        case 6:
        case 10:
        case 14:
            pVidCell->SequenceSet(2);
            break;
        case 4:
        case 12:
            pVidCell->SequenceSet(4);
            break;
        default:
            // __FILE__/__LINE__ literal per the exe assert arm at
            // 0x52C97A-0x52C98B (pushes 0x1365/"FALSE"/file, shared
            // `call 0x780C00`).
            CUtil::UtilAssert(0x1365,
                "C:\\Projects\\Icewind2\\src\\Baldur\\CProjectile.cpp",
                "FALSE", NULL);
            break;
        }
    }

    if (pVidCell == m_animation) {
        field_1DA = m_nDirection;
    }
}

// 0x52C050
void CProjectileBAM::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    CGameObject* pObject;
    BYTE rc;
    BYTE nTargetType;
    CPoint ptTarget;
    CPoint ptReference;
    CRect rFx;

    (void)nHeight;
    (void)nType;

    m_targetId = target;
    m_sourceId = source;
    m_pArea = pArea;

    if (target != CGameObjectArray::INVALID_INDEX) {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(target,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            return;
        }

        nTargetType = pObject->GetObjectType();
        ptTarget = pObject->GetPos();

        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            CGameSprite* pSprite;

            do {
                rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_targetId,
                    CGameObjectArray::THREAD_ASYNCH,
                    reinterpret_cast<CGameObject**>(&pSprite),
                    INFINITE);
            } while (rc == CGameObjectArray::SHARED);

            if (rc == CGameObjectArray::SUCCESS) {
                pSprite->GetAnimation()->CalculateFxRect(rFx, ptReference, pSprite->m_posZ);

                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_targetId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
            } else {
                ptReference.x = 32;
                ptReference.y = 50;
                rFx.left = 0;
                rFx.top = 0;
                rFx.right = 64;
                rFx.bottom = 64;
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        ptTarget = targetPos;
        ptReference.x = 32;
        ptReference.y = 50;
        rFx.left = 0;
        rFx.top = 0;
        rFx.right = 64;
        rFx.bottom = 64;
        nTargetType = CGameObject::TYPE_NONE;
    }

    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        &pObject,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    // NOTE: Inlined DetermineHeight (0x52C27A-0x52C2E3).
    LONG nSourceHeight = DetermineHeight(static_cast<CGameSprite*>(pObject));
    CPoint ptSource = pObject->GetPos();
    BOOL bSourceIsSprite = pObject->GetObjectType() == CGameObject::TYPE_SPRITE;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    CPoint ptLaunch;
    GetSourcePosition(m_sourceId, ptLaunch, TRUE);

    if (bSourceIsSprite) {
        LONG dy = ptTarget.y / CPathSearch::GRID_SQUARE_SIZEY - ptLaunch.y / CPathSearch::GRID_SQUARE_SIZEY;
        LONG dx = ptTarget.x / CPathSearch::GRID_SQUARE_SIZEX - ptLaunch.x / CPathSearch::GRID_SQUARE_SIZEX;
        if (dx * dx + dy * dy <= 2) {
            ptLaunch = ptSource;
        }
    }

    if (strcmp(m_sVisualEffect, "") != 0) {
        // 0x52C3D4-0x52C58B: this function's own copy of the trailing-VEF
        // block (the same source as CProjectileSingleTarget::Fire's
        // 0x5794F1-0x5796A8; the pre-#173 text here cited the SingleTarget
        // range only).
        // NOTE: 0x579519 CVisualEffect::Load; the effect object's class is
        // ported (src/CVisualEffect.cpp:246). Its speed/flags are set through
        // the object-array deny loop below.
        // Load arg5 is the caller's raw targetPos, not ptTarget: 0x52C3DD
        // computes lea ecx,[esp+0x8c] with the frame at E-0x7C -> E+0x10,
        // Fire's own targetPos argument (pushed at 0x52C3E4), even when a
        // target object replaced ptTarget with its GetPos() above. Same
        // family as the msg+0x20/+0x24 stores below. Load keeps the raw
        // point unless it is (-1,-1) (m_ptTargetPos), so ours aimed the
        // trailing effect at the target sprite while the exe aims it at
        // the target point.
        field_182 = CVisualEffect::Load(m_sVisualEffect,
            pArea,
            ptLaunch,
            m_targetId,
            targetPos,
            nSourceHeight);

        // NOTE: The trailing effect is announced to the other players only;
        // its Run is empty (vtable 0x84D328, CMessageProjectileTrailingVFX).
        // Single player queues and drops it (docs/adr/0002-single-player-only.md).
        CString sAreaName;
        pArea->m_resRef.CopyToString(sAreaName);

        CResRef cVisualEffectRes(m_sVisualEffect);
        // The message carries the caller's raw targetPos, not ptTarget: the
        // exe copies Fire's own stack arguments ([esp+0x88]/[esp+0x8c] at
        // 0x52C458, stored to msg+0x20/+0x24 at 0x52C4DD) even when a target
        // object replaced ptTarget with its GetPos() above.
        CMessageProjectileTrailingVFX* pMessage = new CMessageProjectileTrailingVFX(cVisualEffectRes,
            sAreaName,
            ptLaunch,
            targetPos,
            static_cast<SHORT>(nSourceHeight),
            m_id,
            m_targetId);
        g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);

        CVisualEffect* pVisualEffect;

        BYTE rcVisualEffect;
        do {
            rcVisualEffect = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(field_182,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pVisualEffect),
                INFINITE);
        } while (rcVisualEffect == CGameObjectArray::SHARED || rcVisualEffect == CGameObjectArray::DENIED);

        if (rcVisualEffect == CGameObjectArray::SUCCESS) {
            // NOTE: 0x57966E/0x579678: the effect flies at the projectile's
            // speed and carries the render flag bit 0.
            pVisualEffect->m_nSpeed = m_speed;
            pVisualEffect->m_flags |= 1;

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(field_182,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
    }

    m_nStartDistance = (ptTarget.y - ptLaunch.y) * (ptTarget.y - ptLaunch.y) * 16 / 9
        + (ptTarget.x - ptLaunch.x) * (ptTarget.x - ptLaunch.x);

    if (m_bLimitedLifetime) {
        SHORT nDistance = static_cast<SHORT>(static_cast<LONG>(sqrt(static_cast<double>(m_nStartDistance)) + 0.5));
        m_nLifetime = static_cast<SHORT>(nDistance / m_speed + 1);
    }

    SHORT nStartHeight;
    if (nTargetType == CGameObject::TYPE_SPRITE) {
        nStartHeight = static_cast<SHORT>(nSourceHeight - ((rFx.bottom - rFx.top) >> 1));
    } else {
        m_nStartDistance = 1;
        nStartHeight = 0;
    }

    m_nStartHeight = nStartHeight;
    m_nCurrentHeight = nStartHeight;

    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id, this, INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        delete this;
        return;
    }

    CGameObject::AddToArea(pArea, ptLaunch, nSourceHeight, CGameObject::LIST_FRONT);
    // NOTE: Inlined PlaySound.
    PlaySound(m_fireSoundRef, m_loopFireSound, FALSE);

    m_posExactX = ptLaunch.x << CParticle::RESOLUTION_INC;
    m_targetPos.x = ptTarget.x;
    m_posExactY = ((ptLaunch.y << CParticle::RESOLUTION_INC) * 4) / 3;
    m_targetPos.y = ptTarget.y;
    m_nDirection = GetDirection(ptTarget);
}

// 0x52B150
void CProjectileBAM::SetColorRange(USHORT nRange, USHORT nColor)
{
    m_animation->SetPalette(m_palette);
    m_palette.SetRange(nRange, nColor, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
}

// 0x5297D0
DWORD CProjectileBAM::GetField_E6()
{
    return field_E6;
}

// 0x52BD20
void CProjectileBAM::UpdateBasedOnTargetPoint(LONG x, LONG y)
{
    m_nDirection = GetDirection(CPoint(x, y));

    LONG dy = (y * 4) / 3 - (m_pos.y * 4) / 3;
    LONG dx = x - m_pos.x;
    LONG nDistance = static_cast<LONG>(sqrt(static_cast<double>(dx * dx + dy * dy)) + 0.5);

    if (nDistance == 0) {
        m_deltaX = 1;
        m_deltaY = 1;
    } else {
        m_deltaX = dx * (1 << CParticle::RESOLUTION_INC) * m_speed / nDistance;
        m_targetPos.x = x;
        m_deltaY = dy * (1 << CParticle::RESOLUTION_INC) * m_speed / nDistance;
        m_targetPos.y = y;
        m_deltaX += m_driftX;
        m_deltaY += m_driftY;

        LONG nRangeX = m_randomMaxX - m_randomMinX;
        LONG nRangeY = m_randomMaxY - m_randomMinY;
        if (nRangeX > 0) {
            m_deltaX += m_randomMinX + rand() % nRangeX;
        }
        if (nRangeY > 0) {
            m_deltaY += m_randomMinY + rand() % nRangeY;
        }
    }

    m_posExactX += m_deltaX;
    m_posExactY += m_deltaY;

    if (m_driftX < 0) {
        if (-static_cast<LONG>(m_driftDecay) < m_driftX) {
            m_driftX = 0;
        } else {
            m_driftX += m_driftDecay;
        }
    } else if (m_driftX > 0) {
        if (m_driftX < static_cast<LONG>(m_driftDecay)) {
            m_driftX = 0;
        } else {
            m_driftX -= m_driftDecay;
        }
    }

    if (m_driftY < 0) {
        if (-static_cast<LONG>(m_driftDecay) < m_driftY) {
            m_driftY = 0;
        } else {
            m_driftY += m_driftDecay;
        }
    } else if (m_driftY > 0) {
        if (m_driftY < static_cast<LONG>(m_driftDecay)) {
            m_driftY = 0;
        } else {
            m_driftY -= m_driftDecay;
        }
    }

    m_pos.x = m_posExactX >> CParticle::RESOLUTION_INC;
    m_pos.y = ((m_posExactY * 3) / 4) >> CParticle::RESOLUTION_INC;

    if (field_182 != CGameObjectArray::INVALID_INDEX) {
        CGameObject* pObject;

        BYTE rc;
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(field_182,
                CGameObjectArray::THREAD_ASYNCH,
                &pObject,
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            pObject->m_posZ = m_posZ;

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(field_182,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
    }
}

// 0x52D430
BOOL CProjectileExploding::AreaEffect(BOOLEAN bForce)
{
    CTypedPtrList<CPtrList, LONG*> targets;
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    BOOL bHit = FALSE;
    BOOL bResult;

    if (m_bPreScan == 0) {
        // No pre-scan: the original reports success and fires unconditionally.
        bResult = TRUE;
        bHit = TRUE;
    } else {
        m_pArea->GetAllInRange(m_posVertList,
            m_pos,
            m_targetType,
            m_preCheckRange,
            m_terrainTable,
            targets,
            TRUE,
            m_bCheckNonSprites);

        m_pArea->GetAllInRangeBack(m_pos,
            m_targetType,
            m_preCheckRange,
            m_terrainTable,
            targets,
            TRUE,
            FALSE,
            m_bCheckNonSprites);

        bResult = targets.GetCount() != 0;
        if (!bResult) {
            return bResult;
        }
    }

    targets.RemoveAll();

    m_pArea->GetAllInRange(m_posVertList,
        m_pos,
        m_targetType,
        m_strikeRange,
        m_terrainTable,
        targets,
        TRUE,
        m_bCheckNonSprites);

    m_pArea->GetAllInRangeBack(m_pos,
        m_targetType,
        m_strikeRange,
        m_terrainTable,
        targets,
        TRUE,
        FALSE,
        m_bCheckNonSprites);

    POSITION pos = targets.GetHeadPosition();
    while (pos != NULL) {
        LONG nTargetId = static_cast<LONG>(reinterpret_cast<INT_PTR>(targets.GetNext(pos)));

        CGameObject* pObject;

        BYTE rc = pGame->GetObjectArray()->GetShare(nTargetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            return bResult;
        }

        if ((pObject->GetObjectType() & CGameObject::TYPE_AIBASE) == 0) {
            pGame->GetObjectArray()->ReleaseShare(nTargetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            continue;
        }

        CPoint ptTarget;
        if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
            ptTarget = static_cast<CGameSprite*>(pObject)->m_posOld;
        } else {
            ptTarget = pObject->GetPos();
        }

        BOOL bFire;
        if (bForce == FALSE) {
            bFire = TRUE;
        } else {
            LONG nDY = ptTarget.y - m_pos.y;
            LONG nDX = ptTarget.x - m_pos.x;
            if (((nDY * nDY * 0x10) / 9 + nDX * nDX) < (m_strikeRange * m_strikeRange)) {
                bFire = TRUE;
            } else {
                bFire = m_pArea->CheckLOS(m_pos, ptTarget, m_terrainTable, FALSE);
            }
        }

        if (bFire) {
            if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
                static_cast<CGameSprite*>(pObject)->m_posOld = pObject->GetPos();
            }

            bHit = TRUE;

#ifdef IWD2R_IWD2EE
            IWD2EE_SEAM(0x52D6CD, "IEex_Projectile_State.lua:67", iwd2ee::ProjectileCaller(0x52D6D2, nullptr, this));
#endif
            CProjectile* pChild = DecodeProjectile(static_cast<WORD>(m_childProjectileType + 1), NULL, 0);
            pChild->m_nSpellLevel = m_nSpellLevel;
            pChild->m_sourceRes = m_sourceRes;
            pChild->m_fireSoundRef = CResRef("");

            for (POSITION posEffect = m_effectList.GetHeadPosition(); posEffect != NULL;) {
                CGameEffect* pEffect = m_effectList.GetNext(posEffect);
                CGameEffect* pCopy = pEffect->Copy();
                pCopy->m_projectileType = pChild->m_projectileType;

#ifdef IWD2R_IWD2EE
                IWD2EE_SEAM(0x52D745, "IEex_Projectile_Patch.lua:85", iwd2ee::OnAddEffectToProjectile(pChild, pCopy));
#endif
                pChild->m_effectList.AddTail(pCopy);
            }

            CPoint ptFire = pObject->GetPos();
            pChild->Fire(m_pArea, m_id, nTargetId, ptFire, 0x32, 0);
        }

        // NOTE: The original releases m_callBackProjectile here, not the
        // target it just shared, so the target's share leaks and an id that
        // was never shared is released (an original defect, kept).
        pGame->GetObjectArray()->ReleaseShare(m_callBackProjectile,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    if (bHit) {
        Explode();
    }

    return bResult;
}

// 0x78E730 (COMDAT-folded empty body: the same ret as the other empty
// virtuals; the exploding intermediate never does anything on Explode).
void CProjectileExploding::Explode()
{
}

// 0x52CF80
void CProjectileExploding::Render(CGameArea* pArea, CVidMode* pVidMode, int a3)
{
    // DEVIATION: Smooth Motion, drawn where it glides.
    const auto [m_pos, m_posZ] = render::smooth_motion::Drawn(*this);
    CProjectileBAM::Render(pArea, pVidMode, a3);

    if (m_nState == 0 || m_bExplodeCell1Active == 0) {
        return;
    }

    CRect rBounds(0, 0, 0, 0);
    COLORREF rgbTint = RGB(CVidPalette::NO_TINT, CVidPalette::NO_TINT, CVidPalette::NO_TINT);

    DWORD dwFlags = GetField_E6();

    // NOTE: The tile index is PointToTile inlined; the exe's 16-bit imul
    // truncates the row*width product, which the casts reproduce.
    SHORT nTile = static_cast<SHORT>(static_cast<SHORT>(m_pos.y / CVisibilityMap::SQUARE_SIZEY)
        * m_pArea->m_visibility.m_nWidth
        + m_pos.x / CVisibilityMap::SQUARE_SIZEX);
    if (!m_pArea->m_visibility.IsTileVisible(nTile)) {
        return;
    }

    CPoint ptGrid(m_pos.x / CPathSearch::GRID_SQUARE_SIZEX, m_pos.y / CPathSearch::GRID_SQUARE_SIZEY);
    if (m_pArea->m_search.GetMobileCost(ptGrid, m_terrainTable, 3, TRUE) == CPathSearch::COST_IMPASSABLE) {
        return;
    }

    if (field_1C6) {
        dwFlags |= 0x200;
    }

    if (field_1BE) {
        dwFlags |= 0x10000;
    }

    if (m_bExplodeCell2Active) {
        dwFlags |= 0x4;
    }

    CInfinity* pInfinity = &(m_pArea->m_cInfinity);

    CRect rView;
    rView.left = pInfinity->nCurrentX;
    rView.top = pInfinity->nCurrentY;
    rView.right = pInfinity->rViewPort.right - pInfinity->rViewPort.left + rView.left;
    rView.bottom = pInfinity->rViewPort.bottom - pInfinity->rViewPort.top + rView.top;

    CRect rFx;
    CPoint ptReference;
    CalculateFxRect(rFx, ptReference, NULL);

    CPoint ptPos;
    LONG nHeight;
    ptPos.x = m_pos.x;
    if ((!field_1C6 || g_pChitin->cVideo.m_bIs3dAccelerated) && m_bExplodeCell2Active == 0) {
        ptPos.y = m_pos.y - m_posZ;
        nHeight = 0;
    } else {
        ptPos.y = m_pos.y;
        nHeight = m_posZ;
    }

    if (field_1C2) {
        ptPos.y += m_pArea->GetHeightOffset(m_pos, m_listType);
    }

    // Mirrored left to right past north, upside down between west and
    // east.
    if (field_1DA > CGameSprite::DIR_N) {
        rBounds.left = ptReference.x - rFx.right + ptPos.x + rFx.left;
    } else {
        rBounds.left = ptPos.x - ptReference.x;
    }

    if (field_1DA > CGameSprite::DIR_W && field_1DA < CGameSprite::DIR_E) {
        // NOTE: The W..E arm repeats the exploding z-condition above
        // instead of the base's !field_1C6 && !field_1D4.
        if ((!field_1C6 || g_pChitin->cVideo.m_bIs3dAccelerated) && m_bExplodeCell2Active == 0) {
            rBounds.top = rFx.top - rFx.bottom + ptReference.y + ptPos.y;
        } else {
            ptReference.y = rFx.bottom - rFx.top - ptReference.y;
            rBounds.top = ptPos.y - m_posZ - ptReference.y;
        }
        nHeight = -nHeight;
    } else {
        rBounds.top = ptPos.y - ptReference.y;
    }

    rBounds.right = rFx.right - rFx.left + rBounds.left;
    rBounds.bottom = rFx.bottom - rFx.top + rBounds.top;

    if (!rView.IntersectRect(rBounds, rView)) {
        return;
    }

    if (field_1BE || field_1C6) {
        rgbTint = m_pArea->GetTintColor(ptPos, m_listType);
    }

    if (field_1DA > CGameSprite::DIR_N) {
        dwFlags |= CInfinity::MIRROR_FX;
    }

    if (field_1DA > CGameSprite::DIR_W && field_1DA < CGameSprite::DIR_E) {
        dwFlags |= CInfinity::MIRROR_FX_UPDOWN;
    }

    // NOTE: COPYFROMBACK is folded into the preparation flags only; the
    // lock/render/unlock/blit calls keep the plain render flags.
    pInfinity->FXPrep(rFx, CInfinity::FXPREP_COPYFROMBACK | dwFlags, a3, ptPos, ptReference);
    if (!pInfinity->FXLock(rFx, dwFlags)) {
        return;
    }

    if (field_1BE) {
        m_explodeCell1.SetTintColor(rgbTint);
    }

    if (m_bExplodeCell2Active) {
        pInfinity->FXRender(&m_explodeCell2, ptReference.x, ptReference.y, dwFlags, 0);
    }

    pInfinity->FXRender(&m_explodeCell1, ptReference.x, ptReference.y - nHeight, dwFlags, 128);

    pInfinity->FXRenderClippingPolys(ptPos.x, ptPos.y, 0, ptReference, rBounds, FALSE, dwFlags);
    pInfinity->FXUnlock(dwFlags, NULL, CPoint(0, 0));
    pInfinity->FXBltFrom(a3, rFx, ptPos.x, ptPos.y, ptReference.x, ptReference.y, dwFlags);
}

// 0x52D7F0
void CProjectileExploding::OnArrival()
{
    CProjectile* pProjectile;
    BYTE rc;

    if (m_callBackProjectile != CGameObjectArray::INVALID_INDEX) {
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_callBackProjectile,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pProjectile),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc != CGameObjectArray::SUCCESS) {
            return;
        }

        pProjectile->CallBack();

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_callBackProjectile,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    m_nState = 1;
    field_1DE = FALSE;

    // NOTE: Inlined PlaySound.
    PlaySound(m_arrivalSoundRef, m_loopArrivalSound, TRUE);
}

// 0x52D9F0
void CProjectileExploding::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    CGameObject* pObject;
    BYTE rc;
    LONG nDeltaX;
    LONG nDeltaY;

    (void)nHeight;
    (void)nType;

    m_targetId = target;
    m_sourceId = source;
    m_pArea = pArea;

    // 0x52DA35-0x52DA5E: unlike the base's Fire, the source share spins on
    // SHARED and DENIED before giving up.
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    CPoint pt;
    GetSourcePosition(m_sourceId, pt, TRUE);

    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id, this, INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        // 0x52DA9E-0x52DACA: the original deletes itself first and reads
        // m_sourceId back off the freed object for the release; the
        // save-first spelling reads the same field before the delete.
        LONG nSavedSourceId = m_sourceId;
        delete this;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nSavedSourceId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    // NOTE: Inlined DetermineHeight (0x52DAE3-0x52DB47).
    LONG nLaunchZ = DetermineHeight(static_cast<CGameSprite*>(pObject));

    CGameObject::AddToArea(pArea, pt, nLaunchZ, CGameObject::LIST_FRONT);

    // NOTE: Inlined PlaySound.
    PlaySound(m_fireSoundRef, m_loopFireSound, FALSE);

    m_pos = pt;
    m_targetPos = targetPos;
    m_posExactX = pt.x << CParticle::RESOLUTION_INC;
    m_posExactY = ((pt.y << CParticle::RESOLUTION_INC) * 4) / 3;

    nDeltaX = m_targetPos.x - m_pos.x;
    nDeltaY = (m_targetPos.y * 4) / 3 - (m_pos.y * 4) / 3;

    // 0x52DBA0-0x52DBE2: the straight-line distance; CUtil_Hypotenuse's
    // result takes the +0.5 before __ftol truncates (the rounding the
    // spray's own Fire omits).
    LONG nDist = static_cast<LONG>(sqrt(static_cast<double>(nDeltaX * nDeltaX + nDeltaY * nDeltaY)) + 0.5);
    if (nDist == 0) {
        OnArrival();
    } else {
        m_deltaX = nDeltaX * (1 << CParticle::RESOLUTION_INC) * m_speed / nDist;
        m_deltaY = nDeltaY * (1 << CParticle::RESOLUTION_INC) * m_speed / nDist;

        // 0x52DD23-0x52DD4D: aim through the static two-point GetDirection
        // with both points' y rescaled by *4/3 (the exe's signed /3).
        CPoint scaledStart(m_pos.x, (m_pos.y * 4) / 3);
        CPoint scaledTarget(m_targetPos.x, (m_targetPos.y * 4) / 3);
        m_nDirection = CGameSprite::GetDirection(scaledStart, scaledTarget);
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// 0x52DD60
void CProjectileExploding::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // NOTE: As in CProjectileSingleTarget::AIUpdate (the same code), the
    // time stop caster is compared with the projectile's own id.
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_nState == 0) {
        m_animation->FrameAdvance();

        LONG nDistance = (m_targetPos.y - m_pos.y) * (m_targetPos.y - m_pos.y) * 16 / 9
            + (m_targetPos.x - m_pos.x) * (m_targetPos.x - m_pos.x);
        LONG nStep = m_speed + 1;
        if (nDistance <= nStep * nStep) {
            OnArrival();
            return;
        }

        UpdateBasedOnTargetPoint(m_targetPos.x, m_targetPos.y);

        if (m_bSparkle) {
            // A puff of sparkles at the projectile.
            CGameObject84D624* pSparkle = new CGameObject84D624(m_nSparkleColour,
                CGameObject84D624::TYPE_SPARKLE,
                CGameObject84D624::EXPLOSION_PUFFS);
            pSparkle->AddToArea(m_pArea, m_pos, m_posZ, CGameObject::LIST_FRONT);
        }

        m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
        return;
    }

    if (m_bExplodeCell1Active) {
        m_explodeCell1.FrameAdvance();
    }

    if (m_bExplodeCell2Active) {
        m_explodeCell2.FrameAdvance();
    }

    if (m_lingerCountdown != 0) {
        m_lingerCountdown--;
        return;
    }

    m_lingerCountdown = m_lingerPeriod;

    if (AreaEffect(FALSE)) {
        m_strikesLeft--;
    }

    if (m_strikesLeft < 1) {
        RemoveFromArea();
        BYTE rc = pGame->GetObjectArray()->Delete(m_id, CGameObjectArray::THREAD_ASYNCH, NULL, INFINITE);
        if (rc == CGameObjectArray::SUCCESS) {
            delete this;
        }
        return;
    }

    if (m_bBurstPending == 0) {
        return;
    }

    BYTE colorRangeValues[7];
    switch (m_burstType) {
    case 0:
        memset(colorRangeValues, 0x43, sizeof(colorRangeValues));
        m_bBurstPending = 0;
        break;
    case 1:
        memset(colorRangeValues, 0x35, sizeof(colorRangeValues));
        m_bBurstPending = 0;
        break;
    case 2:
        memset(colorRangeValues, 0x31, sizeof(colorRangeValues));
        m_bBurstPending = 0;
        break;
    case 3:
        memset(colorRangeValues, 0x47, sizeof(colorRangeValues));
        m_bBurstPending = 0;
        break;
    case 4:
        memset(colorRangeValues, 0x42, sizeof(colorRangeValues));
        m_bBurstPending = 0;
        break;
    case 5:
        memset(colorRangeValues, 0x41, sizeof(colorRangeValues));
        m_bBurstPending = 0;
        break;
    case 0xFF:
        m_bBurstPending = 0;
        return;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\CProjectile.cpp
        // __LINE__: 5675
        UTIL_ASSERT(FALSE);
        break;
    }

    // The wall mode is the global at 0x85bd6d, which the fork names
    // CGameTemporal::COLLISION_DESTROY; ours has no such constant.
    new CGameObject85BFE8(m_burstType, colorRangeValues, m_pArea, m_pos,
        m_strikeRange, static_cast<BYTE>(m_speed), 1,
        static_cast<USHORT>(m_lingerPeriod * m_strikesLeft));
}

// 0x52E160
void CProjectileSparkleExplosion::Explode()
{
    WORD nChildType;
    switch (m_nSparkleColour) {
    case 1:
    case 9:
    case 10:
        nChildType = 0xC4;
        break;
    case 2:
        nChildType = 0xC5;
        break;
    case 3:
    case 11:
        nChildType = 0xC8;
        break;
    case 4:
        nChildType = 0xC6;
        break;
    case 5:
        nChildType = 0xC7;
        break;
    case 6:
        nChildType = 0xC9;
        break;
    case 7:
    case 8:
        nChildType = 0xCA;
        break;
    case 12:
        nChildType = 0xCB;
        break;
    default:
        return;
    }

    CProjectile* pChild = DecodeProjectile(nChildType, NULL, 0);
    if (pChild != NULL) {
        pChild->Fire(m_pArea, m_sourceId, m_targetId, m_targetPos, 30, m_nSparkleColour);
    }
}

// 0x52E4D0
void CProjectileExplodingWeapon::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    CString sEmpty;

    if (m_nState == 0) {
        m_animation->FrameAdvance();

        LONG nDY = m_targetPos.y - m_pos.y;
        LONG nDX = m_targetPos.x - m_pos.x;
        LONG nSpeed = m_speed + 1;

        if (((nDY * nDY * 0x10) / 9 + nDX * nDX) > nSpeed * nSpeed) {
            UpdateBasedOnTargetPoint(m_targetPos.x, m_targetPos.y);

            if (++m_trailTick == 1) {
                m_trailTick = 0;

                // Three trail chunks, thrown behind the missile with the
                // same rand() offsets as the original (chunk 1,2,3).
                for (int nChunk = 0; nChunk < 3; nChunk++) {
                    LONG nRandX = rand();
                    LONG nRandY = rand();

                    LONG nDivisor = nChunk == 0 ? m_deltaX * 4 / 3
                                   : nChunk == 1 ? m_deltaX
                                                 : m_deltaX * 2 / 3;
                    LONG nDivisorY = nChunk == 0 ? m_deltaY * 4 / 3
                                    : nChunk == 1 ? m_deltaY
                                                  : m_deltaY * 2 / 3;

                    LONG nX = (m_pos.x - 2 + nRandY % 5) * 0x400 - nDivisor;
                    LONG nY = (m_pos.y - 2 + nRandX % 5) * 0x400 - nDivisorY;

                    new CGameObject85BF7C(0x300,
                        m_trailColorRanges,
                        sEmpty,
                        m_pArea,
                        CPoint(nX, nY),
                        -m_posZ,
                        CPoint(0, 0),
                        0,
                        0,
                        1);
                }
            }

            if (m_bSparkle != 0) {
                CGameObject84D624* pSparkle = new CGameObject84D624(m_nSparkleColour,
                    CGameObject84D624::TYPE_SPARKLE,
                    0x19);
                pSparkle->AddToArea(m_pArea, m_pos, m_posZ, 0);
            }

            m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
        } else {
            OnArrival();
        }
    } else {
        if (m_lingerCountdown == 0) {
            m_lingerCountdown = m_lingerPeriod;

            if (AreaEffect(FALSE)) {
                m_strikesLeft--;
            }

            if (m_strikesLeft < 1) {
                RemoveFromArea();

                BYTE rc = pGame->GetObjectArray()->Delete(m_id,
                    CGameObjectArray::THREAD_ASYNCH,
                    NULL,
                    INFINITE);
                if (rc == CGameObjectArray::SUCCESS) {
                    delete this;
                }

                return;
            }
        }

        m_lingerCountdown--;
    }
}

// 0x52EC80
void CProjectileExplodingFlame::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    CString sEmpty; // the original constructs this before the time-stop gate

    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_nState == 0) {
        m_animation->FrameAdvance();

        LONG nDY = m_targetPos.y - m_pos.y;
        LONG nDX = m_targetPos.x - m_pos.x;
        LONG nSpeed = m_speed + 1;

        if (((nDY * nDY * 0x10) / 9 + nDX * nDX) > nSpeed * nSpeed) {
            // Track the live target while it is in this area; otherwise the
            // missile removes itself (the original's own fallback).
            if (m_targetId == CGameObjectArray::INVALID_INDEX) {
                UpdateBasedOnTargetPoint(m_targetPos.x, m_targetPos.y);
            } else {
                CGameObject* pTarget;

                BYTE rc = pGame->GetObjectArray()->GetShare(m_targetId,
                    CGameObjectArray::THREAD_ASYNCH,
                    &pTarget,
                    INFINITE);
                if (rc != CGameObjectArray::SUCCESS) {
                    RemoveSelf();
                    return;
                }

                if (m_pArea != pTarget->m_pArea) {
                    // The exe loads the id (0x52EDA5) before the RemoveSelf
                    // virtual (0x52EDAA), because RemoveSelf can delete this.
                    LONG nTargetId = m_targetId;

                    RemoveSelf();
                    pGame->GetObjectArray()->ReleaseShare(nTargetId,
                        CGameObjectArray::THREAD_ASYNCH,
                        INFINITE);
                    return;
                }

                CPoint ptTarget = pTarget->GetPos();

                pGame->GetObjectArray()->ReleaseShare(m_targetId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);

                UpdateBasedOnTargetPoint(ptTarget.x, ptTarget.y);
            }

            // The exe (0x52EE2C-0x52EE3E) stores the incremented tick and
            // spawns the trail iff it became 1; the spawn path then resets it
            // to 0 before the first allocation (0x52EE49).
            if (++m_trailTick == 1) {
                m_trailTick = 0;

                for (int nChunk = 0; nChunk < 3; nChunk++) {
                    // The exe's VC6 compiles `new CGameObject85BF7C(...)` as
                    // operator new (0x52EE44/0x52EF15/0x52EFC1), a NULL check
                    // that skips the whole chunk body on failure, THEN the two
                    // rand draws and the ctor call.  clang evaluates ctor
                    // arguments before allocating, which would draw the rands
                    // before the new and even on failure -- observable, so the
                    // exe's order is spelled out (deterministic rand draws,
                    // exe 0x52EE44..0x52F091).
                    CGameObject85BF7C* pTrail =
                        static_cast<CGameObject85BF7C*>(
                            ::operator new(sizeof(CGameObject85BF7C)));
                    if (pTrail != NULL) {
                        LONG nRandX = rand();
                        LONG nRandY = rand();

                        LONG nDivisor = nChunk == 0 ? m_deltaX * 4 / 3
                                       : nChunk == 1 ? m_deltaX
                                                     : m_deltaX * 2 / 3;
                        LONG nDivisorY = nChunk == 0 ? m_deltaY * 4 / 3
                                        : nChunk == 1 ? m_deltaY
                                                      : m_deltaY * 2 / 3;

                        LONG nX = (m_pos.x - 2 + nRandY % 5) * 0x400 - nDivisor;
                        LONG nY = (m_pos.y - 2 + nRandX % 5) * 0x400 - nDivisorY;

                        ::new (static_cast<void*>(pTrail))
                            CGameObject85BF7C(0x300,
                                m_trailColorRanges,
                                sEmpty,
                                m_pArea,
                                CPoint(nX, nY),
                                -m_posZ,
                                CPoint(0, 0),
                                0,
                                0,
                                1);
                    }
                }
            }

            if (m_bSparkle != 0) {
                CGameObject84D624* pSparkle = new CGameObject84D624(m_nSparkleColour,
                    CGameObject84D624::TYPE_SPARKLE,
                    0x19);
                pSparkle->AddToArea(m_pArea, m_pos, m_posZ, 0);
            }

            m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
        } else {
            OnArrival();
        }
    } else {
        if (m_lingerCountdown == 0) {
            m_lingerCountdown = m_lingerPeriod;

            if (AreaEffect(FALSE)) {
                m_strikesLeft--;
            }

            if (m_strikesLeft < 1) {
                RemoveFromArea();

                BYTE rc = pGame->GetObjectArray()->Delete(m_id,
                    CGameObjectArray::THREAD_ASYNCH,
                    NULL,
                    INFINITE);
                if (rc == CGameObjectArray::SUCCESS) {
                    delete this;
                }

                return;
            }
        }

        m_lingerCountdown--;
    }
}

// 0x52F9E0
void CProjectileSkullTrap::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_nState == 0) {
        m_animation->FrameAdvance();

        LONG nDY = m_targetPos.y - m_pos.y;
        LONG nDX = m_targetPos.x - m_pos.x;
        LONG nSpeed = m_speed + 1;

        if (((nDY * nDY * 0x10) / 9 + nDX * nDX) <= nSpeed * nSpeed) {
            OnArrival();
            return;
        }

        UpdateBasedOnTargetPoint(m_targetPos.x, m_targetPos.y);

        if (m_bSparkle != 0) {
            CGameObject84D624* pSparkle = new CGameObject84D624(m_nSparkleColour,
                CGameObject84D624::TYPE_SPARKLE,
                0x19);
            pSparkle->AddToArea(m_pArea, m_pos, m_posZ, 0);
        }

        m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
        return;
    }

    if (m_bExplodeCell1Active != 0) {
        m_explodeCell1.FrameAdvance();
    }

    if (m_bExplodeCell2Active != 0) {
        m_explodeCell2.FrameAdvance();
    }

    if (m_lingerCountdown == 0) {
        if (AreaEffect(FALSE)) {
            m_strikesLeft--;
            m_lingerCountdown = m_lingerPeriod;
        }

        if (m_strikesLeft < 1) {
            RemoveFromArea();

            BYTE rc = pGame->GetObjectArray()->Delete(m_id,
                CGameObjectArray::THREAD_ASYNCH,
                NULL,
                INFINITE);
            if (rc == CGameObjectArray::SUCCESS) {
                delete this;
            }

            return;
        }
    } else {
        m_lingerCountdown--;
    }
}

// -----------------------------------------------------------------------------

// 0x5300E0
CProjectile84DF1C::CProjectile84DF1C()
    : CProjectileBAM(CResRef("SPFIREBL"))
{
    m_animation->SequenceSet(0);
    m_palette.SetRange(0, 67, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);
    field_1DE = FALSE;
    field_1D8 = 16;
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
    m_bLimitedLifetime = TRUE;
}

// -----------------------------------------------------------------------------

// 0x5309C0
CProjectile84E030::CProjectile84E030(WORD nType, CResRef resRef, WORD nCount, WORD nPaletteType)
    : CProjectileBAM(resRef)
{
    m_animation->SequenceSet(0);
    m_nCount = nCount;
    m_nType = nType;
    field_E6 |= 0x8;

    switch (nPaletteType) {
    case 0:
        break;
    case 1:
        m_palette.SetRange(0, 33, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        m_animation->SetPalette(m_palette);
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\CProjectile.cpp
        // __LINE__: 7083
        UTIL_ASSERT(FALSE);
    }

    for (SHORT nIndex = 0; nIndex < static_cast<SHORT>(nCount); nIndex++) {
#ifdef IWD2R_IWD2EE
        IWD2EE_SEAM(0x530AC3, "IEex_Projectile_State.lua:67", iwd2ee::ProjectileCaller(0x530AC8));
#endif
        CProjectile* pProjectile = DecodeProjectile(m_nType + 1, NULL, 0);
        if (nIndex != 0) {
            // Only the first one plays its fire sound.
            pProjectile->m_fireSoundRef = "";
        }
        m_projectiles.AddTail(pProjectile);
    }

    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x530B60
CProjectile84E030::~CProjectile84E030()
{
    // NOTE: The projectiles in the list are not deleted: Fire empties it, and
    // a projectile that is never fired keeps them.
}

// 0x530C90
void CProjectile84E030::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    CGameObject* pObject;
    BYTE rc;

    (void)nHeight;

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(target,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    // NOTE: On failure the original returns without deleting this projectile
    // or the ones in its list.
    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    CPoint ptTarget = pObject->GetPos();

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(target,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(source,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    m_pos = pObject->GetPos();

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(source,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // The velocity along the line of flight in the projectiles' units.
    LONG dx = ptTarget.x - m_pos.x;
    LONG dy = ptTarget.y * 4 / 3 - m_pos.y * 4 / 3;
    LONG nDistance = static_cast<LONG>(sqrt(static_cast<double>(dy * dy + dx * dx)) + 0.5);

    LONG vx;
    LONG vy;
    if (nDistance == 0) {
        vx = 1;
        vy = 1;
    } else {
        vx = dx * (1 << CParticle::RESOLUTION_INC) * m_speed / nDistance;
        vy = dy * (1 << CParticle::RESOLUTION_INC) * m_speed / nDistance;
    }

    LONG nVelocity = static_cast<LONG>(sqrt(static_cast<double>(vy * vy + vx * vx)));

    // NOTE: The original copies the effects and fires each projectile with
    // the same code twice, once for each of a pair.
    auto fireOne = [&](CProjectile* pProjectile) {
        POSITION pos = m_effectList.GetHeadPosition();
        while (pos != NULL) {
            CGameEffect* pEffect = m_effectList.GetNext(pos)->Copy();
            pEffect->m_projectileType = pProjectile->m_projectileType;
#ifdef IWD2R_IWD2EE
            IWD2EE_SEAM(0x530EEE, "IEex_Projectile_Patch.lua:85", iwd2ee::OnAddEffectToProjectile(pProjectile, pEffect));
#endif
            pProjectile->m_effectList.AddTail(pEffect);
        }

        pProjectile->m_speed = static_cast<SHORT>(rand() % 20 + pProjectile->m_speed - 10);
        pProjectile->m_nSpellLevel = m_nSpellLevel;
        pProjectile->m_sourceRes = m_sourceRes;
        pProjectile->Fire(pArea, source, target, targetPos, 0, nType);
    };

    BYTE nPair = 1;
    POSITION pos = m_projectiles.GetHeadPosition();
    while (pos != NULL) {
        CProjectile* pFirst = m_projectiles.GetNext(pos);
        fireOne(pFirst);

        CProjectile* pSecond = NULL;
        if (pos != NULL) {
            pSecond = m_projectiles.GetNext(pos);
            fireOne(pSecond);
        }

        if (pSecond != NULL) {
            // A pair drifts out to either side of the line of flight, each
            // pair further than the one before.
            LONG nDriftX = nPair * vy;
            LONG nDriftY = -(nPair * vx);
            WORD nDecay = static_cast<WORD>(nPair * nVelocity / 40);

            pFirst->m_driftX = nDriftX;
            pFirst->m_driftY = nDriftY;
            pFirst->m_driftDecay = nDecay;
            pFirst->m_bTrackTargetHeight = nDriftX != 0 || nDriftY != 0;

            pSecond->m_driftX = -nDriftX;
            pSecond->m_driftY = -nDriftY;
            pSecond->m_driftDecay = nDecay;
            pSecond->m_bTrackTargetHeight = nDriftX != 0 || nDriftY != 0;

            nPair++;
        } else {
            pFirst->m_driftX = 0;
            pFirst->m_driftY = 0;
            pFirst->m_driftDecay = m_speed;
            pFirst->m_bTrackTargetHeight = FALSE;
        }
    }

    m_projectiles.RemoveAll();

    delete this;
}

// -----------------------------------------------------------------------------

// 0x531120
CProjectile84E0C4::CProjectile84E0C4(WORD nCount, WORD nPaletteType)
    : CProjectile84E030(217, CResRef("SPMAGMIS"), nCount, nPaletteType)
{
    field_1BE = 0;
    field_1C2 = FALSE;
    field_1D4 = 0;
    field_1CA = 10;
    field_1CE = 7;
    field_1C6 = 1;
    field_1D2 = 0x80;
    field_1D8 = 1;
    m_fireSoundRef = "";
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// -----------------------------------------------------------------------------

// 0x532000
CProjectileDagger::CProjectileDagger()
    : CProjectileBAM(CResRef("DAGGER"))
{
    m_animation->SequenceSet(0);
    m_palette.SetRange(5, 27, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_palette.SetRange(4, 30, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);
    field_1BE = TRUE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 2);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x5329A0
void CProjectileSPFLMARR::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    CString sEmpty;

    // The exe (0x5329F8-0x532A0E) stores the incremented tick and spawns the
    // trail iff it became 1; the spawn path then resets it to 0 before the
    // first allocation (0x532A1B).
    if (++m_trailTick == 1) {
        m_trailTick = 0;

        // Three trail chunks, thrown behind the missile with the same
        // rand() offsets as the original (chunk 1,2,3).
        for (int nChunk = 0; nChunk < 3; nChunk++) {
            // The exe's VC6 compiles `new CGameObject85BF7C(...)` as
            // operator new (0x532A22/0x532AF4/0x532B9F), a NULL check
            // that skips the whole chunk body on failure, THEN the two
            // rand draws and the ctor call (0x532AE3/0x532B90/0x532C5E).
            // clang evaluates ctor arguments before allocating, which
            // would draw the rands before the new and even on failure --
            // observable, so the exe's order is spelled out.
            CGameObject85BF7C* pTrail =
                static_cast<CGameObject85BF7C*>(
                    ::operator new(sizeof(CGameObject85BF7C)));
            if (pTrail != NULL) {
                LONG nRandX = rand();
                LONG nRandY = rand();

                LONG nDivisor = nChunk == 0 ? m_deltaX * 4 / 3
                               : nChunk == 1 ? m_deltaX
                                             : m_deltaX * 2 / 3;
                LONG nDivisorY = nChunk == 0 ? m_deltaY * 4 / 3
                                : nChunk == 1 ? m_deltaY
                                              : m_deltaY * 2 / 3;

                LONG nX = (m_pos.x - 2 + nRandY % 5) * 0x400 - nDivisor;
                LONG nY = (m_pos.y - 2 + nRandX % 5) * 0x400 - nDivisorY;

                ::new (static_cast<void*>(pTrail))
                    CGameObject85BF7C(0x301,
                        m_trailColorRanges,
                        sEmpty,
                        m_pArea,
                        CPoint(nX, nY),
                        -m_posZ,
                        CPoint(0, 0),
                        0,
                        0,
                        1);
            }
        }
    }

    CProjectileBAM::AIUpdate();
}

// 0x532CA0
CProjectileSPBRNHND::CProjectileSPBRNHND()
    : CProjectileBAM(CResRef("SPBRNHND"))
{
    m_animation->SequenceSet(0);
    m_palette.SetRange(0, 71, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);
    field_E6 |= 0x8;
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_animationLifetime = 55;
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
    field_174 = 23;
    field_178 = 50;
}

// 0x533A50 -- the exe folds this AIUpdate with CProjectileSprayCell's into
// one body (vtable slots 0x84E6A8 and 0x84E730 both hold the address); ours
// keeps both definitions. The WORD lifetime at +0x2A0 is decremented BEFORE
// the FrameAdvance; the `jg` that skips the teardown is SIGNED, so a wrapped
// lifetime still reaches the removal.
void CProjectileSPBRNHND::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    m_animationLifetime = static_cast<WORD>(m_animationLifetime - 1);
    m_animation->FrameAdvance();

    if (static_cast<SHORT>(m_animationLifetime) > 0) {
        return;
    }

    RemoveFromArea();

    BYTE rc = pGame->GetObjectArray()->Delete(m_id, CGameObjectArray::THREAD_ASYNCH, NULL, INFINITE);
    if (rc == CGameObjectArray::SUCCESS) {
        delete this;
    }
}

// The eight 16-entry SHORT tables at 0x84D6B8 (0x20 bytes each; sine/cosine
// style values scaled by 1000). Only the spray spawner (0x533600, in
// CProjectileSPBRNHND::SpawnSprayCells) and its caller — Fire 0x532F00's
// polygon arms (first read at 0x53320C) — read them.
static const SHORT s_sprayDirections[8][16] = {
    { -1000, -924, -707, -383, 0, 383, 707, 924, 1000, 924, 707, 383, 0, -383, -707, -924 },
    { 0, -383, -707, -924, -1000, -924, -707, -383, 0, 383, 707, 924, 1000, 924, 707, 383 },
    { 0, -383, -707, -924, -1000, -924, -707, -383, 0, 383, 707, 924, 1000, 924, 707, 383 },
    { 1000, 924, 707, 383, 0, -383, -707, -924, -1000, -924, -707, -383, 0, 383, 707, 924 },
    { 1000, 924, 707, 383, 0, -383, -707, -924, -1000, -924, -707, -383, 0, 383, 707, 924 },
    { 0, -383, -707, -924, -1000, -924, -707, -383, 0, 383, 707, 924, 1000, 924, 707, 383 },
    { 0, 383, 707, 924, 1000, 924, 707, 383, 0, -383, -707, -924, -1000, -924, -707, -383 },
    { 1000, 924, 707, 383, 0, -383, -707, -924, -1000, -924, -707, -383, 0, 383, 707, 924 },
};

// NOTE: The exe inlines this ctor into its call sites, so it has no address.
CProjectileSprayCell::CProjectileSprayCell(CResRef resRef)
    : CProjectileBAM(resRef)
{
}

// 0x533600 -- CProjectileSPBRNHND::SpawnSprayCells. The exe caller
// (0x5331DE, Fire 0x532F00's spawn line) passes the SPBRNHND projectile as
// `this`, so the spawner is a CProjectileSPBRNHND member even though it
// only constructs CProjectileSprayCell cells; the exe news those as 0x2A2
// bytes (sizeof(CProjectileSprayCell): the 0x2A0 BAM base plus the WORD
// lifetime; 0x533711 and 0x5337E8 call the BAM ctor 0x52AD60 directly) and
// stamps the lifetime WORD from [this+0x2A0] after construction
// (0x53373B/0x53374B, 0x533806/0x533861). The exe divides the projections
// by 1000 with the 0x10624DD3 magic constant (signed division truncated
// toward zero: `imul` by the magic, `sar edx, 6`, then add the sign bit —
// 0x533648-0x533659 and its three siblings at 0x533682/0x5336BF/0x5336EC),
// then sign-extends the low WORD of the quotient; the arithmetic below
// keeps both properties.
void CProjectileSPBRNHND::SpawnSprayCells(const CPoint& pt, SHORT nCount, SHORT nDirection, BOOL bSecondRow)
{
    CPoint pt1;
    pt1.x = pt.x + static_cast<SHORT>((32 * s_sprayDirections[1][nDirection] + 14 * s_sprayDirections[0][nDirection]) / 1000);
    pt1.y = pt.y + static_cast<SHORT>((32 * s_sprayDirections[3][nDirection] + 14 * s_sprayDirections[2][nDirection]) / 1000);
    CPoint pt2;
    pt2.x = pt.x + static_cast<SHORT>((32 * s_sprayDirections[5][nDirection] + 14 * s_sprayDirections[4][nDirection]) / 1000);
    pt2.y = pt.y + static_cast<SHORT>((32 * s_sprayDirections[7][nDirection] + 14 * s_sprayDirections[6][nDirection]) / 1000);

    CProjectileSprayCell* pCell = new CProjectileSprayCell(m_animation->cResRef);
    pCell->field_1BE = 0;
    pCell->field_1C2 = FALSE;
    pCell->field_1C6 = 0;
    pCell->field_1D4 = 0;
    pCell->field_1D8 = 0x10;
    pCell->field_2A0 = m_animationLifetime;
    pCell->m_nDirection = nDirection;
    pCell->SetSequenceDirection(NULL);
    pCell->m_animation->SetPalette(m_palette);
    pCell->m_bHasHeight = m_bHasHeight;
    pCell->AddVisualToArea(m_pArea, pt1, m_posZ);

    if (!bSecondRow) {
        pCell = new CProjectileSprayCell(m_animation->cResRef);
        pCell->field_1BE = 0;
        pCell->field_1C2 = FALSE;
        pCell->field_1C6 = 0;
        pCell->field_1D4 = 0;
        pCell->field_1D8 = 0x10;
        pCell->field_2A0 = m_animationLifetime;
        pCell->m_nDirection = nDirection;
        pCell->SetSequenceDirection(NULL);
        pCell->m_animation->SetPalette(m_palette);
        pCell->m_bHasHeight = m_bHasHeight;
        pCell->AddVisualToArea(m_pArea, pt2, m_posZ);
    }

    if (nCount - 1 > 0) {
        SpawnSprayCells(pt1, nCount - 1, nDirection, TRUE);

        if (!bSecondRow) {
            SpawnSprayCells(pt2, nCount - 1, nDirection, FALSE);
        }
    }
}

// 0x532F00 -- clamps the launch point ten feet toward the target on each
// axis, enters the area, walks the spray grid out with SpawnSprayCells,
// then builds the three-corner polygon from the direction table scaled by
// the target distance and queues the caster's effect list on every
// creature inside it.
void CProjectileSPBRNHND::Fire(CGameArea* pArea, LONG source, LONG target,
    CPoint targetPos, LONG nHeight, SHORT nType)
{
    CGameObject* pObject;
    BYTE rc;

    (void)nType;

    m_targetId = target;
    m_sourceId = source;
    m_pArea = pArea;

    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    CPoint pt;
    GetSourcePosition(m_sourceId, pt, TRUE);

    // 0x532F94-0x532FDD: step the launch point up to ten feet toward the
    // target on each axis; the clamped point is what enters the area and
    // what every later computation reads — the unclamped position is dead
    // after this.
    LONG nDelta = targetPos.x - pt.x;
    if (nDelta < -10) {
        pt.x -= 10;
    } else if (nDelta > 10) {
        pt.x += 10;
    }
    nDelta = targetPos.y - pt.y;
    if (nDelta < -10) {
        pt.y -= 10;
    } else if (nDelta > 10) {
        pt.y += 10;
    }

    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id, this, INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        // 0x533003-0x533035: the exe reads m_sourceId out while `this` is
        // still alive, deletes, and then releases the share — this arm
        // releases where the base's fail arm does not.
        LONG nSavedSourceId = m_sourceId;
        delete this;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nSavedSourceId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    CGameObject::AddToArea(pArea, pt, nHeight, CGameObject::LIST_FRONT);
    // NOTE: Inlined PlaySound.
    PlaySound(m_fireSoundRef, m_loopFireSound, FALSE);

    m_pos = pt;
    m_targetPos = targetPos;
    m_posExactX = pt.x << CParticle::RESOLUTION_INC;
    m_posExactY = ((pt.y << CParticle::RESOLUTION_INC) * 4) / 3;

    // 0x533147-0x533176: aim through the static two-point GetDirection with
    // both points' y rescaled by *4/3 (the exe's signed /3).
    CPoint scaledStart(m_pos.x, (m_pos.y * 4) / 3);
    CPoint scaledTarget(targetPos.x, (targetPos.y * 4) / 3);
    m_nDirection = CGameSprite::GetDirection(scaledStart, scaledTarget);

    // 0x533178-0x5331BE: the spray runs the straight-line distance to the
    // target point; CUtil_Hypotenuse's result goes straight through __ftol,
    // which truncates — no +0.5 rounding here (unlike the base's arrival
    // check). The count travels as a 16-bit value from here on (the exe's
    // movsx sites read its low word).
    LONG nDeltaX = m_pos.x - m_targetPos.x;
    LONG nDeltaY = m_pos.y - m_targetPos.y;
    SHORT nCount = static_cast<SHORT>(static_cast<LONG>(sqrt(static_cast<double>(
        nDeltaX * nDeltaX + nDeltaY * nDeltaY))) / 32);

    SpawnSprayCells(m_pos, nCount, m_nDirection, FALSE);

    // 0x533200-0x5333AC: all three corners start at m_pos; corner 1 steps
    // one spread out, corner 2 doubles it. Each corner adds an A-term (the
    // 14/32 direction-table pair) and a B-term (the field_174/field_178
    // spreads), each scaled by the cell count and divided by 1000
    // independently — the exe runs eight 0x10624DD3 signed divisions
    // (0x533237/0x533276/0x5332AA/0x5332DC/0x533317/0x533354/0x53338D/
    // 0x5333A4) and accumulates origin + A + B with plain adds, all eight
    // terms computed unconditionally.
    CPoint polygon[3] = { m_pos, m_pos, m_pos };
    polygon[1].x += (32 * s_sprayDirections[1][m_nDirection] + 14 * s_sprayDirections[0][m_nDirection]) * nCount / 1000;
    polygon[1].x += (field_174 * s_sprayDirections[0][m_nDirection] + field_178 * s_sprayDirections[1][m_nDirection]) * nCount / 1000;
    polygon[1].y += (32 * s_sprayDirections[3][m_nDirection] + 14 * s_sprayDirections[2][m_nDirection]) * nCount / 1000;
    polygon[1].y += (field_174 * s_sprayDirections[2][m_nDirection] + field_178 * s_sprayDirections[3][m_nDirection]) * nCount / 1000;
    polygon[2].x += (32 * s_sprayDirections[5][m_nDirection] + 14 * s_sprayDirections[4][m_nDirection]) * nCount / 1000;
    polygon[2].x += ((field_174 + field_178) * s_sprayDirections[4][m_nDirection]) * nCount / 1000;
    polygon[2].y += (32 * s_sprayDirections[7][m_nDirection] + 14 * s_sprayDirections[6][m_nDirection]) * nCount / 1000;
    polygon[2].y += ((field_174 + field_178) * s_sprayDirections[6][m_nDirection]) * nCount / 1000;

    CRect bounds(polygon[0], polygon[0]);
    bounds.left = min(bounds.left, min(polygon[1].x, polygon[2].x));
    bounds.top = min(bounds.top, min(polygon[1].y, polygon[2].y));
    bounds.right = max(bounds.right, max(polygon[1].x, polygon[2].x));
    bounds.bottom = max(bounds.bottom, max(polygon[1].y, polygon[2].y));

    CTypedPtrList<CPtrList, LONG*> targets;
    m_pArea->GetAllInPoly(bounds, polygon, 3, CAIObjectType::ANYONE,
        m_pArea->m_visibleTerrainTable, targets, TRUE);

    POSITION position = targets.GetHeadPosition();
    while (position != NULL) {
        LONG targetId = static_cast<LONG>(reinterpret_cast<INT_PTR>(targets.GetNext(position)));

        // 0x5334E1: a failed share skips BOTH the body and its release —
        // the exe jumps straight to the next node.
        CGameObject* pVictim;
        if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pVictim,
            INFINITE) != CGameObjectArray::SUCCESS) {
            continue;
        }

        if ((pVictim->GetObjectType() & CGameObject::TYPE_AIBASE) == 0) {
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(targetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            continue;
        }

        // 0x533524: the exe checks the list head and skips straight to the
        // release when the caster has no effects queued.
        if (m_effectList.GetHeadPosition() != NULL) {
            POSITION effectPosition = m_effectList.GetHeadPosition();
            while (effectPosition != NULL) {
                CGameEffect* pEffect = m_effectList.GetNext(effectPosition);
                CMessage* pMessage = new CMessageAddEffect(pEffect->Copy(), m_sourceId, targetId);
                g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);
            }
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
    DeliverEffects();
}

// 0x533A50 -- the exe folds this AIUpdate with CProjectileSPBRNHND's into
// one body; ours keeps both definitions. The cell's lifetime is the WORD
// field_2A0 (CProjectileSPBRNHND::SpawnSprayCells stamps it from the
// spawner's m_animationLifetime), decremented in place like the exe's
// `dec word [this+0x2A0]`; the lifetime test is SIGNED.
void CProjectileSprayCell::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    // dec word ptr [esi+0x2A0] (0x533A79); cmp word ptr [esi+0x2A0],0 (0x533A84).
    field_2A0 = static_cast<WORD>(field_2A0 - 1);
    WORD wLifetime = field_2A0;
    m_animation->FrameAdvance();

    if (static_cast<SHORT>(wLifetime) > 0) {
        return;
    }

    RemoveFromArea();

    BYTE rc = pGame->GetObjectArray()->Delete(m_id, CGameObjectArray::THREAD_ASYNCH, NULL, INFINITE);
    if (rc == CGameObjectArray::SUCCESS) {
        delete this;
    }
}

// 0x533AE0
void CProjectileSprayCell::AddVisualToArea(CGameArea* pArea, const CPoint& point, LONG height)
{
    m_pArea = pArea;
    if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id, this, INFINITE) != CGameObjectArray::SUCCESS) {
        delete this;
        return;
    }
    CGameObject::AddToArea(pArea, point, height, CGameObject::LIST_FRONT);
    m_sound.Stop();
    if (m_fireSoundRef != "") {
        m_sound.SetResRef(m_fireSoundRef, TRUE, TRUE);
        if (m_loopFireSound) m_sound.SetLoopingFlag(TRUE);
        m_sound.SetChannel(15, reinterpret_cast<DWORD_PTR>(m_pArea));
        m_sound.Play(m_pos.x, m_pos.y, 0, FALSE);
    }
}

// 0x533CB0
CProjectileFollowUp::CProjectileFollowUp(USHORT childType, CResRef resRef, SHORT remaining, SHORT interval, BOOL keepSource, CAIObjectType type)
    : CProjectileBAM(resRef)
{
    m_launchHeight = 0;
    m_launchKind = 0;
    m_checkLOS = FALSE;
    m_delay = 0;
    m_animation->SequenceSet(0);
    m_childType = childType;
    m_remainingShots = remaining;
    m_interval = interval;
    m_keepSource = keepSource;
    m_ready = FALSE;
    m_targetType.Set(type);
    m_nextProjectile = CProjectile::DecodeProjectile(static_cast<WORD>(m_childType + 1), NULL, 0);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x533E10
CProjectileFollowUp::~CProjectileFollowUp()
{
    // The exe body is the implicit one: ~CAIObjectType on m_targetType
    // (CString dtor 0x7FCC1A on this+0x2B2, 0x533E3C), then the inlined
    // ~CProjectileBAM from its vtable stamp 0x84D9C4 (0x533E41) onwards.
}

// 0x78E750 (vtable 0x84E7B0 slot 0x4C)
void CProjectileFollowUp::Render(CGameArea* pArea, CVidMode* pVidMode, int a3)
{
    CGameObject::Render(pArea, pVidMode, a3);
}

// 0x533F40
void CProjectileFollowUp::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    m_sourceId = source;
    m_targetId = target;
    m_targetPos = targetPos;
    m_nDirection = 0;

    // The queued child carries copies of this projectile's effects, each
    // stamped with the child's type in its slot number (0x533F7C-0x533FA5).
    POSITION pos = m_effectList.GetHeadPosition();
    while (pos != NULL) {
        CGameEffect* pCopy = m_effectList.GetNext(pos)->Copy();
        pCopy->m_projectileType = m_nextProjectile->m_projectileType;
#ifdef IWD2R_IWD2EE
        IWD2EE_SEAM(0x533F9E, "IEex_Projectile_Patch.lua:85", iwd2ee::OnAddEffectToProjectile(m_nextProjectile, pCopy));
#endif
        m_nextProjectile->m_effectList.AddTail(pCopy);
    }

    if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id, this, INFINITE) != CGameObjectArray::SUCCESS) {
        delete this;
        return;
    }

    CGameObject::AddToArea(pArea, m_targetPos, nHeight, CGameObject::LIST_FRONT);

    // NOTE: The original inlines PlaySound (0x534000-0x534080) before it
    // stores m_pArea, so the sound's channel area is the previous one.
    PlaySound(m_fireSoundRef, m_loopFireSound, FALSE);

    m_pArea = pArea;
    m_nextProjectile->m_callBackProjectile = m_id;
    m_launchHeight = nHeight;
    m_ready = FALSE;
    m_nextProjectile->Fire(pArea, source, target, targetPos, nHeight, nType);

    m_nextProjectile = CProjectile::DecodeProjectile(static_cast<WORD>(m_childType + 1), NULL, 0);
    m_nextProjectile->m_nSpellLevel = m_nSpellLevel;
    m_nextProjectile->m_sourceRes = m_sourceRes;
    m_remainingShots--;
    m_delay = m_interval;
}

// 0x534140
void CProjectileFollowUp::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    CGameObjectArray* pObjects = pGame->GetObjectArray();
    CGameObject* pObject;
    BYTE rc;

    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    // Waits for the child in flight to call back (CallBack 0x533DE0).
    if (!m_ready) {
        return;
    }

    // The original compares both counters signed (0x534182, 0x534195).
    if (static_cast<SHORT>(m_delay) > 0) {
        m_delay--;
        return;
    }

    if (static_cast<SHORT>(m_remainingShots) > 0) {
        m_nextProjectile->m_callBackProjectile = m_id;

        do {
            rc = pObjects->GetShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc != CGameObjectArray::SUCCESS) {
            RemoveSelf();
            return;
        }

        if (m_pArea != pObject->m_pArea) {
            LONG nOldTarget = m_targetId;
            RemoveSelf();
            pObjects->ReleaseShare(nOldTarget, CGameObjectArray::THREAD_ASYNCH, INFINITE);
            return;
        }

        SHORT nRange = static_cast<SHORT>(m_pArea->m_visibility.field_E << 5);
        LONG nNext;
        if (pObject->GetVertListType() == CGameObject::LIST_FRONT) {
            nNext = m_pArea->GetNearest(m_targetId,
                m_targetType,
                nRange,
                CGameObject::DEFAULT_VISIBLE_TERRAIN_TABLE,
                m_checkLOS,
                TRUE,
                FALSE,
                0,
                FALSE);
        } else {
            const CPoint& pt = pObject->GetPos();
            nNext = m_pArea->sub_46DAE0(pt.x,
                pt.y,
                m_targetType,
                nRange,
                CGameObject::DEFAULT_VISIBLE_TERRAIN_TABLE,
                m_checkLOS,
                TRUE,
                FALSE,
                FALSE);
        }

        pObjects->ReleaseShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, INFINITE);

        if (nNext != CGameObjectArray::INVALID_INDEX) {
            if (!m_keepSource) {
                m_sourceId = m_targetId;
            }
            m_targetId = nNext;

            do {
                rc = pObjects->GetShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE);
            } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

            if (rc != CGameObjectArray::SUCCESS) {
                return;
            }

            m_targetPos = pObject->GetPos();

            pObjects->ReleaseShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, INFINITE);

            POSITION pos = m_effectList.GetHeadPosition();
            while (pos != NULL) {
                CGameEffect* pCopy = m_effectList.GetNext(pos)->Copy();
                pCopy->m_projectileType = m_nextProjectile->m_projectileType;
                m_nextProjectile->m_effectList.AddTail(pCopy);
            }

            m_ready = FALSE;
            m_nextProjectile->Fire(m_pArea,
                m_sourceId,
                m_targetId,
                m_targetPos,
                m_launchHeight,
                static_cast<SHORT>(m_launchKind));

            m_nextProjectile = CProjectile::DecodeProjectile(static_cast<WORD>(m_childType + 1), NULL, 0);
            m_nextProjectile->m_nSpellLevel = m_nSpellLevel;
            m_nextProjectile->m_sourceRes = m_sourceRes;
            m_remainingShots--;
            m_delay = m_interval;
            return;
        }
    }

    // Out of shots or targets: call the parent back, then tear down.
    if (m_callBackProjectile != CGameObjectArray::INVALID_INDEX) {
        do {
            rc = pObjects->GetDeny(m_callBackProjectile, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc != CGameObjectArray::SUCCESS) {
            return;
        }

        static_cast<CProjectile*>(pObject)->CallBack();

        pObjects->ReleaseDeny(m_callBackProjectile, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    }

    RemoveFromArea();

    if (pObjects->Delete(m_id, CGameObjectArray::THREAD_ASYNCH, NULL, INFINITE) == CGameObjectArray::SUCCESS) {
        delete this;
    }
}

// -----------------------------------------------------------------------------

// 0x57E030
CProjectile8510A4::CProjectile8510A4(WORD nPaletteType)
    : CProjectileBAM(CResRef("MMissiT"))
{
    m_animation->SequenceSet(0);
    m_speed *= 2;
    field_1CA = 15;
    field_1CE = 11;
    field_1BE = 0;
    field_1C2 = FALSE;
    field_1C6 = 1;
    field_1D2 = 0x80;
    field_1D4 = 0;
    m_fireSoundRef = "";
    field_E6 |= 0x8;

    switch (nPaletteType) {
    case 0:
        break;
    case 1:
        m_palette.SetRange(0, 33, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        m_animation->SetPalette(m_palette);
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\IcewindCProjectiles.cpp
        // __LINE__: 1481
        UTIL_ASSERT(FALSE);
    }

    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}
