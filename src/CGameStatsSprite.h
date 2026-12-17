#ifndef CGAMESTATSSPRITE_H_
#define CGAMESTATSSPRITE_H_

#include "mfc.h"

#include <cstddef>

#include "BalDataTypes.h"
#include "CResRef.h"
#include "FileFormat.h"

class CGameSprite;

// The exe lays both classes out packed to 2: CGameStatsRes is 0xE bytes
// (CObject vptr 4 + CResRef 8 + SHORT 2), the elements of the two arrays in
// CGameStatsSprite step by 0xE (ctor 0x4CAEF4/0x4CAF11 use 0xE, RecordSpellUse
// 0x4CB0B7 scales by 14), CGameStatsSprite is 0x94 bytes at sprite +0x4BB6
// (2 mod 4) and ends at +0x4C4A (m_currentArea).
#pragma pack(push, 2)
class CGameStatsRes : public CObject {
public:
    CGameStatsRes();
    ~CGameStatsRes() override;

    /* 0004 */ CResRef m_cResRef;
    /* 000C */ SHORT m_nTimesUsed;
};

class CGameStatsSprite {
public:
    CGameStatsSprite();
    ~CGameStatsSprite();
    void RecordKill(CGameSprite* pSprite);
    void GetStrongestKill(STRREF& strName);
    void RecordJoinParty();
    void RecordLeaveParty();
    void GetTimeWithParty(ULONG& nCurrentTimeWithParty);
    void RecordSpellUse(const CResRef& cResSpell);
    void RecordWeaponUse(const CResRef& cResWeapon);
    void GetFavouriteSpell(CResRef& cResSpell);
    void GetFavouriteWeapon(CResRef& cResWeapon);

    void SetSpellStats(BYTE index, BYTE* name, SHORT count);
    void SetWeaponStats(BYTE index, BYTE* name, SHORT count);

    /* 0000 */ STRREF m_strStrongestKillName;
    /* 0004 */ DWORD m_nStrongestKillXPValue;
    /* 0008 */ ULONG m_nPreviousTimeWithParty;
    /* 000C */ ULONG m_nJoinPartyTime;
    /* 0010 */ BOOL m_bWithParty;
    /* 0014 */ DWORD m_nChapterKillsXPValue;
    /* 0018 */ DWORD m_nChapterKillsNumber;
    /* 001C */ DWORD m_nGameKillsXPValue;
    /* 0020 */ DWORD m_nGameKillsNumber;
    /* 0024 */ CGameStatsRes m_pSpellStats[CGAMESAVECHARACTER_NUM_STATS_SPELLS];
    /* 005C */ CGameStatsRes m_pWeaponStats[CGAMESAVECHARACTER_NUM_STATS_WEAPONS];
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CGameStatsRes) == 0xE,
    "exe CGameStatsRes is 0xE bytes (pack(2))");
static_assert(sizeof(void*) != 4 || offsetof(CGameStatsRes, m_cResRef) == 0x4,
    "exe CGameStatsRes+0x4 is m_cResRef");
static_assert(sizeof(void*) != 4 || offsetof(CGameStatsRes, m_nTimesUsed) == 0xC,
    "exe CGameStatsRes+0xC is m_nTimesUsed");
static_assert(sizeof(void*) != 4 || sizeof(CGameStatsSprite) == 0x94,
    "exe CGameStatsSprite is 0x94 bytes");
static_assert(sizeof(void*) != 4 || offsetof(CGameStatsSprite, m_pSpellStats) == 0x24,
    "exe CGameStatsSprite+0x24 is m_pSpellStats");
static_assert(sizeof(void*) != 4 || offsetof(CGameStatsSprite, m_pWeaponStats) == 0x5C,
    "exe CGameStatsSprite+0x5C is m_pWeaponStats");

#endif /* CGAMESTATSSPRITE_H_ */
