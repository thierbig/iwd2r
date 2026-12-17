#ifndef CTIMERWORLD_H_
#define CTIMERWORLD_H_

#include "mfc.h"

#include "BalDataTypes.h"

// The exe compiles CTimerWorld under pack(2): the 4+1+1 tail spans 6 bytes,
// which is what puts CInfGame::m_bGameLoaded at +0x1B7E (CInfGame ctor
// 0x59CC84 constructs m_worldTime at +0x1B78; the dword read at 0x4F7331 is
// +0x1B7E; m_bInLoadGame follows at +0x1B82). Unpacked, the tail rounds to 8
// and shifts the rest of CInfGame by 2.
#pragma pack(push, 2)
class CTimerWorld {
public:
    static const CString TOKEN_MINUTE;
    static const CString TOKEN_HOUR;
    static const CString TOKEN_DAY;
    static const CString TOKEN_MONTH;
    static const CString TOKEN_YEAR;
    static const CString TOKEN_MONTHNAME;
    static const CString TOKEN_DAYANDMONTH;
    static const CString TOKEN_GAMEDAY;
    static const CString TOKEN_GAMEDAYS;
    static const CString TOKEN_DURATION;
    static const CString TOKEN_DURATIONNOAND;
    static const BYTE TIMESCALE_MSEC_PER_SEC;
    static const BYTE TIMESCALE_SEC_PER_MIN;
    static const BYTE TIMESCALE_MIN_PER_HOUR;
    static const BYTE TIMESCALE_HOUR_PER_DAY;
    static const UINT TIMESCALE_MSEC_PER_DAY;
    static const UINT TIMESCALE_MSEC_PER_HOUR;
    static const BYTE TIME_DAWN_HOUR;
    static const UINT TIME_DAWN;
    static const BYTE TIME_DAY_HOUR;
    static const UINT TIME_DAY;
    static const BYTE TIME_DUSK_HOUR;
    static const UINT TIME_DUSK;
    static const BYTE TIME_NIGHT_HOUR;
    static const UINT TIME_NIGHT;
    static const UINT TIME_APPROACHING_DELTA;
    static const UINT TIME_APPROACHING_DAWN;
    static const UINT TIME_APPROACHING_DUSK;
    static const BYTE PERCENTAGE_RESET;
    static const BYTE MULTIPLAYER_TIME_SYNCH_DELTA;
    static const UINT MULTIPLAYER_TIME_SYNCH_INTERVAL;

    CTimerWorld();
    void AdvanceCurrentTime(ULONG gameTime);
    void AddCurrentTime(ULONG gameTime);
    void UpdateTime(BOOLEAN forceUpdate);
    void CheckForTriggerEventAbsolute();
    void CheckForTriggerEventPast();
    static void GetCurrentTimeString(ULONG nFromTime, STRREF strTimeFormat, CString& sTime);
    void StartTime();
    void StopTime();

    BOOLEAN IsDay();
    BOOLEAN IsNight();
    BOOLEAN IsDawn();
    BOOLEAN IsDusk();
    BYTE GetCurrentHour();

    ULONG GetCurrentDayTime();

    static BOOLEAN IsDay(ULONG nTimeOfDay);
    static BOOLEAN IsNight(ULONG nTimeOfDay);
    static BOOLEAN IsDawn(ULONG nTimeOfDay);
    static BOOLEAN IsDusk(ULONG nTimeOfDay);

    /* 0000 */ ULONG m_gameTime;
    /* 0004 */ BOOLEAN m_active;
    /* 0005 */ BYTE m_nLastPercentage;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CTimerWorld) == 0x06, "CTimerWorld is 6 bytes in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CTimerWorld, m_gameTime) == 0x00, "");
static_assert(sizeof(void*) != 4 || offsetof(CTimerWorld, m_active) == 0x04, "");
static_assert(sizeof(void*) != 4 || offsetof(CTimerWorld, m_nLastPercentage) == 0x05, "");

#endif /* CTIMERWORLD_H_ */
