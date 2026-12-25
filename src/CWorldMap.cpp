#include "CWorldMap.h"

#include "CBaldurChitin.h"
#include "CGameArea.h"
#include "CInfGame.h"
#include "CUtil.h"
#include "msvc_atol.h"

// 0x558870
CWorldMap::CWorldMap()
{
    m_cHeader.m_nMapCount = 0;
    m_cHeader.m_nMapOffset = 0;
    m_cHeader.m_nMapCount = 0;
    m_cHeader.m_nMapOffset = 0;
    m_pData = NULL;
    m_ppAreas = NULL;
    m_ppLinks = NULL;
}

// 0x5588A0
CWorldMap::~CWorldMap()
{
    ClearData();
}

// 0x5588B0
void CWorldMap::ClearData()
{
    if (m_ppAreas != NULL) {
        for (DWORD nIndex = 0; nIndex < m_cHeader.m_nMapCount; nIndex++) {
            if (m_ppAreas != NULL) {
                delete[] m_ppAreas[nIndex];
                m_ppAreas[nIndex] = NULL;
            }
        }

        delete[] m_ppAreas;
        m_ppAreas = NULL;
    }

    if (m_ppLinks != NULL) {
        for (DWORD nIndex = 0; nIndex < m_cHeader.m_nMapCount; nIndex++) {
            if (m_ppLinks != NULL) {
                delete[] m_ppLinks[nIndex];
                m_ppLinks[nIndex] = NULL;
            }
        }

        delete[] m_ppLinks;
        m_ppLinks = NULL;
    }

    if (m_pData != NULL) {
        delete[] m_pData;
        m_pData = NULL;
    }

    m_cHeader.m_nMapCount = 0;
    m_cHeader.m_nMapOffset = 0;
}

// 0x558960
void CWorldMap::SetResRef(const CResRef& cResRef)
{
    CWorldMapFile cWorldMapFile;

    ClearData();

    m_cResRef = cResRef;

    cWorldMapFile.SetResRef(cResRef, TRUE, TRUE);

    // NOTE: Uninline.
    BYTE* pData = cWorldMapFile.GetData();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 249
    UTIL_ASSERT(pData != NULL);

    // NOTE: Uninline.
    DWORD nData = cWorldMapFile.GetDataSize();

    DWORD cnt = 8;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 254
    UTIL_ASSERT(cnt <= nData);

    m_cHeader = *reinterpret_cast<CWorldMapHeader*>(pData + cnt);
    cnt += sizeof(CWorldMapHeader);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 258
    UTIL_ASSERT(m_cHeader.m_nMapCount > 0);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 260
    UTIL_ASSERT(cnt <= nData);

    m_pData = new CWorldMapData[m_cHeader.m_nMapCount];

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 264
    UTIL_ASSERT(m_pData);

    m_ppAreas = new CWorldMapArea*[m_cHeader.m_nMapCount];

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 266
    UTIL_ASSERT(m_ppAreas);

    m_ppLinks = new CWorldMapLinks*[m_cHeader.m_nMapCount];

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 268
    UTIL_ASSERT(m_ppLinks);

    DWORD nMap;

    for (nMap = 0; nMap < m_cHeader.m_nMapCount; nMap++) {
        cnt = m_cHeader.m_nMapOffset + sizeof(CWorldMapData) * nMap;

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
        // __LINE__: 274
        UTIL_ASSERT(cnt <= nData);

        memcpy(&(m_pData[nMap]), pData + cnt, sizeof(CWorldMapData));
    }

    for (nMap = 0; nMap < m_cHeader.m_nMapCount; nMap++) {
        DWORD nAreas = m_pData[nMap].m_nAreas;
        if (nAreas != 0) {
            m_ppAreas[nMap] = new CWorldMapArea[nAreas];

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
            // __LINE__: 284
            UTIL_ASSERT(m_ppAreas[nMap] != NULL);

            for (DWORD nArea = 0; nArea < nAreas; nArea++) {
                cnt = m_pData[nMap].m_nAreasOffset + sizeof(CWorldMapArea) * nArea;

                // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
                // __LINE__: 289
                UTIL_ASSERT(cnt + sizeof(CWorldMapArea) <= nData);

                memcpy(&(m_ppAreas[nMap][nArea]), pData + cnt, sizeof(CWorldMapArea));
            }
        } else {
            m_ppAreas[nMap] = NULL;
        }
    }

    for (nMap = 0; nMap < m_cHeader.m_nMapCount; nMap++) {
        DWORD nLinks = m_pData[nMap].m_nLinks;
        if (nLinks != 0) {
            m_ppLinks[nMap] = new CWorldMapLinks[nLinks];

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
            // __LINE__: 305
            UTIL_ASSERT(m_ppLinks[nMap] != NULL);

            for (DWORD nLink = 0; nLink < nLinks; nLink++) {
                cnt = m_pData[nMap].m_nOffsetToLinks + sizeof(CWorldMapLinks) * nLink;

                // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
                // __LINE__: 310
                UTIL_ASSERT(cnt + sizeof(CWorldMapLinks) <= nData);

                memcpy(&(m_ppLinks[nMap][nLink]), pData + cnt, sizeof(CWorldMapLinks));
            }
        } else {
            m_ppLinks[nMap] = NULL;
        }
    }

    // NOTE: Uninline.
    cWorldMapFile.Release();
}

