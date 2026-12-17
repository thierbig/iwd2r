#ifndef CGAMEANIMATIONTYPECHARACTER_H_
#define CGAMEANIMATIONTYPECHARACTER_H_

#include "CGameAnimationType.h"
#include "CVidCell.h"
#include "CVidPalette.h"

// The exe packs CGameAnimationTypeCharacter: m_resRefPaperDoll (CString
// stride) sits at the odd offset 0x3FE right after the 0x3FE-byte base, and
// 0x6C57E0 stores m_currentVidCell at [esi+0x414].
#pragma pack(push, 2)
class CGameAnimationTypeCharacter : public CGameAnimationType {
public:
    CGameAnimationTypeCharacter(USHORT animationID, BYTE* colorRangeValues, WORD facing);
    /* 0000 */ ~CGameAnimationTypeCharacter() override;
    /* 0004 */ void CalculateFxRect(CRect& rFx, CPoint& ptReference, LONG posZ) override;
    /* 0008 */ void CalculateGCBoundsRect(CRect& rGCBounds, const CPoint& pos, const CPoint& ptReference, LONG posZ, LONG nWidth, LONG nHeight) override;
    /* 000C */ void ChangeDirection(SHORT nDirection) override;
    /* 0010 */ void EquipArmor(CHAR armorLevel, BYTE* colorRangeValues) override;
    /* 0014 */ void EquipHelmet(const CString& resRef, BYTE* colorRangeValues) override;
    /* 0018 */ void EquipShield(const CString& resRef, BYTE* colorRangeValues) override;
    /* 001C */ void EquipWeapon(const CString& resRef, BYTE* colorRangeValues, DWORD itemFlags, const WORD* pAttackProb) override;
    /* 0020 */ CVidPalette* GetAnimationPalette(BYTE range) override;
    /* 0024 */ void GetAnimationResRef(CString& resRef, BYTE range) override;
    /* 0028 */ BOOLEAN CanLieDown() override;
    /* 002C */ BOOLEAN DetectedByInfravision() override;
    /* 0058 */ BOOL GetPathSmooth() override;
    /* 0060 */ char* GetSndArmor() override;
    /* 006C */ char* GetSndWalk(SHORT tableIndex) override;
    /* 0074 */ BOOL IsFalseColor() override;
    /* 0078 */ BOOL IsInvulnerable() override;
    /* 007C */ BOOL IsMirroring() override;
    /* 0080 */ BOOL IsBeginningOfSequence() override;
    /* 0084 */ BOOL IsEndOfSequence() override;
    /* 0088 */ void IncrementFrame() override;
    /* 008C */ void DecrementFrame() override;
    /* 0090 */ void Render(CInfinity* pInfinity, CVidMode* pVidMode, INT nSurface, const CRect& rectFX, const CPoint& ptNewPos, const CPoint& ptReference, DWORD dwRenderFlags, COLORREF rgbTintColor, const CRect& rGCBounds, BOOL bDithered, BOOL bFadeOut, LONG posZ, BYTE transparency) override;
    /* 0094 */ void ClearColorEffects(BYTE colorRange) override;
    /* 0098 */ void ClearColorEffectsAll() override;
    /* 009C */ void SetColorEffect(BYTE effectType, BYTE colorRange, COLORREF tintColor, BYTE periodLength) override;
    /* 00A0 */ void SetColorEffectAll(BYTE effectType, COLORREF tintColor, BYTE periodLength) override;
    /* 00A4 */ void SetColorRange(BYTE colorRange, BYTE rangeValue) override;
    /* 00A8 */ void SetColorRangeAll(BYTE rangeValue) override;
    /* 00AC */ SHORT SetSequence(SHORT nSequence) override;
    /* 00C8 */ SHORT GetCurrentFrame() override;
    /* 00CC */ BOOLEAN GetCurrentSequenceAndFrame(SHORT& nSequence, SHORT& nFrame) override;
    /* 00D0 */ BOOLEAN GetCurrentResRef(CString& resBody, CString& resWeapon, CString& resShield, CString& resHelmet) override;

    void Equip1HWeapon(const CString& resRef, BYTE* colorRangeValues);
    void EquipOffHWeapon(const CString& resRef, BYTE* colorRangeValues);

