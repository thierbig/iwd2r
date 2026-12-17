#ifndef CPARTICLE_H_
#define CPARTICLE_H_

#include "mfc.h"

struct CPARTICLE_POINT {
    LONG x;
    LONG y;
    LONG z;
};

// pack(2) in the exe: the ctor 0x7C3540 stores m_rgbColor at +6, m_pos at
// +0x12 and m_nGravity at +0x2A; operator new 0x2E (0x519848).
#pragma pack(push, 2)
class CParticle {
public:
    static const USHORT CONNECT;
    static const USHORT DOTS;
    static const USHORT BLOB;
    static const USHORT RESOLUTION_INC;
    static const USHORT GRAVITY;
    static const WORD CONSTANT_VELOCITY;
    static const WORD NORMAL_VELOCITY;
    static const BYTE AIRBORN;
    static const BYTE GROUNDED;
    static const BYTE DEAD;
    static const LONG LIFESPAN_INFINITE;

    CParticle();
    CParticle(LONG posX, LONG posY, LONG posZ, LONG velX, LONG velY, LONG velZ, COLORREF rgbInitColor, SHORT nTailLength, LONG nGravity, WORD wType);
    CParticle(const CParticle& particle);
    BYTE AsynchronousUpdate();
    void Render(LPVOID pSurface, LONG lPitch, const CRect& rClipRect, USHORT nFlag, USHORT nBlobSize);
    void RenderBlob16(WORD* pSurface, LONG lPitch, LONG lX, LONG lY, const CRect& rClipRect, USHORT nBlobSize, DWORD dwColor);
    void RenderBlob24(BYTE* pSurface, LONG lPitch, LONG lX, LONG lY, const CRect& rClipRect, USHORT nBlobSize, DWORD dwColor);
    void RenderBlob32(DWORD* pSurface, LONG lPitch, LONG lX, LONG lY, const CRect& rClipRect, USHORT nFlag, DWORD dwColor);
    void Render3d(const CRect& rClipRect, const CRect& rLockedRect, USHORT nFlag, USHORT nBlobSize);

    void RenderDot32(DWORD* pSurface, LONG lPitch, LONG lX, LONG lY, const CRect& rClipRect, DWORD color);

    SHORT m_nTimeStamp;
    SHORT m_nTailLength;
    SHORT m_nRenderTime;
    COLORREF m_rgbColor;
    WORD m_wType;
    LONG m_nLifeSpan;
    BOOLEAN m_bTag;
    BYTE _padding;
    CPARTICLE_POINT m_pos;
    CPARTICLE_POINT m_vel;
    LONG m_nGravity;
};

// Layout pins (32-bit builds only).
static_assert(sizeof(void*) != 4 || offsetof(CParticle, m_rgbColor) == 0x6,
    "the ctor stores m_rgbColor at +6 (0x7C3575)");
static_assert(sizeof(void*) != 4 || offsetof(CParticle, m_wType) == 0xA,
    "the ctor stores m_wType at +0xA (0x7C3594)");
static_assert(sizeof(void*) != 4 || offsetof(CParticle, m_nLifeSpan) == 0xC,
    "the ctor stores LIFESPAN_INFINITE at +0xC (0x7C3598)");
static_assert(sizeof(void*) != 4 || offsetof(CParticle, m_bTag) == 0x10,
    "the ctor clears m_bTag at +0x10 (0x7C358A)");
static_assert(sizeof(void*) != 4 || offsetof(CParticle, m_pos) == 0x12,
    "the ctor stores m_pos at +0x12..+0x1A (0x7C354A)");
static_assert(sizeof(void*) != 4 || offsetof(CParticle, m_vel) == 0x1E,
    "the ctor stores m_vel at +0x1E..+0x26 (0x7C355F)");
static_assert(sizeof(void*) != 4 || offsetof(CParticle, m_nGravity) == 0x2A,
    "the ctor stores m_nGravity at +0x2A (0x7C3591)");
static_assert(sizeof(void*) != 4 || sizeof(CParticle) == 0x2E,
    "operator new(0x2E) before the CParticle copy ctor (0x519848, 0x51A3CD)");
#pragma pack(pop)

#endif /* CPARTICLE_H_ */
