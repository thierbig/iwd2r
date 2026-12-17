#ifndef CMARKER_H_
#define CMARKER_H_

#include "mfc.h"

#include <cstddef>

#include "CVidMode.h"

class CGameSprite;
class CInfinity;

// The exe lays CMarker out packed to 2: m_rgbColor at +6 (not +8) and the
// m_recticleDesc at +0xA, ending 0x24 bytes (CGameSprite m_marker +0x5648,
// m_destMarker +0x566C).
#pragma pack(push, 2)
class CMarker {
public:
    static const BYTE RECTICLE;
    static const BYTE ELLIPSE;
    static const COLORREF PC_COLOR;
    static const COLORREF PC_NONECONTROLED_COLOR;
    static const COLORREF PC_NONECONTROLED_SELECTED_COLOR;
    static const COLORREF ENEMY_COLOR;
    static const COLORREF NEUTRAL_COLOR;
    static const COLORREF PC_SELECTED_COLOR;
    static const COLORREF TALKING_COLOR;
    static const COLORREF PC_MORALE_FAILURE_COLOR;
    static const SHORT PICKED_FLASH_PERIOD;
    static const BYTE RECTICLE_DEST_SIZE;
    static const BYTE RECTICLE_MAX_STRETCH;
    static const BYTE RECTICLE_XCTROFFSET;
    static const BYTE RECTICLE_XGAP;

    CMarker();
    void AsynchronousUpdate(CGameSprite* pSprite);
    void Render(CVidMode* pVidMode, INT nSurface, CGameSprite* pSprite);
    void Render(CVidMode* pVidMode, INT nSurface, CInfinity* pInfinity, const CPoint& dest, LONG nXSize, LONG nYSize);
    BYTE SetType(BYTE nType);

    /* 0000 */ BYTE m_type;
    /* 0002 */ SHORT m_nRecticleCounter;
    /* 0004 */ BYTE m_nRecticleForceRender;
    /* 0005 */ BYTE m_nRecticleForceRenderTarget;
    /* 0006 */ COLORREF m_rgbColor;
    /* 000A */ CVIDMODE_RECTICLE_DESCRIPTION m_recticleDesc;
    /* 0022 */ BOOLEAN m_bTalking;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CMarker) == 0x24,
    "exe CMarker is 0x24 bytes");
static_assert(sizeof(void*) != 4 || offsetof(CMarker, m_rgbColor) == 0x6,
    "exe CMarker+0x6 is m_rgbColor");
static_assert(sizeof(void*) != 4 || offsetof(CMarker, m_recticleDesc) == 0xA,
    "exe CMarker+0xA is m_recticleDesc");
static_assert(sizeof(void*) != 4 || offsetof(CMarker, m_bTalking) == 0x22,
    "exe CMarker+0x22 is m_bTalking");

#endif /* CMARKER_H_ */
