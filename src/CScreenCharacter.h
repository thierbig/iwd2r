#ifndef CSCREENCHARACTER_H_
#define CSCREENCHARACTER_H_

#include <cstddef>

#include "C2DArray.h"
#include "CAIObjectType.h"
#include "CBaldurEngine.h"
#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#endif
#include "CGameSpriteSpells.h"
#include "CKeyInfo.h"
#include "CUIControlButton.h"
#include "CUIControlButton3State.h"
#include "CUIControlButtonPlusMinus.h"
#include "CUIControlEdit.h"
#include "CUIControlScrollBar.h"
#include "CUIControlTextDisplay.h"
#include "CVidFont.h"

#define CSCREENCHARACTER_VIRTUAL_KEYS 90
#define CSCREENCHARACTER_ERROR_BUTTONS 3

#define CSCREENCHARACTER_NUM_HATEDRACES 16

class CCreatureFileHeader;
class CDerivedStats;
class CGameSprite;
class CItem;
class CUIPanel;

// The exe lays CScreenCharacter out packed to 2 with three C2DArray members
// between m_nClass and m_bShiftKeyDown that the header used to leave as
// comment offsets only: its ctor (0x5D5220) constructs C2DArrays at +0x108,
// +0x168 and +0x18C (CResRefs at +0x110/+0x170/+0x194), CAIObjectType m_typeAI
// at +0x12C (0x40AE80), m_bShiftKeyDown at +0x1B0, m_spells at +0x1BA
// (0x443320 builds its 9-by-0x1C lists), the key array at +0x300, m_lPopupStack
// at +0x62A, and the fonts at +0x86E/+0xD6E/+0x126E; sizeof 0x1856.
#pragma pack(push, 2)
class CScreenCharacter : public CBaldurEngine {
public:
    static const CString TOKEN_SPELLLEVEL;
    static const CString TOKEN_WEAPONNAME;
    static const CString TOKEN_NUMBER;
    static const CString TOKEN_MINIMUM;
    static const CString TOKEN_MAXIMUM;

    static CString SAVE_NAME;

    CScreenCharacter();
    /* 0004 */ ~CScreenCharacter() override;
    /* 0014 */ void EngineActivated() override;
    /* 0018 */ void EngineDeactivated() override;
    /* 0024 */ void EngineGameInit() override;
    /* 0028 */ void EngineGameUninit() override;
    /* 0038 */ BOOL GetCtrlKey() override;
    /* 0030 */ BOOL CheckSystemKeyCtrl() override;
    /* 0034 */ void SetSystemKeyCtrl(BOOLEAN bValue) override;
    /* 003C */ BOOL CheckSystemKeyShift() override;
    /* 0040 */ void SetSystemKeyShift(BOOL bValue) override;
    /* 0044 */ BOOL GetShiftKey() override;
    /* 0050 */ BOOL CheckSystemKeyCapsLock() override;
    /* 0054 */ void SetSystemKeyCapsLock(BOOL bValue) override;
    /* 0058 */ BOOL GetCapsLockKey() override;
    /* 0060 */ BOOL CheckMouseMove() override;
    /* 0064 */ void OnMouseMove(CPoint pt) override;
    /* 0068 */ BOOL CheckMouseLButton() override;
    /* 006C */ void OnLButtonDblClk(CPoint pt) override;
    /* 0070 */ void OnLButtonDown(CPoint pt) override;
    /* 0074 */ void OnLButtonUp(CPoint pt) override;
    /* 0088 */ BOOL CheckMouseRButton() override;
    /* 0090 */ void OnRButtonDown(CPoint pt) override;
    /* 0094 */ void OnRButtonUp(CPoint pt) override;
    /* 00A0 */ SHORT GetNumVirtualKeys() override;
    /* 00A4 */ CKeyInfo* GetVirtualKeys() override;
    /* 00A8 */ BYTE* GetVirtualKeysFlags() override;
    /* 00C0 */ void TimerAsynchronousUpdate() override;
    /* 00C4 */ void TimerSynchronousUpdate() override;
    /* 00AC */ void OnKeyDown(SHORT nKeysFlags) override;
    /* 00E0 */ void OnPortraitLClick(DWORD nPortrait) override;
    /* 00F0 */ void OnRestButtonClick() override;
    /* 0104 */ void CancelEngine() override;
    /* 0108 */ void UpdateCharacterStatus(LONG nCharacterId) override;

