#ifndef CBLOOD_H_
#define CBLOOD_H_

#include "mfc.h"

#define CBLOOD_NUM_COLORS 3

class CGameArea;
class CParticle;
class CVidMode;

// pack(2) in the exe: the ctor 0x5195B0 stores m_aColors at +0x52
// (0x519630) and m_nDirection at +0x6E (0x519621); operator new 0x7A.
#pragma pack(push, 2)
class CBlood {
public:
    static const BYTE NUM_COLORS;
    static const COLORREF RGB_COLOR1;
    static const COLORREF RGB_COLOR2;
    static const COLORREF RGB_COLOR3;
    static const USHORT SQUIRT_HIGH;
    static const USHORT SQUIRT_MEDIUM;
    static const USHORT SQUIRT_LOW;
    static const USHORT GUSH_HIGH;
    static const USHORT GUSH_MEDIUM;
    static const USHORT GUSH_LOW;
    static const USHORT PULSATING_ARTERY;
    static const USHORT EXPLODING_DEATH;
    static const SHORT STREAM_LENGTH;
    static const SHORT SQUIRT_STREAMS;
    static const SHORT FULL_VELOCITY;
    static const SHORT GUSH_HEIGHT_VELOCITY;
    static const SHORT SQUIRT_HEIGHT_VELOCITY;
    static const SHORT VELOCITY_INC;
    static const SHORT SPLASH_LENGTH;
    static const SHORT SQUIRT_LIFESPAN;
    static const USHORT NUM_EFFECTS;

    CBlood(CGameArea* pArea, LONG nX, LONG nY, LONG nZ, SHORT nDirection, USHORT nType, LONG nCharacterHeight);
    ~CBlood();
    BOOLEAN AsynchronousUpdate();
    void Render(CVidMode* pVidMode, INT nSurface);
    void CalcBoundingRect();
    SHORT GenerateExplodingBlood(LONG nX, LONG nY, LONG nZ);
    SHORT GenerateParticles();

    BOOL BloodLeft() { return !m_particleList.IsEmpty() || !m_lstSplashParticles.IsEmpty(); }
    SHORT GetDirection() { return m_nDirection; }

    /* 0000 */ CGameArea* m_pArea;
    /* 0004 */ CTypedPtrList<CPtrList, CParticle*> m_particleList;
    /* 0020 */ CTypedPtrList<CPtrList, CParticle*> m_lstSplashParticles;
    /* 003C */ CPoint m_refPoint;
    /* 0044 */ CPoint m_pos;
    /* 004C */ LONG m_posZ;
    /* 0050 */ SHORT m_nTimeStamp;
    /* 0052 */ COLORREF m_aColors[CBLOOD_NUM_COLORS];
    /* 005E */ CRect m_rBounding;
    /* 006E */ SHORT m_nDirection;
    /* 0070 */ USHORT m_particleType;
    /* 0072 */ USHORT m_bloodType;
    /* 0074 */ LONG m_nCharHeight;
    /* 0078 */ BOOLEAN m_bLeavePool;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CBlood, m_aColors) == 0x52,
    "the ctor stores the three colors at +0x52/+0x56/+0x5A (0x519630..0x51963E)");
static_assert(sizeof(void*) != 4 || offsetof(CBlood, m_rBounding) == 0x5E,
    "CalcBoundingRect takes &m_rBounding as this+0x5E (0x519CA7)");
static_assert(sizeof(void*) != 4 || offsetof(CBlood, m_nDirection) == 0x6E,
    "the ctor stores m_nDirection at +0x6E (0x519621)");
static_assert(sizeof(void*) != 4 || offsetof(CBlood, m_nCharHeight) == 0x74,
    "the ctor stores m_nCharHeight at +0x74 (0x51961E)");
static_assert(sizeof(void*) != 4 || offsetof(CBlood, m_bLeavePool) == 0x78,
    "the ctor stores m_bLeavePool at +0x78 (0x51965C)");
static_assert(sizeof(void*) != 4 || sizeof(CBlood) == 0x7A,
    "operator new(0x7A) before the CBlood ctor call (0x6F3ABA)");
#pragma pack(pop)

#endif /* CBLOOD_H_ */
