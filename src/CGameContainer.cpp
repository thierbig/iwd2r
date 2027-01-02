#include "CGameContainer.h"

#include "CAIScript.h"
#include "CBaldurChitin.h"
#include "CCreatureFile.h"
#include "CGameArea.h"
#include "CGameEffect.h"
#include "CGameSprite.h"
#include "CInfCursor.h"
#include "CInfGame.h"
#include "CItem.h"
#include "CMessage.h"
#include "CPathSearch.h"
#include "CProjectile.h"
#include "CResRef.h"
#include "CScreenWorld.h"
#include "CStore.h"
#include "CTimerWorld.h"
#include "CUtil.h"
#include "CVidInf.h"
#include "CVidPoly.h"
#include "Iwd2eeUi.h"
#include "marshal_ptr.h"
#include "render/highlight_key.h"

// 0x8D3988
const CResRef CGameContainer::RESREF_AR6051("AR6051");

// 0x8D2564
BYTE CGameContainer::STATICBUFFER[STATICBUFFERSIZE_CGAMECONTAINER];

// 0x47BFA0
CGameContainer::CGameContainer(CGameArea* pArea, CAreaFileContainer* pContainerObject, CAreaPoint* pPoints, WORD maxPts, CCreatureFileItem* pItems, DWORD maxItems)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 113
    UTIL_ASSERT(pArea != NULL && pContainerObject != NULL && pPoints != NULL && pContainerObject->m_pickPointStart + pContainerObject->m_pickPointCount <= maxPts);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 114
    UTIL_ASSERT(pItems != NULL && pContainerObject->m_startingItem + pContainerObject->m_itemCount <= maxItems);

    // FIXME: Probably should reuse `RESREF_AR6051`.
    //
    // 0x8D3998
    static CResRef stru_8D3998("AR6051");

    BOOL bIsAR6051 = FALSE;
    if (pArea->m_resRef == stru_8D3998) {
        bIsAR6051 = TRUE;
    }

    m_objectType = TYPE_CONTAINER;

    if (pContainerObject->m_containerType == 4
        && pContainerObject->m_boundingRectLeft == 0
        && pContainerObject->m_boundingRectTop == 0
        && pContainerObject->m_boundingRectRight == 0
        && pContainerObject->m_boundingRectBottom == 0) {
        pContainerObject->m_boundingRectLeft = CPathSearch::GRID_SQUARE_SIZEX * (pContainerObject->m_posX / CPathSearch::GRID_SQUARE_SIZEX);
        pContainerObject->m_boundingRectRight = CPathSearch::GRID_SQUARE_SIZEX * (pContainerObject->m_posX / CPathSearch::GRID_SQUARE_SIZEX + 1) - 1;
        pContainerObject->m_boundingRectTop = CPathSearch::GRID_SQUARE_SIZEY * (pContainerObject->m_posY / CPathSearch::GRID_SQUARE_SIZEY);
        pContainerObject->m_boundingRectBottom = CPathSearch::GRID_SQUARE_SIZEY * (pContainerObject->m_posY / CPathSearch::GRID_SQUARE_SIZEY + 1) - 1;
    }

    m_rBounding.left = pContainerObject->m_boundingRectLeft;
    m_rBounding.top = pContainerObject->m_boundingRectTop;
    m_rBounding.right = pContainerObject->m_boundingRectRight + 1;
    m_rBounding.bottom = pContainerObject->m_boundingRectBottom + 1;
    m_nPolygon = pContainerObject->m_pickPointCount;

    memcpy(m_scriptRes, pContainerObject->m_script, RESREF_SIZE);

    strncpy(m_scriptName, pContainerObject->m_scriptName, SCRIPTNAME_SIZE);

    CAIScript* pScript = new CAIScript(CResRef(pContainerObject->m_script));
    SetScript(0, pScript);

    m_lockDifficulty = pContainerObject->m_lockDifficulty;
    m_dwFlags = pContainerObject->m_dwFlags;
    m_trapDetectionDifficulty = pContainerObject->m_trapDetectionDifficulty;
    m_trapRemovalDifficulty = pContainerObject->m_trapRemovalDifficulty;
    m_trapActivated = pContainerObject->m_trapActivated;
    m_trapDetected = pContainerObject->m_trapDetected;
    m_posTrapOrigin.x = pContainerObject->m_posXTrapOrigin;
    m_posTrapOrigin.y = pContainerObject->m_posYTrapOrigin;
    m_triggerRange = pContainerObject->m_triggerRange;
    strncpy(m_ownedBy, pContainerObject->m_ownedBy, SCRIPTNAME_SIZE);
    m_keyType = pContainerObject->m_keyType;
    m_breakDifficulty = pContainerObject->m_breakDifficulty;
    m_drawPoly = 0;

    if (m_nPolygon != 0) {
        m_pPolygon = new CPoint[m_nPolygon];

        if (m_pPolygon == NULL) {
            // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
            // __LINE__: 169
            UTIL_ASSERT(FALSE);
        }

        WORD adjust = 0;
        for (WORD cnt = 0; cnt < m_nPolygon; cnt++) {
            m_pPolygon[cnt - adjust].x = pPoints[cnt + pContainerObject->m_pickPointStart].m_xPos;
            m_pPolygon[cnt - adjust].y = pPoints[cnt + pContainerObject->m_pickPointStart].m_yPos;
            if (cnt >= 2) {
                int x2 = m_pPolygon[cnt - adjust - 2].x;
                int y2 = m_pPolygon[cnt - adjust - 2].y;

                int x1 = m_pPolygon[cnt - adjust - 1].x;
                int y1 = m_pPolygon[cnt - adjust - 1].y;

                int x0 = m_pPolygon[cnt - adjust].x;
                int y0 = m_pPolygon[cnt - adjust].y;

                if ((x2 == x1 && x1 == x0)
                    || (y2 == y1 && y1 == y0)
                    || (x2 != x1
                        && x1 != x0
                        && 1000 * (y2 - y1) / (x2 - x1) == 1000 * (y1 - y0) / (x1 - x0))) {
                    m_pPolygon[cnt - adjust - 1] = m_pPolygon[cnt - adjust];
                    adjust++;
                }
            }
        }

        m_nPolygon -= adjust;
    } else {
        m_pPolygon = NULL;
    }

    for (DWORD nItem = pContainerObject->m_startingItem; nItem < pContainerObject->m_startingItem + pContainerObject->m_itemCount; nItem++) {
        CItem* pItem = new CItem(CResRef(pItems[nItem].m_itemId),
            pItems[nItem].m_usageCount[0],
            pItems[nItem].m_usageCount[1],
            pItems[nItem].m_usageCount[2],
            pItems[nItem].m_wear,
            pItems[nItem].m_dynamicFlags);

        if (pItem->cResRef != "") {
            // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
            // __LINE__: 225
            m_lstItems.AddTail(pItem);
        } else {
            delete pItem;
        }
    }

    m_containerType = pContainerObject->m_containerType;

    if (m_containerType == 4) {
        m_ptWalkToUse.x = (pContainerObject->m_boundingRectLeft + pContainerObject->m_boundingRectRight) / 2;
        m_ptWalkToUse.y = (pContainerObject->m_boundingRectTop + pContainerObject->m_boundingRectBottom) / 2;
        RefreshRenderPile();
    } else {
        m_ptWalkToUse.x = pContainerObject->m_posX;
        m_ptWalkToUse.y = pContainerObject->m_posY;
    }

    m_pArea = pArea;

    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id,
        this,
        INFINITE);
    if (rc == CGameObjectArray::SUCCESS) {
        m_pArea = NULL;

        m_typeAI.m_nInstance = m_id;
        AddToArea(pArea, m_ptWalkToUse, 0, LIST_BACK);
        m_bDeleteMe = FALSE;

        if (bIsAR6051 == TRUE) {
            SHORT nSlotNum = 0;
            POSITION pos = m_lstItems.GetHeadPosition();
            while (pos != NULL) {
                CItem* pItem = m_lstItems.GetNext(pos);
                if (pItem != NULL) {
                    sub_480480(nSlotNum, pItem);
                }
                nSlotNum++;
            }
        }

        CVariable name;
        CString sScriptName(m_scriptName);

        m_typeAI.SetName(CString(m_scriptName));

        sScriptName.TrimLeft();
        if (sScriptName != "") {
            name.SetName(CString(m_scriptName));
            name.m_intValue = m_id;
            pArea->GetNamedCreatures()->AddKey(name);
        }

        sub_481890(&m_rBounding, field_8D6);

        field_8EA = NULL;

        if (m_nPolygon != 0) {
            field_8EA = new CAreaPoint[m_nPolygon];

            for (WORD cnt = 0; cnt < m_nPolygon; cnt++) {
                field_8EA[cnt].m_xPos = static_cast<WORD>(m_pPolygon[cnt].x);
                field_8EA[cnt].m_yPos = static_cast<WORD>(m_pPolygon[cnt].y);
            }
        } else {
            field_8EA = NULL;
        }

        field_8D2 = 0;
    } else {
        delete this;
    }
}

