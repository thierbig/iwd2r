#ifndef CDEATHSOUND_H_
#define CDEATHSOUND_H_

#include "CAITrigger.h"

// pack(2) in the exe: m_started at +0xA follows the SHORT m_soundNum
// (0x691F0B); operator new 0x12 (0x691EDA).
#pragma pack(push, 2)
class CDeathSound {
public:
    CDeathSound()
    {
        m_pTrigger = NULL;
    }

    ~CDeathSound()
    {
        if (m_pTrigger != NULL) {
            delete m_pTrigger;
        }
    }

    /* 0000 */ LONG m_soundLength;
    /* 0004 */ LONG m_characterId;
    /* 0008 */ SHORT m_soundNum;
    /* 000A */ BOOL m_started;
    /* 000E */ CAITrigger* m_pTrigger;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CDeathSound, m_started) == 0xA,
    "CScreenWorld 0x691E80 stores m_started at +0xA (0x691F0B, 0x692024)");
static_assert(sizeof(void*) != 4 || offsetof(CDeathSound, m_pTrigger) == 0xE,
    "the inlined ctor clears m_pTrigger at +0xE (0x691EE8)");
static_assert(sizeof(void*) != 4 || sizeof(CDeathSound) == 0x12,
    "operator new(0x12) for a CDeathSound (0x691EDA, 0x691FD3)");
#pragma pack(pop)

#endif /* CDEATHSOUND_H_ */
