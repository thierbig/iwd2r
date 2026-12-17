#ifndef CGAMEANIMATION_H_
#define CGAMEANIMATION_H_

#include "mfc.h"

#include <cstddef>

class CGameAnimationType;
class CInfinity;
class CVidMode;

// The exe lays CGameAnimation out packed to 2: vptr +0, m_animation +4,
// m_nSequence +8, sizeof 0xA (the 2-byte tail is not rounded to 4; it sits
// between m_timeOfDayVisible-4 and the pointer m_pSpriteEffectArray at +0xF6
// in CGameSprite).
#pragma pack(push, 2)
class CGameAnimation {
public:
    CGameAnimation();
    ~CGameAnimation();
    /* 0000 */ virtual void CalculateGCBoundsRect(CRect& rGCBounds, const CPoint& pos, const CPoint& ptReference, LONG posZ, LONG nWidth, LONG nHeight);

    USHORT GetAnimationId();

    void CalculateFxRect(CRect& rFx, CPoint& ptReference, LONG posZ);
    void ChangeDirection(SHORT nDirection);
    void EquipArmor(CHAR armorLevel, BYTE* colorRangeValues);
    void EquipHelmet(const CString& resRef, BYTE* colorRangeValues);
    void EquipShield(const CString& resRef, BYTE* colorRangeValues);
    void EquipWeapon(const CString& resRef, BYTE* colorRangeValues, DWORD itemFlags, const WORD* pAttackProb);
    void GetAnimationResRef(CString& resRef, BYTE range);
    BOOLEAN CanLieDown();
    BOOLEAN DetectedByInfravision();
    BYTE GetColorBlood();
    BYTE GetListType();
    BYTE GetMoveScale();
    BYTE GetMoveScaleDefault();
    void SetMoveScale(BYTE scale);
    void ResetMoveScale();
    const CRect& GetEllipseRect();
    BOOL GetPathSmooth();
    BYTE GetPersonalSpace();
    char* GetSndArmor();
    char* GetSndReady();
    char* GetSndWalk(SHORT tableIndex);
    DWORD GetSndWalkFreq();
    BOOL IsFalseColor();
    BOOL IsInvulnerable();
    BOOL IsMirroring();
    void SetAnimationType(USHORT animationID, BYTE* colorRangeValues, WORD facing);
    void ClearColorEffectsAll();
    void SetColorEffect(BYTE effectType, BYTE colorRange, COLORREF tintColor, BYTE periodLength);
    void SetColorEffectAll(BYTE effectType, COLORREF tintColor, BYTE periodLength);
    void SetColorRange(BYTE colorRange, BYTE rangeValue);
    void SetColorRangeAll(BYTE rangeValue);
    BOOL IsBeginningOfSequence();
    BOOL IsEndOfSequence();
    void IncrementFrame();
    void DecrementFrame();
    void Render(CInfinity* pInfinity, CVidMode* pVidMode, INT nSurface, const CRect& rectFX, const CPoint& ptNewPos, const CPoint& ptReference, DWORD dwRenderFlags, COLORREF rgbTintColor, const CRect& rGCBounds, BOOL bDithered, BOOL bFadeOut, LONG posZ, BYTE transparency);
    SHORT SetSequence(SHORT nSequence);
    BYTE GetAttackFrameType(BYTE numAttacks, BYTE speedFactor, BYTE combatFrame);
    BOOL GetAboveGround();
    SHORT GetCastHeight();
    SHORT GetCurrentFrame();
    BOOLEAN GetCurrentResRef(CString& resBody, CString& resWeapon, CString& resShield, CString& resHelmet);

    /* 0004 */ CGameAnimationType* m_animation;
    /* 0008 */ SHORT m_nSequence;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CGameAnimation) == 0xA,
    "exe CGameAnimation is 0xA bytes");
static_assert(sizeof(void*) != 4 || offsetof(CGameAnimation, m_animation) == 0x4,
    "exe CGameAnimation+0x4 is m_animation");
static_assert(sizeof(void*) != 4 || offsetof(CGameAnimation, m_nSequence) == 0x8,
    "exe CGameAnimation+0x8 is m_nSequence");

#endif /* CGAMEANIMATION_H_ */