// 0x47C890
CGameContainer::CGameContainer(CGameArea* pArea, const CRect& rBound)
{
    m_objectType = TYPE_CONTAINER;
    m_rBounding = rBound;
    m_nPolygon = 0;
    m_pPolygon = NULL;
    m_containerType = 4;
    m_ptWalkToUse.x = (rBound.left + rBound.right) / 2;
    m_ptWalkToUse.y = (rBound.top + rBound.bottom) / 2;
    m_posTrapOrigin.x = 0;
    m_posTrapOrigin.y = 0;
    m_nPileVidCell = 0;
    m_lockDifficulty = 0;
    m_dwFlags = 0;
    m_trapDetectionDifficulty = 0;
    m_trapRemovalDifficulty = 0;
    m_trapActivated = 0;
    m_trapDetected = 0;
    m_posTrapOrigin.y = 0;
    m_triggerRange = 0;
    memset(m_ownedBy, 0, SCRIPTNAME_SIZE);
    memset(m_scriptRes, 0, RESREF_SIZE);
    memset(m_scriptName, 0, SCRIPTNAME_SIZE);
    m_keyType = "";
    m_breakDifficulty = 0;
    m_drawPoly = 0;

    m_pArea = pArea;

    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id,
        this,
        INFINITE);
    if (rc == CGameObjectArray::SUCCESS) {
        m_pArea = NULL;

        AddToArea(pArea, m_ptWalkToUse, 0, LIST_BACK);
        m_bDeleteMe = FALSE;
        field_8EA = NULL;
        field_8D2 = 0;
    } else {
        delete this;
    }
}

// 0x47CAC0
CGameContainer::~CGameContainer()
{
    POSITION pos = m_lstItems.GetHeadPosition();
    while (pos != NULL) {
        CItem* pItem = m_lstItems.GetNext(pos);
        if (pItem != NULL) {
            delete pItem;
        }
    }
    m_lstItems.RemoveAll();

    if (m_pPolygon != NULL) {
        delete[] m_pPolygon;
    }

    if (field_8EA != NULL) {
        delete[] field_8EA;
        field_8EA = NULL;
    }

    // When there is only one element its an unowned pointer to `m_rBounding`.
    if (field_8D6.GetCount() > 1) {
        for (INT nIndex = 0; nIndex < field_8D6.GetCount(); nIndex++) {
            delete field_8D6[nIndex];
        }
    }
    field_8D6.SetSize(0);
}

// 0x47C830
BOOLEAN CGameContainer::CanSaveGame(STRREF& strError)
{
    strError = -1;
    return TRUE;
}

// 0x47CBE0
void CGameContainer::AddEffect(CGameEffect* pEffect, BYTE list, BOOL noSave, BOOL immediateApply)
{
    BOOL bTrapTriggered = FALSE;

    switch (pEffect->m_effectID) {
    case CGAMEEFFECT_KNOCK:
        if (m_lockDifficulty == 100) {
            g_pBaldurChitin->GetBaldurMessage()->DisplayTextRef(
                (STRREF)-1, 0x5A81, 0, 0xD7C8A0, (LONG)-1, m_id, m_id);
            goto cleanup;
        }
        m_dwFlags &= ~0x1U;
        break;

    case CGAMEEFFECT_DETECTTRAPS:
        if (m_trapActivated == 0)
            goto cleanup;

        if (m_trapDetected == 0
                && m_trapDetectionDifficulty < 100
                && (m_dwFlags & 0x8) != 0) {
            CAITrigger trigger(CAITRIGGER_DETECTED, m_typeAI, 0);
            g_pBaldurChitin->GetMessageHandler()->AddMessage(
                new CMessageSetTrigger(trigger, m_id, m_id), FALSE);

            m_trapDetected = 1;
            g_pBaldurChitin->GetMessageHandler()->AddMessage(
                new CMessageTriggerStatus(m_dwFlags, m_trapActivated, m_trapDetected, m_id, m_id), FALSE);
            bTrapTriggered = TRUE;

            // HACK: trap-activator animation (vtable slots on activator unknown) — replaces 0x47CE30
        }

        if (m_trapDetected != 0) {
            // exe order (0x47CF0B..0x47CF24): m_drawPoly == 400 is
            // store-only, then CBaldurMessage::m_bInMessageSetDrawPoly
            // (byte at g_pBaldurChitin+0x497E) gates the send; the
            // m_drawPoly = 400 store runs on every path.
            if (m_drawPoly != 400 &&
                !g_pBaldurChitin->GetBaldurMessage()
                     ->m_bInMessageSetDrawPoly) {
                g_pBaldurChitin->GetMessageHandler()->AddMessage(
                    new CMessageSetDrawPoly(400, m_id, m_id), FALSE);
            }
            m_drawPoly = 400;
        }

        if (!bTrapTriggered)
            goto cleanup;
        break;

    case CGAMEEFFECT_CASTSPELL: {
        CAIObjectType acteeType;
        acteeType.Set(GetAIType());

        CAIAction forceSpell;
        forceSpell.m_actionID = CAIAction::FORCESPELL;
        forceSpell.m_acteeID.Set(acteeType);

        CString spellRes;
        pEffect->m_res.CopyToString(spellRes);
        forceSpell.SetString1(spellRes);
        forceSpell.m_specificID = pEffect->m_effectAmount;

        g_pBaldurChitin->GetMessageHandler()->AddMessage(
            new CMessageInsertAction(forceSpell, m_id, pEffect->m_sourceID), FALSE);
        goto cleanup;
    }

    case CGAMEEFFECT_SUMMON: {
        // 0x47D1E5: the same code as the door's, 0x486EA1.
        ITEM_EFFECT removal;
        CGameEffect::ClearItemEffect(&removal, 68);
        removal.durationType = 4;
        removal.duration = (pEffect->m_duration - g_pBaldurChitin->GetObjectGame()->GetWorldTimer()->m_gameTime) / 15;
        removal.effectAmount = 1;
        CGameEffect* pRemoval = CGameEffect::DecodeEffect(&removal, CPoint(-1, -1), -1, CPoint(-1, -1));
        LONG x = pEffect->m_target.x / CPathSearch::GRID_SQUARE_SIZEX;
        LONG y = pEffect->m_target.y / CPathSearch::GRID_SQUARE_SIZEY;
        CCreatureFile creature;
        creature.SetResRef(pEffect->m_res, TRUE, TRUE);
        DWORD size = creature.GetDataSize();
        BYTE* data = creature.GetData();
        CGameSprite* pSprite = new CGameSprite(data, size, 0, 0, static_cast<DWORD>(-1), 0, 0, 0x7FFFFFFF, CPoint(-1, -1), 0);
        pSprite->SetResRef(CResRef(creature.GetResRef().GetResRefStr()));
        creature.ReleaseData();
        if (pSprite != NULL) {
            LONG id = pSprite->GetId();
            CString res;
            pEffect->m_res.CopyToString(res);
            pSprite->SetResRef(CResRef(res));
            BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(id,
                CGameObjectArray::THREAD_ASYNCH, reinterpret_cast<CGameObject**>(&pSprite), INFINITE);
            if (rc == CGameObjectArray::SUCCESS) {
                CPoint grid = m_pArea->m_search.GetNearestOpenSquare(CPoint(x, y), GetTerrainTable(),
                    pSprite->GetAnimation()->GetPersonalSpace(), -1);
                CPoint pos(grid.x * CPathSearch::GRID_SQUARE_SIZEX, grid.y * CPathSearch::GRID_SQUARE_SIZEY);
                pSprite->AddToArea(m_pArea, pos, 0, pSprite->GetAnimation()->GetListType());
                CProjectile* pProjectile = CProjectile::DecodeProjectile(144, pSprite, 0);
                g_pBaldurChitin->GetMessageHandler()->AddMessage(
                    new CMessageFireProjectile(pProjectile->m_projectileType, id, CPoint(0, 0), 30, id, id, 0), FALSE);
                pProjectile->Fire(m_pArea, id, id, CPoint(0, 0), 0, 0);
                if (pEffect->m_durationType != 1) {
                    pRemoval->m_casterLevel = pEffect->m_casterLevel;
                    pSprite->AddEffect(pRemoval, 1, TRUE, TRUE);
                    pRemoval = NULL;
                }
                pSprite->SetSequence(1);
                pSprite->SetFacing(rand() % 16);
                g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(id,
                    CGameObjectArray::THREAD_ASYNCH, INFINITE);
            }
        }
        // NOTE: The original leaks the effect it does not hand over.
        delete pRemoval;
        goto cleanup;
    }

    default:
        goto cleanup;
    }

    g_pBaldurChitin->GetMessageHandler()->AddMessage(
        new CMessageContainerStatus(m_dwFlags, m_trapActivated, m_trapDetected, m_id, m_id), FALSE);

cleanup:
    delete pEffect;
}

// 0x47D7F0
BOOLEAN CGameContainer::DoAIUpdate(BOOLEAN active, LONG counter)
{
    return active && (counter & m_AISpeed) == (m_AISpeed & m_id);
}

// 0x47D820
void CGameContainer::AIUpdate()
{
    if (m_bDeleteMe) {
        RemoveFromArea();
        return;
    }

    if (m_drawPoly > 0) {
        m_drawPoly--;
    }

    ProcessAI();
}

