#ifndef CGAMESPAWNING_H_
#define CGAMESPAWNING_H_

#include "CGameObject.h"
#include "FileFormat.h"

// pack(2) in the exe: the ctor 0x4C9780 copies m_spawningObject to +0x6E,
// right after the 0x6E-byte CGameObject (0x4C97F8).
#pragma pack(push, 2)
class CGameSpawning : public CGameObject {
public:
    CGameSpawning(CGameArea* pArea, CAreaFileRandomMonsterSpawningPoint* pSpawningObject);
    /* 0000 */ ~CGameSpawning() override;
    /* 0028 */ BOOLEAN CanSaveGame(STRREF& strError) override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
    /* 0048 */ void RemoveFromArea() override;
    /* 0050 */ BOOLEAN DoAIUpdate(BOOLEAN active, LONG counter) override;

    void Spawn(const CPoint& ptFacingTowards, BYTE nTotalCharacterLevels);
    void Marshal(CAreaFileRandomMonsterSpawningPoint** pSpawningObject);

    /* 006E */ CAreaFileRandomMonsterSpawningPoint m_spawningObject;
    /* 0136 */ unsigned char field_136;
    /* 0137 */ BYTE m_terrainTable[16];
    /* 0147 */ BYTE m_visibleTerrainTable[16];
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CGameSpawning, m_spawningObject) == 0x6E,
    "the ctor copies the area spawn record to +0x6E (0x4C97F8)");
static_assert(sizeof(void*) != 4 || offsetof(CGameSpawning, field_136) == 0x136,
    "the ctor clears field_136 at +0x136 (0x4C98A0)");
static_assert(sizeof(void*) != 4 || offsetof(CGameSpawning, m_terrainTable) == 0x137,
    "the ctor copies m_terrainTable to +0x137 (0x4C98AC)");
static_assert(sizeof(void*) != 4 || offsetof(CGameSpawning, m_visibleTerrainTable) == 0x147,
    "the ctor copies m_visibleTerrainTable to +0x147 (0x4C98D3)");
static_assert(sizeof(void*) != 4 || sizeof(CGameSpawning) == 0x158,
    "operator new(0x158) before the CGameSpawning ctor call (0x4744B7)");
#pragma pack(pop)

#endif /* CGAMESPAWNING_H_ */
