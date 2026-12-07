#ifndef CMOVELIST_H_
#define CMOVELIST_H_

#include "mfc.h"

#include "CResRef.h"

class CGameArea;

// pack(2): the exe reads m_nDelay at +0x16 (Marshal 0x5170F0 loads
// [esi+0x16] at 0x517128, facing [esi+0x14] at 0x517122) and sizeof
// 0x1A; without packing, MSVC aligns m_nDelay to +0x18 and pads the
// size to 0x1C. All members are 4-byte scalars/resrefs, so this is
// bit-identical between 32- and 64-bit builds.
#pragma pack(push, 2)
class CMoveListEntry {
public:
    CMoveListEntry();

    /* 0000 */ LONG m_nSpriteId;
    /* 0004 */ CResRef m_areaResRef;
    /* 000C */ CPoint m_ptDestination;
    /* 0014 */ BYTE m_nFacing;
    /* 0016 */ LONG m_nDelay;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CMoveListEntry) == 0x1A, "");
static_assert(sizeof(void*) != 4 || offsetof(CMoveListEntry, m_nSpriteId) == 0x0, "");
static_assert(sizeof(void*) != 4 || offsetof(CMoveListEntry, m_areaResRef) == 0x4, "");
static_assert(sizeof(void*) != 4 || offsetof(CMoveListEntry, m_ptDestination) == 0xC, "");
static_assert(sizeof(void*) != 4 || offsetof(CMoveListEntry, m_nFacing) == 0x14, "");
static_assert(sizeof(void*) != 4 || offsetof(CMoveListEntry, m_nDelay) == 0x16, "");

class CMoveList : public CTypedPtrList<CPtrList, CMoveListEntry*> {
public:
    CMoveList();
    ~CMoveList() override;
    void ClearAll();
    void Marshal(CGameArea* pArea);
    void CheckLoad(CGameArea* pArea);
    void AIUpdate();
};

#endif /* CMOVELIST_H_ */