// 0x47E040
void CGameContainer::DebugDump(const CString& message, BOOLEAN bEchoToScreen)
{
    CScreenWorld* pWorld = g_pBaldurChitin->m_pEngineWorld;

    CString sTemp;
    CString sType;

    switch (m_containerType) {
    case 1:
        sType = "BAG";
        break;
    case 2:
        sType = "CHEST";
        break;
    case 3:
        sType = "DRAWER";
        break;
    case 4:
        sType = "PILE";
        break;
    case 5:
        sType = "TABLE";
        break;
    case 6:
        sType = "SHELF";
        break;
    case 7:
        sType = "ALTAR";
        break;
    case 8:
        sType = "NONVISIBLE";
        break;
    case 9:
        sType = "SPELLBOOK";
        break;
    case 10:
        sType = "BODY";
        break;
    case 11:
        sType = "BARREL";
        break;
    case 12:
        sType = "CRATE";
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
        // __LINE__: 899
        UTIL_ASSERT(FALSE);
    }

    if (bEchoToScreen) {
        pWorld->DisplayText(CString(""),
            CString("DEBUG DUMP: CGameContainer"),
            -1,
            FALSE);

        pWorld->DisplayText(CString(""),
            message,
            -1,
            FALSE);

        sTemp.Format("Current Area: %.*s", RESREF_SIZE, m_pArea->m_resRef.GetResRef());
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Current Position: x=%d y=%d", m_pos.x, m_pos.y);
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Container Type: %s", (LPCSTR)sType);
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Locked: %s\n", (m_dwFlags & 0x1) != 0 ? "TRUE" : "FALSE");
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Lock Difficulty: %d%%\n", m_lockDifficulty);
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Key Type: %.*s", RESREF_SIZE, m_keyType.GetResRef());
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Trapped: %s", m_trapActivated != 0 ? "TRUE" : "FALSE");
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Trap Detected: %s", m_trapDetected != 0 ? "TRUE" : "FALSE");
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Reset Trap: %s", (m_dwFlags & 0x8) != 0 ? "TRUE" : "FALSE");
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Trap Detection Difficulty: %d%%", m_trapDetectionDifficulty);
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Trap Removal Difficulty: %d%%", m_trapRemovalDifficulty);
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Trap Script: %.*s", RESREF_SIZE, m_scriptRes);
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        sTemp.Format("Trap Launching Point: x=%d y=%d", m_posTrapOrigin.x, m_posTrapOrigin.y);
        pWorld->DisplayText(CString(""),
            sTemp,
            -1,
            FALSE);

        pWorld->DisplayText(CString(""),
            CString("Contents:"),
            -1,
            FALSE);

        POSITION pos = m_lstItems.GetHeadPosition();
        while (pos != NULL) {
            CItem* pItem = m_lstItems.GetNext(pos);
            if (pItem != NULL) {
                if ((pItem->m_flags & 0x1) != 0) {
                    sTemp.Format("    %.*s, %d, %d, %d, IDENTIFIED\n",
                        RESREF_SIZE,
                        pItem->GetResRef().GetResRef(),
                        pItem->GetUsageCount(0),
                        pItem->GetUsageCount(1),
                        pItem->GetUsageCount(2));
                    pWorld->DisplayText(CString(""),
                        sTemp,
                        -1,
                        FALSE);
                } else {
                    sTemp.Format("    %.*s, %d, %d, %d\n",
                        RESREF_SIZE,
                        pItem->GetResRef().GetResRef(),
                        pItem->GetUsageCount(0),
                        pItem->GetUsageCount(1),
                        pItem->GetUsageCount(2));
                    pWorld->DisplayText(CString(""),
                        sTemp,
                        -1,
                        FALSE);
                }
            }
        }
    }
}

// 0x47E8A0
BOOL CGameContainer::IsOver(const CPoint& pt)
{
    if (!m_rBounding.PtInRect(pt)) {
        return FALSE;
    }

    if (m_containerType == 4) {
        if (m_lstItems.IsEmpty()) {
            return FALSE;
        }

        SHORT cnt = 0;
        POSITION pos = m_lstItems.GetHeadPosition();
        while (cnt == 0 && pos != NULL) {
            CItem* pItem = m_lstItems.GetNext(pos);
            if (pItem != NULL) {
                cnt++;
            }
        }

        if (cnt == 0) {
            return FALSE;
        }
    }

    if (!g_pBaldurChitin->GetObjectGame()->GetGroup()->IsPartyLeader()) {
        return FALSE;
    }

    if (m_pPolygon != NULL) {
        return CVidPoly::IsPtInPoly(m_pPolygon, m_nPolygon, pt);
    }

    return TRUE;
}

// NOTE: the original builds these actions from CAIAction constants that do not
// exist in our CAIAction yet (that file is owned by another stream); the values
// are the action ids used by the original.
static const SHORT AI_ACTION_USECONTAINER = 112;
static const SHORT AI_ACTION_BASHDOOR = 148;
static const SHORT AI_ACTION_PICKLOCK = 145;
static const SHORT AI_ACTION_REMOVETRAPS = 28;

// 0x47E970
void CGameContainer::OnActionButton(const CPoint& pt)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // NOTE: when multiplayer (g_pBaldurChitin + 0x96E != NULL) the original also
    // broadcasts CMessageContainerAddItem(CItem(), 0x7FFF, FALSE, m_id, m_id) here
    // to replicate the interaction to the server. SP-inert; the network-session
    // field is not yet mapped, so that broadcast is left unrecovered.

    // An empty ground pile behaves like plain ground: just walk there.
    if (m_containerType == 4 && m_lstItems.GetCount() == 0) {
        pGame->SetLastClick(CPoint(-1, -1));
        pGame->SetLastTarget(CGameObjectArray::INVALID_INDEX);
        CGameObject::OnActionButton(pt);
        return;
    }

    CAIGroup* pGroup = pGame->GetGroup();

    switch (pGame->GetState()) {
    case 0:
        pGame->SetLastClick(CPoint(-1, -1));
        pGame->SetLastTarget(CGameObjectArray::INVALID_INDEX);

        if (pGroup->GetCount() != 0) {
            CAIObjectType containerType(0, 0, 0, 0, 0, 0, 0, 0, GetId(), 0, 0);

            // Only the group leader walks to the pile and opens it; the rest of
            // the group is given NULL_ACTION. The action's specificID is the
            // container id (the exe's `local_3a6 = uVar2`, uVar2 = m_id read at
            // 0x47EBF7): CGameSprite::UseContainer reads the target from
            // m_curAction.m_specificID (sprite+0x52C in the exe), not from
            // m_acteeID.
            CAIAction useContainer(AI_ACTION_USECONTAINER, containerType, GetId(), 0, 0);
            pGroup->GroupAction(CAIAction(), TRUE, &useContainer);

            CAIAction moveToPile(CAIAction::MOVETOPOINT, m_ptWalkToUse, 0, -1);
            pGroup->GroupAction(CAIAction(), FALSE, &moveToPile);
        }
        break;

    case 2:
        pGame->SetLastClick(CPoint(-1, -1));
        pGame->SetLastTarget(CGameObjectArray::INVALID_INDEX);

        switch (pGame->GetIconIndex()) {
        case 0x0C: {
            // Bash the container open.
            if ((m_dwFlags & 0x1) == 0) {
                CGameObject::OnActionButton(pt);
                return;
            }
            CAIObjectType containerType(0, 0, 0, 0, 0, 0, 0, 0, GetId(), 0, 0);
            CAIAction bash(AI_ACTION_BASHDOOR, containerType, 0, 0, 0);
            pGroup->GroupAction(CAIAction::NULL_ACTION, TRUE, &bash);
            break;
        }

        case 0x12:
        case 0x28:
        case 0xFF:
            CGameObject::OnActionButton(pt);
            return;

        case 0x14:
            // Cast the pending spell on the container.
            pGame->UseMagicOnObject(GetId());
            break;

        case 0x24: {
            // Thief skills: disarm a known active trap, otherwise pick the lock.
            if (m_trapActivated == 0 || m_trapDetected == 0) {
                if ((m_dwFlags & 0x1) == 0) {
                    CGameObject::OnActionButton(pt);
                    return;
                }
                // NOTE: the original first aborts if the selected leader lacks the
                // pick-locks skill (GetScreenWorld()->GetSelectedCharacter() then a
                // capability byte on that sprite); that gate reads an unmapped
                // CGameSprite field and is left unrecovered.
                CAIObjectType containerType(0, 0, 0, 0, 0, 0, 0, 0, GetId(), 0, 0);
                CAIAction pickLock(AI_ACTION_PICKLOCK, containerType, 0, 0, 0);
                pGroup->GroupAction(CAIAction::NULL_ACTION, TRUE, &pickLock);
            } else {
                // NOTE: the original first aborts if the leader lacks the
                // remove-traps skill (unmapped CGameSprite field); not recovered.
                CAIObjectType containerType(0, 0, 0, 0, 0, 0, 0, 0, GetId(), 0, 0);
                CAIAction removeTraps(AI_ACTION_REMOVETRAPS, containerType, 0, 0, 0);
                pGroup->GroupAction(CAIAction::NULL_ACTION, TRUE, &removeTraps);
            }
            break;
        }

        default:
            // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
            // __LINE__: 1215
            UTIL_ASSERT(FALSE);
        }

        pGame->SetState(0);
        pGame->GetButtonArray()->SetSelectedButton(100);
        pGame->GetButtonArray()->UpdateState();
        break;

    case 3:
        pGame->SetLastClick(CPoint(-1, -1));
        pGame->SetLastTarget(CGameObjectArray::INVALID_INDEX);
        CGameObject::OnActionButton(pt);
        break;

    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
        // __LINE__: 1226
        UTIL_ASSERT(FALSE);
    }
}

// 0x47F580
void CGameContainer::Render(CGameArea* pArea, CVidMode* pVidMode, INT nSurface)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    SHORT nState = pGame->m_nState;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 1267
    UTIL_ASSERT(pVidMode != NULL);

    // The highlight colours (COLORREFs at 0x8A85F8, 0x8A85FC and 0x8A8608,
    // only read): the picked container, a trapped or locked one under the
    // thieving cursors and every one while the menu key is held, and one
    // whose outline is drawn for a while (m_drawPoly).
    COLORREF rgbPicked = RGB(32, 64, 160);
    COLORREF rgbAction = RGB(0, 250, 0);
    COLORREF rgbDrawPoly = RGB(255, 0, 0);
