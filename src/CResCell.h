#ifndef CRESCELL_H_
#define CRESCELL_H_

#include "mfc.h"

#include "CRes.h"
#include "ChDataTypes.h"

// pack(2) in the exe: the ctor 0x77F3F0 clears m_pPalette at +0x6A, right
// after the WORD m_nFrameListSize (0x77F415); operator new 0x82.
#pragma pack(push, 2)
class CResCell : public CRes {
public:
    CResCell();
    /* 0004 */ ~CResCell() override;
    void* Demand();
    FRAMEENTRY* GetFrame(WORD nSequence, WORD nFrame, BOOL bDoubleSize);
    BOOL GetCompressed(FRAMEENTRY* pFrame, BOOL bDoubleSize);
    BYTE* GetFrameData(FRAMEENTRY* pFrame, BOOL bDoubleSize);
    int Release();
    void ResRefChange();
    BOOL Parse(void* pData);

    /* 0050 */ BOOL m_bParsed; // #guess
    /* 0054 */ BAMHEADER* m_pBamHeader;
    /* 0058 */ BAMHEADER* m_pBamHeaderCopy;
    /* 005C */ FRAMEENTRY* m_pFrames;
    /* 0060 */ SEQUENCEENTRY* m_pSequences;
    /* 0064 */ WORD* m_pFrameList;
    /* 0068 */ WORD m_nFrameListSize;
    /* 006A */ RGBQUAD* m_pPalette;
    /* 006E */ FRAMEENTRY m_doubleSizeFrameEntry; // #guess
    /* 007A */ BOOL m_bParsing; // #guess
    /* 007E */ BOOL m_bCacheHeader;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CResCell, m_nFrameListSize) == 0x68,
    "the ctor clears m_nFrameListSize at +0x68 (0x77F411)");
static_assert(sizeof(void*) != 4 || offsetof(CResCell, m_pPalette) == 0x6A,
    "the ctor clears m_pPalette at +0x6A (0x77F415)");
static_assert(sizeof(void*) != 4 || offsetof(CResCell, m_doubleSizeFrameEntry) == 0x6E,
    "GetFrame copies into and doubles the frame entry at +0x6E (0x77F583, 0x77F5AB)");
static_assert(sizeof(void*) != 4 || offsetof(CResCell, m_bParsing) == 0x7A,
    "the ctor clears m_bParsing at +0x7A (0x77F418)");
static_assert(sizeof(void*) != 4 || offsetof(CResCell, m_bCacheHeader) == 0x7E,
    "the ctor stores m_bCacheHeader at +0x7E (0x77F424)");
static_assert(sizeof(void*) != 4 || sizeof(CResCell) == 0x82,
    "operator new(0x82) before the CResCell ctor call (0x78EDA3)");
#pragma pack(pop)

#endif /* CRESCELL_H_ */