// 0x558F40
void CWorldMap::Marshal(const CString& sFilePath)
{
    CWorldMapFile cWorldMapFile;
    DWORD nMap;

    DWORD nData = sizeof(CWorldMapData) * m_cHeader.m_nMapCount + 16;
    for (nMap = 0; nMap < m_cHeader.m_nMapCount; nMap++) {
        nData += sizeof(CWorldMapArea) * m_pData[nMap].m_nAreas + sizeof(CWorldMapLinks) * m_pData[nMap].m_nLinks;
    }

    BYTE* pData = new BYTE[nData];

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 363
    UTIL_ASSERT(pData != NULL);

    memset(pData, 0, nData);

    memcpy(pData, "WMAPV1.0", 8);
    DWORD cnt = 8;

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 369
    UTIL_ASSERT(cnt <= nData);

    m_cHeader.m_nMapOffset = 16;
    *reinterpret_cast<CWorldMapHeader*>(pData + cnt) = m_cHeader;
    cnt += sizeof(CWorldMapHeader);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 375
    UTIL_ASSERT(cnt <= nData);

    DWORD nAreasOffset = sizeof(CWorldMapData) * m_cHeader.m_nMapCount + 16;
    DWORD nLinksOffset = nAreasOffset;
    for (nMap = 0; nMap < m_cHeader.m_nMapCount; nMap++) {
        nLinksOffset += sizeof(CWorldMapArea) * m_pData[nMap].m_nAreas;
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 385
    UTIL_ASSERT(nAreasOffset <= nData);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 386
    UTIL_ASSERT(nLinksOffset <= nData);

    for (nMap = 0; nMap < m_cHeader.m_nMapCount; nMap++) {
        m_pData[nMap].m_nAreasOffset = nAreasOffset;
        m_pData[nMap].m_nOffsetToLinks = nLinksOffset;
        memcpy(pData + cnt, &(m_pData[nMap]), sizeof(CWorldMapData));

        nAreasOffset += sizeof(CWorldMapArea) * m_pData[nMap].m_nAreas;

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
        // __LINE__: 395
        UTIL_ASSERT(nAreasOffset <= nData);

        nLinksOffset += sizeof(CWorldMapLinks) * m_pData[nMap].m_nLinks;

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
        // __LINE__: 397
        UTIL_ASSERT(nLinksOffset <= nData);

        cnt += sizeof(CWorldMapData);

        // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
        // __LINE__: 399
        UTIL_ASSERT(cnt <= nData);
    }

    for (nMap = 0; nMap < m_cHeader.m_nMapCount; nMap++) {
        if (m_pData[nMap].m_nAreas != 0) {
            memcpy(pData + cnt, m_ppAreas[nMap], sizeof(CWorldMapArea) * m_pData[nMap].m_nAreas);
            cnt += sizeof(CWorldMapArea) * m_pData[nMap].m_nAreas;

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
            // __LINE__: 409
            UTIL_ASSERT(cnt <= nData);
        }
    }

    for (nMap = 0; nMap < m_cHeader.m_nMapCount; nMap++) {
        if (m_pData[nMap].m_nLinks != 0) {
            memcpy(pData + cnt, m_ppLinks[nMap], sizeof(CWorldMapLinks) * m_pData[nMap].m_nLinks);
            cnt += sizeof(CWorldMapLinks) * m_pData[nMap].m_nLinks;

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
            // __LINE__: 420
            UTIL_ASSERT(cnt <= nData);
        }
    }

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 424
    UTIL_ASSERT(cnt == nData);

    cWorldMapFile.SetResRef(m_cResRef, TRUE, TRUE);
    cWorldMapFile.GetRes()->Write(sFilePath, pData, nData);

    delete[] pData;
}

// 0x559490
CWorldMapData* CWorldMap::GetMap(DWORD nMap)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 453
    UTIL_ASSERT(nMap < m_cHeader.m_nMapCount);

    return &(m_pData[nMap]);
}