#ifdef IWD2R_IWD2EE
    IWD2EE_SEAM(0x47FB41, "IEex_Render_Patch.lua:304", iwd2ee::GraysEmptyContainer(*this, rgbPicked, rgbAction, rgbDrawPoly));
#endif

    BOOL bFilled = FALSE;
    BOOLEAN bHighlightAll = FALSE;

    if (m_containerType == 4) {
        // A pile of items: its cells drawn through the FX surface, at the
        // container's position.
        if (m_nPileVidCell > 0
            && m_pArea->m_visibility.IsTileExplored(m_pArea->m_visibility.PointToTile(m_pos))) {
            CInfinity* pInfinity = m_pArea->GetInfinity();
            DWORD dwFlags = CInfinity::FXPREP_CLEARFILL | 0x30001;
            CRect rFx(0, 0, 0, 0);
            CPoint ptReference(0, 0);
            BOOLEAN bFadeOut = FALSE;

            for (BYTE nCell = m_nPileVidCell; nCell > 0; nCell--) {
                CPoint ptCenter;
                m_pileVidCell[nCell - 1].GetCurrentCenterPoint(ptCenter, FALSE);

                CSize frameSize;
                m_pileVidCell[nCell - 1].GetCurrentFrameSize(frameSize, FALSE);

                CRect rFrame;
                SetRect(&rFrame, 0, 0, frameSize.cx, frameSize.cy);

                if (ptCenter.x > ptReference.x) {
                    rFx.right += ptCenter.x - ptReference.x;
                    ptReference.x = ptCenter.x;
                }

                if (rFrame.right > rFx.right) {
                    rFx.right = rFrame.right;
                }

                if (ptCenter.y > ptReference.y) {
                    rFx.bottom += ptCenter.y - ptReference.y;
                    ptReference.y = ptCenter.y;
                }

                if (rFrame.bottom > rFx.bottom) {
                    rFx.bottom = rFrame.bottom;
                }
            }

            CPoint ptPos(m_pos.x, m_pArea->GetHeightOffset(m_pos, m_listType) + m_pos.y);

            CRect rBounds;
            rBounds.left = ptPos.x - ptReference.x;
            rBounds.top = m_posZ - ptReference.y + ptPos.y;
            rBounds.right = rFx.right - rFx.left + rBounds.left;
            rBounds.bottom = rBounds.top - rFx.top + rFx.bottom;

            CRect rViewPort;
            rViewPort.left = pInfinity->nCurrentX;
            rViewPort.top = pInfinity->nCurrentY;
            rViewPort.right = pInfinity->rViewPort.Width() + rViewPort.left;
            rViewPort.bottom = pInfinity->rViewPort.Height() + rViewPort.top;

            if (IntersectRect(&rViewPort, &rBounds, &rViewPort)) {
                COLORREF rgbTint = m_pArea->GetTintColor(CPoint(ptPos.x, m_posZ + ptPos.y), m_listType);
                BOOLEAN bDithered = m_id == m_pArea->m_iPicked;

                if (!m_pArea->m_visibility.IsTileVisible(m_pArea->m_visibility.PointToTile(m_pos))) {
                    if (g_pChitin->cVideo.m_bIs3dAccelerated) {
                        rgbTint = RGB(GetRValue(rgbTint) >> 1, GetGValue(rgbTint) >> 1, GetBValue(rgbTint) >> 1);
                    } else {
                        bFadeOut = TRUE;
                    }
                }

#ifdef IWD2R_IWD2EE
                if (IWD2EE_SEAM_TEST(0x47FA0D, "IEex_Render_Patch.lua:78", iwd2ee::SoftFog())) {
                    bFadeOut = FALSE;
                }
#endif
                pInfinity->FXPrep(rFx, dwFlags, nSurface, ptPos, ptReference);

                if (pInfinity->FXLock(rFx, dwFlags)) {
                    for (BYTE nCell = m_nPileVidCell; nCell > 0; nCell--) {
                        CVidCell* pCell = &(m_pileVidCell[nCell - 1]);

                        if (m_id == m_pArea->m_iPicked
                            && pGame->GetGroup()->GetCount() > 0
                            && nState == 0) {
                            pCell->m_bShadowOn = TRUE;
                        } else {
                            pCell->m_bShadowOn = FALSE;
                        }

                        if (g_pBaldurChitin->pActiveEngine == g_pBaldurChitin->m_pEngineWorld
                            && render::highlight_key::Shows(*g_pBaldurChitin->m_pEngineWorld)) {
                            pCell->m_bShadowOn = TRUE;
                            bHighlightAll = TRUE;
                        }

#ifdef IWD2R_IWD2EE
                        if (IWD2EE_SEAM_TEST(0x47F954, "IEex_Gui_Patch.lua:480", m_id == iwd2ee::QuicklootPile())) {
                            pCell->m_bShadowOn = TRUE;
                            bHighlightAll = TRUE;
                        }
#endif
                        pCell->SetTintColor(rgbTint);

                        pInfinity->FXRender(pCell,
                            ptReference.x,
                            ptReference.y,
                            dwFlags,
                            0);
                    }

                    CRect rGCBounds(rBounds.left, rBounds.top - m_posZ, rBounds.right, rBounds.bottom - m_posZ);

                    if (!bHighlightAll) {
                        pInfinity->FXRenderClippingPolys(ptPos.x,
                            ptPos.y - m_posZ,
                            m_posZ,
                            ptReference,
                            rGCBounds,
                            bDithered,
                            dwFlags);
                    }

                    if (bFadeOut) {
                        pInfinity->FXUnlock(dwFlags, &rFx, ptPos + ptReference);
                    } else {
                        pInfinity->FXUnlock(dwFlags, NULL, CPoint(0, 0));
                    }

                    pInfinity->FXBltFrom(nSurface,
                        rFx,
                        ptPos.x,
                        ptPos.y,
                        ptReference.x,
                        ptReference.y,
                        dwFlags);
                }
            }
        }
    } else if (m_id == m_pArea->m_iPicked
        && m_pArea->m_visibility.IsTileExplored(m_pArea->m_visibility.PointToTile(m_pos))) {
        if (pGame->GetGroup()->GetCount() > 0 && nState == 0) {
            if (CInfinity::TRANSLUCENT_BLTS_ON && !g_pChitin->cVideo.m_bIs3dAccelerated) {
                FillPoly(pArea, pVidMode, nSurface, g_pChitin->GetCurrentVideoMode()->PackColor(rgbPicked));
                bFilled = TRUE;
            }

            m_pArea->GetInfinity()->OutlinePoly(m_pPolygon, m_nPolygon, m_rBounding, rgbPicked);
        }

        if (pGame->m_nState == 2) {
            if (pGame->m_iconIndex == 36) {
                if ((m_trapActivated != 0 && m_trapDetected != 0) || (m_dwFlags & 0x1) != 0) {
                    if (CInfinity::TRANSLUCENT_BLTS_ON && !g_pChitin->cVideo.m_bIs3dAccelerated) {
                        FillPoly(pArea, pVidMode, nSurface, g_pChitin->GetCurrentVideoMode()->PackColor(rgbAction));
                        bFilled = TRUE;
                    }

                    m_pArea->GetInfinity()->OutlinePoly(m_pPolygon, m_nPolygon, m_rBounding, rgbAction);
                }
            } else if (pGame->m_iconIndex == 12) {
                if ((m_dwFlags & 0x1) != 0) {
                    if (CInfinity::TRANSLUCENT_BLTS_ON && !g_pChitin->cVideo.m_bIs3dAccelerated) {
                        FillPoly(pArea, pVidMode, nSurface, g_pChitin->GetCurrentVideoMode()->PackColor(rgbAction));
                        bFilled = TRUE;
                    }

                    m_pArea->GetInfinity()->OutlinePoly(m_pPolygon, m_nPolygon, m_rBounding, rgbAction);
                }
            }
        }
    } else if (m_pArea->m_visibility.IsTileExplored(m_pArea->m_visibility.PointToTile(m_pos))
        && g_pBaldurChitin->pActiveEngine == g_pBaldurChitin->m_pEngineWorld
        && render::highlight_key::Shows(*g_pBaldurChitin->m_pEngineWorld)) {
        if (CInfinity::TRANSLUCENT_BLTS_ON && !g_pChitin->cVideo.m_bIs3dAccelerated) {
            FillPoly(pArea, pVidMode, nSurface, g_pChitin->GetCurrentVideoMode()->PackColor(rgbAction));
            bFilled = TRUE;
        }

        m_pArea->GetInfinity()->OutlinePoly(m_pPolygon, m_nPolygon, m_rBounding, rgbAction);
    }

    if (m_drawPoly > 0) {
        if (CInfinity::TRANSLUCENT_BLTS_ON && !g_pChitin->cVideo.m_bIs3dAccelerated && !bFilled) {
            FillPoly(pArea, pVidMode, nSurface, g_pChitin->GetCurrentVideoMode()->PackColor(rgbDrawPoly));
        }

        m_pArea->GetInfinity()->OutlinePoly(m_pPolygon, m_nPolygon, m_rBounding, rgbDrawPoly);
    }
}

// 0x47FE10
void CGameContainer::RemoveFromArea()
{
    CGameObject::RemoveFromArea();

    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
        CGameObjectArray::THREAD_ASYNCH,
        NULL,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
        // __LINE__: 1597
        UTIL_ASSERT(FALSE);
    }

    delete this;
}

