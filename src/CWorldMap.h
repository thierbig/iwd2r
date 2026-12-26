#ifndef CWORLDMAP_H_
#define CWORLDMAP_H_

#include "mfc.h"

#include "CResWorldMap.h"
#include "FileFormat.h"

typedef CList<DWORD, DWORD> CWorldMapList;

class CWorldMap {
public:
    CWorldMap();
    ~CWorldMap();

    void ClearData();
    void SetResRef(const CResRef& cResRef);
    void Marshal(const CString& sFilePath);
    CWorldMapData* GetMap(DWORD nMap);
    CSize GetMapSize(DWORD nMap);
    CSize GetAreaPosition(CWorldMapArea* pArea);
    DWORD GetNumAreas(DWORD nMap);
    CWorldMapArea* GetArea(DWORD nMap, DWORD nArea);
    CWorldMapLinks* GetLink(DWORD nMap, DWORD nLink);
    BOOL GetAreaIndex(DWORD nMap, const CResRef& cResArea, DWORD& nArea);
    CWorldMapList* GetAllLinks(DWORD nMap, DWORD nArea);
    DWORD GetLinkIndex(DWORD nMap, DWORD nSrcArea, DWORD nDstArea);
    CWorldMapList* FindPath(DWORD nMap, DWORD nSrcArea, DWORD nDstArea);
    DWORD FindSourceAreaIndex(DWORD nMap, DWORD nLink);
    void SetExplorable(DWORD nMap, const CResRef& cResArea, BOOL bExplorable);
    void EnableArea(DWORD nMap, const CResRef& cResArea, BOOL bEnable);
    DWORD sub_55A3A0();
    DWORD sub_55A450(CString sResArea);

    CResRef m_cResRef;
    CWorldMapHeader m_cHeader;
    /* 0010 */ CWorldMapData* m_pData;
    /* 0014 */ CWorldMapArea** m_ppAreas;
    /* 0018 */ CWorldMapLinks** m_ppLinks;
};

class CWorldMapFile : public CResHelper<CResWorldMap, 1015> {
public:
    BYTE* GetData();
    DWORD GetDataSize();
    void ReleaseData()
    {
        if (pRes != NULL) {
            pRes->Release();
        }
    }
};

#endif /* CWORLDMAP_H_ */
