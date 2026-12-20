#ifndef CRESMOSAIC_H_
#define CRESMOSAIC_H_

#include "mfc.h"

#include "CRes.h"
#include "ChDataTypes.h"

class CResMosaic : public CRes {
public:
    CResMosaic();
    /* 0004 */ ~CResMosaic() override;
    WORD GetMosaicWidth(BOOL bDoubleSize);
    WORD GetMosaicHeight(BOOL bDoubleSize);
    WORD GetTileSize(BOOL bDoubleSize);
    BYTE* GetTileData(UINT nTile, BOOL bDoubleSize);
    RGBQUAD* GetTilePalette(UINT nTile);
    void* Demand();
    int Release();
    BOOL Parse(void* pData);

    /* 0050 */ MOSAICHEADER* m_pHeader;
    /* 0054 */ RGBQUAD* m_pPalettes;
    /* 0058 */ BYTE* m_pTileData;
    /* 005C */ DWORD* m_pOffsets;
    /* 0060 */ BOOL m_bParsed;
};

#endif /* CRESMOSAIC_H_ */