// 0x47FE70
void CGameContainer::SetCursor(LONG nToolTip)
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    switch (pGame->GetState()) {
    case 0:
        if (pGame->GetGroup()->GetCount() == 0) {
            g_pBaldurChitin->GetObjectCursor()->SetCursor(0, FALSE);
        } else {
            g_pBaldurChitin->GetObjectCursor()->SetCursor(2, FALSE);
        }
        break;
    case 1:
    case 3:
        CGameObject::SetCursor(nToolTip);
        break;
    case 2:
        switch (pGame->GetIconIndex()) {
        case 12:
            if ((m_dwFlags & 0x1) != 0) {
                g_pBaldurChitin->GetObjectCursor()->SetCursor(12, FALSE);
            } else {
                CGameObject::SetCursor(nToolTip);
            }
            break;
        case 18:
        case 40:
        case 255:
            CGameObject::SetCursor(nToolTip);
            break;
        case 20:
            g_pBaldurChitin->GetObjectCursor()->SetCursor(20, FALSE);
            break;
        case 36:
            if (1) {
                INT nNewCursor;
                if (m_trapActivated != 0 && m_trapDetected != 0) {
                    nNewCursor = 38;
                } else {
                    if ((m_dwFlags & 0x1) == 0) {
                        CGameObject::SetCursor(nToolTip);
                        break;
                    }

                    nNewCursor = 26;
                }

                g_pBaldurChitin->GetObjectCursor()->SetCursor(nNewCursor, FALSE);

                SHORT nPortrait = g_pBaldurChitin->m_pEngineWorld->GetSelectedCharacter();

                // NOTE: Uninline.
                LONG nCharacterId = pGame->GetCharacterId(nPortrait);

                CGameSprite* pSprite;

                BYTE rc;
                do {
                    rc = pGame->GetObjectArray()->GetShare(nCharacterId,
                        CGameObjectArray::THREAD_ASYNCH,
                        reinterpret_cast<CGameObject**>(&pSprite),
                        INFINITE);
                } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

                if (rc == CGameObjectArray::SUCCESS) {
                    if (nNewCursor == 26) {
                        if (pSprite->GetBaseStats()->m_skills[CGAMESPRITE_SKILL_OPEN_LOCK] == 0) {
                            g_pBaldurChitin->GetObjectCursor()->SetGreyScale(TRUE);
                        }
                    } else {
                        if (pSprite->GetBaseStats()->m_skills[CGAMESPRITE_SKILL_DISABLE_DEVICE] == 0) {
                            g_pBaldurChitin->GetObjectCursor()->SetGreyScale(TRUE);
                        }
                    }

                    pGame->GetObjectArray()->ReleaseShare(nCharacterId,
                        CGameObjectArray::THREAD_ASYNCH,
                        INFINITE);
                }
            }
            break;
        default:
            // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
            // __LINE__: 1694
            UTIL_ASSERT(FALSE);
        }
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
        // __LINE__: 1704
        UTIL_ASSERT(FALSE);
    }
}

// 0x4801A0
void CGameContainer::CompressContainer()
{
    // NOTE: Uninline.
    if (InControl()) {
        POSITION pos = m_lstItems.GetHeadPosition();
        while (pos != NULL) {
            POSITION posOld = pos;
            CItem* pItem = m_lstItems.GetNext(pos);
            if (pItem == NULL) {
                m_lstItems.RemoveAt(posOld);
            }
        }

        RefreshRenderPile();

        g_pBaldurChitin->GetActiveEngine()->UpdateContainerStatus(m_id, -1);

        // NOTE: Uninline.
        if (InControl()) {
            if (g_pChitin->cNetwork.GetSessionOpen() == TRUE) {
                CMessageContainerItems* pContainerItems = new CMessageContainerItems(this,
                    m_id,
                    m_id);

                g_pBaldurChitin->GetMessageHandler()->AddMessage(pContainerItems, FALSE);
            }
        }
    }
}

// 0x4802B0
CItem* CGameContainer::GetItem(SHORT nSlotNum)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 1791
    UTIL_ASSERT(nSlotNum >= 0);

    POSITION pos = m_lstItems.FindIndex(nSlotNum);
    if (pos != NULL) {
        return m_lstItems.GetAt(pos);
    }

    return NULL;
}

// 0x480300
void CGameContainer::SetItem(SHORT nSlotNum, CItem* pItem)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 1826
    UTIL_ASSERT(nSlotNum >= 0);

    // 0x8D3978
    static const CResRef RESREF_AR6051("AR6051");

    if (m_pArea->m_resRef == RESREF_AR6051) {
        sub_480480(nSlotNum, pItem);
    }

    POSITION pos = m_lstItems.FindIndex(nSlotNum);
    if (pos != NULL) {
        m_lstItems.SetAt(pos, pItem);
    } else {
        if (pItem == NULL) {
            return;
        }

        m_lstItems.AddTail(pItem);
    }

    RefreshRenderPile();

    g_pBaldurChitin->GetActiveEngine()->UpdateContainerStatus(m_id, -1);

    if (g_pChitin->cNetwork.GetSessionOpen() == TRUE) {
        // NOTE: Uninline.
        if (InControl()) {
            CMessageContainerItems* pContainerItems = new CMessageContainerItems(this,
                m_id,
                m_id);

            g_pBaldurChitin->GetMessageHandler()->AddMessage(pContainerItems, FALSE);
        }
    }
}

// 0x480480
void CGameContainer::sub_480480(SHORT nSlotNum, CItem* pItem)  // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
{
    // 0x8D3968
    static const CResRef RESREF_60HEART("60HEART");
    // 0x8D3990
    static const CString HC_SLOT_NAME("HCx");  // re-lint: disable RE002 (char-based CString in this tree; no _T in the tree)

    CItem* pHeartItem = pItem;
    if (pHeartItem == NULL) {
        POSITION pos = m_lstItems.FindIndex(nSlotNum);
        if (pos == NULL) {
            return;
        }
        pHeartItem = m_lstItems.GetAt(pos);
        if (pHeartItem == NULL) {
            return;
        }
    }

    BYTE resRef[RESREF_SIZE];
    pHeartItem->cResRef.GetResRef(resRef);
    BYTE cHeartIndex = resRef[RESREF_SIZE - 1];
    resRef[RESREF_SIZE - 1] = '\0';
    if (CResRef(resRef) != RESREF_60HEART) {
        return;
    }

    CString sName(HC_SLOT_NAME);
    sName.SetAt(sName.GetLength() - 1, cHeartIndex);

    CNamedCreatureVariableHash* pNamedCreatures = m_pArea->GetNamedCreatures();
    CVariable* pVariable = pNamedCreatures->FindKey(sName);
    if (pItem == NULL) {
        if (pVariable != NULL && pVariable->m_intValue == m_id) {
            pNamedCreatures->RemoveKey(sName, FALSE, 0);
        }
    } else {
        if (pVariable != NULL) {
            pVariable->m_intValue = m_id;
        } else {
            CVariable variable;
            variable.SetName(sName);
            variable.m_intValue = m_id;
            pNamedCreatures->AddKey(variable);
        }
    }
}

// 0x480760
BOOLEAN CGameContainer::PlaceItemInBlankSlot(CItem* pItem, BOOLEAN bCompressContainer, SHORT nRecommendedSlotNum)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 1993
    UTIL_ASSERT(pItem != NULL);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 1995
    UTIL_ASSERT(nRecommendedSlotNum >= 0);

    CMessageContainerAddItem* pContainerAddItem = new CMessageContainerAddItem(*pItem,
        nRecommendedSlotNum,
        bCompressContainer,
        m_id,
        m_id);

    g_pBaldurChitin->GetMessageHandler()->AddMessage(pContainerAddItem, FALSE);

    g_pBaldurChitin->GetObjectGame()->AddDisposableItem(pItem);

    return TRUE;
}

