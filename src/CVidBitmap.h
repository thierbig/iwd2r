#ifndef CVIDBITMAP_H_
#define CVIDBITMAP_H_

#include "CResBitmap.h"
#include "CVidImage.h"

#define CVIDBITMAP_4BIT 4
#define CVIDBITMAP_8BIT 8

// The exe compiles CVidBitmap under pack(2): the ctor 0x7B2A40 stores
// m_nBitCount (WORD 8) at +0xB0, a CString at the 2-mod-4 offset +0xB2
// (default CString ptr stored from 0x8C1758 at 0x7B2A9C, destroyed at
// 0x7B2DCE), and m_bDoubleSize (DWORD FALSE) at +0xB6 (0x7B2AB5); the class
// spans 0xBA. Our header had dropped the CString and unpacked placed
// m_bDoubleSize at +0xB4 with sizeof 0xB8, shifting CInfGame from
// m_rgbMasterBitmap (+0x3672, ctor 0x59CD17) to m_cObjectArray (+0x372C).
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
    /* 00B2 */ CString field_B2; // original CString; ctor 0x7B2A40 initializes, dtor 0x7B2DB0 destroys, no other exe access found
    /* 00B6 */ BOOL m_bDoubleSize;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CVidBitmap) == 0xBA, "CVidBitmap is 0xBA bytes in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CVidBitmap, m_nBitCount) == 0xB0, "");
static_assert(sizeof(void*) != 4 || offsetof(CVidBitmap, field_B2) == 0xB2, "");
static_assert(sizeof(void*) != 4 || offsetof(CVidBitmap, m_bDoubleSize) == 0xB6, "");

#endif /* CVIDBITMAP_H_ */