    void UpdateSavingThrows(CUIControlTextDisplay* pText, CDerivedStats& DStats);
    CString GetCurrentPortrait(CGameSprite* pSprite);
    void IncCurrentPortrait(CGameSprite* pSprite);
    void DecCurrentPortrait(CGameSprite* pSprite);
    void ResetAppearancePanel(CUIPanel* pPanel, CGameSprite* pSprite);
    void UpdateAppearancePanel(CGameSprite* pSprite);
    void ResetCustomPortraitsPanel(CUIPanel* pPanel, CGameSprite* pSprite);
    void UpdateCustomPortraitsPanel(CGameSprite* pSprite);
    void UpdatePortraitList(CUIPanel* pPanel, DWORD dwControlId, INT nSelected);
    void ResetCustomSoundsPanel(CUIPanel* pPanel, CGameSprite* pSprite);
    void ResetClassPanel(CGameSprite* pSprite, int a2);
    void ResetHatedRacePanel(CGameSprite* pSprite);
    void ResetExportPanel(CGameSprite* pSprite);
    void UpdateCharacterList(CUIPanel* pPanel, DWORD dwTextId, INT nSelected);
    BOOLEAN IsNameOnExportList(CString sName);
    void ResetBiographyPanel(CGameSprite* pSprite);
    void ResetClassDescriptionPanel(CGameSprite* pSprite);
    void sub_5D8B50(CGameSprite* pSprite);
    void LevelUpStartAbilities(CGameSprite* pSprite);
    BOOL ResetAbility(CGameSprite* pSprite, const CString& sMin, const CString& sMax, const CString& sMod, BYTE& nAbility, BYTE& nMin, BYTE& nMax, INT& nMod);
    void ResetAbilitiesPanel(CGameSprite* pSprite, int a2);
    void ResetSpellsPanel(CGameSprite* pSprite, int a2);
    void ResetClassSelectionPanel(CUIPanel* pPanel, CGameSprite* pSprite);
    void ResetFeatsPanel(CUIPanel* pPanel, CGameSprite* pSprite, int a3);
    void UpdateHatedRacePanel(CGameSprite* pSprite);
    void UpdateSpecializationPanel(CGameSprite* pSprite);
    void UpdateAbilitiesPanel(CGameSprite* pSprite);
    void UpdateSpellsPanel(CGameSprite* pSprite);
    void UpdateInformationPanel();
    void sub_5DB200(CGameSprite* pSprite);
    void GetPartyInformation(DWORD& nPartyChapterKillsXPValue, DWORD& nPartyChapterKillsNumber, DWORD& nPartyGameKillsXPValue, DWORD& nPartyGameKillsNumber);
    void EnableMainPanel(BOOL bEnable);
    STRREF GetRangerHatedRaceStrref(BYTE nRace);
    void UpdateMainPanel(BOOL bCharacterChanged);
    void UpdateGeneralInformation(CUIControlTextDisplay* pText, CGameSprite* pSprite);
    void UpdateEquipmentInformation(CUIControlTextDisplay* pText, CGameSprite* pSprite);
    void sub_5DF910(CUIControlTextDisplay* pText, CGameSprite* pSprite, CItem* pItem, const ITEM_ABILITY* ability, BOOL bMainHand);
    void UpdateMiscInformation(CUIControlTextDisplay* pText, CGameSprite* pSprite);
    void ResetPopupPanel(DWORD dwPanelId, CGameSprite* pSprite, int a3);
    void UpdatePopupPanel(DWORD dwPanelId, CGameSprite* pSprite);
    BOOL CheckSummonPopup(DWORD dwPopupId, CGameSprite* pSprite);
    BOOL SummonNextPopup(DWORD dwPopupId, CGameSprite* pSprite);
    BOOL SummonPreviousPopup(DWORD dwPopupId, CGameSprite* pSprite);
    CUIPanel* GetTopPopup();
    void ShowPopupPanel(DWORD dwPanelId, BOOL bShow);
    void EnablePopupPanel(DWORD dwPanelId, BOOL bEnable);
    void SummonPopup(DWORD dwPopupId, CGameSprite* pSprite, int a3);
    void DismissPopup(CGameSprite* pSprite);
    BOOL IsDoneButtonClickable(CGameSprite* pSprite);
    void OnDoneButtonClick();
    BOOL OnCancelButtonClick();
    void sub_5E4560();
    CString sub_5EFFD0(BYTE& bSuccess);
    static char* sub_5EF760(const CString& sLabel, const CString& sValue, BYTE bIndent);
    static void sub_5EF920(FILE* file, const CString& sLabel, const CString& sValue, BYTE bIndent);
    static void sub_5EF9E0(FILE* file, const CString& sLabel, INT nValue, BYTE bIndent);
    static void sub_5EFAA0(FILE* file, const CString& sLabel, const char* format, INT nValue, BYTE bIndent);
    static void sub_5EFB60(FILE* file, STRREF strDescription);
    static void sub_5EFCC0(FILE* file, CItem* pItem, BYTE bEquipped, BYTE bDescription);
    void OnInformationButtonClick();
    void OnBiographyButtonClick();
    void OnCustomizeBiographyButtonClick();
    void sub_5E4A20();
    void sub_5E4B30();
    void OnScriptButtonClick();
    void OnExportButtonClick();
    BOOL CanLevelUp(CGameSprite* pSprite);
    void OnLevelUpButtonClick();
    void LevelUp(CGameSprite* pSprite);
    void UpdateHelp(DWORD dwPanelId, DWORD dwTextId, DWORD dwStrId);
    void CheckDropEquipment();
    void CheckDropSlot(INT nSlot);
    void ResetErrorPanel(CUIPanel* pPanel);
    void ResetScriptPanel(CUIPanel* pPanel);
    void UpdateCustomizePanel(CGameSprite* pSprite);
    void UpdateScriptPanel(CGameSprite* pSprite);
    void RefreshScripts();
    void OnScriptItemSelect(INT nItem);
    void OnErrorButtonClick(INT nButton);
    void OnCharacterItemSelect(INT nItem);
    void UpdateClassSelectionPanel(CGameSprite* pSprite);
    void UpdateFeatsPanel(CGameSprite* pSprite);
    INT GetNumHatedRaces();
    void SetTopHatedRace(INT nTopHatedRace);
    BYTE GetHatedRace(INT nIndex);
    void CheckMultiPlayerViewableModifyable();
    void OnCustomizeButtonClick();
    void OnAppearanceButtonClick();
    void OnSoundsButtonClick();
    void OnPortraitLargeItemSelect(INT nItem);
    void OnPortraitSmallItemSelect(INT nItem);
    void OnCustomPortraitsButtonClick();
    void OnPlayButtonClick();
    void OnSoundItemSelect(INT nItem);
    void ResetCustomizeBiographyPanel(CUIPanel* pPanel, CGameSprite* pSprite);
    void ResetSkillsPanel(CUIPanel* pPanel, CGameSprite* pSprite, int a3);
    void UpdateSkillsPanel(CGameSprite* pSprite);
    void sub_5F89B0(CGameSprite* pSprite);
    void sub_5F8C90(int a1);
    void sub_5F91F0(int a1);

