#ifndef CGAMESAVE_H_
#define CGAMESAVE_H_

#include "mfc.h"

#include "CResRef.h"

class CItem;

// The exe compiles CGameSave under pack(2): the tail BOOL m_cutScene ends at
// +0x1BE, which is where CInfGame::m_cOptions starts (CInfGame ctor 0x59CEB6
// constructs m_cOptions at +0x43EA after m_gameSave at +0x422C; 0x43EA -
// 0x422C = 0x1BE). Unpacked the tail rounds to 0x1C0.
#pragma pack(push, 2)
class CGameSave {
public:
    CGameSave();

    /* 0000 */ CResRef m_cResCurrentWorldArea;
    /* 0008 */ DWORD m_nCurrentWorldLink;
    /* 000C */ DWORD m_nPartyGold;
    /* 0010 */ SHORT m_curFormation;
    /* 0012 */ SHORT m_quickFormations[5];
    /* 001C */ CItem* m_groupInventory[100];
    /* 01AC */ int field_1AC;
    /* 01B0 */ short field_1B0;
    /* 01B2 */ int field_1B2;
    /* 01B6 */ DWORD m_mode;
    /* 01BA */ BOOL m_cutScene;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CGameSave) == 0x1BE, "CGameSave is 0x1BE bytes in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CGameSave, m_groupInventory) == 0x1C, "");
static_assert(sizeof(void*) != 4 || offsetof(CGameSave, m_mode) == 0x1B6, "");
static_assert(sizeof(void*) != 4 || offsetof(CGameSave, m_cutScene) == 0x1BA, "");

#endif /* CGAMESAVE_H_ */
