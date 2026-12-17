#ifndef CGAMETILEDOBJECT_H_
#define CGAMETILEDOBJECT_H_

#include "CGameAIBase.h"
#include "CTiledObject.h"
#include "FileFormat.h"

// pack(2) in the exe: the ctor 0x4CC270 clears m_pSecondarySearch at
// +0x5AA (0x4CC37F) and copies a 32-byte script name to +0x5C8 (0x4CC3AB).
#pragma pack(push, 2)
class CGameTiledObject : public CGameAIBase {
public:
    CGameTiledObject(CGameArea* pArea, CAreaFileTiledObject* pTiledObject, CAreaPoint* pPoints, WORD maxPts);
    /* 0000 */ ~CGameTiledObject() override;
    /* 0048 */ void RemoveFromArea() override;

    void ToggleState();

    /* 0598 */ CResRef m_resID;
    /* 05A0 */ DWORD m_dwFlags;
    /* 05A4 */ CPoint* m_pPrimarySearch;
    /* 05A8 */ WORD m_nPrimarySearch;
    /* 05AA */ CPoint* m_pSecondarySearch;
    /* 05AE */ WORD m_nSecondarySearch;
    /* 05B0 */ CTiledObject m_tiledObject;
    /* 05C8 */ SCRIPTNAME m_scriptRes; // the area file's 32-byte script name (strncpy 0x20, 0x4CC3A3)
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CGameTiledObject, m_pSecondarySearch) == 0x5AA,
    "the ctor clears m_pSecondarySearch at +0x5AA (0x4CC37F)");
static_assert(sizeof(void*) != 4 || offsetof(CGameTiledObject, m_nSecondarySearch) == 0x5AE,
    "the ctor clears m_nSecondarySearch at +0x5AE (0x4CC385)");
static_assert(sizeof(void*) != 4 || offsetof(CGameTiledObject, m_tiledObject) == 0x5B0,
    "the ctor constructs m_tiledObject (its CResRef first) at +0x5B0 (0x4CC2AD)");
static_assert(sizeof(void*) != 4 || offsetof(CGameTiledObject, m_scriptRes) == 0x5C8,
    "the ctor strncpy's 0x20 bytes of script name to +0x5C8 (0x4CC3A3, 0x4CC3AB)");
static_assert(sizeof(void*) != 4 || sizeof(CGameTiledObject) == 0x5E8,
    "operator new(0x5E8) before the CGameTiledObject ctor call (0x474373)");
#pragma pack(pop)

#endif /* CGAMETILEDOBJECT_H_ */