// 0x4808A0
void CGameContainer::Marshal(CAreaFileContainer** pContainerObject)
{
    CAreaPoint* pPoints;
    DWORD cnt;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 2028
    UTIL_ASSERT(pContainerObject != NULL);

    *pContainerObject = new CAreaFileContainer();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 2037
    UTIL_ASSERT(*pContainerObject != NULL);

    // FIXME: Redundant, memset is a part of constructor.
    memset(*pContainerObject, 0, sizeof(CAreaFileContainer));

    if (m_nPolygon > 0) {
        pPoints = new CAreaPoint[m_nPolygon];

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
        // __LINE__: 2042
        UTIL_ASSERT(pPoints != NULL);

        for (cnt = 0; cnt < m_nPolygon; cnt++) {
            pPoints[cnt].m_xPos = static_cast<WORD>(m_pPolygon[cnt].x);
            pPoints[cnt].m_yPos = static_cast<WORD>(m_pPolygon[cnt].y);
        }

        // The game-file writers resolve the handle (compat/marshal_ptr.h).
        (*pContainerObject)->m_pickPointStart = iwd2r::MarshalPtr(pPoints);
        (*pContainerObject)->m_pickPointCount = m_nPolygon;
    }

    if (m_lstItems.GetCount() > 0) {
        CCreatureFileItem* pItems;
        POSITION pos;

        cnt = 0;
        pos = m_lstItems.GetHeadPosition();
        while (pos != NULL) {
            if (m_lstItems.GetNext(pos) != NULL) {
                cnt++;
            }
        }

        if (cnt > 0) {
            pItems = new CCreatureFileItem[cnt];

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
            // __LINE__: 2064
            UTIL_ASSERT(pItems != NULL)

            // The game-file writers resolve the handle (compat/marshal_ptr.h).
            (*pContainerObject)->m_startingItem = iwd2r::MarshalPtr(pItems);
            (*pContainerObject)->m_itemCount = cnt;

            cnt = 0;
            pos = m_lstItems.GetHeadPosition();
            while (pos != NULL) {
                CItem* pItem = m_lstItems.GetNext(pos);
                if (pItem != NULL) {
                    pItem->GetResRef().GetResRef(pItems[cnt].m_itemId);
                    for (INT ability = 0; ability < 3; ability++) {
                        pItems[cnt].m_usageCount[ability] = pItem->GetUsageCount(ability);
                    }
                    pItems[cnt].m_wear = pItem->m_wear;
                    pItems[cnt].m_dynamicFlags = pItem->m_flags;
                    cnt++;
                }
            }
        }
    }

    (*pContainerObject)->m_boundingRectLeft = static_cast<WORD>(m_rBounding.left);
    (*pContainerObject)->m_boundingRectTop = static_cast<WORD>(m_rBounding.top);
    (*pContainerObject)->m_boundingRectRight = static_cast<WORD>(m_rBounding.right) - 1;
    (*pContainerObject)->m_boundingRectBottom = static_cast<WORD>(m_rBounding.bottom) - 1;
    (*pContainerObject)->m_containerType = m_containerType;
    (*pContainerObject)->m_posX = static_cast<WORD>(m_ptWalkToUse.x);
    (*pContainerObject)->m_posY = static_cast<WORD>(m_ptWalkToUse.y);
    memcpy((*pContainerObject)->m_script, m_scriptRes, RESREF_SIZE);
    strncpy((*pContainerObject)->m_scriptName, m_scriptName, SCRIPTNAME_SIZE);
    (*pContainerObject)->m_lockDifficulty = m_lockDifficulty;
    (*pContainerObject)->m_dwFlags = m_dwFlags;
    (*pContainerObject)->m_trapDetectionDifficulty = m_trapDetectionDifficulty;
    (*pContainerObject)->m_trapRemovalDifficulty = m_trapRemovalDifficulty;
    (*pContainerObject)->m_trapActivated = m_trapActivated;
    (*pContainerObject)->m_trapDetected = m_trapDetected;
    (*pContainerObject)->m_posXTrapOrigin = static_cast<WORD>(m_posTrapOrigin.x);
    (*pContainerObject)->m_posYTrapOrigin = static_cast<WORD>(m_posTrapOrigin.y);
    (*pContainerObject)->m_triggerRange = m_triggerRange;
    (*pContainerObject)->m_triggerRange = m_triggerRange;
    (*pContainerObject)->m_breakDifficulty = m_breakDifficulty;
    strncpy((*pContainerObject)->m_ownedBy, m_ownedBy, SCRIPTNAME_SIZE);
    m_keyType.GetResRef((*pContainerObject)->m_keyType);
}

// 0x480C00
void CGameContainer::MarshalMessage(BYTE** pData, DWORD* dwSize)
{
    CResRef areaResRef;
    DWORD cnt;
    CAreaFileContainer cContainerObject;
    WORD nItems;
    CItem* tempItem;
    BYTE nAreaStringLength;
    CCreatureFileItem* pItems;
    CAreaPoint* pPoints;
    CString sAreaString;
    POSITION pos;

    if (m_nPolygon > 0) {
        pPoints = new CAreaPoint[m_nPolygon];

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
        // __LINE__: 2149
        UTIL_ASSERT(pPoints != NULL);

        for (cnt = 0; cnt < m_nPolygon; cnt++) {
            pPoints[cnt].m_xPos = static_cast<WORD>(m_pPolygon[cnt].x);
            pPoints[cnt].m_yPos = static_cast<WORD>(m_pPolygon[cnt].y);
        }

        cContainerObject.m_pickPointStart = 0;
        cContainerObject.m_pickPointCount = m_nPolygon;
    }

    pItems = NULL;
    // The count starts at 0 before the list is looked at (0x480D09): an
    // empty pile (a new ground pile) marshals no items.
    nItems = 0;
    if (m_lstItems.GetCount() > 0) {
        pos = m_lstItems.GetHeadPosition();
        while (pos != NULL) {
            tempItem = m_lstItems.GetNext(pos);
            if (tempItem != NULL) {
                nItems++;
            }
        }

        if (nItems > 0) {
            pItems = new CCreatureFileItem[nItems];

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
            // __LINE__: 2173
            UTIL_ASSERT(pItems != NULL)

            // FIXME: Unsafe x64 conversion.
            cContainerObject.m_startingItem = 0;
            cContainerObject.m_itemCount = nItems;

            cnt = 0;
            pos = m_lstItems.GetHeadPosition();
            while (pos != NULL) {
                tempItem = m_lstItems.GetNext(pos);
                if (tempItem != NULL) {
                    tempItem->GetResRef().GetResRef(pItems[cnt].m_itemId);
                    for (INT ability = 0; ability < 3; ability++) {
                        pItems[cnt].m_usageCount[ability] = tempItem->GetUsageCount(ability);
                    }
                    pItems[cnt].m_wear = tempItem->m_wear;
                    pItems[cnt].m_dynamicFlags = tempItem->m_flags;
                    cnt++;
                }
            }

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
            // __LINE__: 2191
            UTIL_ASSERT(cnt == nItems)
        }
    }

    cContainerObject.m_boundingRectLeft = static_cast<WORD>(m_rBounding.left);
    cContainerObject.m_boundingRectTop = static_cast<WORD>(m_rBounding.top);
    cContainerObject.m_boundingRectRight = static_cast<WORD>(m_rBounding.right) - 1;
    cContainerObject.m_boundingRectBottom = static_cast<WORD>(m_rBounding.bottom) - 1;
    cContainerObject.m_containerType = m_containerType;
    cContainerObject.m_posX = static_cast<WORD>(m_ptWalkToUse.x);
    cContainerObject.m_posY = static_cast<WORD>(m_ptWalkToUse.y);
    memcpy(cContainerObject.m_script, m_scriptRes, RESREF_SIZE);
    strncpy(cContainerObject.m_scriptName, m_scriptName, SCRIPTNAME_SIZE);
    cContainerObject.m_lockDifficulty = m_lockDifficulty;
    cContainerObject.m_dwFlags = m_dwFlags;
    cContainerObject.m_trapDetectionDifficulty = m_trapDetectionDifficulty;
    cContainerObject.m_trapRemovalDifficulty = m_trapRemovalDifficulty;
    cContainerObject.m_trapActivated = m_trapActivated;
    cContainerObject.m_trapDetected = m_trapDetected;
    cContainerObject.m_posXTrapOrigin = static_cast<WORD>(m_posTrapOrigin.x);
    cContainerObject.m_posYTrapOrigin = static_cast<WORD>(m_posTrapOrigin.y);
    cContainerObject.m_triggerRange = m_triggerRange;
    cContainerObject.m_triggerRange = m_triggerRange;
    cContainerObject.m_breakDifficulty = m_breakDifficulty;
    strncpy(cContainerObject.m_ownedBy, m_ownedBy, SCRIPTNAME_SIZE);
    m_keyType.GetResRef(cContainerObject.m_keyType);

    *dwSize = 0;

    areaResRef = m_pArea->m_resRef;
    areaResRef.CopyToString(sAreaString);
    nAreaStringLength = sAreaString.GetLength();

    *dwSize += sizeof(CAreaFileContainer)
        + sizeof(BYTE)
        + sizeof(WORD)
        + sizeof(WORD)
        + nAreaStringLength
        + sizeof(CAreaPoint) * m_nPolygon
        + sizeof(CCreatureFileItem) * nItems;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 2228
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE_CGAMECONTAINER);

    *pData = STATICBUFFER;

    cnt = 0;

    *reinterpret_cast<BYTE*>(*pData + cnt) = nAreaStringLength;
    cnt += sizeof(BYTE);

    memcpy(*pData + cnt, sAreaString.GetBuffer(nAreaStringLength), nAreaStringLength);
    cnt += nAreaStringLength;

    *reinterpret_cast<WORD*>(*pData + cnt) = m_nPolygon;
    cnt += sizeof(WORD);

    *reinterpret_cast<WORD*>(*pData + cnt) = nItems;
    cnt += sizeof(WORD);

    memcpy(*pData + cnt, &cContainerObject, sizeof(CAreaFileContainer));
    cnt += sizeof(CAreaFileContainer);

    if (m_nPolygon > 0) {
        memcpy(*pData + cnt, pPoints, sizeof(CAreaPoint) * m_nPolygon);
        cnt += sizeof(CAreaPoint) * m_nPolygon;
    }

    if (pItems != NULL) {
        memcpy(*pData + cnt, pItems, sizeof(CCreatureFileItem) * nItems);
        cnt += sizeof(CCreatureFileItem) * nItems;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 2261
    UTIL_ASSERT(cnt == *dwSize);

    if (m_nPolygon > 0) {
        delete[] pPoints;
    }

    if (pItems != NULL) {
        delete[] pItems;
    }
}

// 0x481160
void CGameContainer::RefreshRenderPile()
{
    if (m_containerType == 4) {
        m_nPileVidCell = 0;

        POSITION pos = m_lstItems.GetHeadPosition();
        while (pos != NULL && m_nPileVidCell < 3) {
            CItem* pItem = m_lstItems.GetNext(pos);
            if (pItem != NULL) {
                m_pileVidCell[m_nPileVidCell].SetResRef(pItem->GetGroundIcon(), FALSE, TRUE, TRUE);

                if (m_pileVidCell[m_nPileVidCell].cResRef != "") {
                    m_pileVidCell[m_nPileVidCell].SequenceSet(0);
                    m_pileVidCell[m_nPileVidCell].FrameSet(0);
                    m_nPileVidCell++;
                }
            }
        }
    }
}

