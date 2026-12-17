#ifndef CCOLOREFFECTS_H_
#define CCOLOREFFECTS_H_

#include "mfc.h"

class CGameSprite;

class CColorRange {
public:
    CColorRange();

    /* 0000 */ BYTE m_range;
    /* 0001 */ BYTE m_color;
};

// pack(2) in the exe: the 8-byte record keeps m_tintColor at +0x2
// (Unmarshal 0x4430EF; Marshal stride 8, 0x443062).
#pragma pack(push, 2)
class CColorEffect {
public:
    CColorEffect();

    /* 0000 */ BYTE m_effectType;
    /* 0001 */ BYTE m_range;
    /* 0002 */ COLORREF m_tintColor;
    /* 0006 */ BYTE m_periodLength;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CColorEffect, m_tintColor) == 0x2,
    "Unmarshal clears the new effect's m_tintColor at +0x2 (0x4430EF)");
static_assert(sizeof(void*) != 4 || offsetof(CColorEffect, m_periodLength) == 0x6,
    "Unmarshal sets m_periodLength at +0x6 (0x4430F6)");
static_assert(sizeof(void*) != 4 || sizeof(CColorEffect) == 0x8,
    "Marshal sizes the blob count << 3 (0x443062) and Unmarshal allocates 8 (0x4430D5)");
#pragma pack(pop)

class CColorRanges : public CTypedPtrList<CPtrList, CColorRange*> {
public:
    CColorRanges();
    ~CColorRanges() override;
    void ClearAll();
    ULONG Marshal(BYTE** ppData);
    void Unmarshal(BYTE* pData, ULONG size);
    CColorRanges& operator=(const CColorRanges& other);
    void Apply(CGameSprite* pSprite);
};

class CColorEffects : public CTypedPtrList<CPtrList, CColorEffect*> {
public:
    CColorEffects();
    ~CColorEffects() override;
    void ClearAll();
    ULONG Marshal(BYTE** ppData);
    void Unmarshal(BYTE* pData, ULONG size);
    CColorEffects& operator=(const CColorEffects& other);
    void Apply(CGameSprite* pSprite);
};

#endif /* CCOLOREFFECTS_H_ */
