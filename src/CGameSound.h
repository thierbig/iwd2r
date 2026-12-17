#ifndef CGAMESOUND_H_
#define CGAMESOUND_H_

#include "CGameObject.h"
#include "CSound.h"
#include "FileFormat.h"

// pack(2) in the exe: the ctor 0x4C8B10 copies m_soundObject to +0x6E,
// right after the 0x6E-byte CGameObject (0x4C8B3C).
#pragma pack(push, 2)
class CGameSound : public CGameObject {
public:
    CGameSound(CGameArea* pArea, CAreaFileSoundObject* pSoundObject);
    /* 0000 */ ~CGameSound() override;
    /* 0028 */ BOOLEAN CanSaveGame(STRREF& strError) override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
    /* 0048 */ void RemoveFromArea() override;
    /* 0050 */ BOOLEAN DoAIUpdate(BOOLEAN active, LONG counter) override;

    void SetActive(BOOL bActive);
    BOOL IsActive();
    void Marshal(CAreaFileSoundObject** pSoundObject);

    /* 006E */ CAreaFileSoundObject m_soundObject;
    /* 0142 */ CSound m_looping;
    /* 01A6 */ BOOL m_bLoopPlaying;
    /* 01AA */ LONG m_period;
    /* 01AE */ LONG m_periodCount;
    /* 01B2 */ BYTE m_currentSound;
    /* 01B4 */ DWORD m_timeOfDayActive;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CGameSound, m_soundObject) == 0x6E,
    "the ctor copies the area sound record to +0x6E (0x4C8B3C, 0x4C8BB3)");
static_assert(sizeof(void*) != 4 || offsetof(CGameSound, m_looping) == 0x142,
    "the ctor constructs m_looping at +0x142 (0x4C8B48)");
static_assert(sizeof(void*) != 4 || offsetof(CGameSound, m_bLoopPlaying) == 0x1A6,
    "the ctor clears m_bLoopPlaying at +0x1A6 (0x4C8BE1)");
static_assert(sizeof(void*) != 4 || offsetof(CGameSound, m_currentSound) == 0x1B2,
    "the ctor clears m_currentSound at +0x1B2 (0x4C8BA3)");
static_assert(sizeof(void*) != 4 || offsetof(CGameSound, m_timeOfDayActive) == 0x1B4,
    "the ctor stores m_timeOfDayActive at +0x1B4 (0x4C8C02)");
static_assert(sizeof(void*) != 4 || sizeof(CGameSound) == 0x1B8,
    "operator new(0x1B8) before the CGameSound ctor call (0x4745EB)");
#pragma pack(pop)

#endif /* CGAMESOUND_H_ */