// 0x481350
void CGameContainer::OpenContainer(const CAIObjectType& user)
{
    CMessage* message;
    if (m_trapActivated != 0) {
        CAITrigger opened(CAITrigger::OPENED, user, 0);
        m_pendingTriggers.AddTail(new CAITrigger(opened));

        message = new CMessageSetTrigger(opened, m_id, m_id);
        g_pBaldurChitin->GetMessageHandler()->AddMessage(message, FALSE);

        CAIObjectType type;
        type.m_sName = CString(m_ownedBy);

        LONG targetId = g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->sub_46DAE0(m_pos.x,
            m_pos.y,
            type,
            500,
            0,
            0,
            0,
            0,
            0);

        message = new CMessageSetTrigger(CAITrigger(CAITrigger::OPENED, 0), m_id, targetId);
        g_pBaldurChitin->GetMessageHandler()->AddMessage(message, FALSE);

        if ((m_dwFlags & 0x8) == 0) {
            m_trapActivated = 0;

            message = new CMessageContainerStatus(m_dwFlags,
                m_trapActivated,
                m_trapDetected,
                m_id,
                m_id);
            g_pBaldurChitin->GetMessageHandler()->AddMessage(message, FALSE);
        }
    }
}

// 0x481750
void CGameContainer::SetFlags(DWORD dwFlags)
{
    m_dwFlags = dwFlags;
}

// 0x481760
void CGameContainer::SetTrapActivated(WORD active)
{
    m_trapActivated = active;
}

// 0x481770
void CGameContainer::SetTrapDetected(WORD state)
{
    m_trapDetected = state;
}

// 0x481780
void CGameContainer::SetDrawPoly(SHORT time)
{
    if (m_drawPoly != time) {
        if (!g_pBaldurChitin->GetBaldurMessage()->m_bInMessageSetDrawPoly) {
            CMessageSetDrawPoly* pMessage = new CMessageSetDrawPoly(time, GetId(), GetId());
            g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);
        }
    }
    m_drawPoly = time;
}

// 0x4817F0
SHORT CGameContainer::FindItemSlot(const CResRef& res)
{
    POSITION pos = m_lstItems.GetHeadPosition();

    SHORT nSlot = 0;
    while (pos != NULL) {
        CItem* pItem = m_lstItems.GetNext(pos);
        if (pItem != NULL && pItem->GetResRef() == res) {
            return nSlot;
        }

        nSlot++;
    }

    return -1;
}

// 0x481830
SHORT CGameContainer::CountItem(const CResRef& res)
{
    POSITION pos = m_lstItems.GetHeadPosition();

    SHORT nCount = 0;
    while (pos != NULL) {
        CItem* pItem = m_lstItems.GetNext(pos);
        if (pItem != NULL && pItem->GetResRef() == res) {
            if (pItem->GetMaxStackable() > 1) {
                nCount += pItem->GetUsageCount(0);
            } else {
                nCount++;
            }
        }
    }

    return nCount;
}

// The container's polygon filled with dwColor (in the surface's format)
// through the FX surface, piece by piece: each of the rectangles that cover
// it (field_8D6) that is on screen.
//
// 0x481A10
void CGameContainer::FillPoly(CGameArea* pArea, CVidMode* pVidMode, INT nSurface, DWORD dwColor)
{
    CInfinity* pInfinity = pArea->GetInfinity();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
    // __LINE__: 2691
    UTIL_ASSERT(pInfinity != NULL && pVidMode != NULL);

    CRect rViewPort;
    rViewPort.left = m_pArea->GetInfinity()->nCurrentX;
    rViewPort.top = m_pArea->GetInfinity()->nCurrentY;
    rViewPort.right = m_pArea->GetInfinity()->rViewPort.Width() + rViewPort.left;
    rViewPort.bottom = m_pArea->GetInfinity()->rViewPort.Height() + rViewPort.top;

    INT nRects = field_8D6.GetSize();
    CPoint ptReference(0, 0);

    CVidPoly cPoly;
    cPoly.SetPoly(reinterpret_cast<WORD*>(field_8EA), m_nPolygon);

    for (INT nRect = 0; nRect < nRects; nRect++) {
        CRect* pRect = field_8D6[nRect];
        if (pRect != NULL) {
            CRect rIntersect;
            IntersectRect(&rIntersect, &rViewPort, pRect);

            CRect rClip(rIntersect);
            if (rIntersect.left != 0 || rIntersect.right != 0 || rIntersect.top != 0 || rIntersect.bottom != 0) {
                CPoint ptPos(rIntersect.left, rIntersect.top);

                CRect rFx(rIntersect);
                OffsetRect(&rFx, -rIntersect.left, -rIntersect.top);

                if (pInfinity->FXPrep(rFx, CInfinity::FXPREP_COPYFROMBACK, nSurface, ptPos, ptReference)) {
                    if (pInfinity->FXLock(rFx, 0)) {
                        static_cast<CVidInf*>(pVidMode)->FXRender(&cPoly, rClip, dwColor, 0x10, ptPos, FALSE);

                        if (pInfinity->FXUnlock(0, NULL, CPoint(0, 0))) {
                            pInfinity->FXBltFrom(nSurface,
                                rFx,
                                ptPos.x,
                                ptPos.y,
                                ptReference.x,
                                ptReference.y,
                                0);
                        }
                    }
                }
            }
        }
    }
}

// Counts the items whose resref does NOT equal sItem: a stackable item adds
// its usage count, a bag-type item (0x3A) adds the number of items inside
// the bag, everything else adds one, and the named item adds nothing.
// EvaluateStatusTrigger (0x453840) reads this in its container arms.
//
// 0x481C50
SHORT CGameContainer::CountItemExcept(CString sItem)
{
    SHORT nCount = 0;

    POSITION pos = m_lstItems.GetHeadPosition();
    while (pos != NULL) {
        CItem* pItem = m_lstItems.GetNext(pos);
        if (pItem == NULL) {
            // 0x481C83: a NULL entry ends the walk.
            break;
        }

        if (pItem->GetResRef() == sItem) {
            // 0x481C9D: the named item counts nothing.
            continue;
        }

        if (pItem->GetMaxStackable() > 1) {
            nCount += pItem->GetUsageCount(0);
        } else if (pItem->GetItemType() == 0x3A) {
            nCount += g_pBaldurChitin->GetObjectGame()->GetNumberOfItemsInBag(pItem->GetResRef(),
                CString(""));
        } else {
            nCount++;
        }
    }

    return nCount;
}