// 0x5594D0
CSize CWorldMap::GetMapSize(DWORD nMap)
{
    // NOTE: Uninline.
    CWorldMapData* pData = GetMap(nMap);

    return CSize(pData->m_nWidth * (g_pBaldurChitin->field_4A28 ? 2 : 1),
        pData->m_nHeight * (g_pBaldurChitin->field_4A28 ? 2 : 1));
}

// 0x559540
CSize CWorldMap::GetAreaPosition(CWorldMapArea* pArea)
{
    return CSize(pArea->m_mapLocationX * (g_pBaldurChitin->field_4A28 ? 2 : 1),
        pArea->m_mapLocationY * (g_pBaldurChitin->field_4A28 ? 2 : 1));
}

// 0x559580
DWORD CWorldMap::GetNumAreas(DWORD nMap)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 533
    UTIL_ASSERT(nMap < m_cHeader.m_nMapCount);

    return m_pData[nMap].m_nAreas;
}

// 0x5595C0
CWorldMapArea* CWorldMap::GetArea(DWORD nMap, DWORD nArea)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 559
    UTIL_ASSERT(nMap < m_cHeader.m_nMapCount);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 560
    UTIL_ASSERT(nArea < m_pData[nMap].m_nAreas);

    return &(m_ppAreas[nMap][nArea]);
}

// 0x559630
CWorldMapLinks* CWorldMap::GetLink(DWORD nMap, DWORD nLink)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 586
    UTIL_ASSERT(nMap < m_cHeader.m_nMapCount);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 587
    UTIL_ASSERT(nLink < m_pData[nMap].m_nLinks);

    return &(m_ppLinks[nMap][nLink]);
}

// 0x5596A0
BOOL CWorldMap::GetAreaIndex(DWORD nMap, const CResRef& cResArea, DWORD& nArea)
{
    CString v1;

    CPoint pt;
    CString sArea(cResArea.GetResRefStr());
    if (g_pBaldurChitin->GetObjectGame()->GetRuleTables().m_tAreaLoad.Find(sArea, pt, TRUE) != TRUE) {
        return FALSE;
    }

    pt.x = 1;

    v1 = g_pBaldurChitin->GetObjectGame()->GetRuleTables().m_tAreaLoad.GetAt(pt);

    for (DWORD nIndex = 0; nIndex < m_pData[nMap].m_nAreas; nIndex++) {
        if (v1 == CString(m_ppAreas[nMap][nIndex].m_resCurrentArea)) {
            nArea = nIndex;
            return TRUE;
        }
    }

    return FALSE;
}

// 0x559840
CWorldMapList* CWorldMap::GetAllLinks(DWORD nMap, DWORD nArea)
{
    CWorldMapList* pLinks = new CWorldMapList();
    DWORD nLinkStart;
    DWORD nLinkCount;
    DWORD nLink;

    nLinkStart = m_ppAreas[nMap][nArea].m_nNorthEdgeStartingLink;
    nLinkCount = nLinkStart + m_ppAreas[nMap][nArea].m_nNorthEdgeCount;

    for (nLink = nLinkStart; nLink < nLinkCount; nLink++) {
        pLinks->AddTail(nLink);
    }

    nLinkStart = m_ppAreas[nMap][nArea].m_nSouthEdgeStartingLink;
    nLinkCount = nLinkStart + m_ppAreas[nMap][nArea].m_nSouthEdgeCount;

    for (nLink = nLinkStart; nLink < nLinkCount; nLink++) {
        pLinks->AddTail(nLink);
    }

    nLinkStart = m_ppAreas[nMap][nArea].m_nWestEdgeStartingLink;
    nLinkCount = nLinkStart + m_ppAreas[nMap][nArea].m_nWestEdgeCount;

    for (nLink = nLinkStart; nLink < nLinkCount; nLink++) {
        pLinks->AddTail(nLink);
    }

    nLinkStart = m_ppAreas[nMap][nArea].m_nEastEdgeStartingLink;
    nLinkCount = nLinkStart + m_ppAreas[nMap][nArea].m_nEastEdgeCount;

    for (nLink = nLinkStart; nLink < nLinkCount; nLink++) {
        pLinks->AddTail(nLink);
    }

    return pLinks;
}

