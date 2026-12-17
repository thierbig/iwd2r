#ifndef CGAMESPRITESPELLS_H_
#define CGAMESPRITESPELLS_H_

#include <cstddef>
#include <vector>

#include "FileFormat.h"

// NOTE: For unknown reason almost all function params are references instead of
// plain values. I've added `const` qualifier to make their use a little bit
// easier and to identify which references are actually out params. That in
// turn resulted in pretty ugly interface.
//
// Also since many fields remains unclear, there is mess with signness.

class CGameSpriteSpellListEntry {
public:
    /* 0000 */ UINT m_nID;
    /* 0004 */ unsigned int field_4;
    /* 0008 */ unsigned int field_8;
    /* 000C */ unsigned int field_C;
};

class CGameSpriteSpellList {
public:
    CGameSpriteSpellList();
    ~CGameSpriteSpellList();
    BOOLEAN Add(const UINT& nID, const unsigned int& a2, const unsigned int& a3, const unsigned int& a4);
    BOOLEAN Remove(const UINT& nID, BOOLEAN a2, const unsigned& a3, const unsigned& a4);
    BOOLEAN sub_725C50(const UINT& nID, const unsigned int& a2, const BOOLEAN& a3);
    BOOLEAN sub_725CC0(const UINT& nID, const unsigned int& a2, const BOOLEAN& a3);
    BOOLEAN sub_725D30(const unsigned int& a1, const BOOLEAN& a2);
    BOOLEAN sub_725DB0(const unsigned int& a1, const BOOLEAN& a2);
    BOOLEAN Find(const UINT& nID, UINT& nIndex);

    BOOLEAN CheckF8(UINT nIndex);
    CGameSpriteSpellListEntry* Get(UINT nIndex);

    void Clear();

    /* 0000 */ std::vector<CGameSpriteSpellListEntry> m_List;
#if defined(_MSC_VER) && defined(_M_IX86)
    // The exe's VC6 std::vector is 0x10 bytes (allocator byte at +0 plus the
    // three pointers); the host MSVC x86 std::vector is 0xC.
    /* 000C */ unsigned char m_pad_List[4];
#endif
    /* 0010 */ unsigned int field_10;
    /* 0014 */ unsigned int field_14;
    /* 0018 */ unsigned int field_18;
};

class CGameSpriteGroupedSpellList {
public:
    CGameSpriteGroupedSpellList();
    ~CGameSpriteGroupedSpellList();
    CGameSpriteSpellList* GetSpellsAtLevel(const UINT& nLevel);
    UINT GetNumSpells();
    UINT sub_725F00();
    BOOLEAN Add(const UINT& nID, const UINT& nLevel, const unsigned int& a3, const unsigned int& a4, const unsigned int& a5);
    BOOLEAN Remove(const UINT& nID, const UINT& nLevel, const unsigned int& a3, const unsigned int& a4, const unsigned int& a5);
    BOOLEAN sub_726060(const UINT& nID, const UINT& nLevel, const unsigned int& a3, const unsigned int& a4);
    BOOLEAN sub_7260B0(const UINT& nID, const UINT& nLevel, const unsigned int& a3, const unsigned int& a4);
    BOOLEAN sub_726150(const UINT& nLevel, const unsigned int& a2, const BOOLEAN& a3);
    BOOLEAN sub_7261A0(const UINT& nLevel, const unsigned int& a2, const BOOLEAN& a3);
    BOOLEAN Find(const UINT& nID, const UINT& nLevel, UINT& nIndex);

    void Clear();

    /* 0000 */ CGameSpriteSpellList m_lists[CSPELLLIST_MAX_LEVELS];
    /* 00FC */ UINT m_nHighestLevel;
};

class CGameSpriteSpells {
public:
    CGameSpriteGroupedSpellList* Get(const UINT& nClassIndex);
    CGameSpriteSpellList* GetSpellsAtLevel(UINT nClassIndex, UINT nLevel);

    /* 0000 */ CGameSpriteGroupedSpellList m_spellsByClass[CSPELLLIST_NUM_CLASSES];
};

// Win32 layout pins: the exe's CGameSpriteSpellList is 0x1C bytes (vector
// 0x10 + three UINT), grouped list 9*0x1C+4 = 0x100, spells 7*0x100 = 0x700
// (sprite offsets 0x4284 -> 0x4984 -> 0x4A84 -> 0x4AA0 -> 0x4ABC).
static_assert(sizeof(void*) != 4 || sizeof(CGameSpriteSpellList) == 0x1C,
    "exe CGameSpriteSpellList is 0x1C bytes");
static_assert(sizeof(void*) != 4 || offsetof(CGameSpriteSpellList, field_10) == 0x10,
    "exe CGameSpriteSpellList+0x10 is field_10");
static_assert(sizeof(void*) != 4 || sizeof(CGameSpriteGroupedSpellList) == 0x100,
    "exe CGameSpriteGroupedSpellList is 0x100 bytes");
static_assert(sizeof(void*) != 4 || offsetof(CGameSpriteGroupedSpellList, m_nHighestLevel) == 0xFC,
    "exe CGameSpriteGroupedSpellList+0xFC is m_nHighestLevel");
static_assert(sizeof(void*) != 4 || sizeof(CGameSpriteSpells) == 0x700,
    "exe CGameSpriteSpells is 0x700 bytes");

#endif /* CGAMESPRITESPELLS_H_ */