// DropInventoryEXExclude: every item whose resref does not equal sItem moves
// to the container's ground pile; the named item stays. A missing area or an
// empty list is nothing to drop; a ground pile that cannot be acquired fails
// the action. A dropped slot is compressed away while the slot counter still
// advances, so the item shifted into a dropped slot is skipped - the exe
// walks it that way, and so does this port.
//
// 0x481D30
SHORT CGameContainer::DropInventoryEXExclude(CString sItem)
{
    if (m_pArea == NULL) {
        return ACTION_DONE;
    }

    if (m_lstItems.GetCount() <= 0) {
        return ACTION_DONE;
    }

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    BOOL bDenied = FALSE;
    CGameContainer* pGroundPile = NULL;
    LONG nGroundPileId = 0;

    // The list count is re-read every pass, so the loop ends once the
    // compressed list catches up with the slot counter.
    for (SHORT nSlotNum = 0; nSlotNum < m_lstItems.GetCount(); nSlotNum++) {
        if (!bDenied) {
            nGroundPileId = pGame->GetGroundPile(m_id);
            if (nGroundPileId == CGameObjectArray::INVALID_INDEX) {
                return ACTION_ERROR;
            }

            if (pGame->GetObjectArray()->GetDeny(nGroundPileId,
                    CGameObjectArray::THREAD_ASYNCH,
                    reinterpret_cast<CGameObject**>(&pGroundPile),
                    INFINITE)
                != CGameObjectArray::SUCCESS) {
                return ACTION_ERROR;
            }

            bDenied = TRUE;
        }

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CGameContainer.cpp
        // __LINE__: 1791
        UTIL_ASSERT(nSlotNum >= 0);

        POSITION pos = m_lstItems.FindIndex(nSlotNum);
        CItem* pItem = (pos != NULL) ? m_lstItems.GetAt(pos) : NULL;

        BOOL bCompress = TRUE;
        if (pItem != NULL) {
            if (pItem->GetResRef() != sItem) {
                pGroundPile->PlaceItemInBlankSlot(pItem, TRUE, 0x7FFF);
                SetItem(nSlotNum, NULL);
            } else {
                // 0x481E42: the named item stays, and the list is not
                // compressed for it.
                bCompress = FALSE;
            }
        }

        if (bCompress) {
            CompressContainer();
        }
    }

    if (bDenied) {
        pGame->GetObjectArray()->ReleaseDeny(nGroundPileId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    return ACTION_DONE;
}

// RemoveItem: the slot's item goes to the game's disposable list, the slot
// leaves the list, and - on the AR6051 endgame area - sub_480480 clears the
// slot's render state too. The area resref is read without a null check, as
// the original does. The container-add message that follows carries a
// default-constructed item, not the removed one, and goes out even when the
// slot number found nothing.
//
// 0x481EB0
void CGameContainer::RemoveItem(SHORT nSlotNum)
{
    POSITION pos = m_lstItems.FindIndex(nSlotNum);
    if (pos != NULL) {
        CItem* pItem = m_lstItems.GetAt(pos);
        if (pItem != NULL) {
            g_pBaldurChitin->GetObjectGame()->AddDisposableItem(pItem);
        }

        if (m_pArea->m_resRef == RESREF_AR6051) {
            sub_480480(nSlotNum, NULL);
        }

        m_lstItems.RemoveAt(pos);
    }

    CMessageContainerAddItem* pMessage = new CMessageContainerAddItem(CItem(),
        0x7FFF,
        TRUE,
        m_id,
        m_id);
    g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);
}

// FIXME: `scriptRes` should be reference.
//
// 0x45FE90
void CGameContainer::SetScriptRes(CString scriptRes)
{
    memset(m_scriptRes, 0, RESREF_SIZE);

    for (int index = 0; index < RESREF_SIZE && index < scriptRes.GetLength(); index++) {
        m_scriptRes[index] = scriptRes[index];
    }
}

// 0x45B930
SHORT CGameContainer::GetNumItems()
{
    return static_cast<SHORT>(m_lstItems.GetCount());
}

// 0x47D850
BOOLEAN CGameContainer::CompressTime(DWORD deltaTime)
{
    // 0x47D877: the polygon-draw timer ages by an unsigned compare of the
    // sign-extended value; anything older than the delta clamps to zero.
    if (static_cast<DWORD>(static_cast<INT>(m_drawPoly)) >= deltaTime) {
        m_drawPoly = static_cast<SHORT>(m_drawPoly - static_cast<INT>(deltaTime));
    } else {
        m_drawPoly = 0;
    }

    BOOLEAN bRet = TRUE;

    // 0x47D8A2: less than a full day of compression leaves the pile alone.
    if (deltaTime <= CTimerWorld::TIMESCALE_MSEC_PER_DAY) {
        return TRUE;
    }

    // 0x47D8AE: only ground piles (type 4) decay.
    if (m_containerType != 4) {
        return TRUE;
    }

    POSITION pos = m_lstItems.GetHeadPosition();
    while (pos != NULL) {
        POSITION posSave = pos;
        CItem* pItem = m_lstItems.GetNext(pos);

        if (pItem == NULL) {
            // 0x47D8EE: drop the empty node without deleting anything.
            m_lstItems.RemoveAt(posSave);
            continue;
        }

        if (pItem->GetItemType() == 0x3A) {
            // 0x3A: bag-type item (gem bag, quiver, ...). Its contents are
            // aged through the owning store.
            CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
            CItem tempItem;

            if (g_pChitin->cNetwork.m_bConnectionEstablished == FALSE) {
                // 0x47DD94: no session — the bag's store is a local copy.
                CStore store(pItem->cResRef);

                if (store.m_header.m_nStoreType == 4) {
                    // 0x47DDBA: the bound is the line count ([store+0xFC],
                    // m_lInventory's count), not GetNumItems(), which sums
                    // the stock.
                    for (INT i = 0; i < store.m_lInventory.GetCount(); i++) {
                        store.GetItem(i, tempItem);

                        if (tempItem.GetFlagsFile() & 1) {
                            // 0x47DDEC: the local message carries only the
                            // identity, stack counts and flags — not the
                            // full item copy the network path sends.
                            CMessageContainerAddItem* pMessage = new CMessageContainerAddItem(CItem(), 0x7FFF, FALSE, m_id, m_id);
                            pMessage->m_item.SetResRef(tempItem.cResRef, TRUE);
                            pMessage->m_item.m_useCount1 = tempItem.m_useCount1;
                            pMessage->m_item.m_useCount2 = tempItem.m_useCount2;
                            pMessage->m_item.m_useCount3 = tempItem.m_useCount3;
                            pMessage->m_item.m_wear = tempItem.m_wear;
                            pMessage->m_item.m_flags = tempItem.m_flags;
                            g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);
                            bRet = FALSE;
                        }

                        // 0x47DEA4: every pass takes one off a line (a
                        // stackable line loses one, any other line goes),
                        // the count is re-read and i advances anyway, so an
                        // emptied line makes the walk skip the next one. The
                        // original behaves that way; keep it.
                        store.RemoveItemExt(tempItem.cResRef, tempItem.m_flags, -1, 1, NULL);
                    }

                    // 0x47DED5
                    store.Marshal(pGame->m_sTempDir);
                }
            } else {
                // 0x47D945: a session is up — the bag ages through the
                // shared store, host and client each in their own way.
                CStore store;
                BOOLEAN bDemanded = FALSE;

                if (g_pChitin->cNetwork.m_bIsHost != FALSE) {
                    // 0x47DADF: the host owns the master copy.
                    pGame->DemandServerStore(pItem->cResRef, TRUE);
                    store.SetResRef(pItem->cResRef);
                } else {
                    // 0x47D970: the client works from its local copy and
                    // demands a fresh one only when the copy is stale.
                    store.SetResRef(pItem->cResRef);

                    if (store.m_bLocalCopy == FALSE
                        || memcmp(store.m_pVersion, "STORV9.0", 8) != 0) {
                        // 0x47D9A6: nonzero means the demand went through.
                        if (g_pBaldurChitin->m_cBaldurMessage.DemandResourceFromServer(
                                pItem->cResRef.GetResRefStr(), 1014, TRUE, TRUE, TRUE)
                            == FALSE) {
                            // 0x47D9F4: broken session — drop it and skip
                            // this item entirely, no item-flags tail.
                            // NOTE: the original jumps to 0x47DF45, past the
                            // store of the walk position at 0x47DF41, so the
                            // next item's RemoveAt reuses this bag's POSITION
                            // (and deletes the wrong node's item). The port
                            // keeps the walk position right.
                            g_pChitin->cNetwork.CloseSession(TRUE);
                            continue;
                        }

                        store.SetResRef(pItem->cResRef);
                        bDemanded = TRUE;
                    }
                }

                if (store.m_header.m_nStoreType == 4) {
                    if (g_pChitin->cNetwork.m_bIsHost == FALSE && bDemanded == FALSE) {
                        // 0x47DA82: demand the store through the message
                        // channel.
                        bDemanded = TRUE;
                        g_pBaldurChitin->GetMessageHandler()->AddMessage(
                            new CMessageStoreDemand(pItem->cResRef, CGameObjectArray::INVALID_INDEX, CGameObjectArray::INVALID_INDEX),
                            FALSE);
                    }

                    // 0x47DB1E: the line count again, re-read each pass.
                    for (INT i = 0; i < store.m_lInventory.GetCount(); i++) {
                        store.GetItem(i, tempItem);

                        if (tempItem.GetFlagsFile() & 1) {
                            // 0x47DB56: unlike the local path the network
                            // message carries the full item copy.
                            g_pBaldurChitin->GetMessageHandler()->AddMessage(
                                new CMessageContainerAddItem(tempItem, 0x7FFF, FALSE, m_id, m_id),
                                FALSE);
                            bRet = FALSE;
                        }

                        // 0x47DBE1: every item leaves the store.
                        g_pBaldurChitin->GetMessageHandler()->AddMessage(
                            new CMessageStoreRemoveItem(pItem->cResRef, pItem->cResRef, i, 1, pItem->m_flags, m_id, m_id),
                            FALSE);
                    }

                    if (g_pChitin->cNetwork.m_bIsHost == FALSE
                        && g_pChitin->cNetwork.m_bConnectionEstablished != FALSE) {
                        // 0x47DCA0
                        CStore::InvalidateStore(pItem->cResRef);
                    }
                }

                if (g_pChitin->cNetwork.m_bIsHost != FALSE) {
                    // 0x47DCC5
                    pGame->ReleaseServerStore(store.m_resRef);
                } else if (bDemanded != FALSE) {
                    // 0x47DD01
                    g_pBaldurChitin->GetMessageHandler()->AddMessage(
                        new CMessageStoreRelease(store.m_resRef, CGameObjectArray::INVALID_INDEX, CGameObjectArray::INVALID_INDEX),
                        FALSE);
                }
            }

            // 0x47DEEB: fall through to the item-flags tail.
        }

        // 0x47DF1B: keep flagged items, drop everything else.
        if (pItem->GetFlagsFile() & 1) {
            bRet = FALSE;
        } else {
            m_lstItems.RemoveAt(posSave);
            delete pItem;
        }
    }

    // 0x47DF53: an emptied pile takes its container with it.
    RefreshRenderPile();
    if (bRet) {
        m_bDeleteMe = TRUE;
        return FALSE;
    }
    return TRUE;
}

// 0x482040
SHORT CGameContainer::SpellHitEffect(CGameAIBase* pHitObject, const CPoint& ptTarget,
    LONG targetId, DWORD nType, LONG nHeight)
{
    WORD projectileType;
    CProjectile* pProjectile;

    // 0x482065: 0xd2 fires the plain area projectile decoded from the hit
    // object itself; every other type decodes through the spell-hit table
    // and reports its type offset by 0x1000 in the message.
    if (nType != 0xd2) {
        pProjectile = CProjectile::DecodeSpellHitProjectile(nType, NULL, FALSE);
        projectileType = static_cast<WORD>(nType + 0x1000);
    } else {
        pProjectile = CProjectile::DecodeProjectile(0xd3, pHitObject, 0);
        projectileType = static_cast<WORD>(nType);
    }

    // 0x4820a3: a failed allocation still passes the NULL message on.
    g_pBaldurChitin->GetMessageHandler()->AddMessage(
        new CMessageFireProjectile(projectileType, targetId, ptTarget, nHeight, m_id, m_id, 0),
        FALSE);

    // 0x482119: Fire through vtable slot 0x6C with the point copied by value.
    pProjectile->Fire(m_pArea, m_id, targetId, ptTarget, nHeight, static_cast<SHORT>(nType));

    // 0x482120: the action return is the global ACTION_DONE word.
    return ACTION_DONE;
}
