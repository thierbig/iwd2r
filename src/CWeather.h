#ifndef CWEATHER_H_
#define CWEATHER_H_

#include "mfc.h"

#include "CParticle.h"
#include "CResRef.h"
#include "CSound.h"

class CGameArea;
class CVidMode;

class CRainDrop : public CParticle {
public:
    static const SHORT VELOCITY_LIGHT_WIND_INC;
    static const SHORT VELOCITY_LIGHT_WIND;
    static const SHORT VELOCITY_MED_WIND;
    static const SHORT VELOCITY_HIGH_WIND;

    CRainDrop();
    BYTE AsynchronousUpdate(const CRect& rOldViewPort, const CRect& rNewViewPort);
};

// pack(2) in the exe, like its CParticle base: the ctor 0x558530 stores
// m_nLastDriftVelocity at +0x32 (0x55854A); the flake array steps 0x36.
#pragma pack(push, 2)
class CSnowFlake : public CParticle {
public:
    static const COLORREF SNOWFLAKE_BASE_COLOR;
    static const BYTE MAX_DRIFT_WIDTH;
    static const BYTE MIN_DRIFT_WIDTH;
    static const BYTE DEFAULT_MELT_TIME;
    static const SHORT DRIFT_VELOCITY;

    CSnowFlake();
    BYTE AsynchronousUpdate(const CRect& rOldViewPort, const CRect& rNewViewPort);

    BYTE m_nDriftWidth;
    BYTE m_nDriftCounter;
    USHORT m_nMeltTime;
    LONG m_nLastDriftVelocity;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CSnowFlake, m_nDriftWidth) == 0x2E,
    "the ctor stores m_nDriftWidth at +0x2E (0x55858A)");
static_assert(sizeof(void*) != 4 || offsetof(CSnowFlake, m_nMeltTime) == 0x30,
    "the ctor stores 0x1E in m_nMeltTime at +0x30 (0x558580)");
static_assert(sizeof(void*) != 4 || offsetof(CSnowFlake, m_nLastDriftVelocity) == 0x32,
    "the ctor stores m_nLastDriftVelocity at +0x32 (0x55854A)");
static_assert(sizeof(void*) != 4 || sizeof(CSnowFlake) == 0x36,
    "GenerateFlakes 0x5581B0 steps 0x36 per flake over 250 flakes (cmp 0x34BC)");
#pragma pack(pop)

// CWeather and its two storm members are packed to 2 in the exe, like
// CScreenWorld itself: CWeather spans 0x168 (m_weather sits at
// CScreenWorld+0xF46 and m_scrollLockId follows at +0x10AE). Unpacked here
// the align-4 ULONG/CRect fields rounded the storm members wide and
// CWeather measured 0x174.
#pragma pack(push, 2)
class CRainStorm {
public:
    static const BYTE DENSITY_LIGHT_STORM;
    static const BYTE DENSITY_MEDIUM_STORM;
    static const BYTE DENSITY_HEAVY_STORM;
    static const BYTE RAINDROP_MAX_HEIGHT;

    CRainStorm();
    ~CRainStorm();
    void AsynchronousUpdate();
    void GenerateDrops(const CPoint& ptViewPort, const CRect& rBounds);
    void Render(CVidMode* pVidMode, int a2, const CRect& rClip, COLORREF rgbColor);
    void UnInitialize();

    BOOL IsInitialized() { return m_pRainDrops != NULL; }

    /* 0000 */ CRainDrop* m_pRainDrops;
    /* 0004 */ USHORT m_nCurrentDensity;
    /* 0006 */ CRect m_rOldWorldViewPort;
    /* 0016 */ SHORT m_nWindGustCounter;
    /* 0018 */ CCriticalSection m_cCriticalSection;
};

class CSnowStorm {
public:
    static const BYTE DENSITY_LIGHT_STORM;
    static const BYTE DENSITY_MEDIUM_STORM;
    static const BYTE DENSITY_HEAVY_STORM;
    static const BYTE SNOWFLAKE_MAX_HEIGHT;