// 0x559A70
DWORD CWorldMap::GetLinkIndex(DWORD nMap, DWORD nSrcArea, DWORD nDstArea)
{
    CWorldMapList* pLinks = GetAllLinks(nMap, nSrcArea);
    CWorldMapLinks* pLink;
    DWORD nFoundLink = -1;
    DWORD nLink;

    POSITION pos = pLinks->GetHeadPosition();
    while (pos != NULL) {
        nLink = pLinks->GetNext(pos);

        // NOTE: Uninline.
        pLink = GetLink(nMap, nLink);

        if (pLink->m_nArea == nDstArea) {
            nFoundLink = nLink;
            break;
        }
    }

    delete pLinks;

    return nFoundLink;
}

// 0x559B40
CWorldMapList* CWorldMap::FindPath(DWORD nMap, DWORD nSrcArea, DWORD nDstArea)
{
    // The cheapest chain of links from `nSrcArea` to `nDstArea` over the
    // explorable areas (Dijkstra), as link indexes in travel order; NULL when
    // there is none.

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 1256
    UTIL_ASSERT(nSrcArea < m_pData[nMap].m_nAreas);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 1257
    UTIL_ASSERT(nDstArea < m_pData[nMap].m_nAreas);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 1258
    UTIL_ASSERT((m_ppAreas[nMap][nSrcArea].m_dwFlags & 0x1) != 0);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 1259
    UTIL_ASSERT((m_ppAreas[nMap][nDstArea].m_dwFlags & 0x1) != 0);

    // 0 - done, 1 - open, 2 - not reached.
    CDWordArray aState;
    CDWordArray aPrevious;
    CDWordArray aDistance;
    CWorldMapList lOpen;

    aState.SetSize(m_pData[nMap].m_nAreas, -1);
    aPrevious.SetSize(m_pData[nMap].m_nAreas, -1);
    aDistance.SetSize(m_pData[nMap].m_nAreas, -1);

    for (DWORD nArea = 0; nArea < m_pData[nMap].m_nAreas; nArea++) {
        aState[nArea] = 2;
    }

    aState[nSrcArea] = 0;
    aPrevious[nSrcArea] = -1;
    aDistance[nSrcArea] = 0;

    DWORD nCurArea = nSrcArea;
    BOOL bFailed = FALSE;

    while (nCurArea != nDstArea) {
        if (bFailed) {
            return NULL;
        }

        CWorldMapList* pLinks = GetAllLinks(nMap, nCurArea);

        POSITION pos = pLinks->GetHeadPosition();
        while (pos != NULL) {
            DWORD nLink = pLinks->GetNext(pos);

            // NOTE: Uninline. The links are looked up on the map of the
            // visible area, the areas on `nMap` (as the original).
            DWORD nLinkMap = sub_55A3A0();

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
            // __LINE__: 586
            UTIL_ASSERT(nLinkMap < m_cHeader.m_nMapCount);

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
            // __LINE__: 587
            UTIL_ASSERT(nLink < m_pData[nLinkMap].m_nLinks);

            DWORD nArea = m_ppLinks[nLinkMap][nLink].m_nArea;
            DWORD nDistance = m_ppLinks[nLinkMap][nLink].m_nDistanceScale;

            if ((m_ppAreas[nMap][nArea].m_dwFlags & 0x4) != 0) {
                if (aState[nArea] == 1 && aDistance[nCurArea] + nDistance < aDistance[nArea]) {
                    aPrevious[nArea] = nCurArea;
                    aDistance[nArea] = aDistance[nCurArea] + nDistance;
                }

                if (aState[nArea] == 2) {
                    aState[nArea] = 1;
                    lOpen.AddHead(nArea);
                    aPrevious[nArea] = nCurArea;
                    aDistance[nArea] = aDistance[nCurArea] + nDistance;
                }
            }
        }

        delete pLinks;

        if (lOpen.GetCount() < 1) {
            bFailed = TRUE;
        } else {
            // The open area nearest to the source; the first one on a tie.
            POSITION posBest = lOpen.GetHeadPosition();
            nCurArea = lOpen.GetAt(posBest);
            DWORD nBestDistance = aDistance[nCurArea];

            POSITION posNode = posBest;
            lOpen.GetNext(posNode);
            while (posNode != NULL) {
                POSITION posCurrent = posNode;
                DWORD nArea = lOpen.GetNext(posNode);
                if (aDistance[nArea] < nBestDistance) {
                    nBestDistance = aDistance[nArea];
                    posBest = posCurrent;
                    nCurArea = nArea;
                }
            }

            lOpen.RemoveAt(posBest);
            aState[nCurArea] = 0;
        }
    }

    if (bFailed) {
        return NULL;
    }

    CWorldMapList* pPath = new CWorldMapList();

    // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
    // __LINE__: 1361
    UTIL_ASSERT(nCurArea != -1);

    DWORD nChildArea = nCurArea;
    DWORD nArea = aPrevious[nCurArea];
    while (nArea != -1) {
        CWorldMapList* pLinks = GetAllLinks(nMap, nArea);

        DWORD nFoundLink = -1;
        POSITION pos = pLinks->GetHeadPosition();
        while (pos != NULL) {
            DWORD nLink = pLinks->GetNext(pos);

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
            // __LINE__: 586
            UTIL_ASSERT(nMap < m_cHeader.m_nMapCount);

            // __FILE__: C:\Projects\Icewind2\src\Baldur\CWorldMap.cpp
            // __LINE__: 587
            UTIL_ASSERT(nLink < m_pData[nMap].m_nLinks);

            if (m_ppLinks[nMap][nLink].m_nArea == nChildArea) {
                nFoundLink = nLink;
                break;
            }
        }

        delete pLinks;

        pPath->AddHead(nFoundLink);

        nChildArea = nArea;
        nArea = aPrevious[nArea];
    }

    return pPath;
}

