#ifndef CVIDBITMAP_H_
#define CVIDBITMAP_H_

#include <cstddef>

#include "CResBitmap.h"
#include "CVidImage.h"

#define CVIDBITMAP_4BIT 4
#define CVIDBITMAP_8BIT 8

// The exe lays CVidBitmap out packed to 2: ctor 0x7B2A40 constructs an
// empty CString at +0xB2 (0x7B2A9C; the dtor 0x7B2DCE destroys it), sets
// m_nBitCount 8 at +0xB0 and m_bDoubleSize 0 at +0xB6, sizeof 0xBA.
#pragma pack(push, 2)
class CVidBitmap : public CVidImage, public CResHelper<CResBitmap, 1> {
public:
    CVidBitmap();
    CVidBitmap(CResRef cNewResRef, BOOL bDoubleSize);
    CVidBitmap(CResRef cNewResRef, BOOL bDoubleSize, USHORT nBitCount);
    ~CVidBitmap();
    SHORT GetBitCount(BOOL bDemanded);
    BOOL GetImageDimensions(CSize& size, BOOLEAN bDemanded);
    BOOL GetPixelColor(RGBQUAD& color, INT nX, INT nY, BOOL bLoaded);
    BOOL GetPixelValue(BYTE& value, INT x, INT y, BOOLEAN bDemanded);
    BYTE GetPixelValue(INT x, INT y, BOOLEAN bDemanded);
    void SetRes(CResBitmap* pResBmp);
    BOOL RenderDirect(INT nSurface, INT x, INT y, const CRect& rClip, DWORD dwFlags, BOOLEAN bDemanded);

    BOOL BltBmp8To16(WORD* pSurface, LONG lPitch, BYTE* pData, const CSize& bmpSize, LONG nDataJump, DWORD dwFlags);
    BOOL BltBmp8To24(BYTE* pSurface, LONG lPitch, BYTE* pData, const CSize& bmpSize, LONG nDataJump, DWORD dwFlags);
    BOOL BltBmp8To32(DWORD* pSurface, LONG lPitch, BYTE* pData, const CSize& bmpSize, LONG nDataJump, DWORD dwFlags);
    BOOL BltBmp24To16(WORD* pSurface, LONG lPitch, BYTE* pData, const CSize& bmpSize, LONG nDataJump, DWORD dwFlags);
    BOOL BltBmp24To16Tint(WORD* pSurface, LONG lPitch, BYTE* pData, const CSize& bmpSize, LONG nDataJump, DWORD dwFlags);
    BOOL BltBmp24To24(BYTE* pSurface, LONG lPitch, BYTE* pData, const CSize& bmpSize, LONG nDataJump, DWORD dwFlags);
    BOOL BltBmp24To24Tint(BYTE* pSurface, LONG lPitch, BYTE* pData, const CSize& bmpSize, LONG nDataJump, DWORD dwFlags);
    BOOL BltBmp24To32(DWORD* pSurface, LONG lPitch, BYTE* pData, const CSize& bmpSize, LONG nDataJump, DWORD dwFlags);
    BOOL BltBmp24To32Tint(DWORD* pSurface, LONG lPitch, BYTE* pData, const CSize& bmpSize, LONG nDataJump, DWORD dwFlags);

    void RenderTexture(INT x, INT y, const CSize& bmpSize, const CRect& rClip, DWORD dwFlags);
    BOOL Render3d(INT x, INT y, const CRect& rClip, DWORD dwFlags, BOOLEAN bDemanded);
    BOOL RenderDirect3d(INT x, INT y, const CRect& rClip, DWORD dwFlags, BOOLEAN bDemanded);

    /* 00B0 */ SHORT m_nBitCount;
    // Constructed empty at 0x7B2A9C and destroyed at 0x7B2DCE; no other
    // instruction reads it.
    /* 00B2 */ CString field_B2;
    /* 00B6 */ BOOL m_bDoubleSize;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CVidBitmap) == 0xBA,
    "exe CVidBitmap is 0xBA bytes (pack(2))");
static_assert(sizeof(void*) != 4 || offsetof(CVidBitmap, m_nBitCount) == 0xB0,
    "exe CVidBitmap+0xB0 is m_nBitCount");
static_assert(sizeof(void*) != 4 || offsetof(CVidBitmap, field_B2) == 0xB2,
    "exe CVidBitmap+0xB2 is the CString");
static_assert(sizeof(void*) != 4 || offsetof(CVidBitmap, m_bDoubleSize) == 0xB6,
    "exe CVidBitmap+0xB6 is m_bDoubleSize");

#endif /* CVIDBITMAP_H_ */