    static void ResetBiography(CGameSprite* pSprite);

    // NOTE: Seen in `OnErrorButtonClick` assertion.
    int GetNumErrorButtons() { return m_nNumErrorButtons; }

    /* 0106 */ BYTE m_nClass;
    /* 0108 */ C2DArray field_108;
    /* 012C */ CAIObjectType m_typeAI;
    /* 0168 */ C2DArray field_168;
    /* 018C */ C2DArray field_18C;
    /* 01B0 */ BOOL m_bShiftKeyDown;
    /* 01B4 */ BOOL m_bCapsLockKeyOn;
    /* 01B8 */ BOOLEAN field_1B8;
    /* 01BA */ CGameSpriteGroupedSpellList m_spells;
    /* 02BA */ SHORT m_nTopSkill;
    /* 02BC */ INT m_nLevelUpSkillPoints;
    /* 02C0 */ INT m_storedSkills[16];
    /* 0300 */ CKeyInfo m_pVirtualKeys[CSCREENCHARACTER_VIRTUAL_KEYS];
    /* 05D0 */ BYTE m_pVirtualKeysFlags[CSCREENCHARACTER_VIRTUAL_KEYS];
    /* 062A */ CTypedPtrList<CPtrList, CUIPanel*> m_lPopupStack;
    /* 0646 */ INT m_nExtraFeats;
    /* 064A */ SHORT m_nTopFeat;
    /* 064C */ INT m_nLevelUpFeats;
#ifdef IWD2R_IWD2EE
    // IEex's longer copy of m_storedFeats, which the .cpp uses instead.
    static INT s_iwd2eeStoredFeats[::iwd2ee::MAX_FEATS];
#endif
    /* 0650 */ INT m_storedFeats[75];
    /* 077C */ DWORD field_77C;
    /* 0780 */ int field_780;
    // Unmodeled 0x14-byte gap: the exe ctor zeroes +0x780 and next touches
    // +0x798, and no CScreenCharacter method reads +0x784..+0x797.
    /* 0784 */ DWORD field_784[5];
    /* 0798 */ INT m_nExtraSkillPoints;
    /* 079C */ int field_79C;
    /* 07A0 */ int field_7A0;
    /* 07A4 */ int field_7A4;
    /* 07A8 */ int field_7A8;
    /* 07AC */ int field_7AC;
    /* 07B0 */ int field_7B0;
    /* 07B4 */ BOOLEAN m_bCtrlKeyDown;
    /* 07B6 */ INT m_nExtraMageSpells;
    /* 07BA */ int field_7BA;
    /* 07BE */ CStringList* m_pScripts;
    /* 07C2 */ INT m_nScriptIndex;
    /* 07C6 */ INT m_nErrorState;
    /* 07CA */ DWORD m_dwErrorTextId;
    /* 07CE */ INT m_nNumErrorButtons;
    /* 07D2 */ INT m_strErrorButtonText[CSCREENCHARACTER_ERROR_BUTTONS];
    /* 07DE */ INT m_nCharacterIndex;
    /* 07E2 */ CStringList* m_pCharacters;
    /* 07E6 */ BYTE m_hatedRaces[CSCREENCHARACTER_NUM_HATEDRACES];
    /* 07F6 */ INT m_nTopHatedRace;
    /* 07FA */ BOOL m_bMultiPlayerViewable;
    /* 07FE */ BOOL m_bMultiPlayerModifyable;
    /* 0802 */ int m_nCurrentPortrait;
    /* 0806 */ int m_nPortraitLargeIndex;
    /* 080A */ int m_nPortraitSmallIndex;
    /* 080E */ CStringList* m_pPortraits;
    /* 0812 */ INT m_nCustomSoundSetIndex;
    /* 0816 */ INT m_nCustomSoundIndex;
    /* 081A */ unsigned char field_81A;
    /* 081B */ CResRef m_cResPortraitSmall;
    /* 0823 */ CResRef m_cResPortraitLarge;
    // Unmodeled 7-byte gap before field_832: the exe ctor stores field_832's
    // empty CString at +0x832 (0x5D53F3) and no method reads +0x82B..+0x831.
    /* 082B */ BYTE field_82B[7];
    /* 0832 */ CString field_832;
    /* 0836 */ CResRef m_cResPortraitSmallTemp;
    /* 083E */ CResRef m_cResPortraitLargeTemp;
    /* 0846 */ DWORD m_nSpecialization;
    /* 084A */ CStringList* m_pSounds;
    /* 084E */ CResRef m_cResSoundSet;
    /* 0856 */ CString field_856;
    /* 085A */ CCreatureFileHeader* m_pTempBaseStats;
    /* 085E */ CDerivedStats* m_pTempDerivedStats;
    /* 0862 */ CDerivedStats* m_pBeforeLevelUpDerivedStats;
    /* 0866 */ int field_866;
    /* 086A */ int field_86A;
    /* 086E */ CVidFont m_preLoadFontRealms;
    /* 0D6E */ CVidFont m_preLoadFontStnSml;
    /* 126E */ CVidFont m_preLoadFontTool;
    /* 176E */ CString field_176E;
    /* 1772 */ int field_1772;
    /* 1776 */ BYTE m_nSpellLevel;
    /* 1778 */ INT m_nExtraAbilityPoints;
    /* 177C */ BYTE m_nMinSTR;
    /* 177D */ BYTE m_nMinDEX;
    /* 177E */ BYTE m_nMinCON;
    /* 177F */ BYTE m_nMinINT;
    /* 1780 */ BYTE m_nMinWIS;
    /* 1781 */ BYTE m_nMinCHR;
    /* 1782 */ BYTE m_nMaxSTR;
    /* 1783 */ BYTE m_nMaxDEX;
    /* 1784 */ BYTE m_nMaxCON;
    /* 1785 */ BYTE m_nMaxINT;
    /* 1786 */ BYTE m_nMaxWIS;
    /* 1787 */ BYTE m_nMaxCHR;
    /* 1788 */ INT m_nModSTR;
    /* 178C */ INT m_nModDEX;
    /* 1790 */ INT m_nModCON;
    /* 1794 */ INT m_nModINT;
    /* 1798 */ INT m_nModWIS;
    /* 179C */ INT m_nModCHR;
    /* 17A0 */ INT m_nHatedRaceIndex;
    /* 17A4 */ int field_17A4;
    // Copies of the creature's feat flags (CRE 0x1B8, 24 bytes), feat values
    // (0x1D0, 64 bytes) and skills (0x210, 64 bytes) taken when a level-up
    // starts (LevelUpStartAbilities).
    /* 17A8 */ BYTE m_levelUpFeatFlags[24];
    /* 17C0 */ BYTE m_levelUpFeatValues[64];
    /* 1800 */ BYTE m_levelUpSkills[64];
    /* 1840 */ int field_1840;
    /* 1844 */ unsigned char field_1844;
    /* 1846 */ int field_1846;
    /* 184A */ int field_184A;
    /* 184E */ int field_184E;
    /* 1852 */ int field_1852;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CScreenCharacter) == 0x1856,
    "CScreenCharacter must span 0x1856 on 32-bit builds");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_nClass) == 0x106,
    "CScreenCharacter::m_nClass sits at +0x106 in the exe (0x5D5515)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, field_108) == 0x108,
    "CScreenCharacter::field_108 (C2DArray) sits at +0x108 in the exe (0x5D5247)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_typeAI) == 0x12C,
    "CScreenCharacter::m_typeAI sits at +0x12C in the exe (0x5D52AF)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, field_168) == 0x168,
    "CScreenCharacter::field_168 (C2DArray) sits at +0x168 in the exe (0x5D52BF)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, field_18C) == 0x18C,
    "CScreenCharacter::field_18C (C2DArray) sits at +0x18C in the exe (0x5D5319)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_bShiftKeyDown) == 0x1B0,
    "CScreenCharacter::m_bShiftKeyDown sits at +0x1B0 in the exe (0x5D546D)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_spells) == 0x1BA,
    "CScreenCharacter::m_spells sits at +0x1BA in the exe (0x5D5382)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_nTopSkill) == 0x2BA,
    "CScreenCharacter::m_nTopSkill sits at +0x2BA in the exe (0x5F7904)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_pVirtualKeys) == 0x300,
    "CScreenCharacter::m_pVirtualKeys sits at +0x300 in the exe (0x5D5399)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_lPopupStack) == 0x62A,
    "CScreenCharacter::m_lPopupStack sits at +0x62A in the exe (0x5D53C8)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, field_784) == 0x784,
    "CScreenCharacter::field_784 sits at +0x784 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_nExtraSkillPoints) == 0x798,
    "CScreenCharacter::m_nExtraSkillPoints sits at +0x798 in the exe (0x5D547F)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_nExtraMageSpells) == 0x7B6,
    "CScreenCharacter::m_nExtraMageSpells sits at +0x7B6 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, field_82B) == 0x82B,
    "CScreenCharacter::field_82B sits at +0x82B in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, field_832) == 0x832,
    "CScreenCharacter::field_832 sits at +0x832 in the exe (0x5D53F3)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_pTempBaseStats) == 0x85A,
    "CScreenCharacter::m_pTempBaseStats sits at +0x85A in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_pTempDerivedStats) == 0x85E,
    "CScreenCharacter::m_pTempDerivedStats sits at +0x85E in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_pBeforeLevelUpDerivedStats) == 0x862,
    "CScreenCharacter::m_pBeforeLevelUpDerivedStats sits at +0x862 in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, m_preLoadFontRealms) == 0x86E,
    "CScreenCharacter::m_preLoadFontRealms sits at +0x86E in the exe (0x5D542B)");