// 0x55A230
DWORD CWorldMap::FindSourceAreaIndex(DWORD nMap, DWORD nLink)
{
    DWORD nArea;
    CWorldMapList* pLinks;
    POSITION pos;

    for (nArea = 0; nArea < m_pData[nMap].m_nAreas; nArea++) {
        pLinks = GetAllLinks(nMap, nArea);

        pos = pLinks->Find(nLink);

        delete pLinks;

        if (pos != NULL) {
            return nArea;
        }
    }

    return -1;
}

// 0x55A2C0
void CWorldMap::SetExplorable(DWORD nMap, const CResRef& cResArea, BOOL bExplorable)
{
    DWORD nArea;
    if (GetAreaIndex(nMap, cResArea, nArea)) {
        if (bExplorable) {
            m_ppAreas[nMap][nArea].m_dwFlags |= 0x4 | 0x1;
        } else {
            m_ppAreas[nMap][nArea].m_dwFlags &= ~0x4;
        }
    }
}

// 0x55A320
void CWorldMap::EnableArea(DWORD nMap, const CResRef& cResArea, BOOL bEnable)
{
    DWORD nArea;
    if (GetAreaIndex(nMap, cResArea, nArea)) {
        if (bEnable) {
            m_ppAreas[nMap][nArea].m_dwFlags |= 0x2 | 0x1;
        } else {
            m_ppAreas[nMap][nArea].m_dwFlags &= ~0x2;
        }
    }
}

// 0x55A3A0
DWORD CWorldMap::sub_55A3A0()
{
    CResRef cResArea = g_pBaldurChitin->GetObjectGame()->GetVisibleArea()->m_resRef;
    CString sResArea;
    cResArea.CopyToString(sResArea);
    return sub_55A450(sResArea);
}

// 0x55A450
DWORD CWorldMap::sub_55A450(CString sResArea)
{
    if (sResArea.GetLength() <= 3
        || sResArea[0] == '\0'
        || sResArea[1] == '\0'
        || sResArea[2] == '\0') {
        return 0;
    }

    INT nNumber = iwd2r_atol(sResArea.Mid(2));
    if (nNumber < 4000) {
        return 0;
    }

    if (nNumber < 6000) {
        return 1;
    }

    return 2;
}

// 0x55A550
BYTE* CWorldMapFile::GetData()
{
    if (pRes != NULL) {
        return static_cast<BYTE*>(pRes->Demand());
    } else {
        return NULL;
    }
}

// 0x55A560
DWORD CWorldMapFile::GetDataSize()
{
    if (pRes == NULL) {
        return 0;
    }

    if (pRes->Demand() == NULL) {
        return 0;
    }

    DWORD nSize = pRes->m_nResSizeActual;

    pRes->Release();

    return nSize;
}