    /* 03FE */ CString m_resRefPaperDoll;
    /* 0402 */ CString m_resRef;
    /* 0406 */ CString m_heightCode;
    /* 040A */ CString m_heightCodeHelmet;
    /* 040E */ CString m_heightCodeShieldPaperDoll;
    /* 0412 */ CHAR m_armorCode;
    /* 0413 */ CHAR m_armorMaxCode;
    /* 0414 */ CVidCell* m_currentVidCell;
    /* 0418 */ CVidCell* m_currentVidCellBase;
    /* 041C */ CVidCell m_g1VidCellBase;
    /* 04F6 */ CVidCell m_caVidCellBase;
    /* 05D0 */ CVidCell m_a1VidCellBase;
    /* 06AA */ CVidCell m_a2VidCellBase;
    /* 0784 */ CVidCell m_a3VidCellBase;
    /* 085E */ CVidPalette m_charPalette;
    /* 0882 */ CString m_weaponResRef;
    /* 0886 */ CVidCell* m_currentVidCellWeapon;
    /* 088A */ CVidCell* m_currentVidCellWeaponBase;
    /* 088E */ CVidCell m_g1VidCellWeaponBase;
    /* 0968 */ CVidCell m_a1VidCellWeaponBase;
    /* 0A42 */ CVidCell m_a2VidCellWeaponBase;
    /* 0B1C */ CVidCell m_a3VidCellWeaponBase;
    /* 0BF6 */ CVidPalette m_weaponPalette;
    /* 0C1A */ CString m_shieldResRef;
    /* 0C1E */ CVidCell* m_currentVidCellShield;
    /* 0C22 */ CVidCell* m_currentVidCellShieldBase;
    /* 0C26 */ CVidCell m_g1VidCellShieldBase;
    /* 0D00 */ CVidCell m_a1VidCellShieldBase;
    /* 0DDA */ CVidCell m_a2VidCellShieldBase;
    /* 0EB4 */ CVidCell m_a3VidCellShieldBase;
    /* 0F8E */ CVidPalette m_shieldPalette;
    /* 0FB2 */ CString m_helmetResRef;
    /* 0FB6 */ CVidCell* m_currentVidCellHelmet;
    /* 0FBA */ CVidCell* m_currentVidCellHelmetBase;
    /* 0FBE */ CVidCell m_g1VidCellHelmetBase;
    /* 1098 */ CVidCell m_caVidCellHelmetBase;
    /* 1172 */ CVidCell m_a1VidCellHelmetBase;
    /* 124C */ CVidCell m_a2VidCellHelmetBase;
    /* 1326 */ CVidCell m_a3VidCellHelmetBase;
    /* 1400 */ CVidPalette m_helmetPalette;
    /* 1424 */ SHORT m_currentBamSequence;
    /* 1426 */ SHORT m_currentBamDirection;
    /* 1428 */ BOOLEAN m_renderWeapons;
    /* 1429 */ unsigned char field_1429[3];
    /* 142C */ BOOLEAN m_renderHelmet;
    /* 142D */ unsigned char field_142D[3];
    /* 1430 */ BOOL m_bEquipHelmet;
    /* 1434 */ unsigned char field_1434;
    /* 1435 */ unsigned char field_1435[3];
    /* 1438 */ BOOL m_falseColor;
    /* 143C */ BYTE m_weaponCode;
    /* 143D */ BYTE m_extendDirectionTest;
    /* 143E */ BOOLEAN m_bDetectedByInfravision;
    /* 143F */ BOOLEAN m_bInvulnerable;
    /* 1440 */ BOOLEAN m_bCanLieDown;
    /* 1441 */ unsigned char field_1441;
    /* 1442 */ unsigned char field_1442;
    /* 1443 */ unsigned char field_1443;
    /* 1444 */ int field_1444;
    /* 1448 */ unsigned char field_1448;
    /* 1449 */ unsigned char field_1449; // exe gap: byte stores at 0x144C (0x6CDBCF...) prove the next members
    /* 144A */ unsigned short field_144A;
    /* 144C */ CHAR field_144C;
    /* 144D */ unsigned char field_144D;
};

static_assert(sizeof(void*) != 4 || offsetof(CGameAnimationTypeCharacter, m_resRefPaperDoll) == 0x3FE,
              "CGameAnimationTypeCharacter must match the packed exe layout (m_resRefPaperDoll at odd +0x3FE) on 32-bit builds");
static_assert(sizeof(void*) != 4 || offsetof(CGameAnimationTypeCharacter, m_currentVidCell) == 0x414,
              "CGameAnimationTypeCharacter must match the packed exe layout (0x6C57E0 stores m_currentVidCell at +0x414) on 32-bit builds");
static_assert(sizeof(void*) != 4 || offsetof(CGameAnimationTypeCharacter, field_144D) == 0x144D,
              "CGameAnimationTypeCharacter must match the packed exe layout (0x6C42D8 mov byte [esi+0x144D],imm8; ~20 byte stores at 0x144C e.g. 0x6CDBCF) on 32-bit builds");
#pragma pack(pop)

#endif /* CGAMEANIMATIONTYPECHARACTER_H_ */