    CSnowStorm();
    ~CSnowStorm();
    void AsynchronousUpdate();
    void GenerateFlakes(const CPoint& ptViewPort, const CRect& rBounds);
    void Render(CVidMode* pVidMode, int a2, const CRect& rClip, COLORREF rgbColor);
    void UnInitialize();

    BOOL IsInitialized() { return m_pSnowFlakes != NULL; }

    /* 0000 */ CSnowFlake* m_pSnowFlakes;
    /* 0004 */ USHORT m_nCurrentDensity;
    /* 0006 */ CRect m_rOldWorldViewPort;
    /* 0016 */ CCriticalSection m_cCriticalSection;
};

class CWeather {
public:
    static const COLORREF OVERCAST_COLOR;
    static const COLORREF RGB_OVERCAST_INCREMENT;
    static const USHORT VOLUME_LIGHT;
    static const USHORT VOLUME_MEDIUM;
    static const USHORT VOLUME_HEAVY;
    static const SHORT WEATHER_DURATION_MIN;
    static const SHORT WEATHER_DURATION_MAX;
    static const SHORT WEATHER_DURATION_MULTIPLAYER;
    static const USHORT WEATHER_TRANSITION_TIME;
    static const CResRef SOUND_WIND;
    static const CResRef SOUND_RAIN;

    CWeather();
    ~CWeather();
    void CancelCurrentWeather(CGameArea* pArea, ULONG nCurrentTime);
    void CheckWeather();
    void Unmarshal(WORD wWeatherFlags);
    WORD Marshal();
    void AdvanceWeatherLevel(ULONG nCurrentTime);
    void CompressTime();
    void ResetWeather(CGameArea* pArea);
    void SetCurrentWeather(CGameArea* pArea, WORD wWeatherFlags);
    void SetCurrentWeather(CGameArea* pArea, ULONG nCurrentTime, BYTE nWeatherType);
    BYTE GetWind();
    void SetRainSound(SHORT nRainLevel, ULONG nLevelPercentage);
    void SetWind(SHORT nWindLevel, ULONG nLevelPercentage, BOOLEAN bResetAmbients);
    void OnAreaChange(BOOLEAN bForceOff);
    void Update();
    void UpdateRain();
    void UpdateSnow();

    /* 0000 */ BOOLEAN m_bOverCast;
    /* 0002 */ USHORT m_nLightningFreq;
    /* 0004 */ USHORT m_nCurrentWeather;
    /* 0006 */ USHORT m_nWeatherLevel;
    /* 0008 */ ULONG m_nWeatherEndTime;
    /* 000C */ ULONG m_nWeatherStageEndTime;
    /* 0010 */ ULONG m_nWeatherDuration;
    /* 0014 */ ULONG m_nLastTimeChecked;
    /* 0018 */ USHORT m_nWindLevel;
    /* 001A */ COLORREF m_rgbCurrentOverCastColor;
    /* 001E */ ULONG m_nDurationCounter;
    /* 0022 */ CSnowStorm m_snowStorm;
    /* 0058 */ CRainStorm m_rainStorm;
    /* 0090 */ CSound m_sndRain;
    /* 00F4 */ CSound m_sndWind;
    /* 0158 */ BOOLEAN m_bWindOn;
    /* 0159 */ BOOLEAN m_bUpgrading;
    /* 015A */ ULONG m_nNextTimeToStartChecking;
    /* 015E */ ULONG m_nWindVolumeLevel;
    /* 0162 */ ULONG m_nRainVolumeLevel;
    /* 0166 */ BOOLEAN m_bReInitialize;
};

// Layout pins (32-bit builds only), the same pattern as CChitin.h.
static_assert(sizeof(void*) != 4 || sizeof(CWeather) == 0x168,
    "CWeather must span 0x168 on 32-bit builds (CScreenWorld::m_scrollLockId follows at +0x10AE)");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_snowStorm) == 0x22,
    "m_snowStorm sits at CWeather+0x22 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_sndRain) == 0x90,
    "m_sndRain sits at CWeather+0x90 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CWeather, m_bWindOn) == 0x158,
    "m_bWindOn sits at CWeather+0x158 in the exe");
#pragma pack(pop)

#endif /* CWEATHER_H_ */
