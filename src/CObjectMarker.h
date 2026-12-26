#ifndef COBJECTMARKER_H_
#define COBJECTMARKER_H_

#include "mfc.h"

#include "CGameObject.h"

// pack(2) in the exe: the ctor 0x766620 builds m_lstObjectIds at +0x6E,
// right after the 0x6E-byte CGameObject (0x76663C); operator new 0x8A.
#pragma pack(push, 2)
class CObjectMarker : public CGameObject {
public:
    CObjectMarker();
    /* 0000 */ ~CObjectMarker() override;
    /* 0008 */ void AddToArea(CGameArea* pNewArea, const CPoint& pos, LONG posZ, BYTE listType) override;
    /* 0028 */ BOOLEAN CanSaveGame(STRREF& strError) override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
    /* 0048 */ void RemoveFromArea() override;
    /* 004C */ void Render(CGameArea* pArea, CVidMode* pVidMode, int a3) override;

    void AddObject(LONG id);
    void RemoveObject(LONG id);
    void CopyObjectIds(CList<LONG>& lstCopy);

    /* 006E */ CList<LONG> m_lstObjectIds;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CObjectMarker, m_lstObjectIds) == 0x6E,
    "the ctor builds the list at +0x6E: vtable 0x85C210 there (0x76663C), m_nBlockSize at +0x86 (0x766643)");
static_assert(sizeof(void*) != 4 || sizeof(CObjectMarker) == 0x8A,
    "operator new(0x8A) before the CObjectMarker ctor call (0x4733C0)");
#pragma pack(pop)

#endif /* COBJECTMARKER_H_ */
