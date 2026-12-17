#ifndef CGAMESPRITEEQUIPMENT_H_
#define CGAMESPRITEEQUIPMENT_H_

#include "mfc.h"

#include <cstddef>

#include "FileFormat.h"

class CGameSprite;
class CItem;

class CGameSpriteEquipment {
public:
    static const BYTE SLOT_AMULET;
    static const BYTE SLOT_ARMOR;
    static const BYTE SLOT_BELT;
    static const BYTE SLOT_BOOTS;
    static const BYTE SLOT_CLOAK;
    static const BYTE SLOT_HELMET;
    static const BYTE SLOT_GAUNTLETS;
    static const BYTE SLOT_RING_LEFT;
    static const BYTE SLOT_RING_RIGHT;
    static const BYTE SLOT_SHIELD;
    static const BYTE SLOT_FIST;
    static const BYTE SLOT_AMMO;
    static const BYTE SLOT_MISC;
    static const BYTE SLOT_WEAPON;
    static const BYTE NUM_SLOT;
    static const WORD NO_WEAPON;

    CGameSpriteEquipment();
    ~CGameSpriteEquipment();
    void ClearMarshal(BOOL bUnequip);
    void Marshal(CCreatureFileEquipment* pHeader, CCreatureFileItem** pItems, DWORD* nItems, BOOL bAllItems);
    void Unmarshal(CCreatureFileEquipment* pHeader, CCreatureFileItem* pItems, DWORD nItems, CGameSprite* pSprite);
    UINT GetUsedSlotsCount();

    void SetSpritePointer(CGameSprite* pSprite);

    /* 0000 */ CItem* m_items[51];
    /* 00CC */ BYTE m_selectedWeapon;
    /* 00CE */ WORD m_selectedWeaponAbility;
    /* 00D0 */ CGameSprite* m_pSprite;
};

// Win32 layout pins: the exe ctor 0x7123F0 zeroes [0x00..0xD4], no member
// after m_pSprite; CGameSprite::m_pDialogData starts at +0x4BAC (0x4AD8 +
// 0xD4). The CItem* read at 0x71CD4F (sprite+0x4B00) is m_items[SLOT_FIST]
// (equipment+0x28), not an extra field.
static_assert(sizeof(void*) != 4 || sizeof(CGameSpriteEquipment) == 0xD4,
    "exe CGameSpriteEquipment is 0xD4 bytes");
static_assert(sizeof(void*) != 4 || offsetof(CGameSpriteEquipment, m_pSprite) == 0xD0,
    "exe CGameSpriteEquipment+0xD0 is m_pSprite");

#endif /* CGAMESPRITEEQUIPMENT_H_ */
