#ifndef CRESCELLHEADER_H_
#define CRESCELLHEADER_H_

#include "mfc.h"

#include "CRes.h"
#include "ChDataTypes.h"

// pack(2) in the exe: the frame entry at +0x6A follows the WORD
// m_nFrameListSize (GetFrame 0x77FE03); operator new 0x7A.
#pragma pack(push, 2)
class CResCellHeader : public CRes {
public:
    CResCellHeader();
    /* 0004 */ ~CResCellHeader() override;
    void* Demand();
    FRAMEENTRY* GetFrame(WORD nSequence, WORD nFrame, BOOL bDoubleSize);
    int Release();
    void ResRefChange();
    BOOL Parse(void* pData);

    /* 0050 */ BOOL m_bParsed;
    /* 0054 */ BAMHEADER* m_pBamHeader; // #guess
    /* 0058 */ BAMHEADER* m_pBamHeaderCopy;
    /* 005C */ FRAMEENTRY* m_pFrames;
    /* 0060 */ SEQUENCEENTRY* m_pSequences;
    /* 0064 */ WORD* m_pFrameList;
    /* 0068 */ WORD m_nFrameListSize; // #guess
    /* 006A */ FRAMEENTRY m_doubleSizeFrameEntry; // #guess
    /* 0076 */ BOOL m_bParsing;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CResCellHeader, m_nFrameListSize) == 0x68,
    "the ctor clears m_nFrameListSize at +0x68 (0x77FCA2)");
static_assert(sizeof(void*) != 4 || offsetof(CResCellHeader, m_doubleSizeFrameEntry) == 0x6A,
    "GetFrame copies into and doubles the frame entry at +0x6A (0x77FE03, 0x77FE2B)");
static_assert(sizeof(void*) != 4 || offsetof(CResCellHeader, m_bParsing) == 0x76,
    "the ctor clears m_bParsing at +0x76 (0x77FCA6)");
static_assert(sizeof(void*) != 4 || sizeof(CResCellHeader) == 0x7A,
    "operator new(0x7A) before the CResCellHeader ctor call (0x78EE25)");
#pragma pack(pop)

#endif /* CRESCELLHEADER_H_ */
