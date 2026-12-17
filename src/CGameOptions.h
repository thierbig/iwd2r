#ifndef CGAMEOPTIONS_H_
#define CGAMEOPTIONS_H_

#include "mfc.h"

// Seen in `CUIControlSliderOptionsSlider::OnThumbFinalChange` assertion.
#define CGAMEOPTIONS_GUIFEEDBACK_HIGHEST 5

// The exe compiles CGameOptions under pack(2): the BYTE at +0xC0 is followed
// by m_nNightmareMode at the 2-mod-4 offset +0xC2 (0x43D7A7 stores
// pGame+0x44AC = CInfGame::m_cOptions +0x43EA + 0xC2), and the final int
// m_nHitPointBarSequence at +0xDA ends the class at +0xDE (CInfGame::
// m_cJournal follows at +0x44C8 = 0x43EA + 0xDE). Unpacked the tail is 0xE0
// and every field from +0xC2 drifts +2.
#pragma pack(push, 2)
class CGameOptions {
public:
    CGameOptions();

    /* 0000 */ DWORD m_nGore;
    /* 0004 */ DWORD m_nGoreOption;
    /* 0008 */ DWORD m_nMouseScrollSpeed;
    /* 000C */ BOOL m_bSubtitles;
    /* 0010 */ DWORD m_nGuiFeedbackLevel;
    /* 0014 */ DWORD m_nLocatorFeedbackLevel;
    /* 0018 */ DWORD m_nVolumeMusic; // #guess
    /* 001C */ DWORD m_nVolumeSFX; // #guess
    /* 0020 */ DWORD m_nVolumeVoices; // #guess
    /* 0024 */ DWORD m_nVolumeAmbients;
    /* 0028 */ DWORD m_nVolumeMovie; // #guess
    /* 002C */ BOOL m_bFootStepsSounds;
    /* 0030 */ int field_30;
    /* 0034 */ BOOL m_bTranslucentShadows;
    /* 0038 */ int field_38;
    /* 003C */ int field_3C;
    /* 0040 */ int m_nTooltips; // #guess
    /* 0044 */ LONG m_nBoredTime;
    /* 0048 */ DWORD m_nCommandSoundsFrequency;
    /* 004C */ DWORD m_nSelectionSoundsFrequency;
    /* 0050 */ BOOL m_bAlwaysDither;
    /* 0054 */ DWORD m_nKeyboardScrollSpeed;
    /* 0058 */ DWORD m_nEffectTextLevel;
    /* 005C */ int m_nTutorialState;
    /* 0060 */ BOOL m_bAttackSounds;
    /* 0064 */ DWORD m_nAutoPauseState;
    /* 0068 */ BOOL m_bAutoPauseCenter;
    /* 006C */ DWORD m_nDifficultyLevel;
    /* 0070 */ LONG m_nDifficultyMultiplier;
    /* 0074 */ LONG m_nMPDifficultyMultiplier;
    /* 0078 */ BOOL m_bDarkvision;
    /* 007C */ BOOL m_bQuickItemMapping;
    /* 0080 */ int m_bWeatherEnabled;
    /* 0084 */ BOOL m_bCheatsEnabled;
    /* 0088 */ BOOL m_bEnvironmentalAudio;
    /* 008C */ BOOL m_bTerrainHugging;
    /* 0090 */ BOOL m_bDisplayMovieSubtitles; // #guess
    /* 0094 */ int field_94;
    /* 0098 */ BOOL m_bStaticAnimations;
    /* 009C */ BOOL m_bTranslucentBlts;
    /* 00A0 */ BOOL m_bMaxHP;
    /* 00A4 */ BOOL m_bAutoPauseOnTrap;
    /* 00A8 */ BOOL m_bShowQuestXP;
    /* 00AC */ int field_AC;
    /* 00B0 */ BOOL m_bCriticalHitScreenShake;
    /* 00B4 */ BOOL m_bHotkeysOnToolTips;
    /* 00B8 */ BOOL m_bSuppressExtraDifficultyDamage;
    /* 00BC */ BOOL m_bDuplicateFloatingText;
    /* 00C0 */ unsigned char m_nTilesPrecachePercent;
    /* 00C2 */ int m_nNightmareMode;
    /* 00C6 */ int m_nDefaultCharGenPointsPool;
    /* 00CA */ int m_nDefaultCharGenPoints;
    /* 00CE */ int m_nShadedSelectionBox; // #guess
    /* 00D2 */ BOOL m_bAllScreenShake;
    /* 00D6 */ int m_nOldPortraitHealth;
    /* 00DA */ int m_nHitPointBarSequence;
};
#pragma pack(pop)

static_assert(sizeof(void*) != 4 || sizeof(CGameOptions) == 0xDE, "CGameOptions is 0xDE bytes in the exe");
static_assert(sizeof(void*) != 4 || offsetof(CGameOptions, m_nTilesPrecachePercent) == 0xC0, "");
static_assert(sizeof(void*) != 4 || offsetof(CGameOptions, m_nNightmareMode) == 0xC2, "");
static_assert(sizeof(void*) != 4 || offsetof(CGameOptions, m_nHitPointBarSequence) == 0xDA, "");

#endif /* CGAMEOPTIONS_H_ */