static_assert(sizeof(void*) != 4 || offsetof(CScreenCharacter, field_1852) == 0x1852,
    "CScreenCharacter::field_1852 sits at +0x1852 in the exe");

class CUIControlButtonCharacterSpecializationSelection : public CUIControlButton3State {
public:
    CUIControlButtonCharacterSpecializationSelection(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterSpecializationSelection() override;
    void OnLButtonClick(CPoint pt) override;

    DWORD GetSpecialization();
};

class CUIControlButtonCharacterAbilitiesPlusMinus : public CUIControlButtonPlusMinus {
public:
    CUIControlButtonCharacterAbilitiesPlusMinus(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterAbilitiesPlusMinus() override;
    BOOL OnLButtonDown(CPoint pt) override;
    void AdjustValue() override;
};

class CUIControlScrollBarCharacterHatedRace : public CUIControlScrollBar {
public:
    CUIControlScrollBarCharacterHatedRace(CUIPanel* panel, UI_CONTROL_SCROLLBAR* controlInfo);
    ~CUIControlScrollBarCharacterHatedRace() override;
    void OnScroll() override;
    void OnScrollUp() override;
    void OnScrollDown() override;
    void OnPageUp(DWORD nLines) override;
    void OnPageDown(DWORD nLines) override;
    void UpdateScrollBar();
    void InvalidateItems();
};

class CUIControlButtonCharacterHatedRaceSelection : public CUIControlButton3State {
public:
    CUIControlButtonCharacterHatedRaceSelection(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterHatedRaceSelection() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacter5EA7D0 : public CUIControlButton {
public:
    CUIControlButtonCharacter5EA7D0(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacter5EA7D0() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacter5EA900 : public CUIControlButton {
public:
    CUIControlButtonCharacter5EA900(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacter5EA900() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacter5EAA30 : public CUIControlButton {
public:
    CUIControlButtonCharacter5EAA30(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacter5EAA30() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacterCustomize : public CUIControlButton {
public:
    CUIControlButtonCharacterCustomize(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterCustomize() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacterInformation : public CUIControlButton {
public:
    CUIControlButtonCharacterInformation(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterInformation() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacterExport : public CUIControlButton {
public:
    CUIControlButtonCharacterExport(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterExport() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacterLevelUp : public CUIControlButton {
public:
    CUIControlButtonCharacterLevelUp(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterLevelUp() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacterClassSelection : public CUIControlButton3State {
public:
    CUIControlButtonCharacterClassSelection(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterClassSelection() override;
    void OnLButtonClick(CPoint pt) override;

    BYTE GetClass();
};

class CUIControlButtonInformationDone : public CUIControlButton {
public:
    CUIControlButtonInformationDone(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonInformationDone() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonInformationBiography : public CUIControlButton {
public:
    CUIControlButtonInformationBiography(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonInformationBiography() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacter5EBC60 : public CUIControlButton3State {
public:
    CUIControlButtonCharacter5EBC60(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacter5EBC60() override;
    BOOL Render(BOOL bForce) override;
    void OnLButtonClick(CPoint pt) override;
    void SetSpell(CResRef cResRef);

    /* 066E */ CResRef m_iconResRef;
    /* 0676 */ CResRef m_spellResRef;
};

class CUIControlButtonCharacterPopupDone : public CUIControlButton {
public:
    CUIControlButtonCharacterPopupDone(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo, INT nType);
    ~CUIControlButtonCharacterPopupDone() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacterPopupCancel : public CUIControlButton {
public:
    CUIControlButtonCharacterPopupCancel(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo, INT nType);
    ~CUIControlButtonCharacterPopupCancel() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacterBiographyRevert : public CUIControlButton {
public:
    CUIControlButtonCharacterBiographyRevert(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterBiographyRevert() override;
    BOOL OnLButtonDown(CPoint pt) override;
    void OnLButtonUp(CPoint pt) override;
    BOOL OnLButtonDblClk(CPoint pt) override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacterBiographyClear : public CUIControlButton {
public:
    CUIControlButtonCharacterBiographyClear(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterBiographyClear() override;
    BOOL OnLButtonDown(CPoint pt) override;
    void OnLButtonUp(CPoint pt) override;
    BOOL OnLButtonDblClk(CPoint pt) override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlTextDisplayCharacterScriptScripts : public CUIControlTextDisplay {
public:
    CUIControlTextDisplayCharacterScriptScripts(CUIPanel* panel, UI_CONTROL_TEXTDISPLAY* controlInfo);
    ~CUIControlTextDisplayCharacterScriptScripts() override;
    void OnItemSelected(LONG lMarker) override;
};

class CUIControlButtonCharacterError : public CUIControlButton {
public:
    CUIControlButtonCharacterError(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterError() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlTextDisplayCharacterExportCharacters : public CUIControlTextDisplay {
public:
    CUIControlTextDisplayCharacterExportCharacters(CUIPanel* panel, UI_CONTROL_TEXTDISPLAY* controlInfo);
    ~CUIControlTextDisplayCharacterExportCharacters() override;
    void OnItemSelected(LONG lMarker) override;
};

class CUIControlEditCharacter : public CUIControlEdit {
public:
    CUIControlEditCharacter(CUIPanel* panel, UI_CONTROL_EDIT* controlInfo);
    ~CUIControlEditCharacter() override;
    void OnKeyDown(SHORT nKey) override;
    void OnEditReturn(CString sText) override;
};

class CUIControlButtonCharacterCustomizeMenu : public CUIControlButton {
public:
    CUIControlButtonCharacterCustomizeMenu(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterCustomizeMenu() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlTextDisplayCharacterPortraits : public CUIControlTextDisplay {
public:
    CUIControlTextDisplayCharacterPortraits(CUIPanel* panel, UI_CONTROL_TEXTDISPLAY* controlInfo);
    ~CUIControlTextDisplayCharacterPortraits() override;
    void OnItemSelected(LONG lMarker) override;
};

class CUIControlButtonCharacterSoundPlay : public CUIControlButton {
public:
    CUIControlButtonCharacterSoundPlay(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterSoundPlay() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlButtonCharacterAppearanceCustom : public CUIControlButton {
public:
    CUIControlButtonCharacterAppearanceCustom(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterAppearanceCustom() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlTextDisplayCharacterSoundSounds : public CUIControlTextDisplay {
public:
    CUIControlTextDisplayCharacterSoundSounds(CUIPanel* panel, UI_CONTROL_TEXTDISPLAY* controlInfo);
    ~CUIControlTextDisplayCharacterSoundSounds() override;
    void OnItemSelected(LONG lMarker) override;
};

class CUIControlScrollBarCharacterFeats : public CUIControlScrollBar {
public:
    CUIControlScrollBarCharacterFeats(CUIPanel* panel, UI_CONTROL_SCROLLBAR* controlInfo);
    ~CUIControlScrollBarCharacterFeats() override;
    void OnScroll() override;
    void OnScrollUp() override;
    void OnScrollDown() override;
    void OnPageUp(DWORD nLines) override;
    void OnPageDown(DWORD nLines) override;
    void UpdateScrollBar();
    void InvalidateItems();
};

class CUIControlButtonCharacterFeatsPlusMinus : public CUIControlButtonPlusMinus {
public:
    CUIControlButtonCharacterFeatsPlusMinus(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterFeatsPlusMinus() override;
    BOOL OnLButtonDown(CPoint pt) override;
    void AdjustValue() override;
};

class CUIControlButtonCharacterFeatsCircle : public CUIControlButton {
public:
    CUIControlButtonCharacterFeatsCircle(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterFeatsCircle() override;
    BOOL Render(BOOL bForce) override;
};

class CUIControlScrollBarCharacterSkills : public CUIControlScrollBar {
public:
    CUIControlScrollBarCharacterSkills(CUIPanel* panel, UI_CONTROL_SCROLLBAR* controlInfo);
    ~CUIControlScrollBarCharacterSkills() override;
    void OnScroll() override;
    void OnScrollUp() override;
    void OnScrollDown() override;
    void OnPageUp(DWORD nLines) override;
    void OnPageDown(DWORD nLines) override;
    void UpdateScrollBar();
    void InvalidateItems();
};

class CUIControlButtonCharacterSkillsPlusMinus : public CUIControlButtonPlusMinus {
public:
    CUIControlButtonCharacterSkillsPlusMinus(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterSkillsPlusMinus() override;
    BOOL OnLButtonDown(CPoint pt) override;
    void AdjustValue() override;
};

class CUIControlButtonCharacterInformationFolder : public CUIControlButton3State {
public:
    CUIControlButtonCharacterInformationFolder(CUIPanel* panel, UI_CONTROL_BUTTON* controlInfo);
    ~CUIControlButtonCharacterInformationFolder() override;
    void OnLButtonClick(CPoint pt) override;
};

class CUIControlScrollbarCharacter5F9410 : public CUIControlScrollBar {
public:
    CUIControlScrollbarCharacter5F9410(CUIPanel* panel, UI_CONTROL_SCROLLBAR* controlInfo);
    ~CUIControlScrollbarCharacter5F9410() override;
    void OnScroll() override;
    void OnScrollUp() override;
    void OnScrollDown() override;
    void OnPageUp(DWORD nLines) override;
    void OnPageDown(DWORD nLines) override;
    void UpdateScrollBar();
};

#endif /* CSCREENCHARACTER_H_ */
