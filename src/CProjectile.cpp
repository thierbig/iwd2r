#include "CProjectile.h"

#include "CBaldurChitin.h"
#include "CCreatureFile.h"
#include "CGameAnimationType.h"
#include "CGameArea.h"
#include "CGameChunk.h"
#include "CGameContainer.h"
#include "CGameDoor.h"
#include "CGameEffect.h"
#include "CGameObject84D624.h"
#include "CGameSprite.h"
#include "CGameStatic.h"
#include "CGameTrigger.h"
#include "CInfGame.h"
#include "CMessage.h"
#include "CParticle.h"
#include "CPathSearch.h"
#include "CProjectile84DFA4.h"
#include "CProjectile84E940.h"
#include "CProjectile84E9C0.h"
#include "CProjectile850F9C.h"
#include "CProjectileArea.h"
#include "CProjectileBAM.h"
#include "CProjectileShaft.h"
#include "CProjectileSingleTarget.h"
#include "CProjectileSpellHit.h"
#include "CProjectileSunray.h"
#include "CTimerWorld.h"
#include "CUtil.h"
#include "IcewindCVisualEffect.h"
#include "IcewindMisc.h"

#include <list>
#include <math.h>
#include <new>
#include "render/smooth_motion.h"
#ifdef IWD2R_IWD2EE
#include "Iwd2eeSeam.h"
#endif

// 0x529490
CProjectile::CProjectile()
{
    m_nSpellLevel = 0;
    m_projectileType = 0;
    m_speed = 0;
    m_sourceId = 0;
    m_targetId = 0;
    m_nSparkleColour = 0;
    m_driftDecay = 0;
    field_E6 = 0;
    m_pArea = NULL;
    m_nStartHeight = 0;
    m_nCurrentHeight = 0;
    m_nStartDistance = 0;
    field_17C = 0;
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_bHasHeight = FALSE;
    m_bTrackTargetHeight = FALSE;
    // NOTE: the original leaves m_targetPos (+0xC8) uninitialized here (the
    // 850F9C ctor's inlined copy stores +0xC4 only, 0x57CBB4); ours' CPoint
    // default ctor zeroes it.
    m_bSparkle = FALSE;
    m_fireSoundRef = "";
    m_loopFireSound = FALSE;
    m_arrivalSoundRef = "";
    m_loopArrivalSound = FALSE;
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x51E9B0
CProjectile::~CProjectile()
{
    POSITION pos = m_effectList.GetHeadPosition();
    while (pos != NULL) {
        CGameEffect* node = m_effectList.GetNext(pos);
        if (node != NULL) {
            delete node;
        }
    }
    m_effectList.RemoveAll();
}

// 0x6A3130
BOOLEAN CProjectile::IsProjectile()
{
    return TRUE;
}

// 0x5551B0
void CProjectile::RemoveSelf()
{
    RemoveFromArea();

    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
        CGameObjectArray::THREAD_ASYNCH,
        NULL,
        INFINITE);
    if (rc == CGameObjectArray::SUCCESS) {
        delete this;
    }
}

// 0x51EA90
void CProjectile::AddEffect(CGameEffect* pEffect)
{
    pEffect->m_projectileType = m_projectileType;
#ifdef IWD2R_IWD2EE
    IWD2EE_SEAM(0x51EAA4, "IEex_Projectile_Patch.lua:85", iwd2ee::OnAddEffectToProjectile(this, pEffect));
#endif
    m_effectList.AddTail(pEffect);
}

// 0x51EAB0
void CProjectile::AddEffect2(CGameEffect* pEffect)
{
    // The original adds only when no session is up, or when this machine
    // hosts it (chitin +0x1032/+0x1033: cNetwork.m_bConnectionEstablished
    // and m_bIsHost).
    if (g_pChitin->cNetwork.m_bConnectionEstablished == FALSE
        || (g_pChitin->cNetwork.m_bConnectionEstablished == TRUE
            && g_pChitin->cNetwork.m_bIsHost == TRUE)) {
        pEffect->m_projectileType = m_projectileType;
#ifdef IWD2R_IWD2EE
        IWD2EE_SEAM(0x51EAE0, "IEex_Projectile_Patch.lua:85", iwd2ee::OnAddEffectToProjectile(this, pEffect));
#endif
        m_effectList.AddTail(pEffect);
    }
}

// 0x51EAF0
CProjectile* CProjectile::DecodeProjectile(WORD nProjectileType, CGameAIBase* pSprite, BYTE nUnknown)
{
    CProjectile* pProjectile = NULL;
    CProjectileArea* pArea;
    CProjectileMAGMISS* pMAGMISS;
    CProjectile850DDC* pPuff;
    CProjectileSpellHit* pSpellHit;
    CProjectileSingleTarget* pSingle;
    CProjectileSparkle* pSparkle;
    CProjectileSparkleExplosion* pSparkleExplosion;
    CProjectileExploding* pExploding;
    CProjectileExploding* pPick;
    CProjectileBAM* pBam;
    CProjectileSPFLMARR* pFlame;
    CProjectileExplodingWeapon* pWeapon;
    CProjectileExplodingFlame* pExplodingFlame;
    CProjectileLightningBolt* pBolt;
    CProjectileReboundingBolt* pRebound;
    CProjectileSkullTrap* pSkull;
    CProjectile84DE0C* pJet;
    CProjectile84DE94* pLight;
    CProjectile84DA4C* pCow;
    CProjectileShaft* pShaft;
    CProjectile84E940* pDoor;
    CProjectile84DFA4* pBurst;
    CString sResRef;
    CString sTemp1;
    CString sTemp2;
    IcewindCVisualEffect visualEffect;

#ifdef IWD2R_IWD2EE
    iwd2ee::ProjectileDecode iwd2eeDecode;
    IWD2EE_SEAM(0x51EAF0, "IEex_Projectile_Patch.lua:5", iwd2eeDecode.Begin(&nProjectileType, pSprite));
#endif
    if (nProjectileType > 0x1000) {
        pProjectile = DecodeSpellHitProjectile(nProjectileType - 0x1001, NULL, FALSE);
        if (pProjectile == NULL) {
            // NOTE: The original writes the type through the NULL that
            // DecodeSpellHitProjectile returns for a type it does not know.
            // Bounded (ruling P4-10): the instant projectile takes its place.
            pProjectile = new CProjectile84D8B8();
        }
        pProjectile->m_projectileType = nProjectileType - 1;
#ifdef IWD2R_IWD2EE
        IWD2EE_SEAM(0x528E5E, "IEex_Projectile_Patch.lua:39", iwd2eeDecode.End(pProjectile, nProjectileType));
#endif
        return pProjectile;
    }

    switch (nProjectileType) {
    case 1:
        pProjectile = new CProjectile84D8B8();
        break;
    case 2:
    case 6:
        // The plain arrow: height flag and empty sound tails.
        pProjectile = new CProjectileArrow();
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 3:
        // The exploding flame arrow: the flame missile with the axe's
        // launch sound.
        pExplodingFlame = new CProjectileExplodingFlame();
        pExplodingFlame->m_bHasHeight = TRUE;
        pExplodingFlame->m_fireSoundRef = "TRA_10";
        pExplodingFlame->m_arrivalSoundRef = "";
        pProjectile = pExplodingFlame;
        break;
    case 5:
        // The arrow with the third palette range recoloured. The original
        // calls SetPalette before SetRange (the palette pointer is shared,
        // so the later SetRange lands in the cell's copy too).
        pBam = new CProjectileArrow();
        pBam->m_bHasHeight = TRUE;
        pBam->m_animation->SetPalette(pBam->m_palette);
        pBam->m_palette.SetRange(2, 0x39, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        pBam->m_fireSoundRef = "";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 7:
    case 10:
    case 11:
        // The throwing axe: height flag and empty sound tails.
        pProjectile = new CProjectileAxe();
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 12:
    case 15:
    case 16:
        // The bolt: height flag and empty sound tails.
        pProjectile = new CProjectileBolt();
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 18:
        // The exploding sling stone: the burst missile on the stone cell,
        // no launch sound.
        pWeapon = new CProjectileExplodingWeapon();
        pWeapon->SetVidCell(CResRef("MAGICSTN"));
        pWeapon->m_bHasHeight = TRUE;
        pWeapon->m_fireSoundRef = "";
        pWeapon->m_arrivalSoundRef = "";
        pProjectile = pWeapon;
        break;
    case 17:
    case 20:
    case 21:
        // The sling stone: height flag and empty sound tails.
        pProjectile = new CProjectileSlingStone();
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 40:
        // Lightning Bolt: the line-beam carrier with a 50-foot tracker.
        pBolt = new CProjectileLightningBolt("LightnT");
        // (The exe re-stores the 400 beam the ctor just set — dead, kept as
        // a comment.)
        pBolt->m_targetMap.m_nRange = 50;
        pBolt->m_speed = 20;
        pBolt->field_1D8 = 16;
        pBolt->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pBolt->m_bHasHeight = TRUE;
        pBolt->field_1C2 = TRUE;
        pBolt->m_fireSoundRef = "TRA_09";
        pProjectile = pBolt;
        break;
    case 41:
        // The sling stone with the base palette range recoloured. The
        // original points the cell's palette back at the projectile's own
        // before recolouring range 0.
        pBam = new CProjectileSlingStone();
        pBam->m_animation->SetPalette(pBam->m_palette);
        pBam->m_palette.SetRange(0, 0x1C, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        pBam->m_bHasHeight = TRUE;
        pBam->m_fireSoundRef = "";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 27:
    case 30:
    case 31:
        // The dagger: height flag and empty sound tails.
        pProjectile = new CProjectileDagger();
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 32:
    case 35:
    case 36:
        // The dart: height flag and empty sound tails.
        pProjectile = new CProjectileDart();
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 45:
        // 0x5201C0: the smoke jet (CProjectile84D838, vtable 0x84D838). The
        // arm runs the CProjectile84E9C0 ctor with "Spsmkjet", no palette and
        // flags 8, stamps the derived vtable, then clears both sound resrefs.
        pProjectile = new CProjectile84D838("Spsmkjet", "", "", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 56:
    case 59:
    case 60:
        // The spear: height flag and empty sound tails.
        pProjectile = new CProjectileSpear();
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 57:
        // The exploding spear.
        pWeapon = new CProjectileExplodingWeapon();
        pWeapon->SetVidCell(CResRef("SPEAR"));
        pWeapon->m_bHasHeight = TRUE;
        pWeapon->m_fireSoundRef = "";
        pWeapon->m_arrivalSoundRef = "";
        pProjectile = pWeapon;
        break;
    case 26:
        // The burning-hands stream: the height flag first, then the cell's
        // palette rebound to the projectile's own and range 0 recoloured to
        // 0x43 over the ctor's 71.
        pBam = new CProjectileSPBRNHND();
        pBam->m_bHasHeight = TRUE;
        pBam->m_animation->SetPalette(pBam->m_palette);
        pBam->m_palette.SetRange(0, 0x43, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        pBam->m_fireSoundRef = "EFF_M20";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 4:
        // The plain flame arrow, playing the arrow-launch tail.
        pBam = new CProjectileSPFLMARR();
        pBam->m_bHasHeight = TRUE;
        pBam->m_fireSoundRef = "TRA_24";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 8:
        // The exploding throwing axe: the burst missile on the axe cell,
        // no launch sound.
        pWeapon = new CProjectileExplodingWeapon();
        pWeapon->SetVidCell(CResRef("AXE"));
        pWeapon->m_bHasHeight = TRUE;
        pWeapon->m_fireSoundRef = "";
        pWeapon->m_arrivalSoundRef = "";
        pProjectile = pWeapon;
        break;
    case 9:
        // The flame arrow over the throwing-axe cell.
        pBam = new CProjectileSPFLMARR();
        pBam->SetVidCell(CResRef("AXE"));
        pBam->m_bHasHeight = TRUE;
        pBam->m_fireSoundRef = "TRA_10";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 13:
        // The exploding bolt — the only weapon missile with a launch
        // sound.
        pWeapon = new CProjectileExplodingWeapon();
        pWeapon->SetVidCell(CResRef("BOLT"));
        pWeapon->m_bHasHeight = TRUE;
        pWeapon->m_fireSoundRef = "TRA_10";
        pWeapon->m_arrivalSoundRef = "";
        pProjectile = pWeapon;
        break;
    case 14:
        // The flame arrow over the bolt cell.
        pBam = new CProjectileSPFLMARR();
        pBam->SetVidCell(CResRef("BOLT"));
        pBam->m_bHasHeight = TRUE;
        pBam->m_fireSoundRef = "TRA_10";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 28:
        // The exploding thrown dagger.
        pWeapon = new CProjectileExplodingWeapon();
        pWeapon->SetVidCell(CResRef("DAGGER"));
        pWeapon->m_bHasHeight = TRUE;
        pWeapon->m_fireSoundRef = "";
        pWeapon->m_arrivalSoundRef = "";
        pProjectile = pWeapon;
        break;
    case 29:
        // The flame arrow over the dagger cell.
        pBam = new CProjectileSPFLMARR();
        pBam->SetVidCell(CResRef("DAGGER"));
        pBam->m_bHasHeight = TRUE;
        pBam->m_fireSoundRef = "TRA_10";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 33:
        // The exploding dart.
        pWeapon = new CProjectileExplodingWeapon();
        pWeapon->SetVidCell(CResRef("DART"));
        pWeapon->m_bHasHeight = TRUE;
        pWeapon->m_fireSoundRef = "";
        pWeapon->m_arrivalSoundRef = "";
        pProjectile = pWeapon;
        break;
    case 34:
        // The flame arrow over the dart cell.
        pBam = new CProjectileSPFLMARR();
        pBam->SetVidCell(CResRef("DART"));
        pBam->m_bHasHeight = TRUE;
        pBam->m_fireSoundRef = "TRA_10";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 102:
        // The hottest flame-arrow tint: the cell's palette is rebound to
        // the projectile's own, range 0 recoloured to 0x45 over the ctor's
        // 0x43, and all seven trail colours follow it.
        pFlame = new CProjectileSPFLMARR();
        pFlame->m_animation->SetPalette(pFlame->m_palette);
        pFlame->m_palette.SetRange(0, 0x45, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        memset(pFlame->m_trailColorRanges, 0x45, sizeof(pFlame->m_trailColorRanges));
        pFlame->m_bHasHeight = TRUE;
        pFlame->m_fireSoundRef = "TRA_10";
        pFlame->m_arrivalSoundRef = "";
        pProjectile = pFlame;
        break;
    case 103:
        // The mid flame-arrow tint: range 0 and the trail colours to 0x44.
        pFlame = new CProjectileSPFLMARR();
        pFlame->m_animation->SetPalette(pFlame->m_palette);
        pFlame->m_palette.SetRange(0, 0x44, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        memset(pFlame->m_trailColorRanges, 0x44, sizeof(pFlame->m_trailColorRanges));
        pFlame->m_bHasHeight = TRUE;
        pFlame->m_fireSoundRef = "TRA_10";
        pFlame->m_arrivalSoundRef = "";
        pProjectile = pFlame;
        break;
    case 188:
        // The coolest flame-arrow tint: range 0 and the trail colours to
        // 0x47.
        pFlame = new CProjectileSPFLMARR();
        pFlame->m_animation->SetPalette(pFlame->m_palette);
        pFlame->m_palette.SetRange(0, 0x47, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        memset(pFlame->m_trailColorRanges, 0x47, sizeof(pFlame->m_trailColorRanges));
        pFlame->m_bHasHeight = TRUE;
        pFlame->m_fireSoundRef = "TRA_10";
        pFlame->m_arrivalSoundRef = "";
        pProjectile = pFlame;
        break;
    case 104:
        // The hottest weapon tint: like the flame arrows, the cell's palette
        // is rebound to the projectile's own before recolouring — range 0 to
        // 0x45 over the ctor's 0x43, all seven trail colours and the
        // explosion colour following it, with the arrow-launch tail.
        pWeapon = new CProjectileExplodingWeapon();
        pWeapon->m_animation->SetPalette(pWeapon->m_palette);
        pWeapon->m_palette.SetRange(0, 0x45, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        memset(pWeapon->m_trailColorRanges, 0x45, sizeof(pWeapon->m_trailColorRanges));
        pWeapon->m_explodeColorRange = 0x45;
        pWeapon->m_bHasHeight = TRUE;
        pWeapon->m_fireSoundRef = "TRA_06";
        pWeapon->m_arrivalSoundRef = "";
        pProjectile = pWeapon;
        break;
    case 204:
        // The coolest weapon tint: range 0, the trail colours and the
        // explosion colour to 0x47.
        pWeapon = new CProjectileExplodingWeapon();
        pWeapon->m_animation->SetPalette(pWeapon->m_palette);
        pWeapon->m_palette.SetRange(0, 0x47, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        memset(pWeapon->m_trailColorRanges, 0x47, sizeof(pWeapon->m_trailColorRanges));
        pWeapon->m_explodeColorRange = 0x47;
        pWeapon->m_bHasHeight = TRUE;
        pWeapon->m_fireSoundRef = "TRA_06";
        pWeapon->m_arrivalSoundRef = "";
        pProjectile = pWeapon;
        break;
    case 108:
        // The acid blob: height flag and empty sound tails.
        pProjectile = new CProjectileAcidBlob();
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 192:
        // The acid blob tinted through SetColorRange: the cell's palette is
        // rebound to the projectile's own and range 0 recoloured to 0x56
        // over the ctor's 73, after the height flag.
        pBam = new CProjectileAcidBlob();
        pBam->m_bHasHeight = TRUE;
        pBam->SetColorRange(0, 0x56);
        pBam->m_fireSoundRef = "";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 193:
        // The acid blob tinted to 0x6e.
        pBam = new CProjectileAcidBlob();
        pBam->m_bHasHeight = TRUE;
        pBam->SetColorRange(0, 0x6e);
        pBam->m_fireSoundRef = "";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 194:
        // The acid blob tinted to 0x1a.
        pBam = new CProjectileAcidBlob();
        pBam->m_bHasHeight = TRUE;
        pBam->SetColorRange(0, 0x1a);
        pBam->m_fireSoundRef = "";
        pBam->m_arrivalSoundRef = "";
        pProjectile = pBam;
        break;
    case 23:
        // Call Lightning's standing bolt, the only shaft with a fixed
        // 20-frame duration instead of the timescale-scaled one.
        pShaft = new CProjectileShaft("CallLiH", "", 0xFF, TRUE, FALSE, 20);
        pShaft->m_fireSoundRef = "EFF_P19";
        pShaft->m_arrivalSoundRef = "";
        pProjectile = pShaft;
        break;
    case 66:
        pShaft = new CProjectileShaft("HMightH", "", 0xFF, TRUE, FALSE,
            CTimerWorld::TIMESCALE_MSEC_PER_SEC * 2);
        pShaft->m_fireSoundRef = "";
        pShaft->m_arrivalSoundRef = "";
        pProjectile = pShaft;
        break;
    case 146:
        // Flame Strike's shaft: the one opaque, non-random shaft.
        pShaft = new CProjectileShaft("FlmStrk", "", 0xFF, FALSE, FALSE,
            CTimerWorld::TIMESCALE_MSEC_PER_SEC * 2);
        pShaft->m_fireSoundRef = "";
        pShaft->m_arrivalSoundRef = "";
        pProjectile = pShaft;
        break;
    case 147:
        pShaft = new CProjectileShaft("HLYMITE", "", 0xFF, TRUE, FALSE,
            CTimerWorld::TIMESCALE_MSEC_PER_SEC * 2);
        pShaft->m_fireSoundRef = "";
        pShaft->m_arrivalSoundRef = "";
        pProjectile = pShaft;
        break;
    case 195:
        // The tinted holy-mite shaft: same construction as 147 with the
        // animation fully tinted before the sound tails are set.
        pShaft = new CProjectileShaft("HLYMITE", "", 0xFF, TRUE, FALSE,
            CTimerWorld::TIMESCALE_MSEC_PER_SEC * 2);
        pShaft->m_animation.SetTintColor(0xFF);
        pShaft->m_fireSoundRef = "EFF_M10";
        pShaft->m_arrivalSoundRef = "";
        pProjectile = pShaft;
        break;
    case 110:
        // The dimension door: the ctor's empty-palette arm runs (no palette
        // BAM), the door animation provides the visuals.
        pDoor = new CProjectile84E940("SPDimDr", "", "", 0, 0);
        pDoor->m_fireSoundRef = "EFF_M09";
        pDoor->m_arrivalSoundRef = "";
        pProjectile = pDoor;
        break;
    case 143:
        // The spell-hit burst with the gold colour range: same construction
        // the Visual Spell Hit modes 0x20..0x22 use.
        pBurst = new CProjectile84DFA4();
        pBurst->field_1D8 = 1;
        pBurst->SetColorRange(0, 0x43);
        pBurst->m_fireSoundRef = "";
        pBurst->m_arrivalSoundRef = "";
        pProjectile = pBurst;
        break;
    case 144:
        // The spell-hit burst with the blue-green colour range.
        pBurst = new CProjectile84DFA4();
        pBurst->field_1D8 = 1;
        pBurst->SetColorRange(0, 0x41);
        pBurst->m_fireSoundRef = "";
        pBurst->m_arrivalSoundRef = "";
        pProjectile = pBurst;
        break;
    case 145:
        // The spell-hit burst with the violet colour range.
        pBurst = new CProjectile84DFA4();
        pBurst->field_1D8 = 1;
        pBurst->SetColorRange(0, 0x45);
        pBurst->m_fireSoundRef = "";
        pBurst->m_arrivalSoundRef = "";
        pProjectile = pBurst;
        break;
    case 98:
        // The ice-storm cloud: the ctor carries the whole description.
        pProjectile = new CProjectileIceStorm();
        break;
    case 210:
        // Chain lightning, first hop. The exe's case body (0x5250B0) news
        // 0x2BE and builds an empty std::set<LONG> temp with the VC6 _Tree
        // ctor 0x537010, hands it by reference to the carrier ctor 0x57C510,
        // then destroys the temp with 0x5370C0 and jumps to the shared store
        // tail (stamping m_projectileType = 0xD1). Subsequent hops call the
        // ctor directly and keep its default type, so only this first decode
        // passes the empty set. The body's two conditionals are the
        // operator-new null check and the SEH temp bit test — both excluded.
        pProjectile = new IcewindCProjectileChainLightning(std::set<LONG>());
        break;
    case 211:
        // The acid-storm cloud.
        pProjectile = new CProjectileAcidStorm();
        break;
    case 214:
        // The fiery cloud.
        pProjectile = new CProjectileFieryCloud();
        break;
    case 215:
        // The produce-fire circle.
        pProjectile = new CProjectileProduceFire();
        break;
    case 216:
        // The insect plague.
        pProjectile = new CProjectileInsectPlague();
        break;
    case 217:
        // The snowball swarm.
        pProjectile = new CProjectileSnowballSwarm();
        break;
    case 274:
        // The sunray carrier.
        pProjectile = new CProjectileArea85024C();
        break;
    case 283:
        // The aura carrier.
        pProjectile = new CProjectileArea850384();
        break;
    case 350:
        // The one-shot area strike.
        pProjectile = new CProjectileArea8507C8();
        break;
    case 355:
        // The warrior-gated one-shot strike.
        pProjectile = new CProjectileArea850864();
        break;
    case 356:
        // The fighter-gated one-shot strike.
        pProjectile = new CProjectileArea850900();
        break;
    case 360:
        // The delayed blast fireball.
        pProjectile = new CProjectileDBFireball();
        break;
    case 267:
        // The circle of death.
        pProjectile = new CProjectileCircleOfDeath();
        break;
    case 279:
        // The corrosive fog.
        pProjectile = new CProjectileCorrosiveFog();
        break;
    case 304:
        // The wall of moonlight.
        pProjectile = new CProjectileWallOfMoonlight();
        break;
    case 305:
        // The wandering tornado (Whirlwind, Wing Buffet).
        pProjectile = new CProjectileWhirlwind();
        break;
    case 306:
        // The tremor.
        pProjectile = new CProjectileTremor();
        break;
    case 383:
        // The big boulder.
        pProjectile = new CProjectileBigBoulder();
        break;
    case 249:
        // Hold Animal.
        pArea = new CProjectileHoldAnimal();
        pArea->TargetEnemy(pSprite);
        pProjectile = pArea;
        break;
    case 262:
        // The static-charge area.
        pArea = new CProjectileArea850078();
        pArea->TargetEnemy(pSprite);
        pProjectile = pArea;
        break;
    case 263:
        // Hold Monster.
        pArea = new CProjectileHoldMonster();
        pArea->TargetEnemy(pSprite);
        pProjectile = pArea;
        break;
    case 278:
        // Power Word, Kill.
        pArea = new CProjectilePowerWordKill();
        pArea->TargetEnemy(pSprite);
        pProjectile = pArea;
        break;
    case 357:
        // Halt Undead.
        pArea = new CProjectileHaltUndead();
        pArea->TargetEnemy(pSprite);
        pArea->m_fireSoundRef = CResRef("TRA_04C");
        pArea->m_arrivalSoundRef = CResRef("EFF_M05");
        pProjectile = pArea;
        break;
    case 294:
        // The portal opening.
        pArea = new CProjectilePortalAnimFlip();
        pArea->m_explosion1.m_sound = "PRTL_OP";
        pProjectile = pArea;
        break;
    case 297:
        // The portal closing.
        pArea = new CProjectilePortalAnimFlip();
        pArea->m_explosion1.m_sound = "PRTL_CL";
        pProjectile = pArea;
        break;
    case 209:
        // The rage burst area.
        pArea = new CProjectileArea8504BC(150);
        pArea->m_explosion1.m_animation = "MRageX";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 308:
        // The slow pulse area.
        pArea = new CProjectileArea8504BC(70);
        pArea->m_explosion3.m_sound = "EFF_P101";
        pArea->m_nTriggerInterval = 5;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 0x14;
        pArea->m_nDuration = 0x12C;
        pProjectile = pArea;
        break;
    case 311:
        // The fast pulse area.
        pArea = new CProjectileArea8504BC(70);
        pArea->m_nTriggerInterval = 5;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 0x14;
        pArea->m_explosion3.m_sound = "EFF_P100";
        pArea->m_nDuration = 0xC8;
        pProjectile = pArea;
        break;
    case 312:
        // A memberless leaf straight on CProjectile; its Fire (0x57F390)
        // throws the four LightningBolt spread.
        pProjectile = new CProjectile85133C();
        break;
    case 313:
        // Lance of Disruption: the 600-long rake.
        pBolt = new CProjectileLightningBolt("LoDisrT");
        pBolt->m_speed = 20;
        pBolt->field_1D8 = 16;
        pBolt->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pBolt->m_bHasHeight = TRUE;
        pBolt->field_1C2 = TRUE;
        pBolt->m_targetMap.m_nRange = 50;
        pBolt->m_beamRange = 600;
        pBolt->m_fireSoundRef = "TRA_59";
        pProjectile = pBolt;
        break;
    case 335:
        // The fire-burst area.
        pArea = new CProjectileArea8504BC(250);
        pArea->m_explosion1.m_animation = "FirebaX";
        pArea->m_explosion1.m_sound = "RNG_M03";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion2.m_animation = "FirebaR";
        pArea->m_explosion2.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion2.field_2C = TRUE;
        pArea->m_explosion2.field_2E = 0x14;
        pArea->m_explosion3.m_animation = "FirebaA";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_36 = TRUE;
        pArea->m_nTriggerInterval = 0x2710;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 0xA;
        pArea->m_nDuration = 0x2D;
        pProjectile = pArea;
        break;
    case 369:
        // The plain pulse area.
        pArea = new CProjectileArea8504BC(70);
        pProjectile = pArea;
        break;
    case 375:
        // The boulder.
        pProjectile = new CProjectileBoulder();
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 363:
    case 364:
        // Symbol of death (363/364 share the jump-table entry 0x52831D).
        // The vanilla decoder builds and fully dresses a CProjectileArea(300)
        // here — enemy target, SoHopeX burst on EFF_P50, the copy-from-back
        // flag — and then drops it on the floor when the symbol object is
        // allocated (the mov esi,eax overwrites its only pointer). Ported
        // literally, abandoned dressing included.
        pArea = new CProjectileArea(300);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "SoHopeX";
        pArea->m_explosion1.m_sound = "EFF_P50";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea = new CProjectileSymbolOfDeath();
        pArea->TargetEnemy(pSprite);
        pProjectile = pArea;
        break;
    case 365:
        // Symbol of death.
        pArea = new CProjectileSymbolOfDeath();
        pArea->TargetEnemy(pSprite);
        pProjectile = pArea;
        break;
    case 109:
        // The scorcher beam: the ctor's own fire sound (TRA_M04) is
        // replaced with TRA_17.
        pProjectile = new IcewindCProjectileScorcher();
        pProjectile->m_fireSoundRef = "TRA_17";
        break;
    case 111:
        // The necromancy casting glow. The loop count is the caller's
        // nUnknown, or 50 when the caller passed none (the exe's
        // test al,al two-arm). The visual effect is the function's own
        // default-built local, as in the original.
        pProjectile = new CProjectile850F9C("NecroCG", "", (nUnknown != 0) ? nUnknown : 0x32, 0, visualEffect);
        break;
    case 112:
        // The alteration casting glow; loop count as in 111.
        pProjectile = new CProjectile850F9C("AlterCG", "", (nUnknown != 0) ? nUnknown : 0x32, 0, visualEffect);
        break;
    case 113:
        // The enchantment casting glow; loop count as in 111.
        pProjectile = new CProjectile850F9C("EnchaCG", "", (nUnknown != 0) ? nUnknown : 0x32, 0, visualEffect);
        break;
    case 114:
        // The abjuration casting glow; loop count as in 111.
        pProjectile = new CProjectile850F9C("AbjurCG", "", (nUnknown != 0) ? nUnknown : 0x32, 0, visualEffect);
        break;
    case 115:
        // The illusion casting glow; loop count as in 111.
        pProjectile = new CProjectile850F9C("IllusCG", "", (nUnknown != 0) ? nUnknown : 0x32, 0, visualEffect);
        break;
    case 116:
        // The conjuration casting glow; loop count as in 111.
        pProjectile = new CProjectile850F9C("ConjuCG", "", (nUnknown != 0) ? nUnknown : 0x32, 0, visualEffect);
        break;
    case 117:
        // The invocation casting glow; loop count as in 111.
        pProjectile = new CProjectile850F9C("InvocCG", "", (nUnknown != 0) ? nUnknown : 0x32, 0, visualEffect);
        break;
    case 118:
        // The divination casting glow; loop count as in 111.
        pProjectile = new CProjectile850F9C("DivinCG", "", (nUnknown != 0) ? nUnknown : 0x32, 0, visualEffect);
        break;
    case 68:
    case 69:
    case 70:
    case 71:
    case 72:
    case 73:
    case 74:
    case 75:
    case 76:
    case 77:
    case 78:
        // Magic Missile, 1 to 11 missiles. NOTE: The WORD at 0x85E84A is 1.
        pProjectile = new CProjectile84E0C4(nProjectileType - 67, 1);
        pProjectile->m_fireSoundRef = "TRA_22";
        pProjectile->m_arrivalSoundRef = "";
        pProjectile->m_bHasHeight = TRUE;
        break;
    case 38:
        // Fireball.
        pProjectile = new CProjectileArea84F580();
        break;
    case 42:
        // Sleep: those not evil, or not those, by the caster's side.
        pArea = new CProjectileArea84FEA4();
        if (pSprite != NULL) {
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
            if (pSprite->GetAIType().m_nEnemyAlly <= CAIObjectType::EA_NOTEVIL) {
                type.m_nEnemyAlly = CAIObjectType::EA_EVILCUTOFF;
            } else {
                type.m_nEnemyAlly = CAIObjectType::EA_NOTEVIL;
            }
            pArea->m_targetType.Set(type);
        }
        pArea->m_fireSoundRef = "TRA_04C";
        pArea->m_arrivalSoundRef = "EFF_M05";
        pProjectile = pArea;
        break;
    case 64:
        // Web.
        pProjectile = new CProjectileArea8502E8();
        break;
    case 67:
        // Flame Strike.
        pProjectile = new CProjectileArea84F754();
        break;
    case 79:
        pProjectile = new CProjectile84DF1C();
        break;
    // The plain flame jet (0x52FC20, CProjectile84DE0C): type 80 as cast,
    // type 105 the same jet with its palette range widened one entry (0x44
    // over the ctor's 0x43; the tint order is SetPalette then SetRange,
    // the reverse of the ctor's).
    case 80:
        pJet = new CProjectile84DE0C("SPFIREBL");
        pJet->m_bHasHeight = TRUE;
        pJet->m_fireSoundRef = "TRA_06";
        pJet->m_arrivalSoundRef = "";
        pProjectile = pJet;
        break;
    case 105:
        pJet = new CProjectile84DE0C("SPFIREBL");
        pJet->m_animation->SetPalette(pJet->m_palette);
        pJet->m_palette.SetRange(0, 0x44, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        pJet->m_bHasHeight = TRUE;
        pJet->m_fireSoundRef = "TRA_06";
        pJet->m_arrivalSoundRef = "";
        pProjectile = pJet;
        break;
    // The follow-up magic-missile barrage (0x534600, CProjectileMAGMISS),
    // one body for types 81 to 91: 1 to 11 shots of type 22 (MAGMISS), and
    // the target type the caster's side picks. NOTE: Unlike case 42 the
    // original dereferences pSprite here with no NULL check.
    case 81:
    case 82:
    case 83:
    case 84:
    case 85:
    case 86:
    case 87:
    case 88:
    case 89:
    case 90:
    case 91:
        pMAGMISS = new CProjectileMAGMISS(nProjectileType - 80, 1);
        {
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
            if (pSprite->GetAIType().m_nEnemyAlly <= CAIObjectType::EA_NOTEVIL) {
                type.m_nEnemyAlly = CAIObjectType::EA_EVILCUTOFF;
            } else {
                type.m_nEnemyAlly = CAIObjectType::EA_NOTEVIL;
            }
            pMAGMISS->m_targetType.Set(type);
        }
        pProjectile = pMAGMISS;
        break;
    case 92:
        // Fire Storm, Lightning Bolt.
        pProjectile = new CProjectileArea84F6B8();
        break;
    // The wave-puff cones (0x579B40, CProjectile850DDC), one entry per type:
    // each builds its cone on the invisible MMissiT cell (the empty
    // animation argument) with its own puff animation in m_sPuff, arms the
    // visual effect, and sets a fire sound - except the two silent types.
    // The ctor leaves the speed word at 20; some types triple it, double it,
    // or multiply it by 3/2.
    case 22:
        // Burning Hands.
        pPuff = new CProjectile850DDC("", "BHandsT");
        pPuff->m_nWidth = 200;
        pPuff->m_nLength = 80;
        pPuff->field_317 = 0;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->field_2EE = 16;
        pPuff->m_nPuffSpacing = 50;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_15";
        pProjectile = pPuff;
        break;
    case 25:
        // Cone of Cold.
        pPuff = new CProjectile850DDC("", "CoColdT");
        pPuff->m_nWidth = 200;
        pPuff->m_nLength = 350;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->m_speed = static_cast<SHORT>(pPuff->m_speed * 3);
        pPuff->m_nPuffSpacing = 50;
        pPuff->m_nFrames = 8;
        pPuff->m_nWaveInterval = 4;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_08";
        pProjectile = pPuff;
        break;
    case 97:
        // Color Spray.
        pPuff = new CProjectile850DDC("", "CSprayT");
        pPuff->m_nWidth = 200;
        pPuff->m_nLength = 200;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->m_nPuffSpacing = 30;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_16";
        pProjectile = pPuff;
        break;
    case 272:
        // Prismatic Spray.
        pPuff = new CProjectile850DDC("", "PSprayT");
        pPuff->m_nWidth = 175;
        pPuff->m_nLength = 400;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->m_nPuffSpacing = 30;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_21";
        pProjectile = pPuff;
        break;
    case 296:
        // Cone of Cold (the short cone).
        pPuff = new CProjectile850DDC("", "CoColdT");
        pPuff->m_nWidth = 200;
        pPuff->m_nLength = 120;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->m_speed = static_cast<SHORT>(pPuff->m_speed * 2);
        pPuff->m_nPuffSpacing = 50;
        pPuff->m_nFrames = 8;
        pPuff->m_nWaveInterval = 4;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_08";
        pProjectile = pPuff;
        break;
    case 303:
        // The TSprayT cone; no fire sound.
        pPuff = new CProjectile850DDC("", "TSprayT");
        pPuff->m_nWidth = 600;
        pPuff->m_nLength = 300;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->field_317 = 0;
        pPuff->field_2EE = 16;
        pPuff->m_speed = static_cast<SHORT>(pPuff->m_speed * 3);
        pPuff->m_nPuffSpacing = 35;
        pPuff->m_nFrames = 8;
        pPuff->m_nWaveInterval = 4;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pPuff;
        break;
    case 314:
        // The MFMissT wanderer (the strike-tracker traveler).
        pProjectile = new CProjectile851554();
        break;
    case 315:
        // Shout.
        pPuff = new CProjectile850DDC("", "ShoutT");
        pPuff->m_nWidth = 100;
        pPuff->m_nLength = 300;
        pPuff->field_2EE = 16;
        pPuff->m_speed = static_cast<SHORT>(pPuff->m_speed * 3 / 2);
        pPuff->m_nPuffSpacing = 1000;
        pPuff->m_nPuffSpeed = 75;
        pPuff->m_nPuffSpeedRandom = 0;
        pPuff->m_nFrames = 12;
        pPuff->m_nWaveInterval = 2;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_08";
        pProjectile = pPuff;
        break;
    case 319:
        // The GShoutT cone.
        pPuff = new CProjectile850DDC("", "GShoutT");
        pPuff->m_nWidth = 100;
        pPuff->m_nLength = 300;
        pPuff->field_2EE = 16;
        pPuff->m_speed = static_cast<SHORT>(pPuff->m_speed * 3 / 2);
        pPuff->m_nPuffSpacing = 1000;
        pPuff->m_nPuffSpeed = 75;
        pPuff->m_nPuffSpeedRandom = 0;
        pPuff->m_nFrames = 12;
        pPuff->m_nWaveInterval = 2;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_08";
        pProjectile = pPuff;
        break;
    case 343:
        // The WOWispT cone; no fire sound.
        pPuff = new CProjectile850DDC("", "WOWispT");
        pPuff->m_nWidth = 200;
        pPuff->m_nLength = 200;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->m_nPuffSpacing = 30;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pPuff;
        break;
    case 368:
        // The FFingeT cone.
        pPuff = new CProjectile850DDC("", "FFingeT");
        pPuff->m_nWidth = 200;
        pPuff->m_nLength = 80;
        pPuff->field_317 = 0;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->field_2EE = 16;
        pPuff->m_nPuffSpacing = 50;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_15";
        pProjectile = pPuff;
        break;
    case 374:
        // Shout (the narrow cone).
        pPuff = new CProjectile850DDC("", "ShoutT");
        pPuff->m_nWidth = 120;
        pPuff->m_nLength = 300;
        pPuff->field_2EE = 16;
        pPuff->m_speed = static_cast<SHORT>(pPuff->m_speed * 3 / 2);
        pPuff->m_nPuffSpacing = 1000;
        pPuff->m_nPuffSpeed = 75;
        pPuff->m_nPuffSpeedRandom = 0;
        pPuff->m_nFrames = 12;
        pPuff->m_nWaveInterval = 2;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_08";
        pProjectile = pPuff;
        break;
    case 379:
        // The HDFBreT cone.
        pPuff = new CProjectile850DDC("", "HDFBreT");
        pPuff->m_nWidth = 300;
        pPuff->m_nLength = 300;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->m_speed = static_cast<SHORT>(pPuff->m_speed * 3);
        pPuff->m_nPuffSpacing = 50;
        pPuff->m_nFrames = 8;
        pPuff->m_nWaveInterval = 4;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_08";
        pProjectile = pPuff;
        break;
    case 380:
        // The six-rebound searing light (SPLightB) — the same flight as
        // type 206 with the decoder's bounce count stamped 6.
        pLight = new CProjectile84DE94();
        pLight->m_bHasHeight = TRUE;
        pLight->m_fireSoundRef = "TRA_09";
        pLight->m_arrivalSoundRef = "";
        pLight->m_nBounces = 6;
        pProjectile = pLight;
        break;
    case 382:
        // The GShoutT cone (the narrow cone).
        pPuff = new CProjectile850DDC("", "GShoutT");
        pPuff->m_nWidth = 120;
        pPuff->m_nLength = 300;
        pPuff->field_2EE = 16;
        pPuff->m_speed = static_cast<SHORT>(pPuff->m_speed * 3 / 2);
        pPuff->m_nPuffSpacing = 1000;
        pPuff->m_nPuffSpeed = 75;
        pPuff->m_nPuffSpeedRandom = 0;
        pPuff->m_nFrames = 12;
        pPuff->m_nWaveInterval = 2;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_08";
        pProjectile = pPuff;
        break;
    case 386:
        // The HDFBreT cone (the short cone).
        pPuff = new CProjectile850DDC("", "HDFBreT");
        pPuff->m_nWidth = 150;
        pPuff->m_nLength = 150;
        pPuff->m_bRandomPuffFrame = 1;
        pPuff->m_speed = static_cast<SHORT>(pPuff->m_speed * 3);
        pPuff->m_nPuffSpacing = 50;
        pPuff->m_nFrames = 8;
        pPuff->m_nWaveInterval = 4;
        pPuff->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pPuff->m_fireSoundRef = "TRA_08";
        pProjectile = pPuff;
        break;
    // The MFMissT barrages (0x5309C0, CProjectile84E030): one body for types
    // 324 to 334 - 1 to 11 missiles of child type 314 - and type 345's seven
    // of child type 344, all on the MFMissT cell. The palette type is the
    // WORD 1 at 0x85E84A. The children are decoded with pSprite NULL; type
    // 314 falls to the default path's fallback until its family is wired
    // (344 wires to the MFMissT single-target below).
    case 324:
    case 325:
    case 326:
    case 327:
    case 328:
    case 329:
    case 330:
    case 331:
    case 332:
    case 333:
    case 334:
        pProjectile = new CProjectile84E030(313, "MFMissT", nProjectileType - 323, 1);
        pProjectile->m_fireSoundRef = "TRA_55";
        pProjectile->m_arrivalSoundRef = "";
        pProjectile->m_bHasHeight = TRUE;
        break;
    case 345:
        pProjectile = new CProjectile84E030(343, "MFMissT", 7, 1);
        pProjectile->m_fireSoundRef = "TRA_55";
        pProjectile->m_arrivalSoundRef = "";
        pProjectile->m_bHasHeight = TRUE;
        break;
    case 346:
        // The short AScorcT beam (the Scorcher's ten-tick sibling). It has
        // its own sound in place of the constructor's (0x527DB6).
        pProjectile = new CProjectile8515DC();
        pProjectile->m_fireSoundRef = "TRA_17";
        break;
    // The spell-hit cells (0x57E490, CProjectileSpellHit): one animation
    // played where the spell lands, its effects delivered the moment it
    // fires. DecodeProjectile's prologue default-constructs the shared
    // visual effect (0x586A40); every entry but type 361 arms it
    // (the 0x586A90 arm call, m_dwFlags 0x20200) before the ctor copies it, so
    // GateX keeps the bare default (0x20000). The five summoning and
    // elemental hits also take the EFF_M13 arrival sound and draw behind
    // sprites.
    case 289:
        // The MSumm1X hit.
        visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSpellHit = new CProjectileSpellHit("MSumm1X", visualEffect);
        pSpellHit->m_arrivalSoundRef = "EFF_M13";
        pSpellHit->m_bDrawBehind = TRUE;
        pProjectile = pSpellHit;
        break;
    case 290:
        // The ASumm1X hit.
        visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSpellHit = new CProjectileSpellHit("ASumm1X", visualEffect);
        pSpellHit->m_arrivalSoundRef = "EFF_M13";
        pSpellHit->m_bDrawBehind = TRUE;
        pProjectile = pSpellHit;
        break;
    case 291:
        // The CEElemX hit.
        visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSpellHit = new CProjectileSpellHit("CEElemX", visualEffect);
        pSpellHit->m_arrivalSoundRef = "EFF_M13";
        pSpellHit->m_bDrawBehind = TRUE;
        pProjectile = pSpellHit;
        break;
    case 292:
        // The CFElemX hit.
        visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSpellHit = new CProjectileSpellHit("CFElemX", visualEffect);
        pSpellHit->m_arrivalSoundRef = "EFF_M13";
        pSpellHit->m_bDrawBehind = TRUE;
        pProjectile = pSpellHit;
        break;
    case 293:
        // The CWElemX hit.
        visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSpellHit = new CProjectileSpellHit("CWElemX", visualEffect);
        pSpellHit->m_arrivalSoundRef = "EFF_M13";
        pSpellHit->m_bDrawBehind = TRUE;
        pProjectile = pSpellHit;
        break;
    case 347:
        // The PortalH hit.
        visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = new CProjectileSpellHit("PortalH", visualEffect);
        break;
    case 353:
        // The IllusH hit.
        visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = new CProjectileSpellHit("IllusH", visualEffect);
        break;
    case 354:
        // The CCDamaH hit.
        visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = new CProjectileSpellHit("CCDamaH", visualEffect);
        break;
    case 361:
        // The GateX hit: bare default visual effect, no 0x586A90 arm call.
        pProjectile = new CProjectileSpellHit("GateX", visualEffect);
        break;
    // The single-target missiles (0x578110, CProjectileSingleTarget): one
    // animation flying to one target. Every entry builds a CResRef for its
    // cell and hands it to the ctor by value; the object's own visual
    // effect at 0x2A2 is armed afterwards (the 0x586A90 call) except for
    // MSporeT, which instead displays effect feedback 4386 off pSprite
    // before constructing and leaves the effect bare. Types 269 and 271
    // share their OFSpheT tail block byte for byte.
    case 24:
        // The COrbT missile.
        pSingle = new CProjectileSingleTarget(CResRef("COrbT"));
        pSingle->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSingle->m_bHasHeight = TRUE;
        pSingle->m_fireSoundRef = "TRA_23";
        pSingle->m_arrivalSoundRef = "";
        pProjectile = pSingle;
        break;
    case 251:
        // The IcelanT missile.
        pSingle = new CProjectileSingleTarget(CResRef("IcelanT"));
        pSingle->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSingle->field_1D8 = 0x10;
        pSingle->m_fireSoundRef = "TRA_19";
        pProjectile = pSingle;
        break;
    case 268:
        // The DisintT missile.
        pSingle = new CProjectileSingleTarget(CResRef("DisintT"));
        pSingle->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSingle->field_1D8 = 0x10;
        pSingle->m_fireSoundRef = "TRA_20";
        pProjectile = pSingle;
        break;
    case 269:
    case 271:
        // The OFSpheT missiles: one shared body for both types.
        pSingle = new CProjectileSingleTarget(CResRef("OFSpheT"));
        pSingle->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSingle->field_1D8 = 0x10;
        pProjectile = pSingle;
        break;
    case 285:
        // The MSporeT missile: feedback text first, bare visual effect.
        IcewindMisc::sub_584880(static_cast<CGameSprite*>(pSprite), 4386, 0); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = new CProjectileSingleTarget(CResRef("MSporeT"));
        break;
    case 298:
        // The ALanceT missile.
        pSingle = new CProjectileSingleTarget(CResRef("ALanceT"));
        pSingle->m_speed = static_cast<SHORT>(pSingle->m_speed * 2);
        pSingle->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSingle->field_1D8 = 0x10;
        pSingle->field_2A0 = 0;
        pSingle->m_fireSoundRef = "TRA_57";
        pProjectile = pSingle;
        break;
    case 316:
        // The VSpherT missile.
        pSingle = new CProjectileSingleTarget(CResRef("VSpherT"));
        pSingle->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSingle->m_speed = static_cast<SHORT>(pSingle->m_speed * 2);
        pSingle->field_1D8 = 1;
        pSingle->m_bHasHeight = TRUE;
        pSingle->field_1C2 = TRUE;
        pSingle->m_fireSoundRef = "TRA_60";
        pSingle->m_arrivalSoundRef = "";
        pProjectile = pSingle;
        break;
    case 344:
        // The MFMissT missile (type 345's barrage children decode here).
        pSingle = new CProjectileSingleTarget(CResRef("MFMissT"));
        pSingle->m_speed = static_cast<SHORT>(pSingle->m_speed * 2);
        pSingle->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pSingle->m_bHasHeight = TRUE;
        pSingle->field_1C2 = TRUE;
        pProjectile = pSingle;
        break;
    // The sparkle-stream missiles (0x52CA10, CProjectileSparkle): the
    // travelling spell bolt. Every entry constructs with the palette type
    // read from the WORD at 0x85E848, which is 0 — no recolour — then,
    // except type 37, swaps the cell to TRAVEL, and, except types 51 to 53,
    // arms the alternate palette bitmap (0x529660) before the sparkle tail
    // (m_bSparkle, m_nSparkleColour, m_bHasHeight) and the two sound refs.
    // Types 47 to 55 and 184/185 are the eight STTRAVL colours plus the
    // three plain (colour-only) bolts; 65 doubles the flight speed once
    // more, on top of the ctor's own doubling.
    case 37:
        // The bare bolt: no TRAVEL swap, no sparkle tail.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "TRA_02";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 47:
        // Colour 2.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->SetAltPalette("STTRAVL1");
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 2;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "TRA_04A";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 48:
        // Colour 4.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->SetAltPalette("STTRAVL2");
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 4;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "TRA_04C";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 49:
        // Colour 6.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->SetAltPalette("STTRAVL5");
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 6;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 50:
        // Colour 9.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->SetAltPalette("STTRAVL7");
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 9;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "TRA_01";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 51:
        // Colour 10, no alternate palette.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 0xA;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 52:
        // Colour 1, no alternate palette.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 1;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 53:
        // Colour 3, no alternate palette.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 3;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 54:
        // Colour 7.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->SetAltPalette("STTRAVL6");
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 7;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 55:
        // Colour 5.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->SetAltPalette("STTRAVL3");
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 5;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "TRA_04D";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 65:
        // Colour 10: field_1DE re-cleared after the ctor already cleared
        // it, and the flight speed doubled once more.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->SetAltPalette("STTRAVL2");
        pSparkle->field_1DE = FALSE;
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 0xA;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_speed = static_cast<SHORT>(pSparkle->m_speed * 2);
        pSparkle->m_fireSoundRef = "TRA_04C";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 184:
        // Colour 11.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->SetAltPalette("STTRAVL4");
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 0xB;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "TRA_04A";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    case 185:
        // Colour 12.
        pSparkle = new CProjectileSparkle(0);
        pSparkle->SetVidCell(CResRef("TRAVEL"));
        pSparkle->SetAltPalette("STTRAVL8");
        pSparkle->m_bSparkle = TRUE;
        pSparkle->m_nSparkleColour = 0xC;
        pSparkle->m_bHasHeight = TRUE;
        pSparkle->m_fireSoundRef = "TRA_03";
        pSparkle->m_arrivalSoundRef = "";
        pProjectile = pSparkle;
        break;
    // The sparkle-burst missiles (0x5297B0, CProjectileSparkleExplosion):
    // the delayed-burst carrier built on the exploding intermediate, with
    // TRAVEL handed to the ctor as the cell (no post-construct swap, unlike
    // the sparkle-stream family). Every entry overwrites the ctor's child
    // projectile ([+0x2A4], 78) with the burst's own, then arms the sparkle
    // tail (m_bSparkle, m_nSparkleColour, m_bHasHeight), sets the trails
    // flag (field_E6 |= 8 — load-bearing here, since unlike the
    // sparkle-stream ctor the exploding ctor chain leaves field_E6 at
    // 0x20000), and the two sound refs — the arrival ref is a real sound
    // here, not the empty string. Types 153 to 155 skip the alternate
    // palette; 182 reuses 157's child (54) with colour 11.
    case 149:
        // Colour 2, child 46.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->SetAltPalette("STTRAVL1");
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 2;
        pSparkleExplosion->m_childProjectileType = 0x2E;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "TRA_04A";
        pSparkleExplosion->m_arrivalSoundRef = "CAS_M08";
        pProjectile = pSparkleExplosion;
        break;
    case 150:
        // Colour 4, child 47.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->SetAltPalette("STTRAVL2");
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 4;
        pSparkleExplosion->m_childProjectileType = 0x2F;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "TRA_04C";
        pSparkleExplosion->m_arrivalSoundRef = "EFF_M05";
        pProjectile = pSparkleExplosion;
        break;
    case 151:
        // Colour 6, child 48.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->SetAltPalette("STTRAVL5");
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 6;
        pSparkleExplosion->m_childProjectileType = 0x30;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "TRA_04B";
        pSparkleExplosion->m_arrivalSoundRef = "CAS_P03";
        pProjectile = pSparkleExplosion;
        break;
    case 152:
        // Colour 9, child 49. Both sound refs are the empty string.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->SetAltPalette("STTRAVL7");
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 9;
        pSparkleExplosion->m_childProjectileType = 0x31;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "";
        pSparkleExplosion->m_arrivalSoundRef = "";
        pProjectile = pSparkleExplosion;
        break;
    case 153:
        // Colour 10, child 50; no alternate palette.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 0xA;
        pSparkleExplosion->m_childProjectileType = 0x32;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "";
        pSparkleExplosion->m_arrivalSoundRef = "";
        pProjectile = pSparkleExplosion;
        break;
    case 154:
        // Colour 1, child 51; no alternate palette. The exe holds one 1 in
        // eax and feeds it to all three stores at once (sparkle, colour,
        // has-height); ours spells the literals out.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 1;
        pSparkleExplosion->m_childProjectileType = 0x33;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "";
        pSparkleExplosion->m_arrivalSoundRef = "";
        pProjectile = pSparkleExplosion;
        break;
    case 155:
        // Colour 3, child 52; no alternate palette.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 3;
        pSparkleExplosion->m_childProjectileType = 0x34;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "";
        pSparkleExplosion->m_arrivalSoundRef = "";
        pProjectile = pSparkleExplosion;
        break;
    case 156:
        // Colour 7, child 53.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->SetAltPalette("STTRAVL6");
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 7;
        pSparkleExplosion->m_childProjectileType = 0x35;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "";
        pSparkleExplosion->m_arrivalSoundRef = "";
        pProjectile = pSparkleExplosion;
        break;
    case 157:
        // Colour 5, child 54.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->SetAltPalette("STTRAVL3");
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 5;
        pSparkleExplosion->m_childProjectileType = 0x36;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "TRA_04A";
        pSparkleExplosion->m_arrivalSoundRef = "CAS_P02";
        pProjectile = pSparkleExplosion;
        break;
    case 182:
        // Colour 11, child 54 — the same child as 157.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->SetAltPalette("STTRAVL4");
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 0xB;
        pSparkleExplosion->m_childProjectileType = 0x36;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "";
        pSparkleExplosion->m_arrivalSoundRef = "";
        pProjectile = pSparkleExplosion;
        break;
    case 183:
        // Colour 12, child 184.
        pSparkleExplosion = new CProjectileSparkleExplosion(CResRef("TRAVEL"));
        pSparkleExplosion->SetAltPalette("STTRAVL8");
        pSparkleExplosion->m_bSparkle = TRUE;
        pSparkleExplosion->m_nSparkleColour = 0xC;
        pSparkleExplosion->m_childProjectileType = 0xB8;
        pSparkleExplosion->m_bHasHeight = TRUE;
        pSparkleExplosion->field_E6 |= 8;
        pSparkleExplosion->m_fireSoundRef = "TRA_03";
        pSparkleExplosion->m_arrivalSoundRef = "EFF_M04";
        pProjectile = pSparkleExplosion;
        break;
    // The bare exploding missiles (0x52CCE0, CProjectileExploding, one
    // entry per type): every type allocates 0x4B2 bytes and runs the
    // exploding ctor on the "MAGMISS" cell, then only tweaks what it needs.
    // The child re-stores of 0x4E in 94/158/159/205 and the empty-string
    // sound stores in 93 re-write what the ctor already wrote — ported
    // exactly. Types 158 and 159 narrow the exploding target type by the
    // caster's EA against the GOODCUTOFF global 0x847C3B (30): both arms
    // of the branch store one — 158 picks EA_GOODCUTOFF at-or-below and
    // EA_NOTGOOD above (159 the reverse, its other arm reading 0x847C3D,
    // 31). A NULL sprite skips the pick (the ctor's ANYONE target type
    // stays).
    case 93:
        // Child 22 — the only type here whose field_1DE stays TRUE.
        pExploding = new CProjectileExploding(CResRef("MAGMISS"));
        pExploding->m_childProjectileType = 0x16;
        pExploding->m_fireSoundRef = "";
        pExploding->m_arrivalSoundRef = "";
        pProjectile = pExploding;
        break;
    case 94:
        pExploding = new CProjectileExploding(CResRef("MAGMISS"));
        pExploding->m_childProjectileType = 0x4E;
        pExploding->field_1DE = FALSE;
        pProjectile = pExploding;
        break;
    case 158:
        pExploding = new CProjectileExploding(CResRef("MAGMISS"));
        pExploding->m_childProjectileType = 0x4E;
        pExploding->field_1DE = FALSE;
        if (pSprite != NULL) {
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
            if (pSprite->GetAIType().m_nEnemyAlly <= CAIObjectType::EA_GOODCUTOFF) {
                type.m_nEnemyAlly = CAIObjectType::EA_GOODCUTOFF;
            } else {
                type.m_nEnemyAlly = CAIObjectType::EA_NOTGOOD;
            }
            pExploding->m_targetType.Set(type);
        }
        pProjectile = pExploding;
        break;
    case 159:
        // The guard still reads EA_GOODCUTOFF; the arms are 159's reverse
        // of 158's: NOTGOOD at-or-below, GOODCUTOFF above.
        pExploding = new CProjectileExploding(CResRef("MAGMISS"));
        pExploding->m_childProjectileType = 0x4E;
        pExploding->field_1DE = FALSE;
        if (pSprite != NULL) {
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
            if (pSprite->GetAIType().m_nEnemyAlly <= CAIObjectType::EA_GOODCUTOFF) {
                type.m_nEnemyAlly = CAIObjectType::EA_NOTGOOD;
            } else {
                type.m_nEnemyAlly = CAIObjectType::EA_GOODCUTOFF;
            }
            pExploding->m_targetType.Set(type);
        }
        pProjectile = pExploding;
        break;
    case 205:
        // Strike ranges tightened from the ctor's 0x100 to 0x50.
        pExploding = new CProjectileExploding(CResRef("MAGMISS"));
        pExploding->m_childProjectileType = 0x4E;
        pExploding->field_1DE = FALSE;
        pExploding->m_strikeRange = 0x50;
        pExploding->m_preCheckRange = 0x50;
        pProjectile = pExploding;
        break;
    case 206:
        // The searing light (SPLightB), single pass — the decoder's only
        // difference from 380 is the bounce count stamped 1.
        pLight = new CProjectile84DE94();
        pLight->m_bHasHeight = TRUE;
        pLight->m_fireSoundRef = "TRA_09";
        pLight->m_arrivalSoundRef = "";
        pLight->m_nBounces = 1;
        pProjectile = pLight;
        break;
    case 207:
        // The rebounding bolt (the searing light's child carrier): the
        // ctor starts it unbounced (-1); the decoder's only case-body
        // store is the real count — the bolt stops at its first wall.
        pRebound = new CProjectileReboundingBolt();
        pRebound->m_nBounces = 1;
        pProjectile = pRebound;
        break;
    // The recursing bolt wrappers (six entries in the exe, one body each):
    // every type re-decodes an already-wired bolt as its carrier and most
    // then retarget it — the same two-armed pick as 158/159 (the guard
    // always reads the GOODCUTOFF global 0x847C3B; both arms store one,
    // only the stored EA differs), applied to the RESULT's exploding
    // target type (+0x2B4). 160-168 and 169-177 offset their own type
    // (-11 / -20, both landing in the sparkle bursts 149-157); 178/180
    // re-decode the fixed bolt 182, 179/181 the bolt 183; 186 re-decodes
    // 94 with no pick but sets m_bCheckNonSprites (+0x2F2, an int) on the
    // result.
    //
    // NOTE: the original writes r+0x2B4 and r+0x2F2 with no type check and
    // no NULL check on the decoded result — every carrier these re-decode
    // (149-157 and 182/183 = CProjectileSparkleExplosion, 0x5297B0; 94 =
    // CProjectileExploding, 0x52CCE0) IS-A CProjectileExploding, so the
    // downcast here is static. The pSprite NULL check stays (the original
    // tests the sprite before reading its EA).
    case 160:
    case 161:
    case 162:
    case 163:
    case 164:
    case 165:
    case 166:
    case 167:
    case 168:
        pProjectile = DecodeProjectile(nProjectileType - 11, pSprite, 0);
        pPick = static_cast<CProjectileExploding*>(pProjectile);
        if (pSprite != NULL) {
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
            if (pSprite->GetAIType().m_nEnemyAlly <= CAIObjectType::EA_GOODCUTOFF) {
                type.m_nEnemyAlly = CAIObjectType::EA_GOODCUTOFF;
            } else {
                type.m_nEnemyAlly = CAIObjectType::EA_NOTGOOD;
            }
            pPick->m_targetType.Set(type);
        }
        break;
    case 169:
    case 170:
    case 171:
    case 172:
    case 173:
    case 174:
    case 175:
    case 176:
    case 177:
        pProjectile = DecodeProjectile(nProjectileType - 20, pSprite, 0);
        pPick = static_cast<CProjectileExploding*>(pProjectile);
        if (pSprite != NULL) {
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
            if (pSprite->GetAIType().m_nEnemyAlly <= CAIObjectType::EA_GOODCUTOFF) {
                type.m_nEnemyAlly = CAIObjectType::EA_NOTGOOD;
            } else {
                type.m_nEnemyAlly = CAIObjectType::EA_GOODCUTOFF;
            }
            pPick->m_targetType.Set(type);
        }
        break;
    case 178:
    case 179:
        // Entries 0x524260/0x524342: fixed bolts 182/183, NOTGOOD below /
        // GOODCUTOFF above.
        pProjectile = DecodeProjectile(nProjectileType == 178 ? 182 : 183, pSprite, 0);
        pPick = static_cast<CProjectileExploding*>(pProjectile);
        if (pSprite != NULL) {
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
            if (pSprite->GetAIType().m_nEnemyAlly <= CAIObjectType::EA_GOODCUTOFF) {
                type.m_nEnemyAlly = CAIObjectType::EA_NOTGOOD;
            } else {
                type.m_nEnemyAlly = CAIObjectType::EA_GOODCUTOFF;
            }
            pPick->m_targetType.Set(type);
        }
        break;
    case 180:
    case 181:
        // Entries 0x524424/0x524506: fixed bolts 182/183, GOODCUTOFF below /
        // NOTGOOD above.
        pProjectile = DecodeProjectile(nProjectileType == 180 ? 182 : 183, pSprite, 0);
        pPick = static_cast<CProjectileExploding*>(pProjectile);
        if (pSprite != NULL) {
            CAIObjectType type(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0);
            if (pSprite->GetAIType().m_nEnemyAlly <= CAIObjectType::EA_GOODCUTOFF) {
                type.m_nEnemyAlly = CAIObjectType::EA_GOODCUTOFF;
            } else {
                type.m_nEnemyAlly = CAIObjectType::EA_NOTGOOD;
            }
            pPick->m_targetType.Set(type);
        }
        break;
    case 186:
        // Entry 0x5245E8: re-decode 94, then set m_bCheckNonSprites only
        // (the +0x2F2 write above — no type or NULL check in the original).
        pProjectile = DecodeProjectile(94, pSprite, 0);
        pPick = static_cast<CProjectileExploding*>(pProjectile);
        pPick->m_bCheckNonSprites = 1;
        break;
    case 95:
        // Stinking Cloud.
        pProjectile = new CProjectileArea8501B0();
        break;
    case 96:
        // Skull Trap: the skull rides sklT with ShSkull as its shadow, and
        // the trap hums ARE_M06 in flight (looped) and breaks with EFF_M35.
        pSkull = new CProjectileSkullTrap(CResRef("sklT"), CResRef("ShSkull"), 0x400);
        pSkull->m_bHasHeight = TRUE;
        pSkull->m_strikeRange = 0x64;
        pSkull->m_preCheckRange = 0x32;
        pSkull->m_arrivalSoundRef = "ARE_M06";
        pSkull->m_loopArrivalSound = TRUE;
        pSkull->m_explodeSound = "EFF_M35";
        pProjectile = pSkull;
        break;
    case 100:
        // Glyph of Warding: glphwrdT rides ShGlyph as its shadow, the glyph
        // hums EFF_P22a in flight (looped) and breaks with EFF_P22b; the
        // entry also mirrors the sprite (field_1C6 — the fork's m_mirror),
        // stored last in the exe.
        pSkull = new CProjectileSkullTrap(CResRef("glphwrdT"), CResRef("ShGlyph"), 0x410);
        pSkull->m_bHasHeight = TRUE;
        pSkull->m_strikeRange = 0x50;
        pSkull->m_preCheckRange = 0x32;
        pSkull->m_fireSoundRef = "EFF_P22a";
        pSkull->m_loopFireSound = TRUE;
        pSkull->m_arrivalSoundRef = "";
        pSkull->m_explodeSound = "EFF_P22b";
        pSkull->field_1C6 = 1;
        pProjectile = pSkull;
        break;
    case 101:
        // Grease.
        pProjectile = new CProjectileArea84F7F0();
        break;
    // The elemental spell-hit visuals (0x535F20, CProjectile84E9C0): an
    // animation, an empty sound, an optional palette tint, flags 8, trans 0;
    // both sound refs are then cleared.
    case 119:
        // Air.
        pProjectile = new CProjectile84E9C0("SHAir", "", "", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 120:
        // Earth.
        pProjectile = new CProjectile84E9C0("SHEarth", "", "", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 121:
        // Water.
        pProjectile = new CProjectile84E9C0("SHWater", "", "", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 122:
        // Air, palette 1.
        pProjectile = new CProjectile84E9C0("SHAir", "", "SHAir1", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 123:
        // Earth, palette 1.
        pProjectile = new CProjectile84E9C0("SHEarth", "", "SHEarth1", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 124:
        // Water, palette 1.
        pProjectile = new CProjectile84E9C0("SHWater", "", "SHWater1", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 125:
        // Air, palette 2.
        pProjectile = new CProjectile84E9C0("SHAir", "", "SHAir2", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 126:
        // Earth, palette 2.
        pProjectile = new CProjectile84E9C0("SHEarth", "", "SHEarth2", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 127:
        // Water, palette 2.
        pProjectile = new CProjectile84E9C0("SHWater", "", "SHWater2", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 128:
        // Air, palette 3.
        pProjectile = new CProjectile84E9C0("SHAir", "", "SHAir3", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 129:
        // Earth, palette 3.
        pProjectile = new CProjectile84E9C0("SHEarth", "", "SHEarth3", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 130:
        // Water, palette 3.
        pProjectile = new CProjectile84E9C0("SHWater", "", "SHWater3", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 131:
        // Air, palette 4.
        pProjectile = new CProjectile84E9C0("SHAir", "", "SHAir4", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 132:
        // Earth, palette 4.
        pProjectile = new CProjectile84E9C0("SHEarth", "", "SHEarth4", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 133:
        // Water, palette 4.
        pProjectile = new CProjectile84E9C0("SHWater", "", "SHWater4", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 134:
        // Air, palette 5.
        pProjectile = new CProjectile84E9C0("SHAir", "", "SHAir5", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 135:
        // Earth, palette 5.
        pProjectile = new CProjectile84E9C0("SHEarth", "", "SHEarth5", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 136:
        // Water, palette 5.
        pProjectile = new CProjectile84E9C0("SHWater", "", "SHWater5", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 137:
        // Air, palette 6.
        pProjectile = new CProjectile84E9C0("SHAir", "", "SHAir6", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 138:
        // Earth, palette 6.
        pProjectile = new CProjectile84E9C0("SHEarth", "", "SHEarth6", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 139:
        // Water, palette 6.
        pProjectile = new CProjectile84E9C0("SHWater", "", "SHWater6", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 140:
        // Air, palette 7.
        pProjectile = new CProjectile84E9C0("SHAir", "", "SHAir7", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 141:
        // Earth, palette 7.
        pProjectile = new CProjectile84E9C0("SHEarth", "", "SHEarth7", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 142:
        // Water, palette 7.
        pProjectile = new CProjectile84E9C0("SHWater", "", "SHWater7", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 148:
        // Air, palette 7 again.
        pProjectile = new CProjectile84E9C0("SHAir", "", "SHAir7", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 187:
        // Cloudkill.
        pProjectile = new CProjectileArea84F310();
        break;
    case 189:
        // The ACOWG1 cow shot. The exe's store order interleaves the
        // WORD at +0x1D8 with the fire-sound pushes; everything else is a
        // plain tail — the same ambient loop on both sound refs, the speed
        // doubled (shl ax,1), and the raised-shot height byte.
        pCow = new CProjectile84DA4C(CResRef("ACOWG1"));
        pCow->field_1D8 = 1;
        pCow->m_fireSoundRef = CResRef("AMB_E42A");
        pCow->m_arrivalSoundRef = CResRef("AMB_E42A");
        pCow->m_speed = static_cast<SHORT>(pCow->m_speed * 2);
        pCow->m_bHasHeight = TRUE;
        pProjectile = pCow;
        break;
    case 190:
        // Hold Person.
        pArea = new CProjectileArea84F9C4();
        pArea->TargetEnemy(pSprite);
        pArea->m_fireSoundRef = CResRef("TRA_04C");
        pArea->m_arrivalSoundRef = CResRef("EFF_M05");
        pProjectile = pArea;
        break;
    // The area spell-hit visuals (0x535F20, CProjectile84E9C0), built like
    // the elemental ones above.
    case 196:
        // Area.
        pProjectile = new CProjectile84E9C0("SHAREA", "", "", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 197:
        // Area, palette 1.
        pProjectile = new CProjectile84E9C0("SHAREA", "", "SHAREA1", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 198:
        // Area.
        pProjectile = new CProjectile84E9C0("SHAREA", "", "", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 199:
        // Area, palette 3.
        pProjectile = new CProjectile84E9C0("SHAREA", "", "SHAREA3", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 200:
        // Area, palette 4.
        pProjectile = new CProjectile84E9C0("SHAREA", "", "SHAREA4", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 201:
        // Area, palette 5.
        pProjectile = new CProjectile84E9C0("SHAREA", "", "SHAREA5", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 202:
        // Area, palette 6.
        pProjectile = new CProjectile84E9C0("SHAREA", "", "SHAREA6", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 203:
        // Area, palette 2.
        pProjectile = new CProjectile84E9C0("SHAREA", "", "SHAREA2", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 208:
        // Death.
        pProjectile = new CProjectile84E9C0("SPFDEATH", "", "", 8, 0);
        pProjectile->m_fireSoundRef = "";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 212:
        // Acid Fog.
        pProjectile = new CProjectileArea84F3AC();
        break;
    case 213:
        // Spike Stones.
        pProjectile = new CProjectileArea84FFDC();
        break;
    case 218:
        // One magic missile. NOTE: The WORD at 0x85E848 is 0.
        pProjectile = new CProjectile8510A4(0);
        pProjectile->m_bHasHeight = TRUE;
        pProjectile->m_fireSoundRef = "TRA_02";
        pProjectile->m_arrivalSoundRef = "";
        break;
    case 227:
        // School travel: Abjuration.
        pProjectile = new CProjectile8511AC("AbjurT");
        break;
    case 228:
        // School travel: Alteration.
        pProjectile = new CProjectile8511AC("AlterT");
        break;
    case 229:
        // School travel: Invocation.
        pProjectile = new CProjectile8511AC("InvocT");
        break;
    case 230:
        // School travel: Necromancy.
        pProjectile = new CProjectile8511AC("NecroT");
        break;
    case 231:
        // School travel: Conjuration.
        pProjectile = new CProjectile8511AC("ConjuT");
        break;
    case 232:
        // School travel: Enchantment.
        pProjectile = new CProjectile8511AC("EnchaT");
        break;
    case 233:
        // School travel: Illusion.
        pProjectile = new CProjectile8511AC("IllusT");
        break;
    case 234:
        // School travel: Divination.
        pProjectile = new CProjectile8511AC("DivinT");
        break;
    case 235:
        // Entangle.
        pProjectile = new CProjectileArea84F4E4();
        break;
    case 236:
        // Bless.
        pArea = new CProjectileArea(250);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "Area1X";
        pArea->m_explosion1.m_sound = "EFF_P99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 237:
        // Bane.
        pArea = new CProjectileArea(250);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "Area1X";
        pArea->m_explosion1.m_sound = "EFF_P99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 238:
        // Remove Fear.
        pArea = new CProjectileArea(300);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "AbjuraX";
        pArea->m_explosion1.m_sound = "ARE_M20";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 239:
        // An area burst.
        pArea = new CProjectileArea(300);
        pArea->m_explosion1.m_animation = "Area2X";
        pArea->m_explosion1.m_sound = "EFF_M99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 240:
        // See Invisibility, Invisibility Purge.
        pArea = new CProjectileArea(300);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "Area2X";
        pArea->m_explosion1.m_sound = "EFF_M99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 241:
        // Horror.
        pArea = new CProjectileArea(150);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "Area4X";
        pArea->m_explosion1.m_sound = "EFF_M99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 242:
        // An abjuration burst over friends.
        pArea = new CProjectileArea(300);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "AbjuraX";
        pArea->m_explosion1.m_sound = "ARE_M20";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 243:
        // An area burst.
        pArea = new CProjectileArea(350);
        pArea->m_explosion1.m_animation = "Area1X";
        pArea->m_explosion1.m_sound = "EFF_P99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 244:
        // Find Traps.
        pArea = new CProjectileArea(250);
        pArea->m_bCheckForNonSprites = TRUE;
        pProjectile = pArea;
        break;
    case 245:
        // Silence.
        pArea = new CProjectileArea(150);
        pArea->m_explosion1.m_animation = "AlteraX";
        pArea->m_explosion1.m_sound = "ARE_M19";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 246:
        // Dispel Magic.
        pProjectile = new CProjectileArea850C0C();
        break;
    case 247:
        // An alteration burst over friends.
        pArea = new CProjectileArea(200);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "AlteraX";
        pArea->m_explosion1.m_sound = "ARE_M19";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 248:
        // An alteration burst over enemies.
        pArea = new CProjectileArea(200);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "AlteraX";
        pArea->m_explosion1.m_sound = "ARE_M19";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 250:
        // Remove Paralysis.
        pArea = new CProjectileArea(200);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "AbjuraX";
        pArea->m_explosion1.m_sound = "ARE_M20";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 252:
        // An alteration burst over friends.
        pArea = new CProjectileArea(250);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "AlteraX";
        pArea->m_explosion1.m_sound = "ARE_M19";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 253:
        // Prayer.
        pArea = new CProjectileArea(600);
        pArea->m_explosion1.m_animation = "Area1X";
        pArea->m_explosion1.m_sound = "EFF_P99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 254:
        // An enchantment burst over enemies.
        pArea = new CProjectileArea(300);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "EnchanX";
        pArea->m_explosion1.m_sound = "ARE_M21";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 255:
        // Emotion.
        pArea = new CProjectileArea(150);
        pArea->m_explosion1.m_animation = "EnchanX";
        pArea->m_explosion1.m_sound = "ARE_M21";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 256:
        // An enchantment burst over enemies.
        pArea = new CProjectileArea(300);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "EnchanX";
        pArea->m_explosion1.m_sound = "ARE_M21";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 257:
        // An enchantment burst over friends.
        pArea = new CProjectileArea(100);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "EnchanX";
        pArea->m_explosion1.m_sound = "ARE_M21";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 258:
        // Magic Circle Against Evil, Holy Aura.
        pArea = new CProjectileArea(200);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "AbjuraX";
        pArea->m_explosion1.m_sound = "ARE_M20";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 260:
        // Recitation.
        pArea = new CProjectileArea(600);
        pArea->m_explosion1.m_animation = "Area1X";
        pArea->m_explosion1.m_sound = "EFF_P99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 261:
        // A memberless leaf on the instant 84D8B8 base; its only real
        // override is DeliverEffects (0x57E1D0).
        pProjectile = new CProjectile85112C();
        break;
    case 264:
        // An enchantment burst over enemies.
        pArea = new CProjectileArea(200);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "EnchanX";
        pArea->m_explosion1.m_sound = "ARE_M21";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 266:
        // Righteous Wrath of the Faithful.
        pArea = new CProjectileArea(350);
        pArea->m_explosion1.m_animation = "AbjuraX";
        pArea->m_explosion1.m_sound = "ARE_M20";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->TargetFriend(pSprite);
        pProjectile = pArea;
        break;
    case 275:
    case 339:
        pArea = new CProjectileArea(200);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "EnchanX";
        pArea->m_explosion1.m_sound = "ARE_M21";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 270:
        // Fire Seeds, Flaming Oil.
        pProjectile = new CProjectileArea84F61C();
        break;
    case 273:
        // An area burst over friends.
        pArea = new CProjectileArea(300);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "Area3X";
        pArea->m_explosion1.m_sound = "EFF_M99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 276:
        // Symbol of Pain, Symbol of Stunning.
        pArea = new CProjectileArea(300);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "SoPainX";
        pArea->m_explosion1.m_sound = "EFF_P49";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 277:
        // Symbol of Hopelessness, Symbol of Fear.
        pArea = new CProjectileArea(300);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "SoHopeX";
        pArea->m_explosion1.m_sound = "EFF_P50";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 280:
        // A plain area. The original reads the radius from the read-only
        // dword at 0x84F06C, which is 100.
        pArea = new CProjectileArea(100);
        pProjectile = pArea;
        break;
    case 281:
        // A plain area.
        pArea = new CProjectileArea(250);
        pProjectile = pArea;
        break;
    case 282:
        // A stinking cloud, after a floating line over the caster.
        IcewindMisc::sub_584880(static_cast<CGameSprite*>(pSprite), 4388, 0); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea = new CProjectileArea(100);
        pArea->m_explosion2.m_animation = "SCloudR";
        pArea->m_explosion2.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion2.field_2C = TRUE;
        pArea->m_explosion2.field_2E = 7;
        pProjectile = pArea;
        break;
    case 284:
        // SPIN991: the same cloud, after a floating line over the caster.
        IcewindMisc::sub_584880(static_cast<CGameSprite*>(pSprite), 4387, 0); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = new CProjectileArea84F310();
        break;
    case 286:
        // An incendiary cloud.
        pArea = new CProjectileArea(150);
        pArea->m_explosion3.m_animation = "ICloudB";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_36 = TRUE;
        pArea->m_explosion3.field_38 = 500;
        pProjectile = pArea;
        break;
    case 287:
        // An incendiary cloud.
        pArea = new CProjectileArea(150);
        pArea->m_explosion3.m_animation = "ICloudA";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.field_38 = 500;
        pArea->m_nDuration = 200;
        pProjectile = pArea;
        break;
    case 288:
        // A plain area over enemies.
        pArea = new CProjectileArea(300);
        pArea->TargetEnemy(pSprite);
        pProjectile = pArea;
        break;
    case 295:
        // A plain area over enemies.
        pArea = new CProjectileArea(250);
        pArea->TargetEnemy(pSprite);
        pProjectile = pArea;
        break;
    case 299:
        // Soul Eater.
        pArea = new CProjectileArea(120);
        pArea->m_explosion3.m_animation = "SEaterA";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.m_sound = "ARE_M18";
        pArea->m_explosion3.field_38 = 200;
        pProjectile = pArea;
        break;
    case 300:
        // Spike Growth.
        pArea = new CProjectileArea(150);
        pArea->m_explosion1.m_animation = "SGrowtX";
        pArea->m_explosion1.m_sound = "EFF_P111";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.m_animation = "SGrowtA";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.m_sound = "AFT_P24";
        pArea->m_explosion3.field_38 = 250;
        pArea->m_nTriggerInterval = 10;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10;
        pArea->m_nDuration = 2000;
        pProjectile = pArea;
        break;
    case 301:
        // A lingering cloud.
        pArea = new CProjectileArea(300);
        pArea->m_explosion3.m_animation = "CloudBA";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.m_sound = "ARE_P24";
        pArea->m_explosion3.field_38 = 100;
        pArea->m_nTriggerInterval = 10;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10;
        pArea->m_nDuration = 200;
        pProjectile = pArea;
        break;
    case 302:
        // Smashing Wave: the water-jet beam hugs the ground.
        pBolt = new CProjectileLightningBolt("SWaveX");
        pBolt->m_speed = 10;
        pBolt->field_1D8 = 16;
        pBolt->field_2A0 = 0;
        pBolt->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pBolt->m_bHasHeight = FALSE;
        pBolt->field_1C2 = FALSE;
        pBolt->m_targetMap.m_nRange = 50;
        pBolt->m_fireSoundRef = "TRA_56";
        // (The exe re-stores the 400 beam the ctor just set after the sound
        // — dead, kept as a comment.)
        pProjectile = pBolt;
        break;
    case 307:
        // A miasma.
        pArea = new CProjectileArea(120);
        pArea->m_explosion1.m_sound = "EFF_P104";
        pArea->m_explosion3.m_animation = "MoEldaA";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.field_38 = 1200;
        pProjectile = pArea;
        break;
    case 309:
        // A pestilence cloud.
        pArea = new CProjectileArea(200);
        pArea->m_explosion3.m_animation = "CoPestA";
        pArea->m_explosion3.m_visualEffect.sub_586AC0(TRUE, 0x80); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.m_sound = "ARE_P25";
        pArea->m_explosion3.field_38 = 175;
        pArea->m_nTriggerInterval = 10;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10;
        pArea->m_nDuration = 400;
        pProjectile = pArea;
        break;
    case 310:
        // A lingering cloud without an animation.
        pArea = new CProjectileArea(200);
        pArea->m_explosion1.m_sound = "ARE_P28";
        pArea->m_explosion3.m_sound = "AFT_P27";
        pArea->m_nTriggerInterval = 10;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10000;
        pArea->m_nDuration = 1000;
        pProjectile = pArea;
        break;
    case 317:
        // A suffocation cloud.
        pArea = new CProjectileArea(120);
        pArea->m_explosion3.m_animation = "SuffocA";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.m_sound = "AFT_M18";
        pArea->m_explosion3.field_38 = 1000;
        pArea->m_nTriggerInterval = 10;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10;
        pArea->m_nDuration = 400;
        pProjectile = pArea;
        break;
    case 318:
        // Horrid Wilting.
        pArea = new CProjectileArea(300);
        pArea->m_explosion1.m_animation = "ADHWilX";
        pArea->m_explosion1.m_sound = "ARE_M17";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 320:
        // A plain area.
        pArea = new CProjectileArea(225);
        pProjectile = pArea;
        break;
    case 321:
        // A plain area.
        pArea = new CProjectileArea(250);
        pProjectile = pArea;
        break;
    case 322:
        // A plain area.
        pArea = new CProjectileArea(150);
        pProjectile = pArea;
        break;
    case 323:
        // A plain area.
        pArea = new CProjectileArea(200);
        pProjectile = pArea;
        break;
    case 336:
        // Power Word: Stun.
        pArea = new CProjectileArea(150);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "PWStunH";
        pArea->m_explosion1.m_sound = "EFF_M38";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 337:
        // Holy Smite.
        pArea = new CProjectileArea(200);
        pArea->m_explosion3.m_animation = "HSmiteA";
        pArea->m_explosion3.m_visualEffect.sub_586AC0(TRUE, 0x40); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_38 = 300;
        pArea->m_nTriggerInterval = 10000;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10;
        pArea->m_nDuration = 45;
        pProjectile = pArea;
        break;
    case 338:
        // Unholy Blight.
        pArea = new CProjectileArea(200);
        pArea->m_explosion3.m_animation = "UBlighA";
        pArea->m_explosion3.m_visualEffect.sub_586AC0(TRUE, 0x40); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_38 = 300;
        pArea->m_nTriggerInterval = 10000;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10;
        pArea->m_nDuration = 45;
        pProjectile = pArea;
        break;
    case 340:
        // A twin of 341 (Holy Word, Blasphemy).
        pArea = new CProjectileArea(300);
        pArea->m_explosion1.m_animation = "SoHopeX";
        pArea->m_explosion1.m_sound = "EFF_P50";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 341:
        // Holy Word, Blasphemy.
        pArea = new CProjectileArea(300);
        pArea->m_explosion1.m_animation = "SoHopeX";
        pArea->m_explosion1.m_sound = "EFF_P50";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 342:
        // A plain area over enemies.
        pArea = new CProjectileArea(500);
        pArea->TargetEnemy(pSprite);
        pProjectile = pArea;
        break;
    case 349:
        // A breath.
        pProjectile = new CProjectileArea85072C();
        break;
    case 351:
        // A cloudkill, after a floating line over the caster.
        IcewindMisc::sub_584880(static_cast<CGameSprite*>(pSprite), 27030, 0); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea = new CProjectileArea(125);
        pArea->m_explosion2.m_animation = "CloudKR";
        pArea->m_explosion2.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion2.field_2C = TRUE;
        pArea->m_explosion2.field_2E = 7;
        pProjectile = pArea;
        break;
    case 358:
        // A healing circle.
        pArea = new CProjectileArea(125);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "Area1X";
        pArea->m_explosion1.m_sound = "EFF_M99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 359:
        // Healing Circle, Mass Heal.
        pArea = new CProjectileArea(300);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "Area1X";
        pArea->m_explosion1.m_sound = "EFF_P99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 352:
        // The bare shot: the exe's case body (0x527F57) is nothing but
        // operator new(0x192), the ctor call and the jump to the shared
        // store tail — no stores, no sounds, no animation.
        pProjectile = new CProjectile84DAD4();
        break;
    case 362:
        // An area burst over enemies.
        pArea = new CProjectileArea(300);
        pArea->TargetEnemy(pSprite);
        pArea->m_explosion1.m_animation = "Area1X";
        pArea->m_explosion1.m_sound = "EFF_W99";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 366:
        // A swarm. The original also re-stores the radius (a no-op here).
        pArea = new CProjectileArea(300);
        pArea->m_explosion3.m_animation = "MSwarmA";
        pArea->m_explosion3.m_sound = "ARE_P03";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_34 = FALSE;
        pArea->m_explosion3.field_35 = FALSE;
        pArea->m_explosion3.field_38 = 250;
        pArea->m_nTriggerInterval = 10;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10000;
        pArea->m_nDuration = 45;
        pArea->field_1D8 = 1;
        pProjectile = pArea;
        break;
    case 367:
        // An alteration burst over friends.
        pArea = new CProjectileArea(200);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "AlteraX";
        pArea->m_explosion1.m_sound = "ARE_M19";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 370:
        // The Wall of Fire (the moonlight wall's fire sibling).
        pProjectile = new CProjectileWallOfFire();
        break;
    case 371:
        // An alteration burst over friends.
        pArea = new CProjectileArea(70);
        pArea->TargetFriend(pSprite);
        pArea->m_explosion1.m_animation = "AlteraX";
        pArea->m_explosion1.m_sound = "ARE_M19";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 372:
        // An abjuration burst.
        pArea = new CProjectileArea(160);
        pArea->m_explosion1.m_animation = "AbjuraX";
        pArea->m_explosion1.m_sound = "ARE_M20";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 373:
        // Control Undead, Mass Dominate.
        pArea = new CProjectileArea(200);
        pArea->m_explosion1.m_animation = "EnchanX";
        pArea->m_explosion1.m_sound = "ARE_M21";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pProjectile = pArea;
        break;
    case 376:
        // Turn Undead.
        pArea = new CProjectileArea850A38();
        pArea->TargetEnemy(pSprite); // 0x528880
        pProjectile = pArea;
        break;
    case 377:
        // A pestilence cloud.
        pArea = new CProjectileArea(200);
        pArea->m_explosion3.m_animation = "CoPestA";
        pArea->m_explosion3.m_visualEffect.sub_586AC0(TRUE, 0x80); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_34 = TRUE;
        pArea->m_explosion3.m_sound = "ARE_P25";
        pArea->m_explosion3.field_38 = 175;
        pArea->m_nTriggerInterval = 10;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10;
        pArea->m_nDuration = 300;
        pProjectile = pArea;
        break;
    case 378:
        // The half-dragon acid breath: the disruption rake's twin.
        pBolt = new CProjectileLightningBolt("HDABreT");
        pBolt->m_speed = 20;
        pBolt->field_1D8 = 16;
        pBolt->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pBolt->m_bHasHeight = TRUE;
        pBolt->field_1C2 = TRUE;
        pBolt->m_targetMap.m_nRange = 50;
        pBolt->m_beamRange = 600;
        pBolt->m_fireSoundRef = "TRA_59";
        pProjectile = pBolt;
        break;
    case 381:
        // A breath of gas. The original also re-stores the radius (a
        // no-op here).
        pArea = new CProjectileArea(200);
        pArea->m_explosion1.m_animation = "GABreaX";
        pArea->m_explosion1.m_sound = "ARE_M21";
        pArea->m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.m_animation = "GABreaA";
        pArea->m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pArea->m_explosion3.field_35 = TRUE;
        pArea->m_explosion3.field_36 = TRUE;
        pArea->m_explosion3.field_38 = 500;
        pArea->m_nTriggerInterval = 10000;
        pArea->m_nTriggerCountdown = 0;
        pArea->m_nHitModulus = 10;
        pArea->m_nDuration = 45;
        pProjectile = pArea;
        break;
    case 384:
    case 385:
        // A plain area.
        pArea = new CProjectileArea(65);
        pProjectile = pArea;
        break;
    default:
        // Unconditional, as in the exe (0x528DEF: UtilAssert 0x780C00 at
        // 0x528E00): the jump table 0x528E7C sends the in-range types 106,
        // 107, 219-226, 259 and 265 here as well, and the assert runs before
        // the fallback.
        // __FILE__: C:\Projects\Icewind2\src\Baldur\CProjectile.cpp
        // __LINE__: 3127
        UTIL_ASSERT(FALSE);

        // NOTE: the jump table at 0x528E7C (0x51EB93-0x528DEF) builds one
        // class per type, 2 to 386; every arm is ported above (the last gap,
        // type 45's CProjectile84D838, is the case above). The types 19, 39,
        // 43, 44, 46, 58, 61, 62, 63, 99, 191 and 348 assert in their own
        // inline arms and 106, 107, 219-226, 259 and 265 here, and all of
        // them then fall through to the fallback below in the original too,
        // so this default path is the exe's.
        (void)pSprite;
        (void)nUnknown;
        break;
    }

    if (pProjectile == NULL) {
        pProjectile = new CProjectile84D8B8();
    }

    pProjectile->m_projectileType = nProjectileType - 1;

#ifdef IWD2R_IWD2EE
    IWD2EE_SEAM(0x528E5E, "IEex_Projectile_Patch.lua:39", iwd2eeDecode.End(pProjectile, nProjectileType));
#endif
    return pProjectile;
}

// 0x529F10
void CProjectile::ClearEffects()
{
    POSITION pos = m_effectList.GetHeadPosition();
    while (pos != NULL) {
        CGameEffect* node = m_effectList.GetNext(pos);
        delete node;
    }
    m_effectList.RemoveAll();
}

// 0x529F40
LONG CProjectile::DetermineHeight(CGameSprite* pSprite)
{
    if (!m_bHasHeight) {
        return 0;
    }

    if (pSprite->GetObjectType() != TYPE_SPRITE) {
        return 32;
    }

    return pSprite->GetAnimation()->GetCastHeight();
}

// 0x78E740
void CProjectile::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
}

// 0x529FB0
void CProjectile::OnArrival()
{
    CProjectile* pProjectile;
    BYTE rc;

    if (m_callBackProjectile != CGameObjectArray::INVALID_INDEX) {
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_callBackProjectile,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pProjectile),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc != CGameObjectArray::SUCCESS) {
            return;
        }

        pProjectile->CallBack();

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_callBackProjectile,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    // NOTE: Uninline.
    PlaySound(m_arrivalSoundRef, m_loopArrivalSound, TRUE);

    if (field_182 != CGameObjectArray::INVALID_INDEX) {
        do {
            rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(field_182,
                CGameObjectArray::THREAD_ASYNCH,
                reinterpret_cast<CGameObject**>(&pProjectile),
                INFINITE);
        } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

        if (rc == CGameObjectArray::SUCCESS) {
            // Direct base call in the binary at 0x52A118.
            pProjectile->CProjectile::RemoveSelf();

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(field_182,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
    }

    DeliverEffects();
    RemoveFromArea();

    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
        CGameObjectArray::THREAD_ASYNCH,
        NULL,
        INFINITE);
    if (rc == CGameObjectArray::SUCCESS) {
        delete this;
    }
}

// 0x52A1A0
void CProjectile::DeliverEffects()
{
    CGameObject* pObject;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if ((pObject->GetObjectType() & CGameObject::TYPE_AIBASE) == 0) {
        POSITION pos = m_effectList.GetHeadPosition();
        while (pos != NULL) {
            CGameEffect* node = m_effectList.GetNext(pos);
            if (node != NULL) {
                delete node;
            }
        }
        m_effectList.RemoveAll();

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
        if (pSprite->GetDerivedStats()->m_cImmunitiesProjectile.OnList(m_projectileType)
            || (static_cast<BYTE>(m_nSpellLevel) < 9
                && pSprite->GetDerivedStats()->m_cImmunitiesSpellLevel.m_levels[static_cast<BYTE>(m_nSpellLevel)] != FALSE)) {
            POSITION pos = m_effectList.GetHeadPosition();
            while (pos != NULL) {
                CGameEffect* node = m_effectList.GetNext(pos);
                if (node != NULL) {
                    delete node;
                }
            }
            m_effectList.RemoveAll();

            CGameEffect::FeedBackImmuneToResource(pSprite, m_sourceRes);

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            return;
        }
    }

    std::list<CMessage*> messages;

    POSITION pos = m_effectList.GetHeadPosition();
    while (pos != NULL) {
        CGameEffect* node = m_effectList.GetNext(pos);
        CMessage* message = new CMessageAddEffect(node, m_sourceId, m_targetId);
        messages.push_back(message);
    }
    m_effectList.RemoveAll();

    CMessage* message = new CMessageGroup(messages, m_sourceId, m_targetId);
    g_pBaldurChitin->GetMessageHandler()->AddMessage(message, FALSE);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// 0x52A480
SHORT CProjectile::GetDirection(CPoint target)
{
    CPoint ptStart;
    ptStart.x = m_pos.x;
    ptStart.y = 4 * m_pos.y / 3;

    CPoint ptTarget;
    ptTarget.x = target.x;
    ptTarget.y = 4 * target.y / 3;

    return CGameSprite::GetDirection(ptStart, ptTarget);
}

// The assert here must CONTINUE, not trap: the exe's cdecl UtilAssert call
// site cleans up and falls through into the despawn chain (0x536F6C call;
// 0x536F71 add esp,0x10; join 0x536F74, which doubles as the timescale-gate
// ja target).  CUtil::UtilAssert is __declspec(noreturn) in CUtil.h -- the
// right contract for its terminal call sites, 26 of which live in
// CGameEffect.cpp where a non-noreturn decl turns the dead return path into
// error C4716 -- and a direct call under that decl makes MSVC end this
// assert arm with int3 (ours 0x6BEB50, seen as UC_ERR_EXCEPTION in the
// 0x536F40 case).  noreturn is not part of the function type, so this one
// TU routes the call through a volatile function pointer: the forced load
// keeps the call indirect, and an indirect call through a plain pointer
// keeps its continuation.
static void CompressTimeAssertContinue(int nLineNumber, const char* szFileName,
                                       const char* pExp, const char* pText)
{
    void (*volatile pfn)(int, const char*, const char*, const char*) =
        &CUtil::UtilAssert;
    pfn(nLineNumber, szFileName, pExp, pText);
}

// CompressTime (vtable slot 0x2C): the game is fast-forwarding time past
// this projectile and nothing here survives a skip, so it removes itself
// from the object array and deletes itself. It first asserts the skip is
// more than one minute (the exe multiplies the two timer bytes 15 and 60).
// NOTE: The exe masks the low byte off its return in every path, so the
// BOOLEAN answer is always FALSE.
// 0x536F40
BOOLEAN CProjectile::CompressTime(DWORD deltaTime)
{
    if (!(deltaTime > CTimerWorld::TIMESCALE_MSEC_PER_SEC * CTimerWorld::TIMESCALE_SEC_PER_MIN)) {
        CompressTimeAssertContinue(__LINE__, __FILE__,
                                   "deltaTime > CTimerWorld::TIMESCALE_MSEC_PER_SEC * CTimerWorld::TIMESCALE_SEC_PER_MIN",
                                   NULL);
    }

    // the thread byte is widened before the accessor chain: the exe
    // zero-extends it (xor ecx,ecx; mov cl,[0x851873] at 0x536F83) so the
    // pushed dword is exactly 0, while a bare BYTE static read lets MSVC
    // reuse the live ecx (the game pointer) and push garbage upper bits
    DWORD nThreadType = CGameObjectArray::THREAD_ASYNCH;
    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
        static_cast<BYTE>(nThreadType),
        NULL,
        INFINITE);
    if (rc == CGameObjectArray::SUCCESS) {
        delete this;
    }

    return FALSE;
}

// 0x536FC0
// TRUE when the target is immune to this projectile: the projectile type is
// on the target's projectile-immunity list, or m_nSpellLevel (when it is 8
// or less) indexes a set slot of the spell-level immunity table (the table
// CGameEffectImmunityToSpellLevel writes).
BOOL CProjectile::IsTargetImmune(CGameSprite* pSprite)
{
    if (pSprite->GetDerivedStats()->m_cImmunitiesProjectile.OnList(m_projectileType) == 0
        && ((m_nSpellLevel & 0xFF) > 8
            || pSprite->GetDerivedStats()->m_cImmunitiesSpellLevel.m_levels[m_nSpellLevel & 0xFF] == 0)) {
        return FALSE;
    }

    return TRUE;
}

// 0x52A640
void CProjectile::GetSourcePosition(LONG nObjectId, CPoint& pt, BOOLEAN bLaunchOffset)
{
    CGameObject* pObject;

    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(nObjectId,
        CGameObjectArray::THREAD_ASYNCH,
        &pObject,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    switch (pObject->GetObjectType()) {
    case 0x00:
    case 0x01:
    case 0x10:
    case 0x20:
    case 0x30:
    case 0x31:
    case 0x40:
    case 0x50:
        pt = pObject->GetPos();
        break;
    case 0x11:
        pt = static_cast<CGameContainer*>(pObject)->m_posTrapOrigin;
        break;
    case 0x21:
        pt.x = static_cast<CGameDoor*>(pObject)->m_posXTrapOrigin;
        pt.y = static_cast<CGameDoor*>(pObject)->m_posYTrapOrigin;
        break;
    case 0x41:
        pt = static_cast<CGameTrigger*>(pObject)->m_posTrapOrigin;
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\CProjectile.cpp
        // __LINE__: 3590
        UTIL_ASSERT(FALSE);
        break;
    }

    if (bLaunchOffset && pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);
        SHORT nOffset;

        switch (pSprite->m_nDirection) {
        case 0:
        case 1:
            pt.y += pSprite->GetAnimation()->GetEllipseRect().bottom >> 1;
            break;
        case 2:
        case 3:
            nOffset = GetLaunchOffset(pSprite);
            pt.x += nOffset * -2;
            pt.y += nOffset * 2;
            break;
        case 4:
        case 5:
            pt.x += pSprite->GetAnimation()->GetEllipseRect().right * -2;
            pt.y += 1;
            break;
        case 6:
        case 7:
            nOffset = GetLaunchOffset(pSprite);
            pt.x += nOffset * -2;
            pt.y += nOffset * -2;
            break;
        case 8:
        case 9:
            pt.y += pSprite->GetAnimation()->GetEllipseRect().bottom * -2;
            break;
        case 10:
        case 11:
            nOffset = GetLaunchOffset(pSprite);
            pt.x += nOffset * 2;
            pt.y += nOffset * -2;
            break;
        case 12:
        case 13:
            pt.x += pSprite->GetAnimation()->GetEllipseRect().right * 2;
            pt.y += 1;
            break;
        case 14:
        case 15:
            nOffset = GetLaunchOffset(pSprite);
            pt.x += nOffset * 2;
            pt.y += nOffset * 2;
            break;
        default:
            // __FILE__: C:\Projects\Icewind2\src\Baldur\CProjectile.cpp
            // __LINE__: 3664
            UTIL_ASSERT(FALSE);
            break;
        }
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nObjectId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// NOTE: Inlined in GetSourcePosition (0x52A79A-0x52A889): the distance to
// the sprite's ellipse along a diagonal, from its two radii. The products
// are 16-bit, as in the original.
SHORT CProjectile::GetLaunchOffset(CGameSprite* pSprite)
{
    const CRect& rEllipse = pSprite->GetAnimation()->GetEllipseRect();
    SHORT a = static_cast<SHORT>(static_cast<SHORT>(rEllipse.right) * static_cast<SHORT>(rEllipse.right));
    SHORT b = static_cast<SHORT>(static_cast<SHORT>(rEllipse.bottom) * static_cast<SHORT>(rEllipse.bottom));

    // DEVIATION: Without an ellipse the original divides by zero (0x52A864).
    if (a + b == 0) {
        return 0;
    }

    LONG nProduct = (a * b) / (b + a);
    return static_cast<SHORT>(static_cast<LONG>(sqrt(static_cast<double>(nProduct))));
}

// 0x52A4E0
void CProjectile::PlaySound(CResRef resRef, BOOL loop, BOOL fireAndForget)
{
    m_sound.Stop();
    if (resRef != "") {
        m_sound.SetResRef(resRef, TRUE, TRUE);
        if (loop) {
            m_sound.SetLoopingFlag(TRUE);
        }
        if (fireAndForget) {
            m_sound.SetFireForget(TRUE);
        }
        m_sound.SetChannel(15, reinterpret_cast<DWORD_PTR>(m_pArea));
        m_sound.Play(m_pos.x, m_pos.y, 0, FALSE);
    }
}

// 0x78E730
void CProjectile::CallBack()
{
}

// -----------------------------------------------------------------------------

// 0x530790
CProjectile84D8B8::CProjectile84D8B8()
{
    // NOTE: The exe has the base CProjectile constructor (0x529490) inlined
    // here whole, then stamps vtable 0x84D8B8; the implicit base construction
    // already performs these stores, so the re-statement below mirrors the
    // exe's instruction stream rather than adding state. It is the fork's
    // constructor body completed with the four stores its class model puts on
    // CProjectileTravelling instead (m_driftDecay, field_E6,
    // m_bTrackTargetHeight, m_bSparkle).
    m_nSpellLevel = 0;
    m_projectileType = 0;
    m_speed = 0;
    m_sourceId = 0;
    m_targetId = 0;
    m_nSparkleColour = 0;
    m_driftDecay = 0;
    field_E6 = 0;
    m_pArea = NULL;
    m_nStartHeight = 0;
    m_nCurrentHeight = 0;
    m_nStartDistance = 0;
    field_17C = 0;
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_bHasHeight = FALSE;
    m_bTrackTargetHeight = FALSE;
    m_bSparkle = FALSE;
    m_fireSoundRef = "";
    m_loopFireSound = FALSE;
    m_arrivalSoundRef = "";
    m_loopArrivalSound = FALSE;
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x5295D0
void CProjectileBAM::SetVidCell(CResRef resRef)
{
    if (m_animation != NULL) {
        delete m_animation;
    }
    m_animation = new CVidCell(resRef, FALSE);
}

// 0x529660
// (the exe takes the CString its caller built from the literal; ours takes
// the name directly) — points the alternate palette bitmap (field_1E2) at
// the named resource, clears its double-size flag, and arms it (field_29C)
// as the palette Render swaps in for the cell. The exe's empty-name arm
// returns before the CResRef and the two tail stores; every caller passes
// a literal.
void CProjectileBAM::SetAltPalette(const char* sName)
{
    if (sName == NULL || sName[0] == '\0') {
        return;
    }
    field_1E2.SetResRef(CResRef(sName), TRUE, TRUE);
    field_1E2.m_bDoubleSize = FALSE;
    field_29C = 1;
}

// 0x5297B0
CProjectileSparkleExplosion::CProjectileSparkleExplosion(CResRef resRef)
    : CProjectileExploding(resRef)
{
}

// 0x529950
void CProjectile84D8B8::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    m_targetId = target;
    m_sourceId = source;
    m_pArea = pArea;
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;

    OnArrival();

    // NOTE: OnArrival's Delete fails (the projectile was never added to the
    // object array), so the projectile deletes itself here.
    delete this;
}

// 0x529CE0
CProjectile84DAD4::CProjectile84DAD4()
{
    // NOTE: The exe has the base CProjectile constructor (0x529490) inlined
    // here whole, stamping the base vtable 0x84D7B8 mid-construction
    // (0x529D75) before installing 0x84DAD4 (0x529E0E); the implicit base
    // construction already performs these stores, so the re-statement below
    // mirrors the exe's instruction stream rather than adding state. The
    // member-store sequence is identical to sibling 0x530790 (verified
    // store-for-store; only the final vtable stamp differs).
    m_nSpellLevel = 0;
    m_projectileType = 0;
    m_speed = 0;
    m_sourceId = 0;
    m_targetId = 0;
    m_nSparkleColour = 0;
    m_driftDecay = 0;
    field_E6 = 0;
    m_pArea = NULL;
    m_nStartHeight = 0;
    m_nCurrentHeight = 0;
    m_nStartDistance = 0;
    field_17C = 0;
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_bHasHeight = FALSE;
    m_bTrackTargetHeight = FALSE;
    m_bSparkle = FALSE;
    m_fireSoundRef = "";
    m_loopFireSound = FALSE;
    m_arrivalSoundRef = "";
    m_loopArrivalSound = FALSE;
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x52CA10
CProjectileSparkle::CProjectileSparkle(SHORT nPaletteType)
    : CProjectileBAM(CResRef("SPMAGMIS"))
{
    m_shadow = NULL;
    field_1D8 = 0;
    field_1DA = 0;
    m_nDirection = 0;
    field_1DE = FALSE;
    field_29C = 0;
    m_bLimitedLifetime = FALSE;
    m_nLifetime = 0;

    m_animation->SequenceSet(0);

    m_speed = static_cast<SHORT>(m_speed << 1);
    field_1CA = 0xF;
    field_1CE = 0xB;
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1C6 = TRUE;
    field_1D2 = 0x80;
    field_1D4 = FALSE;
    m_fireSoundRef = "";
    field_E6 |= 8;

    if (nPaletteType != 0) {
        if (nPaletteType == CVidPalette::TYPE_RANGE) {
            m_palette.SetRange(0, 0x21, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
            m_animation->SetPalette(m_palette);
        } else {
            UTIL_ASSERT(FALSE);
        }
    }

    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x52CCE0
CProjectileExploding::CProjectileExploding(CResRef resRef)
    : CProjectileBAM(resRef)
    , m_targetType(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0)
{
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
    m_childProjectileType = 0x4E;
    m_strikesLeft = 1;
    m_nState = 0;
    m_lingerPeriod = 100;
    m_lingerCountdown = 0;
    m_targetType.Set(CAIObjectType::ANYONE);
    m_strikeRange = 0x100;
    m_preCheckRange = 0x100;
    m_bPreScan = 0;
    m_bBurstPending = 0;
    field_1BE = 0;
    m_bExplodeCell1Active = 0;
    m_bExplodeCell2Active = 0;
    m_bCheckNonSprites = 0;
    m_burstType = 0xFF;
}

// 0x52CE30
CProjectileExploding::~CProjectileExploding()
{
    // The listing teardown is entirely compiler-generated destruction,
    // so the body stays empty: the exe destroys 0x3D8 m_explodeCell2,
    // 0x2FA m_explodeCell1 and 0x2B4 m_targetType (member dtors in
    // reverse declaration order — ours does the same through the member
    // types), then the inlined base chain runs (vtable stamps 0x84D9C4 =
    // CProjectileBAM, 0x84D7B8 = CProjectile, 0x8486B0 = CGameObject —
    // including the heap m_animation/m_shadow deletes), which ours gets
    // from the ~CProjectileBAM chain. The scalar deleting half,
    // 0x52CE10, calls this and then operator-deletes when the flags bit
    // 0 is set.
}

// 0x52E230
CProjectileExplodingWeapon::CProjectileExplodingWeapon()
    : CProjectileExploding(CResRef("SPFIREBL"))
{
    m_animation->SequenceSet(0);
    m_palette.SetRange(0, 0x43, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);
    field_1CA = 0xF;
    field_1CE = 0xB;
    m_explodeColorRange = 0x43;
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1C6 = TRUE;
    field_1D2 = 0x80;
    field_1D4 = FALSE;
    field_1D8 = 0x10;
    m_speed = static_cast<SHORT>(static_cast<USHORT>(m_speed) << 1);
    m_fireSoundRef = "";
    memset(m_trailColorRanges, 0x41, sizeof(m_trailColorRanges));
    m_trailTick = 0;
    // The base ctor already stored 0x4E; the exe stores it again.
    m_childProjectileType = 0x4E;
}

// 0x52E940
//
// The weapon missile's burst: the fireball (CGameObject85BFE8) with its
// colour ranges set from the leaf's own explosion colour range — the strike
// range around, expanding at half the flight speed, destroyed by the first
// wall it meets, no duration of its own.
void CProjectileExplodingWeapon::Explode()
{
    BYTE colorRangeValues[7];
    memset(colorRangeValues, m_explodeColorRange, sizeof(colorRangeValues));
    new CGameObject85BFE8(0, colorRangeValues, m_pArea, m_pos, m_strikeRange,
        static_cast<BYTE>(m_speed) >> 1, 1, 0);
}

// 0x52E9F0
//
// The flame missile: builds the "SPFLMARR" exploding base, then configures
// it like its plain sibling CProjectileSPFLMARR — first animation sequence,
// a two-range palette recolour (0x43/0x39, ranges 0 and 2) from the game
// master bitmap, an untinted unmirrored 16-direction cell at 3x the base
// velocity, an empty fire-sound resref, and the default 'A' trail colour
// ranges.
CProjectileExplodingFlame::CProjectileExplodingFlame()
    : CProjectileExploding(CResRef("SPFLMARR"))
{
    m_animation->SequenceSet(0);

    m_palette.SetRange(0, 0x43, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_palette.SetRange(2, 0x39, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);

    m_speed = static_cast<SHORT>(m_speed * 3);
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 0x10;
    m_fireSoundRef = "";
    memset(m_trailColorRanges, 0x41, sizeof(m_trailColorRanges));
    m_trailTick = 0;
    // The base ctor already stored 0x4E; the exe stores it again.
    m_childProjectileType = 0x4E;
}

// 0x52F1C0
//
// The flame missile's burst: the same fireball with the colour ranges
// hardwired to 0x43.
void CProjectileExplodingFlame::Explode()
{
    BYTE colorRangeValues[7];
    memset(colorRangeValues, 0x43, sizeof(colorRangeValues));
    new CGameObject85BFE8(0, colorRangeValues, m_pArea, m_pos, m_strikeRange,
        static_cast<BYTE>(m_speed) >> 1, 1, 0);
}

// 0x52F260
//
// The skull trap and glyph carrier. Exe store order: the exploding base
// (the missile ref); the nil CString sentinel into +0x4B4 (the m_explodeSound
// member's default construction here); the burst BAM as a new non-double-sized
// shadow cell, sequence 0 on it and on the animation; the doubled-speed read
// (kept a single expression at its later store — nothing between reads it);
// the empty fire sound; the mirror trio cleared; field_1D4=TRUE and
// field_1D8=1; the doubled speed; the type; the child-type re-store; one
// strike; the 100-tick linger; the pre-scan; then the two explosion cells,
// each through CVidCell::SetResRef with its active flag set to whether the
// ref was non-empty.
CProjectileSkullTrap::CProjectileSkullTrap(const CResRef& cMissileRef,
    const CResRef& cExplodeRef, SHORT nType)
    : CProjectileExploding(cMissileRef)
{
    m_shadow = new CVidCell(cExplodeRef, FALSE);
    m_shadow->SequenceSet(0);
    m_animation->SequenceSet(0);
    m_fireSoundRef = "";
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = TRUE;
    field_1D8 = 1;
    m_speed = static_cast<SHORT>(static_cast<USHORT>(m_speed) << 1);
    m_nType = nType;
    // The base ctor already stored 0x4E; the exe stores it again.
    m_childProjectileType = 0x4E;
    m_strikesLeft = 1;
    m_lingerPeriod = 100;
    m_bPreScan = 1;
    m_explodeCell1.SetResRef(cMissileRef, FALSE, TRUE, TRUE);
    m_bExplodeCell1Active = (cMissileRef != "");
    m_explodeCell2.SetResRef(cExplodeRef, FALSE, TRUE, TRUE);
    m_bExplodeCell2Active = (cExplodeRef != "");
}

// 0x52F760
//
// The skull trap's burst: the ShSkull sound (the CString the ctor and the
// decoder store at +0x4B4) fire-and-forget on channel 14, then the bone chunk
// spray the shatter effect throws — one CGameChunk per count, sized by the
// trap's own child type, thrown sideways at up to 5 either way and upwards
// at one of three speeds, the chunk lifetime the shatter effect uses.
void CProjectileSkullTrap::Explode()
{
    CSound sound;
    CString sSound(""); // re-lint: disable RE002 (char-based CString in this tree; no _T in the tree)
    // NOTE: the exe passes a stack buffer it never writes here.
    BYTE colorRangeValues[7];

    sound.SetResRef(CResRef(m_explodeSound), TRUE, TRUE);
    sound.SetFireForget(TRUE);
    sound.SetChannel(14, reinterpret_cast<DWORD_PTR>(m_pArea));
    sound.Play(m_pos.x, m_pos.y, 0, FALSE);

    BYTE nChunks = static_cast<BYTE>(rand() % 16 + 10);
    while (nChunks != 0) {
        // The exe's VC6 compiles `new CGameChunk(...)` as operator new, a
        // NULL check that skips the whole body on failure, THEN the argument
        // expressions and the ctor call.  clang evaluates ctor arguments
        // before allocating, which would draw the three rands before the
        // new and even on allocation failure -- observable, so the exe's
        // order is spelled out (deterministic rand draws, exe 0x52f8df..
        // 0x52f91b).
        CGameChunk* pChunk = static_cast<CGameChunk*>(::operator new(sizeof(CGameChunk)));
        if (pChunk != NULL) {
            LONG nPosZDelta = rand() % 3 * 3 + 3; // the exe draws this one first
            CPoint ptVelocity;
            ptVelocity.y = rand() % 11 - 5; // …then y…
            ptVelocity.x = rand() % 11 - 5; // …then x
            ::new (static_cast<void*>(pChunk))
                CGameChunk(m_nType, colorRangeValues, sSound, m_pArea, m_pos,
                    ptVelocity, -m_posZ, nPosZDelta, (CHUNK_DURATION + 1) << 2,
                    CHUNK_DURATION + 1);
        }
        nChunks--;
    }
}

// 0x529A90
CProjectile84DA4C::CProjectile84DA4C(CResRef resRef)
    : CProjectileBAM(resRef)
{
}

// 0x536D40
void CProjectile84DA4C::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    m_animation->FrameAdvance();

    if (m_posZ <= m_speed) {
        OnArrival();
        return;
    }

    if (m_targetId != CGameObjectArray::INVALID_INDEX) {
        LONG nTargetId = m_targetId;

        CGameObject* pTarget;
        BYTE rc = pGame->GetObjectArray()->GetShare(nTargetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            RemoveSelf();
            return;
        }

        if (m_pArea != pTarget->GetArea()) {
            RemoveSelf();
            pGame->GetObjectArray()->ReleaseShare(nTargetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            return;
        }

        m_pos = pTarget->GetPos();
        m_posZ -= m_speed;

        pGame->GetObjectArray()->ReleaseShare(nTargetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        m_posZ -= m_speed;
    }

    if (m_bSparkle) {
        CGameObject84D624* pSparkle = new CGameObject84D624(m_nSparkleColour,
            CGameObject84D624::TYPE_SPARKLE,
            CGameObject84D624::EXPLOSION_PUFFS);
        pSparkle->AddToArea(m_pArea, m_pos, m_posZ, CGameObject::LIST_FRONT);
    }

    m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
}

// 0x5369A0
// It starts over the target, as high as the view is tall. NOTE: The original
// also works out a sprite target's FX rectangle and drops it.
void CProjectile84DA4C::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    (void)targetPos;
    (void)nHeight;
    (void)nType;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    m_pArea = pArea;
    m_sourceId = source;
    m_targetId = target;

    CGameObject* pTarget;
    BYTE rc = pGame->GetObjectArray()->GetShare(target,
        CGameObjectArray::THREAD_ASYNCH,
        &pTarget,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        // NOTE: The original leaks the projectile here, as the base does.
        return;
    }

    CPoint ptTarget = pTarget->GetPos();

    pGame->GetObjectArray()->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    // DEVIATION: The view without the camera zoom.
    LONG nViewHeight = m_pArea->m_cInfinity.GetPlainView().Height();

    rc = pGame->GetObjectArray()->Add(&m_id, this, INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        delete this;
        return;
    }

    CGameObject::AddToArea(pArea, ptTarget, nViewHeight, CGameObject::LIST_FRONT);
    PlaySound(m_fireSoundRef, m_loopFireSound, FALSE);

    m_posExactX = ptTarget.x << CParticle::RESOLUTION_INC;
    m_posExactY = ((ptTarget.y << CParticle::RESOLUTION_INC) * 4) / 3;
    m_targetPos = ptTarget;
    m_nDirection = 0;
}

// 0x52FC20
CProjectile84DE0C::CProjectile84DE0C(const char* szResRef)
    : CProjectileBAM(CResRef(szResRef))
{
    m_animation->SequenceSet(0);
    m_palette.SetRange(0, 0x43, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);
    field_1CA = 0xF;
    field_1CE = 0xB;
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1C6 = TRUE;
    field_1D2 = 0x80;
    field_1D4 = FALSE;
    field_1D8 = 0x10;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 3);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x52FE90
CProjectile84DE94::CProjectile84DE94()
    : CProjectileBAM(CResRef("SPLightB"))
{
    m_nBounces = CGameObjectArray::INVALID_INDEX;
}

// 0x530010
// The searing light launches one wall-rebounding bolt per call (the child
// ctor 0x57D390, type 207). The body then copies every effect of this shot
// into the child — each through the effect's own Copy vtable slot, stamped
// with the child's projectile type (still 0 on a fresh ctor: the exe reads
// [child+0x6E]) and appended to the child's effect list; this shot keeps
// its own list — hands m_nBounces (+0x2A0) to the child's +0x2B2, and
// launches the child with the source id in BOTH id slots (the original
// never reads the target argument), the same target point, height and type.
// The child's dispatch is its own slot 0x6C (0x57D700 in the exe, parked
// here; ours inherits CProjectileSingleTarget::Fire).
void CProjectile84DE94::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    (void)target;

    CProjectileReboundingBolt* pChild = new CProjectileReboundingBolt();

    POSITION pos = m_effectList.GetHeadPosition();
    while (pos != NULL) {
        CGameEffect* pEffect = m_effectList.GetNext(pos)->Copy();
        pEffect->m_projectileType = pChild->m_projectileType;
#ifdef IWD2R_IWD2EE
        IWD2EE_SEAM(0x530086, "IEex_Projectile_Patch.lua:85", iwd2ee::OnAddEffectToProjectile(pChild, pEffect));
#endif
        pChild->m_effectList.AddTail(pEffect);
    }

    pChild->m_nBounces = m_nBounces;
    pChild->Fire(pArea, source, source, targetPos, nHeight, nType);
}

// 0x531360
CProjectileBolt::CProjectileBolt()
    : CProjectileBAM(CResRef("BOLT"))
{
    m_animation->SequenceSet(0);
    field_1BE = TRUE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 5);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x531570
CProjectileBoulder::CProjectileBoulder()
    : CProjectileBAM(CResRef("BOULDER"))
{
    m_animation->SequenceSet(0);
    field_1BE = TRUE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 3 / 2);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x531790
CProjectileDart::CProjectileDart()
    : CProjectileBAM(CResRef("DART"))
{
    m_animation->SequenceSet(0);
    field_1BE = TRUE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 3);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x5319A0
CProjectileSlingStone::CProjectileSlingStone()
    : CProjectileBAM(CResRef("MAGICSTN"))
{
    m_animation->SequenceSet(0);
    m_palette.SetRange(0, 27, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);
    field_1BE = TRUE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 1;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 5);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x531BE0
CProjectileAxe::CProjectileAxe()
    : CProjectileBAM(CResRef("AXE"))
{
    m_animation->SequenceSet(0);
    field_1BE = TRUE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 2);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x531DF0
CProjectileSpear::CProjectileSpear()
    : CProjectileBAM(CResRef("SPEAR"))
{
    m_animation->SequenceSet(0);
    field_1BE = TRUE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 2);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x532260
CProjectileAcidBlob::CProjectileAcidBlob()
    : CProjectileBAM(CResRef("ACIDBLOB"))
{
    m_animation->SequenceSet(0);
    m_palette.SetRange(0, 73, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);
    field_1BE = TRUE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x5324A0
CProjectileArrow::CProjectileArrow()
    : CProjectileBAM(CResRef("ARARROW"))
{
    m_animation->SequenceSet(0);
    m_palette.SetRange(5, 0x1B, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_palette.SetRange(4, 0x17, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_palette.SetRange(2, 0x2E, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);
    field_1BE = TRUE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 5);
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x532720
CProjectileSPFLMARR::CProjectileSPFLMARR()
    : CProjectileBAM(CResRef("SPFLMARR"))
{
    m_animation->SequenceSet(0);
    m_palette.SetRange(0, 0x43, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_palette.SetRange(1, 0x2E, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
    m_animation->SetPalette(m_palette);
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1C6 = FALSE;
    field_1D4 = FALSE;
    field_1D8 = 16;
    m_fireSoundRef = "";
    m_speed = static_cast<SHORT>(m_speed * 5);
    m_trailTick = 0;
    memset(m_trailColorRanges, 0x41, sizeof(m_trailColorRanges));
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x533DE0
void CProjectileFollowUp::CallBack()
{
    m_ready = TRUE;
}

// 0x534600
CProjectileMAGMISS::CProjectileMAGMISS(SHORT count, USHORT /*unused*/)
    : CProjectileFollowUp(0x16, CResRef("MAGMISS"), count, 300, TRUE, CAIObjectType::ANYONE)
{
    field_1CA = 10;
    field_1CE = 7;
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1C6 = TRUE;
    field_1D2 = 0x80;
    field_1D4 = FALSE;
    field_1D8 = 1;
    m_fireSoundRef = "";
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;

    CAIObjectType type;
    type.m_nEnemyAlly = CAIObjectType::EA_NOTGOOD;
    m_targetType.Set(type);
    m_checkLOS = TRUE;
}

// 0x56F1F0
//
// The exe's body is the compiler-generated member destruction — the set,
// the two CSounds, the three explosion strings (third to first), the
// target-hits map, the two embedded CVidCells, the target filter's CString,
// then the CProjectileSingleTarget dtor (0x5783E0). Ours is the empty
// braces the compiler emits the same destruction from.
CProjectileArea::~CProjectileArea()
{
}

// 0x56FDC0
//
// The second explosion's description: the base (two empty strings and the
// visual effect), then the animation-mode byte clear and the field_2E
// sentinel INT_MAX (the fork names them m_animMode and m_maxMovingSpawn —
// the cap on moving pieces the emission may still spawn).
CProjectileAreaExplosion2::CProjectileAreaExplosion2()
{
    field_2C = 0;
    field_2E = 0x7FFFFFFF;
}

// 0x56FE30
//
// The third explosion description's ctor: no burned points yet, the two
// chance bytes and the trailing flags clear, a 250 density base, a 6-tick
// emission period and a 30 density-ramp divisor. (The exe also stores
// uninitialized stack bytes into the two string flags at +0x00/+0x10 — a
// VC6 artifact our default-constructed string members cover; our
// CProjectileArea ctor at 0x56EDD0 stores these same values again after the
// member ctor has run, so the net construction is unchanged.)
CProjectileAreaExplosion3::CProjectileAreaExplosion3()
{
    m_pPoints = NULL;
    field_30 = 0;
    field_34 = 0;
    field_35 = 0;
    field_36 = 0;
    field_38 = 250;
    field_3C = 6;
    field_40 = 30;
    field_44 = 0;
}

// 0x571170
CProjectileAcidStorm::CProjectileAcidStorm()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "AStormX";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion3.m_animation = "AStormA";
    m_explosion3.m_sound = "ARE_M04";
    m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion3.field_35 = TRUE;
    m_explosion3.field_36 = TRUE;
    m_nTriggerInterval = 10;
    m_nTriggerCountdown = 0;
    m_nHitModulus = 10000;
    m_nDuration = 45;
    field_1D8 = 1;
    m_nRadius = 200;
}

// 0x571930
CProjectileCircleOfDeath::CProjectileCircleOfDeath()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "DSpellX";
    m_explosion1.m_sound = "EFF_M42";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_nTriggerInterval = 10000;
    m_nTriggerCountdown = 0;
    m_nHitModulus = 10;
    m_nDuration = 45;
    m_nRadius = 300;
}

// 0x572830
CProjectileHoldAnimal::CProjectileHoldAnimal()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "EnchanX";
    m_explosion1.m_sound = "ARE_M21";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_nTriggerInterval = 10000;
    m_nTriggerCountdown = 0;
    m_nHitModulus = 10;
    m_nDuration = 45;
    m_nRadius = 200;
}

// 0x572B30
CProjectileHoldMonster::CProjectileHoldMonster()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "EnchanX";
    m_explosion1.m_sound = "ARE_M21";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_nTriggerInterval = 10000;
    m_nTriggerCountdown = 0;
    m_nHitModulus = 10;
    m_nDuration = 45;
    m_nRadius = 200;
}

// 0x573160
CProjectileHaltUndead::CProjectileHaltUndead()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "EnchanX";
    m_explosion1.m_sound = "ARE_M21";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_nTriggerInterval = 10000;
    m_nTriggerCountdown = 0;
    m_nHitModulus = 10;
    m_nDuration = 45;
    m_nRadius = 150;
}

// 0x573460
CProjectileIceStorm::CProjectileIceStorm()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "IStormX";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion3.m_animation = "IStormA";
    m_explosion3.m_sound = "ARE_M04";
    m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion3.field_34 = TRUE;
    m_explosion3.field_35 = TRUE;
    m_nTriggerInterval = 10;
    m_nTriggerCountdown = 0;
    m_nHitModulus = 10000;
    m_nDuration = 100;
    field_1D8 = 1;
    m_nRadius = 200;
}

// 0x573600
CProjectileFieryCloud::CProjectileFieryCloud()
    : CProjectileArea(0x100)
{
    field_65E = 0;
    m_explosion1.m_animation = "ICloudX";
    m_explosion1.m_sound = "EFF_M40";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion2.m_animation = "ICloudR";
    m_explosion2.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion2.field_2C = TRUE;
    m_explosion2.field_2E = 13;
    m_explosion3.m_animation = "ICloudA";
    m_explosion3.m_sound = "ARE_M05";
    m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion3.field_34 = TRUE;
    m_explosion3.field_35 = TRUE;
    m_explosion3.field_38 = 1500;
    m_explosion3.field_44 = TRUE;
    m_nDuration = 1050;
    field_1D8 = 1;
    m_nRadius = 100;
}

// 0x5737F0
// Until it bursts it is any area projectile. Then the cloud burns by its own
// clock, not the base's trigger: every 100 ticks (not at once) it plays
// ARE_M05a and strikes everyone within its radius and in line of sight.
void CProjectileFieryCloud::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (!m_bExploded) {
        CProjectileArea::AIUpdate();
        return;
    }

    if (m_bAnimation1) {
        m_animation1.FrameAdvance();
    }

    if (m_bAnimation2) {
        m_animation2.FrameAdvance();
    }

    if (field_65E != 0 && static_cast<LONG>(field_65E) % 100 == 0) {
        PlaySound(CResRef("ARE_M05a"), FALSE, TRUE);

        CTypedPtrList<CPtrList, LONG*> targets(10);
        m_pArea->GetAllInRange(m_posVertList, m_pos, m_targetType, m_nRadius, m_terrainTable, targets, TRUE, m_bCheckForNonSprites);
        m_pArea->GetAllInRangeBack(m_pos, m_targetType, m_nRadius, m_terrainTable, targets, TRUE, FALSE, m_bCheckForNonSprites);

        POSITION pos = targets.GetHeadPosition();
        while (pos != NULL) {
            CreateSecondary(static_cast<LONG>(reinterpret_cast<INT_PTR>(targets.GetNext(pos))));
        }
    }

    field_65E++;
    if (--m_nDuration <= 0) {
        RemoveSelf();
    }
}

// 0x573AF0
CProjectileInsectPlague::CProjectileInsectPlague()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "IPlaguX";
    m_explosion1.m_sound = "RNG_P01";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion2.m_animation = "IPlaguR";
    m_explosion2.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion2.field_2C = TRUE;
    m_explosion2.field_2E = 13;
    m_explosion3.m_animation = "IPlaguA";
    m_explosion3.m_sound = "ARE_P02";
    m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_nTriggerInterval = 10;
    m_nHitModulus = 10;
    m_explosion3.field_34 = TRUE;
    m_explosion3.field_35 = TRUE;
    m_nTriggerCountdown = 0;
    m_nDuration = 1500;
    field_1D8 = 1;
    m_nRadius = 250;
}

// 0x573CC0
CProjectileCorrosiveFog::CProjectileCorrosiveFog()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "DFogX";
    m_explosion1.m_sound = "RNG_M01";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion2.m_animation = "DFogR";
    m_explosion2.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion2.field_2C = TRUE;
    m_explosion2.field_2E = 26;
    m_explosion3.m_animation = "DFogA";
    m_explosion3.m_sound = "ARE_M02";
    m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_nTriggerInterval = 10;
    m_nHitModulus = 10;
    m_explosion3.field_34 = TRUE;
    m_explosion3.field_35 = TRUE;
    m_explosion3.field_38 = 500;
    m_nTriggerCountdown = 0;
    m_nDuration = 2000;
    field_1D8 = 1;
    m_nRadius = 250;
}

// 0x573E90
CProjectilePowerWordKill::CProjectilePowerWordKill()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "PWKillX";
    m_explosion1.m_sound = "EFF_M39";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_nTriggerInterval = 10000;
    m_nTriggerCountdown = 0;
    m_nHitModulus = 10;
    m_nDuration = 45;
    m_nRadius = 150;
}

// 0x574140
CProjectileProduceFire::CProjectileProduceFire()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "PFireX";
    m_explosion1.m_sound = "EFF_P45";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion3.m_animation = "PFireA";
    m_explosion3.m_sound = "ARE_P03";
    m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion3.field_34 = TRUE;
    m_explosion3.field_35 = TRUE;
    m_explosion3.field_38 = 750;
    m_nTriggerInterval = 10;
    m_nTriggerCountdown = 0;
    m_nHitModulus = 10000;
    m_nDuration = 100;
    field_1D8 = 1;
    m_nRadius = 60;
}

// 0x5745E0
CProjectileSnowballSwarm::CProjectileSnowballSwarm()
    : CProjectileArea(0x100)
{
    // NOTE: Inlined: the travel animation of a name that is not empty.
    const char* szTravel = "SSSwarT";
    if (strlen(szTravel) != 0) {
        field_1DE = TRUE;
        SetTravelAnimation(CResRef(szTravel));
        m_bTravels = TRUE;
    } else {
        field_1DE = FALSE;
        m_bTravels = FALSE;
    }

    m_fireSoundRef = "TRA_18";
    m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion1.m_animation = "SSSwarX";
    m_explosion1.m_sound = "RNG_M02";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion2.m_animation = "SSSwarR";
    m_explosion2.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion2.field_2C = TRUE;
    m_explosion2.field_2E = 26;
    m_speed <<= 1;
    m_nTriggerCountdown = 0;
    m_nTriggerInterval = 10000;
    m_nHitModulus = 10;
    m_nDuration = 45;
    field_1D8 = 16;
    m_nRadius = 250;
}

// 0x574D50
CProjectileArea85024C::CProjectileArea85024C()
    : CProjectileArea(0x100)
{
    m_nTriggerInterval = 10;
    m_nHitModulus = 10;
    m_nTriggerCountdown = 0;
    m_nDuration = 325;
    m_nRadius = 150;
}

// 0x574DA0
// Vtable slot 0x70 of 0x85024C: the carrier itself never shows — on arrival
// it builds the sunray spell hit directly (the same shape CProjectileSpellHit
// spells for spell-hit case 57) and fires it at its own position with no
// height and no type, then chains to the family teardown.
void CProjectileArea85024C::OnArrival()
{
    CProjectileSunray* pSunray = new CProjectileSunray(CString("SunrayX"), CString(""), 0xFF, TRUE, FALSE, 325);
    pSunray->Fire(m_pArea, m_sourceId, m_targetId, m_pos, 0, 0);
    CProjectileArea::OnArrival();
}

// 0x575090
CProjectileArea850384::CProjectileArea850384()
    : CProjectileArea(0x100)
{
    m_nTicks = 0;
    m_nRadius = 250;
}

// 0x5752E0
// Vtable slot 0x0C of 0x850384: the aura's own update. It is frozen under
// Time Stop unless this projectile itself is the caster (the original
// compares the caster against the projectile's id, not the source sprite's).
// On its first tick and every hundredth after it re-shares its source,
// re-centres on it and strikes every sprite the dual gather finds that it
// has not struck yet — one secondary each; a round whose source share
// fails returns at once. The every-tick tail then keeps the source
// discipline: gone or dead source, RemoveSelf.
void CProjectileArea850384::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();

    // Time Stop: frozen unless this projectile is the caster.
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    // NOTE: The exe loads the source id into edi before either RemoveSelf
    // too (0x5753CA, 0x5755FB): reading it once, here, is the same.
    const LONG nSourceId = m_sourceId;

    if (++m_nTicks % 100 == 1) {
        CTypedPtrList<CPtrList, LONG*> inRange(10);

        CGameObject* pSource;
        BYTE rc = pGame->GetObjectArray()->GetShare(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            &pSource,
            INFINITE);
        if (rc == CGameObjectArray::SUCCESS) {
            m_pos = pSource->GetPos();

            CGameSprite* pSprite = NULL;
            if (pSource->GetObjectType() == CGameObject::TYPE_SPRITE) {
                pSprite = static_cast<CGameSprite*>(pSource);
            }

            // NOTE: The original passes the possibly-NULL sprite straight
            // through to IsDead (0x5753B1).
            if (IcewindMisc::IsDead(pSprite) == TRUE) {
                RemoveSelf();
                pGame->GetObjectArray()->ReleaseShare(nSourceId,
                    CGameObjectArray::THREAD_ASYNCH,
                    INFINITE);
                return;
            }

            m_pArea->GetAllInRange(m_posVertList,
                m_pos,
                m_targetType,
                m_nRadius,
                m_terrainTable,
                inRange,
                TRUE,
                m_bCheckForNonSprites);
            m_pArea->GetAllInRangeBack(m_pos,
                m_targetType,
                m_nRadius,
                m_terrainTable,
                inRange,
                TRUE,
                FALSE,
                m_bCheckForNonSprites);

            POSITION pos = inRange.GetHeadPosition();
            while (pos != NULL) {
                LONG nId = static_cast<LONG>(reinterpret_cast<INT_PTR>(inRange.GetNext(pos)));

                if (nId == m_sourceId) {
                    continue;
                }

                CGameObject* pObject;
                rc = pGame->GetObjectArray()->GetShare(nId,
                    CGameObjectArray::THREAD_ASYNCH,
                    &pObject,
                    INFINITE);
                if (rc != CGameObjectArray::SUCCESS) {
                    // NOTE: One failed share drops the whole round
                    // (0x57562B) — release the source and bail, not skip.
                    pGame->GetObjectArray()->ReleaseShare(nSourceId,
                        CGameObjectArray::THREAD_ASYNCH,
                        INFINITE);
                    return;
                }

                if (pObject->GetObjectType() == CGameObject::TYPE_SPRITE) {
                    // NOTE: The original releases the target's share
                    // before the set probe and the secondary (0x57553D).
                    pGame->GetObjectArray()->ReleaseShare(nId,
                        CGameObjectArray::THREAD_ASYNCH,
                        INFINITE);
                    if (m_struckTargets.insert(nId).second) {
                        CreateSecondary(nId);
                    }
                } else {
                    pGame->GetObjectArray()->ReleaseShare(nId,
                        CGameObjectArray::THREAD_ASYNCH,
                        INFINITE);
                }
            }

            pGame->GetObjectArray()->ReleaseShare(nSourceId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        } else {
            // NOTE: A round whose source share fails ends the update here
            // (0x57538E -> 0x5753F3): no second share and no RemoveSelf on
            // this tick.
            return;
        }
    }

    // The every-tick tail: gone or dead source, RemoveSelf.
    CGameObject* pSource;
    BYTE rc = pGame->GetObjectArray()->GetShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        &pSource,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        // NOTE: RemoveSelf — and the original still releases the source
        // share below even though this GetShare never took one (0x575675).
        RemoveSelf();
    } else if (pSource->GetObjectType() == CGameObject::TYPE_SPRITE
        && IcewindMisc::IsDead(static_cast<CGameSprite*>(pSource)) == TRUE) {
        RemoveSelf();
    }

    pGame->GetObjectArray()->ReleaseShare(nSourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// 0x5756C0
CProjectilePortalAnimFlip::CProjectilePortalAnimFlip()
    : CProjectileArea(0x7D0)
{
    m_targetType.Set(CAIObjectType::NOT_SPRITE);
}

// 0x575720
// The portal's one update after it lands: each static object 1105MS1 within
// 2000 swaps its open and closed cells (sequences 0-3 with 4-7), five gate
// hits (spell-hit type 0x47) play at fixed points, and it is done.
void CProjectilePortalAnimFlip::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (!m_bExploded && !m_bTravels) {
        m_pos = m_targetPos;
        OnArrival();
        return;
    }

    CTypedPtrList<CPtrList, LONG*> targets(10);
    m_pArea->GetAllInRange(m_posVertList, m_pos, m_targetType, m_nRadius, m_terrainTable, targets, FALSE, TRUE);
    m_pArea->GetAllInRangeBack(m_pos, m_targetType, m_nRadius, m_terrainTable, targets, FALSE, FALSE, TRUE);

    POSITION pos = targets.GetHeadPosition();
    while (pos != NULL) {
        LONG nId = static_cast<LONG>(reinterpret_cast<INT_PTR>(targets.GetNext(pos)));

        CGameObject* pObject;
        BYTE rc = pGame->GetObjectArray()->GetShare(nId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            return;
        }

        if (pObject->GetObjectType() == CGameObject::TYPE_STATIC) {
            CVidCell& vidCell = static_cast<CGameStatic*>(pObject)->m_vidCell;
            if (strcmp(vidCell.cResRef.GetResRefStr(), "1105MS1") == 0) {
                WORD nSequence = static_cast<WORD>(vidCell.m_nCurrentSequence);
                if (nSequence <= 7) {
                    vidCell.SequenceSet(static_cast<SHORT>((nSequence + 4) % 8));
                } else {
                    // __FILE__: C:\Projects\Icewind2\src\Baldur\IcewindCProjectileArea.cpp
                    // __LINE__: 2939
                    UTIL_ASSERT(FALSE);
                }
            }
        }

        pGame->GetObjectArray()->ReleaseShare(nId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    static const POINT aGates[5] = { { 0x240, 0x140 }, { 0x25F, 0x15F }, { 0x229, 0x155 }, { 0x21F, 0x12C }, { 0x269, 0x127 } };
    for (INT nGate = 0; nGate < 5; nGate++) {
        CPoint ptGate(aGates[nGate].x, aGates[nGate].y);

        CProjectile* pProjectile = CProjectile::DecodeSpellHitProjectile(0x47, NULL, FALSE);
        CMessage* pMessage = new CMessageFireProjectile(0x1047, m_id, ptGate, 0, m_id, m_id, 0);
        g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, FALSE);
        pProjectile->Fire(CGameObject::m_pArea, m_id, m_id, ptGate, 0, 0);
    }

    RemoveSelf();
}

// 0x575B90
CProjectileTremor::CProjectileTremor()
    : CProjectileArea(0x100)
{
    m_explosion1.m_sound = "ARE_P27";
    m_nRadius = 0x15E;
}

// 0x575C90
void CProjectileTremor::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    SendScreenShakeMessage(source);
    CProjectileArea::Fire(pArea, source, target, targetPos, nHeight, nType);
}

// 0x576080
CProjectileArea8507C8::CProjectileArea8507C8()
    : CProjectileArea(0x100)
{
    m_nRadius = 450;
}

// The 0x8507C8 slot-0 copy of the family-wide folded empty dtor (0x5768A0,
// anchored on the Acid Fog row below): the class adds no members of its
// own, so ours is the empty braces that chain to
// CProjectileArea::~CProjectileArea.
CProjectileArea8507C8::~CProjectileArea8507C8()
{
}

// 0x5760B0
// Vtable slot 0x0C of 0x8507C8: the whole life of the one-shot strike.
// Unlike the family it does not check Time Stop and does not chain to the
// base update — it gathers, applies and removes itself at once.
void CProjectileArea8507C8::AIUpdate()
{
    std::list<LONG> targets = GetTargets();
    ApplyToTargets(targets);
    RemoveSelf();
}

// 0x576150
// Vtable slot 0x6C of 0x8507C8: the landing. The effect list and the
// travel delta block of the base Fire are gone — this carrier exists only
// to stand somewhere (the source's position, line of sight resolved) and
// let the next update strike.
void CProjectileArea8507C8::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    (void)nHeight;
    (void)nType;

    if (pArea == NULL) {
        return;
    }

    m_sourceId = source;
    m_targetId = target;
    m_pArea = pArea;

    CGameObject* pSource;

    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            &pSource,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    CPoint origin;
    GetSourcePosition(m_sourceId, origin, TRUE);

    rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id, this, INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        LONG nSourceId = m_sourceId;
        delete this;

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nSourceId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    // DEVIATION: The original hands the area itself to DetermineHeight
    // (0x576250) as the sprite and stops on its first virtual call; the
    // shared pSource is fetched and never read. No spell in use has this
    // projectile.
    CGameObject::AddToArea(pArea,
        origin,
        DetermineHeight(static_cast<CGameSprite*>(pSource)),
        CGameObject::LIST_FRONT);
    PlaySound(m_fireSoundRef, m_loopFireSound, FALSE);

    m_posExactX = origin.x << CParticle::RESOLUTION_INC;
    m_posExactY = ((origin.y << CParticle::RESOLUTION_INC) * 4) / 3;
    m_targetPos.x = targetPos.x;
    m_pos.x = origin.x;
    m_pos.y = origin.y;
    m_targetPos.y = targetPos.y;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// 0x576310
// Vtable slot 0x90 of 0x8507C8: the base's dual find with the hit
// bookkeeping, but both gathers drop the line-of-sight requirement the
// base passes TRUE for.
std::list<LONG> CProjectileArea8507C8::GetTargets()
{
    CTypedPtrList<CPtrList, LONG*> found;

    m_pArea->GetAllInRange(m_posVertList,
        m_pos,
        m_targetType,
        m_nRadius,
        m_terrainTable,
        found,
        FALSE,
        m_bCheckForNonSprites);
    m_pArea->GetAllInRangeBack(m_pos,
        m_targetType,
        m_nRadius,
        m_terrainTable,
        found,
        FALSE,
        FALSE,
        m_bCheckForNonSprites);

    // Forget the targets that are no longer in range.
    std::map<LONG, LONG>::iterator it = m_targetHits.begin();
    while (it != m_targetHits.end()) {
        BOOL bFound = FALSE;
        POSITION pos = found.GetHeadPosition();
        while (pos != NULL) {
            LONG nId = static_cast<LONG>(reinterpret_cast<INT_PTR>(found.GetNext(pos)));
            if (nId == it->first) {
                bFound = TRUE;
                break;
            }
        }

        if (bFound) {
            ++it;
        } else {
            std::map<LONG, LONG>::iterator next = it;
            ++next;
            m_targetHits.erase(it);
            it = next;
        }
    }

    std::list<LONG> targets;

    POSITION pos = found.GetHeadPosition();
    while (pos != NULL) {
        LONG nId = static_cast<LONG>(reinterpret_cast<INT_PTR>(found.GetNext(pos)));

        if (m_targetHits.find(nId) == m_targetHits.end()) {
            m_targetHits[nId] = 0;
        }

        if (m_targetHits[nId] % m_nHitModulus == 0) {
            // NOTE: As in the base CProjectileArea::GetTargets (0x56FED0),
            // the original prepends each emitted id, reversing the found
            // order.
            targets.push_front(nId);
        }

        m_targetHits[nId]++;
    }

    return targets;
}

// 0x5765F0
// Vtable slot 0x94 of 0x8507C8: the strike. Unlike the base it shares the
// source first and only strikes targets on the opposite side of the
// caster's allegiance (IcewindMisc::sub_5852A0) — and only the first one:
// the original returns right after the first qualifying secondary.
void CProjectileArea8507C8::ApplyToTargets(std::list<LONG>& targets)
{
    CGameObject* pSource;

    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        &pSource,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        // NOTE: The original releases the source share here (0x576649)
        // even though this GetShare never took one.
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    if (pSource->GetObjectType() != CGameObject::TYPE_SPRITE) {
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    for (std::list<LONG>::iterator it = targets.begin(); it != targets.end(); ++it) {
        CGameObject* pTarget;

        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(*it,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            // NOTE: The original returns here without undoing anything
            // (0x5766d3) — the source share leaks on this path.
            return;
        }

        if (pTarget->GetObjectType() == CGameObject::TYPE_SPRITE
            && IcewindMisc::sub_5852A0(static_cast<CGameSprite*>(pTarget),
                   static_cast<CGameSprite*>(pSource))
                == TRUE) {
            CreateSecondary(*it);

            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(*it,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);

            // NOTE: One shot — the original returns after the first
            // qualifying target (0x576767) and never releases the source
            // share on this path either.
            return;
        }

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(*it,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }

    // NOTE: List exhausted — the original never releases the source share
    // on this path either (0x57672d).
}

// 0x576770
// The exe's bytes call the area base 0x56EDD0 directly and re-store the
// radius 450 (the VC6-flattened ctor chain); chaining to the parent here
// reaches the identical end state.
CProjectileArea850864::CProjectileArea850864()
    : CProjectileArea8507C8()
{
}

// The 0x850864 slot-0 copy of the same fold (0x5768A0): memberless like
// its parent, so unmarked empty braces — it exists so the class declares
// every slot its vtable overrides.
CProjectileArea850864::~CProjectileArea850864()
{
}

// 0x5767A0
// Vtable slot 0x94 of 0x850864: the warrior filter in front of the
// parent's one-shot strike. Every gathered id that is not a sprite with
// at least one warrior class bit (Barbarian/Fighter/Paladin/Ranger,
// mask 0xD1) is erased before the strike sees the list.
void CProjectileArea850864::ApplyToTargets(std::list<LONG>& targets)
{
    std::list<LONG>::iterator it = targets.begin();
    while (it != targets.end()) {
        CGameObject* pTarget;

        BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(*it,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            // NOTE: The original returns here outright (0x576864) —
            // nothing is released and the parent strike never runs.
            return;
        }

        if (pTarget->GetObjectType() != CGameObject::TYPE_SPRITE) {
            // NOTE: The original jumps to the loop bottom without
            // advancing (0x5767f6), so it releases this id and re-tests
            // this node forever. Unreachable in practice: the gather it
            // filters (0x576310) emits only sprite ids.
        } else if ((pTarget->GetAIType().m_nClassMask
                       & (CLASSMASK_BARBARIAN | CLASSMASK_FIGHTER | CLASSMASK_PALADIN
                           | CLASSMASK_RANGER))
            != 0) {
            // A warrior: keep it.
            ++it;
        } else {
            // Not a warrior: take it out of the list.
            it = targets.erase(it);
        }

        // Loop bottom (0x57682c): the original releases the id at the
        // NEW position — esi advanced in both sprite paths first — a
        // share this iteration never took, while the just-taken one is
        // never released; only the non-sprite path (no advance) releases
        // the right id. At the end position the original still calls
        // UndoShare with the head node's value slot — ours skips the
        // call there, no real id to release. Kept faithfully.
        if (it != targets.end()) {
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(*it,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
    }

    // The original's empty-list entry jumps straight here (0x57685a): the
    // direct call is the parent's strike on the filtered list.
    CProjectileArea8507C8::ApplyToTargets(targets);
}

// 0x576870
// The exe's bytes call the area base 0x56EDD0 directly and re-store the
// radius 450 (the VC6-flattened ctor chain); chaining to the parent here
// reaches the identical end state.
CProjectileArea850900::CProjectileArea850900()
    : CProjectileArea8507C8()
{
}

// The 0x850900 slot-0 copy of the same fold (0x5768A0): memberless like
// its parent, so unmarked empty braces.
CProjectileArea850900::~CProjectileArea850900()
{
}

// 0x5768C0
// Vtable slot 0x94 of 0x850900: the fighter filter in front of the
// parent's one-shot strike — the warrior filter of 0x5767A0 with one
// operand different (the mask byte 0x10, Fighter alone). Every gathered
// id that is not a sprite with the Fighter class bit is erased before
// the strike sees the list.
void CProjectileArea850900::ApplyToTargets(std::list<LONG>& targets)
{
    std::list<LONG>::iterator it = targets.begin();
    while (it != targets.end()) {
        CGameObject* pTarget;

        BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(*it,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            // NOTE: The original returns here outright (0x576984) —
            // nothing is released and the parent strike never runs.
            return;
        }

        if (pTarget->GetObjectType() != CGameObject::TYPE_SPRITE) {
            // NOTE: The original jumps to the loop bottom without
            // advancing (0x576916), so it releases this id and re-tests
            // this node forever. Unreachable in practice: the gather it
            // filters (0x576310) emits only sprite ids.
        } else if ((pTarget->GetAIType().m_nClassMask & CLASSMASK_FIGHTER) != 0) {
            // A fighter: keep it.
            ++it;
        } else {
            // Not a fighter: take it out of the list.
            it = targets.erase(it);
        }

        // Loop bottom (0x57694c): the original releases the id at the
        // NEW position — esi advanced in both sprite paths first — a
        // share this iteration never took, while the just-taken one is
        // never released; only the non-sprite path (no advance) releases
        // the right id. At the end position the original still calls
        // UndoShare with the head node's value slot — ours skips the
        // call there, no real id to release. Kept faithfully.
        if (it != targets.end()) {
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(*it,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
        }
    }

    // The original's empty-list entry jumps straight here (0x57697a): the
    // direct call is the parent's strike on the filtered list.
    CProjectileArea8507C8::ApplyToTargets(targets);
}

// 0x5768A0
// Acid Fog's slot-0 destructor. The body at 0x5768A0 is the deleting
// thunk MSVC emits beside every destructor definition; the exe
// ICF-folds every empty spell-hit leaf onto it — Tremor's 0x850558,
// PortalAnimFlip's 0x850420, DBFireball's 0x85099C, SnowballSwarm's
// 0x84FF40 and the sunray carrier's 0x85024C all carry 0x5768A0
// as slot 0, and the scalar half 0x575B20 is a bare jump to the base
// dtor 0x56F1F0. The fog adds no members of its own, so ours is the
// empty braces that chain to CProjectileArea::~CProjectileArea.
CProjectileArea84F3AC::~CProjectileArea84F3AC()
{
}

// The DBFireball half of the same fold (0x85099C slot 0): both members are
// trivial (a BYTE flag and a LONG timer), so the empty braces are the whole
// body. The exe ICF-folds this copy onto the Acid Fog row above, so the
// definition carries no address marker of its own; it exists so the class
// declares every slot its vtable overrides.
CProjectileDBFireball::~CProjectileDBFireball()
{
}

// 0x576990
// Delayed Blast Fireball (projectile type 360, vtable 0x85099C): the
// Fireball carrier of the 0x571E80 shape on a wider 300 radius — the bead
// flies as FirebaT on TRA_06 at doubled speed, lands without detonating
// (the OnArrival below only latches the flag) and later bursts the
// FirebaX/R/A triple over a 10000-tick trigger, hit modulus 10, 45 ticks.
CProjectileDBFireball::CProjectileDBFireball()
    // NOTE: The radius is the WORD at 0x84F1BC (256), then 300.
    : CProjectileArea(256)
{
    m_bBlasted = 0;
    m_scanTimer = 0;

    // NOTE: Inlined: the travel animation of a name that is not empty.
    const char* szTravel = "FirebaT";
    if (strlen(szTravel) != 0) {
        field_1DE = TRUE;
        SetTravelAnimation(CResRef(szTravel));
        m_bTravels = TRUE;
    } else {
        field_1DE = FALSE;
        m_bTravels = FALSE;
    }

    m_fireSoundRef = "TRA_06";
    m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)

    m_explosion1.m_animation = "FirebaX";
    m_explosion1.m_sound = "RNG_M03";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)

    m_explosion2.m_animation = "FirebaR";
    m_explosion2.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_explosion2.field_2C = TRUE;
    m_explosion2.field_2E = 20;

    m_explosion3.m_animation = "FirebaA";
    m_explosion3.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)

    m_nTriggerCountdown = 0;
    m_speed <<= 1;
    m_explosion3.field_34 = TRUE;
    m_explosion3.field_35 = TRUE;
    m_explosion3.field_36 = TRUE;
    m_nTriggerInterval = 10000;
    m_nHitModulus = 10;
    m_nDuration = 45;
    field_1D8 = 16;
    m_nRadius = 300;
}

// 0x576BA0
void CProjectileDBFireball::AIUpdate()
{
    if (m_bExploded == 0) {
        CProjectileArea::AIUpdate();
        return;
    }
    if (m_bBlasted == 1) {
        CProjectileArea::AIUpdate();
        return;
    }

    if (++m_scanTimer == 5) {
        m_scanTimer = 0;

        CTypedPtrList<CPtrList, LONG*> targets;
        m_pArea->GetAllInRange(m_posVertList, m_pos, CAIObjectType::ANYONE, 100, m_terrainTable, targets, TRUE, FALSE);
        m_pArea->GetAllInRangeBack(m_pos, CAIObjectType::ANYONE, 100, m_terrainTable, targets, TRUE, FALSE, FALSE);

        if (targets.GetCount() != 0) {
            CProjectileArea::OnArrival();
            m_bBlasted = TRUE;
        }
    }

    m_animation->FrameAdvance();
}

// 0x576CE0
// Vtable slot 0x70 of 0x85099C: the landing does not detonate — the bead
// only latches the exploded flag so the AIUpdate scan above (and the base
// teardown) sees the arrival; the actual burst comes later through
// CProjectileArea::OnArrival.
void CProjectileDBFireball::OnArrival()
{
    m_bExploded = TRUE;
}

// The exe keeps these in the zero-initialized virtual tail of .data — the
// raw range ends at 0x8C6000, and the elements sit at 0x8E52D4/0x8E52D8/
// 0x8E52DC with the flag at 0x8E52E8 — so the loaded image starts them all
// at 0. Default construction matches; the flag is set FALSE explicitly for
// definedness.
std::vector<CPoint> IcewindCProjectileScorcher::m_offsets;
// 0x8E52E8
BYTE IcewindCProjectileScorcher::m_offsetsInitialized = FALSE;

// 0x577590
CProjectileBigBoulder::CProjectileBigBoulder()
    : CProjectileArea(100)
{
    const char* szTravel = "BIGBOLDR";
    if (strlen(szTravel) != 0) {
        field_1DE = TRUE;
        SetTravelAnimation(CResRef(szTravel));
        m_bTravels = TRUE;
    } else {
        field_1DE = FALSE;
        m_bTravels = FALSE;
    }

    m_explosion3.field_34 = TRUE;
    m_explosion3.field_35 = FALSE;
    m_nTriggerInterval = 10;
    m_nTriggerCountdown = 0;
    m_nHitModulus = 10;
    field_1D8 = 1;
    m_nRadius = 100;
    m_speed = 7;
    m_fireSoundRef = CResRef("AM6103e");
    m_arrivalSoundRef = CResRef("AM5101e");
}

// 0x5776E0
// The boulder strikes along its way: every m_nTriggerInterval ticks of the
// flight it applies to what is around it. Landing shakes the screen, bursts
// and ends it; the area projectile's burning phase never runs.
void CProjectileBigBoulder::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    m_animation->FrameAdvance();

    LONG dy = m_targetPos.y - m_pos.y;
    LONG dx = m_targetPos.x - m_pos.x;
    LONG nStep = m_speed + 1;
    if (dy * dy * 16 / 9 + dx * dx <= nStep * nStep) {
        CMessage* pMessage = new CMessageScreenShake(30, 30, -30, FALSE, m_sourceId, m_sourceId);
        g_pBaldurChitin->GetMessageHandler()->AddMessage(pMessage, TRUE);
        OnArrival();
        RemoveSelf();
        return;
    }

    UpdateBasedOnTargetPoint(m_targetPos.x, m_targetPos.y);
    m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);

    if (--m_nTriggerCountdown <= 0) {
        std::list<LONG> targets = GetTargets();
        ApplyToTargets(targets);
        m_nTriggerCountdown = m_nTriggerInterval;
    }
}

// 0x5778A0
//
// Everything the spell is lives in the first explosion: the SoPainX burst
// on the EFF_P49 sound with the copy-from-back mode set on the visual
// effect — the same first-explosion shape the spell-hit cases of
// DecodeProjectile build inline. The base is handed 256, then the radius
// is widened to 300.
CProjectileSymbolOfDeath::CProjectileSymbolOfDeath()
    : CProjectileArea(0x100)
{
    m_explosion1.m_animation = "SoPainX";
    m_explosion1.m_sound = "EFF_P49";
    m_explosion1.m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_nRadius = 300;
}

// 0x579DE0
//
// The exe's body is the compiler-generated member destruction: the vector
// buffer freed through the triple at +0x2F6/+0x2FA/+0x2FE, then the
// refcounted puff name released at +0x2E2 (count byte at ptr−1, the block
// freed when the count reaches 0 or was the 0xFF sentinel), then the
// CProjectileSingleTarget dtor (0x5783E0). Ours is the empty braces the
// compiler emits the same destruction from — m_puffPoints is declared
// after m_sPuff, so it dies first. Neither this body nor the deleting
// wrapper 0x579DC0 stores the vtable: the cone is a leaf, and no virtual
// dispatch happens during the teardown.
CProjectile850DDC::~CProjectile850DDC()
{
}

// 0x57AEB0
IcewindCProjectileScorcher::IcewindCProjectileScorcher()
    : CProjectileSingleTarget(CResRef("AScorcT"))
{
    m_tickCount = 0;
    m_strikePeriod = 3;
    m_clearPeriod = 60;
    m_deltaZ = 0;
    m_bGlow = FALSE;
    m_strikeTarget = 0;
    InitializeOffsets();
    m_animation->FrameSet(0);
    field_1C2 = 0;
    field_1D4 = 0;
    field_1D8 = 16;
    m_fireSoundRef = "TRA_M04";
    CSize size;
    m_animation->GetFrameSize(0, 0, size, FALSE);
    m_speed = static_cast<SHORT>(static_cast<LONG>(static_cast<DWORD>(size.cy) * 3) / 4);
    m_callBackProjectile = -1;
    m_sVisualEffect = "";
    field_182 = -1;
    m_nSegments = 0;
    m_lifeSpan = 110;
    m_bHasHeight = TRUE;
    field_1C2 = 1;
}

// 0x57B1D0
void IcewindCProjectileScorcher::Fire(CGameArea* pArea, LONG source, LONG target,
    CPoint targetPos, LONG nHeight, SHORT nType)
{
    CProjectileSingleTarget::Fire(pArea, source, target, targetPos, nHeight, nType);
    m_strikeTarget = target;
    DeliverEffects();
}

// 0x57B210
// One tick of the wave: count the tick, end the wave (removed, deleted)
// once its life span runs out, track the target point and height, turn
// the caster toward it, re-anchor at the caster's launch point, forget the
// struck ids every m_clearPeriod ticks and strike every m_strikePeriod
// ticks, then re-aim the segments from the caster to the target.
void IcewindCProjectileScorcher::AIUpdate()
{
    m_tickCount++;

    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_lifeSpan == 0) {
        RemoveFromArea();
        if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
                CGameObjectArray::THREAD_ASYNCH,
                NULL,
                INFINITE)
            == CGameObjectArray::SUCCESS) {
            delete this;
        }
        return;
    }

    m_lifeSpan--;
    m_animation->FrameAdvance();

    if (m_targetId != CGameObjectArray::INVALID_INDEX) {
        CGameObject* pTarget;
        BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            RemoveSelf();
            return;
        }

        if (m_pArea != pTarget->m_pArea) {
            LONG nTargetId = m_targetId;
            RemoveSelf();
            g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(nTargetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            return;
        }

        m_targetPos = pTarget->GetPos();
        m_deltaZ = pTarget->m_posZ - m_posZ;
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        m_deltaZ = 0;
    }

    CGameObject* pSource;
    BYTE rc;
    do {
        rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            &pSource,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if (pSource->GetObjectType() == CGameObject::TYPE_SPRITE) {
        CGameSprite* pSprite = static_cast<CGameSprite*>(pSource);
        m_nDirection = pSprite->GetDirection(m_targetPos);
        pSprite->SetDirection(m_nDirection);
    } else {
        m_nDirection = GetDirection(m_targetPos);
    }
    SetSequenceDirection(NULL);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    GetSourcePosition(m_sourceId, m_pos, TRUE);

    if (m_tickCount % m_clearPeriod == 1) {
        m_struckTargets.clear();
    }

    if (m_tickCount % m_strikePeriod == 1) {
        if (m_struckTargets.find(m_strikeTarget) == m_struckTargets.end()) {
            Strike(m_strikeTarget, TRUE);
            m_struckTargets.insert(m_strikeTarget);
        }
        GatherTargets();
    }

    m_posExactX = m_pos.x << CGameSprite::EXACT_SCALE;
    m_posExactY = ((m_pos.y << CGameSprite::EXACT_SCALE) << 2) / 3;

    LONG dx = m_targetPos.x - m_pos.x;
    LONG dy = (m_targetPos.y << 2) / 3 - (m_pos.y << 2) / 3;
    LONG nDistance = static_cast<LONG>(sqrt(static_cast<double>(dx * dx + dy * dy)) + 0.5);
    // NOTE: The original divides by m_speed (0x57B724) and by the BYTE
    // segment count (0x57B73F, 0x57B752) unchecked; a zero speed or a
    // count that wraps to 0 would fault there. Ours ends the wave on a
    // zero speed and leaves the step untouched on a zero count.
    if (nDistance == 0 || m_speed == 0) {
        m_lifeSpan = 0;
        m_nSegments = 0;
    } else {
        m_nSegments = static_cast<BYTE>((m_speed + nDistance - 1) / m_speed);
        if (m_nSegments != 0) {
            m_deltaX = dx * (1 << CGameSprite::EXACT_SCALE) / m_nSegments;
            m_deltaY = dy * (1 << CGameSprite::EXACT_SCALE) / m_nSegments;
        }
    }

    m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
}

// 0x57B780
void IcewindCProjectileScorcher::Render(CGameArea* pArea, CVidMode* pVidMode, int nSurface)
{
    // DEVIATION: Smooth Motion, drawn where it glides.
    const auto [m_pos, m_posZ] = render::smooth_motion::Drawn(*this);
    // __FILE__: C:\Projects\Icewind2\src\Baldur\IcewindCProjectiles.cpp
    // __LINE__: 207
    if (pVidMode == NULL) {
        CUtil::UtilAssert(207, "C:\\Projects\\Icewind2\\src\\Baldur\\IcewindCProjectiles.cpp", "pVidMode != NULL", NULL);
    }

    CInfinity* pInfinity = m_pArea->GetInfinity();
    DWORD flags = 0x200;
    if (CGameSprite::DIR_N < field_1DA) {
        flags |= CInfinity::MIRROR_FX;
    }
    if (CGameSprite::DIR_W < field_1DA && field_1DA < CGameSprite::DIR_E) {
        flags |= CInfinity::MIRROR_FX_UPDOWN;
    }
    CRect viewport(pInfinity->nCurrentX, pInfinity->nCurrentY,
        pInfinity->nCurrentX + pInfinity->rViewPort.Width(),
        pInfinity->nCurrentY + pInfinity->rViewPort.Height());
    CPoint point(m_pos.x, m_pos.y - m_posZ + m_pArea->GetHeightOffset(m_pos, m_listType));
    CPoint reference;
    CSize size;
    m_animation->GetCurrentCenterPoint(reference, FALSE);
    m_animation->GetCurrentFrameSize(size, FALSE);
    CRect bounds;
    bounds.SetRect(0, 0, size.cx, size.cy);
    for (BYTE index = 0; index < m_nSegments; ++index) {
        SHORT tile = static_cast<SHORT>(static_cast<SHORT>(point.y / CVisibilityMap::SQUARE_SIZEY)
                * m_pArea->m_visibility.m_nWidth
            + point.x / CVisibilityMap::SQUARE_SIZEX);
        if (!m_pArea->m_visibility.IsTileVisible(tile)) {
            continue;
        }
        CRect gcBounds;
        gcBounds.left = CGameSprite::DIR_N < field_1DA
            ? reference.x - bounds.right + point.x + bounds.left
            : point.x - reference.x;
        gcBounds.top = CGameSprite::DIR_W < field_1DA && field_1DA < CGameSprite::DIR_E
            ? bounds.top - bounds.bottom + reference.y + point.y
            : point.y - reference.y;
        gcBounds.right = gcBounds.left + bounds.Width();
        gcBounds.bottom = gcBounds.top + bounds.Height();
        CRect intersection;
        intersection.IntersectRect(gcBounds, viewport);
        if (intersection.IsRectEmpty()) {
            continue;
        }
        flags |= CInfinity::FXPREP_COPYFROMBACK;
        pInfinity->FXPrep(bounds, flags, nSurface, point, reference);
        if (pInfinity->FXLock(bounds, flags)) {
            pInfinity->FXRender(m_animation, reference.x, reference.y, flags, 0);
            pInfinity->FXRenderClippingPolys(point.x, point.y, 0, reference, gcBounds, FALSE, flags);
            pInfinity->FXUnlock(flags, NULL, CPoint(0, 0));
            pInfinity->FXBltFrom(nSurface, bounds, point.x, point.y, reference.x, reference.y, flags);
        }
        INT step = index + 1;
        point.x = static_cast<LONG>(static_cast<DWORD>(m_deltaX) * step + static_cast<DWORD>(m_posExactX))
            >> CGameSprite::EXACT_SCALE;
        LONG scaledY = static_cast<LONG>((static_cast<DWORD>(m_deltaY) * step + static_cast<DWORD>(m_posExactY)) * 3);
        point.y = ((scaledY / 4) >> CGameSprite::EXACT_SCALE) - m_posZ
            + m_pArea->GetHeightOffset(m_pos, m_listType);
        if (m_deltaZ > 0) {
            point.y -= step < m_deltaZ ? step : m_deltaZ;
        } else if (m_deltaZ < 0) {
            LONG delta = static_cast<LONG>(0u - static_cast<DWORD>(m_deltaZ));
            point.y = static_cast<LONG>(static_cast<DWORD>(point.y)
                + static_cast<DWORD>(step < delta ? step : delta));
        }
    }
}

// 0x57BBC0
void IcewindCProjectileScorcher::InitializeOffsets()
{
    if (m_offsetsInitialized != TRUE) {
        // count: the exe loads it from the byte at 0x85BB48 (0x10).
        const size_t count = 16;
        if (m_offsets.size() < count) {
            CPoint point;
            m_offsets.insert(m_offsets.end(), count - m_offsets.size(), point);
        } else if (count < m_offsets.size()) {
            m_offsets.erase(m_offsets.begin() + count, m_offsets.end());
        }
        // The exe reads each store's element index from the .rdata byte
        // table at 0x85BB38 (00 02 04 06 08 0a 0c 0e 01 03 05 07 09 0b 0d
        // 0f) and writes (x, y) as two DWORDs — the same sixteen pairs, in
        // the same order, as these assignments.
        m_offsets[12] = CPoint(0, -20);
        m_offsets[11] = CPoint(-10, -18);
        m_offsets[10] = CPoint(-19, -14);
        m_offsets[9] = CPoint(-25, -8);
        m_offsets[8] = CPoint(-27, 0);
        m_offsets[7] = CPoint(-25, 8);
        m_offsets[6] = CPoint(-19, 14);
        m_offsets[5] = CPoint(-10, 18);
        m_offsets[4] = CPoint(0, 20);
        m_offsets[3] = CPoint(10, 18);
        m_offsets[2] = CPoint(19, 14);
        m_offsets[1] = CPoint(25, 8);
        m_offsets[0] = CPoint(-20, 0);
        m_offsets[15] = CPoint(-24, 8);
        m_offsets[14] = CPoint(-19, 14);
        m_offsets[13] = CPoint(-10, 18);
        // movb $0x1,0x8e52e8
        m_offsetsInitialized = TRUE;
    }
}

// 0x57BE80
void IcewindCProjectileScorcher::GatherTargets()
{
    const CPoint& offset = m_offsets[m_nDirection];
    CPoint polygon[4] = {
        CPoint(m_pos.x + offset.x, m_pos.y + offset.y),
        CPoint(m_pos.x - offset.x, m_pos.y - offset.y),
        CPoint(m_targetPos.x - offset.x, m_targetPos.y - offset.y),
        CPoint(m_targetPos.x + offset.x, m_targetPos.y + offset.y)
    };
    CRect bounds(polygon[0], polygon[0]);
    for (INT i = 1; i < 4; ++i) {
        bounds.left = min(bounds.left, polygon[i].x);
        bounds.top = min(bounds.top, polygon[i].y);
        bounds.right = max(bounds.right, polygon[i].x);
        bounds.bottom = max(bounds.bottom, polygon[i].y);
    }
    CTypedPtrList<CPtrList, LONG*> targets;
    m_pArea->GetAllInPoly(bounds, polygon, 4, CAIObjectType::ANYONE,
        m_pArea->m_visibleTerrainTable, targets, TRUE);
    POSITION position = targets.GetHeadPosition();
    while (position != NULL) {
        LONG target = static_cast<LONG>(reinterpret_cast<INT_PTR>(targets.GetNext(position)));
        if (m_struckTargets.find(static_cast<DWORD>(target)) == m_struckTargets.end()
            && target != m_sourceId) {
            Strike(target, FALSE);
            m_struckTargets.insert(static_cast<DWORD>(target));
        }
    }
}

// 0x57C1D0
void IcewindCProjectileScorcher::Strike(LONG target, BYTE initial)
{
    CGameObjectArray* objects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    CGameObject* victim;
    if (objects->GetShare(target, CGameObjectArray::THREAD_ASYNCH, &victim, INFINITE)
        != CGameObjectArray::SUCCESS) {
        return;
    }

    if ((victim->GetObjectType() & CGameObject::TYPE_AIBASE) == 0) {
        objects->ReleaseShare(target, CGameObjectArray::THREAD_ASYNCH, INFINITE);
        return;
    }

    if (victim->GetObjectType() == CGameObject::TYPE_SPRITE
        && IsTargetImmune(static_cast<CGameSprite*>(victim)) == TRUE) {
        CGameEffect::FeedBackImmuneToResource(static_cast<CGameSprite*>(victim), m_sourceRes);
        objects->ReleaseShare(target, CGameObjectArray::THREAD_ASYNCH, INFINITE);
        return;
    }

    CGameObject* source;
    if (objects->GetShare(m_sourceId, CGameObjectArray::THREAD_ASYNCH, &source, INFINITE)
        != CGameObjectArray::SUCCESS) {
        objects->ReleaseShare(target, CGameObjectArray::THREAD_ASYNCH, INFINITE);
        return;
    }

    CPoint origin;
    GetSourcePosition(m_sourceId, origin, TRUE);
    if (m_pArea->CheckLOS(origin, victim->GetPos(), m_terrainTable, FALSE)) {
        std::list<CGameEffect*> effects = IcewindMisc::GetSpellResrefEffects(source,
            reinterpret_cast<const BYTE*>(initial == TRUE ? "EffAS1" : "EffAS2"),
            1);
        for (std::list<CGameEffect*>::iterator it = effects.begin(); it != effects.end(); it++) {
            CGameEffect* effect = *it;
            effect->m_sourceRes = CResRef("SpWi217");
            CMessage* message = new CMessageAddEffect(effect, m_sourceId, target);
            g_pBaldurChitin->GetMessageHandler()->AddMessage(message, FALSE);
        }
    }

    objects->ReleaseShare(target, CGameObjectArray::THREAD_ASYNCH, INFINITE);
    objects->ReleaseShare(m_sourceId, CGameObjectArray::THREAD_ASYNCH, INFINITE);
}

// NOTE: The original's slot holds 0x799CA0, a bare `ret`: MSVC ICF-folded it with
// CProjectileArea85072C::OnArrival (also empty), and the Scorcher's
// vtable slot 0x0078 points here.
void IcewindCProjectileScorcher::DeliverEffects()
{
}

// 0x57C510
IcewindCProjectileChainLightning::IcewindCProjectileChainLightning(const std::set<LONG>& struckTargets)
    : CProjectileSingleTarget(CResRef("CLightT"))
    , m_struckTargets(struckTargets)
{
    m_animation->SequenceSet(0);
    field_1D8 = 16;
    m_fireSoundRef = "TRA_09";
    m_speed = static_cast<SHORT>(static_cast<USHORT>(m_speed) << 1);
    m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_bHasHeight = FALSE;
    field_1C2 = FALSE;
}

// 0x57C7B0
// Records the struck target, then chains: the nearest object to it
// (GetNearest's nNearest steps 0..20 until it names one this chain has not
// struck yet) gets a fresh carrier with the struck set and copies of this
// carrier's effects, fired from the struck target's point. The first hop
// halves the damage dice; a damage effect whose caster level no longer
// exceeds the number of struck targets ends the chain. Either way the base
// delivery runs last.
void IcewindCProjectileChainLightning::DeliverEffects()
{
    m_struckTargets.insert(m_targetId);

    CGameObjectArray* pObjectArray = g_pBaldurChitin->GetObjectGame()->GetObjectArray();
    CGameObject* pObject;
    if (pObjectArray->GetShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, &pObject, INFINITE)
        == CGameObjectArray::SUCCESS) {
        CGameArea* pArea = pObject->m_pArea;
        UTIL_ASSERT(pArea != NULL);
        pObjectArray->ReleaseShare(m_targetId, CGameObjectArray::THREAD_ASYNCH, INFINITE);

        BYTE nNearest = 0;
        LONG nTarget = 0;
        for (;;) {
            LONG nPrevious = nTarget;
            CAIObjectType type(CAIObjectType::ANYONE);
            type.m_nEnemyAlly = CAIObjectType::EA_ENEMY;
            nTarget = pArea->GetNearest(m_targetId,
                type,
                0x7FFF,
                m_pArea->m_visibleTerrainTable,
                TRUE,
                TRUE,
                TRUE,
                nNearest,
                FALSE);
            if (nTarget == nPrevious || nTarget == CGameObjectArray::INVALID_INDEX || nNearest > 20) {
                CProjectile::DeliverEffects();
                return;
            }
            nNearest++;
            if (m_struckTargets.find(nTarget) == m_struckTargets.end()) {
                break;
            }
        }

        IcewindCProjectileChainLightning* pChild = new IcewindCProjectileChainLightning(m_struckTargets);

        CGameObject* pNext;
        if (pObjectArray->GetShare(nTarget, CGameObjectArray::THREAD_ASYNCH, &pNext, INFINITE)
            == CGameObjectArray::SUCCESS) {
            CPoint pt = pNext->GetPos();
            LONG nId = pNext->m_id;
            pObjectArray->ReleaseShare(nTarget, CGameObjectArray::THREAD_ASYNCH, INFINITE);

            POSITION pos = m_effectList.GetHeadPosition();
            while (pos != NULL) {
                CGameEffect* pEffect = m_effectList.GetNext(pos)->Copy();
                if (pEffect->m_effectID == CGAMEEFFECT_DAMAGE) {
                    if (m_struckTargets.size() == 1) {
                        pEffect->m_numDice >>= 1;
                    }
                    if (m_struckTargets.size() >= static_cast<BYTE>(pEffect->m_casterLevel)) {
                        // NOTE: The original (0x57CA63 to 0x57C9E2) deletes
                        // the carrier but leaks this copy.
                        delete pEffect;
                        delete pChild;
                        CProjectile::DeliverEffects();
                        return;
                    }
                }
                pChild->AddEffect(pEffect);
            }

            pChild->Fire(m_pArea, m_id, nId, pt, m_posZ, 0);
        } else {
            delete pChild;
        }
    }

    CProjectile::DeliverEffects();
}

// 0x57D390
// The rebounding bolt: the older, wall-rebounding LightnT carrier. The
// base binds the cell, the strike tracker's ctor 0x55ACC0 runs as the
// implicit member init at +0x2B6, then the retune: the bolt starts
// unbounced (-1 — the type-207 decode stamps 1, and the searing light's
// Fire 0x530010 hands its own count down per rebound), sequence 0,
// render flag 8, both height gates cleared, 16 directions, TRA_09b fire
// sound, the speed doubled with a native WORD shift, a 60-tick duration,
// and the tracker armed (strike interval 33, service period 2, range 50).
CProjectileReboundingBolt::CProjectileReboundingBolt()
    : CProjectileSingleTarget(CResRef("LightnT"))
{
    m_nBounces = -1;
    m_animation->SequenceSet(0);
    field_E6 |= 0x8;
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1D4 = 0;
    field_1D8 = 16;
    m_fireSoundRef = "TRA_09b";
    m_speed = static_cast<SHORT>(static_cast<USHORT>(m_speed) << 1);
    m_nDuration = 60;
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
    m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_targetMap.m_pOwner = this;
    m_targetMap.m_strikeInterval = 33;
    m_targetMap.m_servicePeriod = 2;
    m_targetMap.m_nRange = 50;
}

// 0x57D4C0
// The rebounding bolt's slot-0 destructor: the body at 0x57D4C0 is the
// deleting thunk (call the scalar body 0x57D5D0, free this when the
// flag's bit 0 is set), and the scalar body is the compiler's member
// teardown — the strike tracker's std::map at +0x2B6 (its _Myhead read
// at +0x2C2 opens the body), then the CProjectileSingleTarget dtor.
// Empty braces spell it: the members go down implicitly, exactly what
// the exe runs.
CProjectileReboundingBolt::~CProjectileReboundingBolt()
{
}

// 0x57D700
// The rebounding bolt's launch. Unlike the base Fire, the bolt flies from
// `source` but is OWNED by `target`: m_sourceId takes the third argument
// and the target is INVALID_INDEX (0x57D71A/0x57D71D). The launch point is
// the source's (GetSourcePosition 0x52A640 under a share, 0x57D749..
// 0x57D788); once registered (Add 0x59A0F0 — a failed add deletes this,
// 0x57D7B2..0x57D7C0) the owner's position is read under a second share as
// the fallback origin, its y on the 4/3 isometric scale (0x57D7F1..
// 0x57D84D). The bolt enters the area at the launch point (AddToArea
// 0x4C7BE0), plays its fire sound (0x52A4E0), seeds the exact position
// (0x57D8B7/0x57D8CA) and its heading toward targetPos (0x57D8D8), then
// steps along launch -> targetPos at m_speed, or along owner -> targetPos
// when the launch point already sits on the target (0x57D94F); with no
// distance either way the flight's duration is zeroed (0x57D99F).
void CProjectileReboundingBolt::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    CGameObject* pObject;
    CPoint ptLaunch;
    CPoint ptOwner;

    (void)nType;

    m_sourceId = target;
    m_targetId = CGameObjectArray::INVALID_INDEX;
    m_pArea = pArea;

    if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(source,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE)
        != CGameObjectArray::SUCCESS) {
        return;
    }

    GetSourcePosition(source, ptLaunch, TRUE);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(source,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id, this, INFINITE) != CGameObjectArray::SUCCESS) {
        delete this;
        return;
    }

    if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            &pObject,
            INFINITE)
        != CGameObjectArray::SUCCESS) {
        return;
    }

    ptOwner = pObject->GetPos();
    ptOwner.y = (ptOwner.y * 4) / 3;

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    field_17C = 1;
    CGameObject::AddToArea(pArea, ptLaunch, nHeight, CGameObject::LIST_FRONT);
    PlaySound(m_fireSoundRef, m_loopFireSound, FALSE);

    m_posExactX = ptLaunch.x << CParticle::RESOLUTION_INC;
    m_posExactY = ((ptLaunch.y << CParticle::RESOLUTION_INC) * 4) / 3;
    m_nDirection = GetDirection(targetPos);

    LONG nTargetY = (targetPos.y * 4) / 3;
    LONG dx = targetPos.x - m_pos.x;
    LONG dy = nTargetY - (m_pos.y * 4) / 3;
    LONG nDistance = static_cast<LONG>(sqrt(static_cast<double>(dx * dx + dy * dy)) + 0.5);
    if (nDistance == 0) {
        dx = targetPos.x - ptOwner.x;
        dy = nTargetY - ptOwner.y;
        nDistance = static_cast<LONG>(sqrt(static_cast<double>(dx * dx + dy * dy)) + 0.5);
        if (nDistance == 0) {
            m_nDuration = 0;
            return;
        }
    }

    m_deltaX = dx * (1 << CParticle::RESOLUTION_INC) * m_speed / nDistance;
    m_deltaY = dy * (1 << CParticle::RESOLUTION_INC) * m_speed / nDistance;
}

// 0x57D9F0
// The rebounding bolt's flight tick. Frozen by Time Stop unless this is the
// caster's own shot (0x57DA18..0x57DA2C). A spent duration removes the
// bolt (0x57DA32); otherwise it counts down, the animation advances
// (0x57DAA8) and the bolt steps. Off the area it is removed (0x57DB26..
// 0x57DB4C). On entering a new search-map cell that is impassable (LOS
// cost FF or table index 8, 0x57DBA7..0x57DBBA) it uses up one bounce —
// the last one removes it (0x57DBC0..0x57DBD3) — and rebounds: along the
// dominant axis it first tries backing off that axis alone (X-major
// 0x57DC56, Y-major 0x57DDAE), and reflects the other one when that probe
// is blocked too, re-probing after (the X-major re-probe honours index 8,
// the Y-major one only the cost, 0x57DE8A). The bolt then re-aims one step
// ahead (0x57DECD..0x57DF1A). Any cell change trails a sparkle puff when
// the sparkle flag is set (0x57DF20..0x57DF91). Every live tick services
// the strike tracker (vtable slot 0 of +0x2B6, 0x57DFA0) and moves the
// loop sound (0x57DFB4). Removal is RemoveFromArea (vtable +0x48), then
// Delete 0x59A530 and `delete this` on success.
void CProjectileReboundingBolt::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_nDuration == 0) {
        RemoveAndDelete();
        return;
    }

    m_nDuration--;
    m_animation->FrameAdvance();

    CPoint ptOldGrid(m_pos.x / CPathSearch::GRID_SQUARE_SIZEX, m_pos.y / CPathSearch::GRID_SQUARE_SIZEY);

    m_posExactX += m_deltaX;
    m_posExactY += m_deltaY;
    m_pos.x = m_posExactX >> CParticle::RESOLUTION_INC;
    m_pos.y = ((m_posExactY * 3) / 4) >> CParticle::RESOLUTION_INC;

    if (m_pos.x < 0
        || m_pos.y < 0
        || m_pos.x >= m_pArea->m_cInfinity.nAreaX
        || m_pos.y >= m_pArea->m_cInfinity.nAreaY) {
        RemoveAndDelete();
        return;
    }

    CPoint ptGrid(m_pos.x / CPathSearch::GRID_SQUARE_SIZEX, m_pos.y / CPathSearch::GRID_SQUARE_SIZEY);
    if (ptGrid.x != ptOldGrid.x || ptGrid.y != ptOldGrid.y) {
        SHORT nTableIndex;
        if (m_pArea->m_search.GetLOSCost(ptGrid, m_terrainTable, nTableIndex, FALSE) == CPathSearch::COST_IMPASSABLE
            || nTableIndex == 8) {
            if (m_nBounces > 0) {
                m_nBounces--;
                if (m_nBounces <= 0) {
                    RemoveAndDelete();
                    return;
                }
            }

            LONG nAbsDeltaX = m_deltaX >= 0 ? m_deltaX : -m_deltaX;
            LONG nAbsDeltaY = m_deltaY >= 0 ? m_deltaY : -m_deltaY;
            if (nAbsDeltaX >= nAbsDeltaY) {
                // Would backing off x alone clear the cell?
                CPoint ptProbe(((m_posExactX - 2 * m_deltaX) >> CParticle::RESOLUTION_INC) / CPathSearch::GRID_SQUARE_SIZEX,
                    m_pos.y / CPathSearch::GRID_SQUARE_SIZEY);
                if (m_pArea->m_search.GetLOSCost(ptProbe, m_terrainTable, nTableIndex, FALSE) != CPathSearch::COST_IMPASSABLE
                    && nTableIndex != 8) {
                    ReverseX();
                } else {
                    ReverseY();

                    ptProbe.x = m_pos.x / CPathSearch::GRID_SQUARE_SIZEX;
                    ptProbe.y = m_pos.y / CPathSearch::GRID_SQUARE_SIZEY;
                    if (m_pArea->m_search.GetLOSCost(ptProbe, m_terrainTable, nTableIndex, FALSE) == CPathSearch::COST_IMPASSABLE
                        || nTableIndex == 8) {
                        ReverseX();
                    }
                }
            } else {
                // Would backing off y alone clear the cell?
                CPoint ptProbe(m_pos.x / CPathSearch::GRID_SQUARE_SIZEX,
                    ((((m_posExactY - 2 * m_deltaY) * 3) / 4) >> CParticle::RESOLUTION_INC) / CPathSearch::GRID_SQUARE_SIZEY);
                if (m_pArea->m_search.GetLOSCost(ptProbe, m_terrainTable, nTableIndex, FALSE) != CPathSearch::COST_IMPASSABLE
                    && nTableIndex != 8) {
                    ReverseY();
                } else {
                    ReverseX();

                    // NOTE: Only the cost is re-probed here (0x57DE8A),
                    // unlike the X-major re-probe.
                    ptProbe.x = m_pos.x / CPathSearch::GRID_SQUARE_SIZEX;
                    ptProbe.y = m_pos.y / CPathSearch::GRID_SQUARE_SIZEY;
                    if (m_pArea->m_search.GetLOSCost(ptProbe, m_terrainTable, nTableIndex, FALSE) == CPathSearch::COST_IMPASSABLE) {
                        ReverseY();
                    }
                }
            }

            CPoint ptNext((m_posExactX + m_deltaX) >> CParticle::RESOLUTION_INC,
                (((m_posExactY + m_deltaY) * 3) / 4) >> CParticle::RESOLUTION_INC);
            m_nDirection = GetDirection(ptNext);
            m_targetPos = ptNext;
        }

        if (m_bSparkle) {
            // A puff of sparkles trailing the bolt.
            CGameObject84D624* pSparkle = new CGameObject84D624(m_nSparkleColour,
                CGameObject84D624::TYPE_SPARKLE,
                CGameObject84D624::EXPLOSION_PUFFS);
            pSparkle->AddToArea(m_pArea, m_pos, m_posZ, CGameObject::LIST_FRONT);
        }
    }

    m_targetMap.Service();
    m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
}

// Inlined into AIUpdate 0x57D9F0 (0x57DCB8, 0x57DD7C, 0x57DE1C): back off
// one step along x and reflect the x step.
void CProjectileReboundingBolt::ReverseX()
{
    m_posExactX -= 2 * m_deltaX;
    m_deltaX = -m_deltaX;
    m_pos.x = m_posExactX >> CParticle::RESOLUTION_INC;
}

// Inlined into AIUpdate 0x57D9F0 (0x57DCEA, 0x57DE92): back off one step
// along y and reflect the y step.
void CProjectileReboundingBolt::ReverseY()
{
    m_posExactY -= 2 * m_deltaY;
    m_deltaY = -m_deltaY;
    m_pos.y = ((m_posExactY * 3) / 4) >> CParticle::RESOLUTION_INC;
}

// Inlined into AIUpdate 0x57D9F0 (0x57DA3C, 0x57DBD5, 0x57DFCC): leave the
// area, and free this once the object array lets go of it.
void CProjectileReboundingBolt::RemoveAndDelete()
{
    RemoveFromArea();
    if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
            CGameObjectArray::THREAD_ASYNCH,
            NULL,
            INFINITE)
        == CGameObjectArray::SUCCESS) {
        delete this;
    }
}

// 0x57E1B0
// Type 261's leaf: the exe body is six instructions — the base ctor call
// 0x530790 and the vtable stamp 0x85112C, nothing else. The class adds no
// members (the decoder allocates the base's 0x192), so the implicit base
// constructor call and the compiler's own stamp spell the whole thing.
CProjectile85112C::CProjectile85112C()
{
}

// 0x57E1D0
// The effects allow the saving throw 0x8 when the target is the source's
// enemy, and none otherwise.
void CProjectile85112C::DeliverEffects()
{
    CGameObjectArray* pObjects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();

    CGameObject* pSource;
    BYTE rc;
    do {
        rc = pObjects->GetShare(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            &pSource,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    LONG nSourceId = m_sourceId;
    LONG nTargetId = m_targetId;

    CGameObject* pTarget;
    do {
        rc = pObjects->GetShare(nTargetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED || rc == CGameObjectArray::DENIED);

    if (rc != CGameObjectArray::SUCCESS) {
        pObjects->ReleaseShare(nSourceId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
        return;
    }

    // The gate is the SOURCE's type, not the target's: 0x57E2AE-0x57E2BD
    // reads the first GetShare's out-pointer (the slot the retry block's
    // lea ecx,[esp+8] at 0x57E1EB fills) through vtable slot 4 and compares
    // it against [0x84C507] == TYPE_SPRITE (raw byte 0x31 at file offset
    // 0x44C507). The same pointer is 0x585230's first argument at
    // 0x57E315-0x57E325.
    if (pSource->GetObjectType() == CGameObject::TYPE_SPRITE) {
        // NOTE: The original also asks 0x585230 here and drops the answer.
        DWORD nSavingThrow = 0;
        if (IcewindMisc::sub_5852A0(static_cast<CGameSprite*>(pSource), static_cast<CGameSprite*>(pTarget)) == TRUE) { // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
            nSavingThrow = 0x8;
        }

        POSITION pos = m_effectList.GetHeadPosition();
        while (pos != NULL) {
            m_effectList.GetNext(pos)->m_savingThrow = nSavingThrow;
        }
    }

    CProjectile::DeliverEffects();

    // NOTE: With a sprite source the original keeps both shares for good —
    // the sprite path 0x57E360-0x57E36D contains no ReleaseShare; only the
    // non-sprite path (0x57E2BF-0x57E30B) releases. Ours always gives them
    // back.
    pObjects->ReleaseShare(nSourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
    pObjects->ReleaseShare(nTargetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);
}

// 0x57E370
// The spell-school travel projectile: the school's BAM goes through the base
// ctor (the char* argument folds through a CString temp into the CResRef the
// base takes), then the retune. The "" first stored into m_fireSoundRef is
// dead — the TRA_02 store below overwrites it — but kept as the exe spells
// it.
CProjectile8511AC::CProjectile8511AC(const char* szResRef)
    : CProjectileSingleTarget(CResRef(CString(szResRef)))
{
    m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_animation->SequenceSet(0);
    field_1BE = FALSE;
    field_1C2 = FALSE;
    field_1D4 = 0;
    m_speed = static_cast<SHORT>(static_cast<USHORT>(m_speed) << 1);
    m_fireSoundRef = ""; // dead store in the exe: TRA_02 below overwrites it
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_sVisualEffect = "";
    field_182 = CGameObjectArray::INVALID_INDEX;
    m_bHasHeight = TRUE;
    m_fireSoundRef = "TRA_02";
    m_arrivalSoundRef = "";
}

// 0x57F210
CProjectile85133C::CProjectile85133C()
{
    // NOTE: The exe has the base CProjectile constructor (0x529490) inlined
    // here whole — the CGameObject base call (0x4C7B30), the m_effectList
    // container (0x5371A0), the CSound member (0x7A8BB0), the three CResRef
    // members (0x78A960) and the base's own "" assigns (0x78AD40) — stamping
    // the base vtable 0x84D7B8 mid-construction (0x57F2A5) before installing
    // 0x85133C (0x57F33E); the implicit base construction already performs
    // these stores, so the re-statement below mirrors the exe's instruction
    // stream rather than adding state. The member-store sequence is identical
    // to sibling 0x530790 (verified store-for-store; only the final vtable
    // stamp differs).
    m_nSpellLevel = 0;
    m_projectileType = 0;
    m_speed = 0;
    m_sourceId = 0;
    m_targetId = 0;
    m_nSparkleColour = 0;
    m_driftDecay = 0;
    field_E6 = 0;
    m_pArea = NULL;
    m_nStartHeight = 0;
    m_nCurrentHeight = 0;
    m_nStartDistance = 0;
    field_17C = 0;
    m_callBackProjectile = CGameObjectArray::INVALID_INDEX;
    m_bHasHeight = FALSE;
    m_bTrackTargetHeight = FALSE;
    m_bSparkle = FALSE;
    m_fireSoundRef = "";
    m_loopFireSound = FALSE;
    m_arrivalSoundRef = "";
    m_loopArrivalSound = FALSE;
    field_182 = CGameObjectArray::INVALID_INDEX;
}

// 0x57F390
// The four-bolt spread: with the source held, take its position and build a
// cross around the source-to-target line: the target itself, the two
// perpendiculars (-dy, dx) and (dy, -dx), then the point straight behind the
// caster (-dx, -dy), each measured from the source and scaled to the
// source-target distance. Then, once per point, news a LightningBolt,
// copies this projectile's effects into it, retunes it (a 300-long rake,
// 50 range, speed 20, 16 directions, TRA_09) and launches it through its
// own Fire with the source's area/id and no target object. The share is
// dropped after the fourth launch.
void CProjectile85133C::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    (void)pArea;
    (void)target;
    (void)nHeight;
    (void)nType;

    CGameObject* pSource;
    if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(
            source, CGameObjectArray::THREAD_ASYNCH, &pSource, INFINITE)
        != CGameObjectArray::SUCCESS) {
        return;
    }

    const CPoint& sourcePos = pSource->GetPos();
    LONG dx = targetPos.x - sourcePos.x;
    LONG dy = targetPos.y - sourcePos.y;
    // The exe takes CUtil_Hypotenuse (sqrt) straight into __ftol, which
    // truncates; there is no +0.5 rounding here.
    LONG nDistance = static_cast<LONG>(sqrt(static_cast<double>(dx * dx + dy * dy)));

    CPoint points[4];
    points[0] = targetPos;
    // sub_5847B0 is (pt, x, y, radius); esi = dx and edi = dy.
    points[1] = IcewindMisc::sub_5847B0(sourcePos, -dy, dx, nDistance);
    points[2] = IcewindMisc::sub_5847B0(sourcePos, dy, -dx, nDistance);
    points[3] = IcewindMisc::sub_5847B0(sourcePos, -dx, -dy, nDistance);

    for (int i = 0; i < 4; i++) {
        CProjectileLightningBolt* pBolt = new CProjectileLightningBolt("LightnT");
        // The exe inlines the bolt ctor 0x5806C0 (base ctor, tracker and
        // its owner/period/interval arm) and then overrides the rake.
        pBolt->m_beamRange = 300;
        pBolt->m_targetMap.m_nRange = 50;
        pBolt->m_speed = 20;
        pBolt->field_1D8 = 16;
        pBolt->m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
        pBolt->m_bHasHeight = TRUE;
        pBolt->field_1C2 = TRUE;
        pBolt->m_fireSoundRef = "TRA_09";

        POSITION pos = m_effectList.GetHeadPosition();
        while (pos != NULL) {
            CGameEffect* effect = m_effectList.GetNext(pos);
            pBolt->AddEffect(effect->Copy());
        }

        pBolt->Fire(pSource->m_pArea, pSource->m_id, CGameObjectArray::INVALID_INDEX, points[i], 0, 0);
    }

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(
        source, CGameObjectArray::THREAD_ASYNCH, INFINITE);
}

// 0x57F640
// The wandering tornado: the base binds the WhirlwX cell, the strike
// tracker's ctor 0x55ACC0 and the loop sound's CSound ctor 0x7A8BB0 run
// as the implicit member inits (+0x2BA, +0x2F0), then the retune: a
// 1000-tick lifetime and leg budget, the finishing flag and the wander
// seed cleared (the seed itself is MP-replicated into +0x356 later,
// through the CMessageFireProjectile path), one wander direction, speed
// 5, the tracker armed — this projectile owns it, 8 strikes total,
// gather radius 70, re-strike interval 33, service period 3, and it
// never strikes the caster — copy-from-back on the visual effect, both
// height gates cleared, and the EFF_P105 fire sound looped.
CProjectileWhirlwind::CProjectileWhirlwind()
    : CProjectileSingleTarget(CResRef("WhirlwX"))
{
    m_nLifetime = 1000;
    m_nLegBudget = 1000;
    field_2B6 = 0;
    m_bFinishing = 0;
    m_wanderSeed = 0;
    field_1D8 = 1;
    m_speed = 5;
    m_targetMap.m_pOwner = this;
    m_targetMap.m_maxStrikesTotal = 8;
    m_targetMap.m_nRange = 70;
    m_targetMap.m_strikeInterval = 33;
    m_targetMap.m_servicePeriod = 3;
    m_targetMap.m_bSkipSource = TRUE;
    m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_bHasHeight = FALSE;
    field_1C2 = FALSE;
    m_fireSoundRef = "EFF_P105";
    m_loopFireSound = TRUE;
}

// 0x57F760
// The tornado's slot-0 destructor: the body at 0x57F760 is the deleting
// thunk (call the scalar body 0x57F780, free this when the flag's bit 0
// is set), and the scalar body is the compiler's member teardown — the
// loop sound's CSound dtor first (+0x2F0), then the strike tracker map
// at +0x2C2 (each node's value through 0x582670, the node freed, the
// tree orphaned), then the CProjectileSingleTarget dtor. Empty braces
// spell it: the members go down implicitly, in reverse declaration
// order, exactly what the exe runs.
CProjectileWhirlwind::~CProjectileWhirlwind()
{
}

// 0x57F8D0
// The tornado's tick. Frozen by Time Stop unless this is the caster's own
// object (0x57F8E3..0x57F8F9). A finishing tornado waits for its
// aftermath sound, then is removed (0x57F8FF..0x57F967). The wander leg
// counts down; a spent leg picks the next wander point (0x57F971..
// 0x57F9A8). An expired lifetime or a strike tracker that spent its cap
// (+0x2EA) turns the tornado into its aftermath: AFT_P23 fire-and-forget
// on channel 15 at the tornado, the finishing flag set and the visual
// cleared (0x57FE50..0x57FF64). Otherwise it steps; off the area it is
// removed (0x57FA31..0x57FA57). Standing on an impassable search-map cell
// (LOS cost FF or table index 8, probed every tick, 0x57FA96..0x57FAAD) it
// rebounds along the dominant axis — X-major (0x57FAD7) probes backing off
// x alone, reflecting x when that clears and y when not (then x as well
// when the cost alone is still impassable, 0x57FBEF); Y-major (0x57FC27)
// mirrors it, its re-probe honouring index 8 too (0x57FD02..0x57FD0F) —
// then re-aims three steps ahead and rolls a new leg (0x57FD4C..
// 0x57FDB4). Every live tick services the strike tracker (vtable slot 0 of
// +0x2BA, 0x57FDC6), moves the projectile sound (0x57FDDA), picks a new
// wander point within 32 x 24 of the current one (0x57FDDF..0x57FE3B) and
// runs the base tick (0x578AB0).
void CProjectileWhirlwind::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_bFinishing == TRUE) {
        if (m_loopSound.IsSoundPlaying()) {
            return;
        }

        RemoveAndDelete();
        return;
    }

    if (m_nLegBudget <= 0) {
        m_targetPos = PickWanderPoint(FALSE);
        m_nLegBudget = rand() % 50 + 50;
    } else {
        m_nLegBudget--;
    }

    if (m_nLifetime <= 0 || m_targetMap.m_bDone == TRUE) {
        m_loopSound.SetResRef(CResRef("AFT_P23"), TRUE, TRUE);
        m_loopSound.SetFireForget(TRUE);
        m_loopSound.SetChannel(15, reinterpret_cast<DWORD_PTR>(m_pArea));
        m_loopSound.Play(m_pos.x, m_pos.y, 0, FALSE);
        m_bFinishing = TRUE;
        field_1DE = FALSE;
        return;
    }

    m_nLifetime--;

    m_posExactX += m_deltaX;
    m_posExactY += m_deltaY;
    m_pos.x = m_posExactX >> CParticle::RESOLUTION_INC;
    m_pos.y = ((m_posExactY * 3) / 4) >> CParticle::RESOLUTION_INC;

    if (m_pos.x < 0
        || m_pos.y < 0
        || m_pos.x >= m_pArea->m_cInfinity.nAreaX
        || m_pos.y >= m_pArea->m_cInfinity.nAreaY) {
        RemoveAndDelete();
        return;
    }

    SHORT nTableIndex;
    CPoint ptGrid(m_pos.x / CPathSearch::GRID_SQUARE_SIZEX, m_pos.y / CPathSearch::GRID_SQUARE_SIZEY);
    if (m_pArea->m_search.GetLOSCost(ptGrid, m_terrainTable, nTableIndex, FALSE) == CPathSearch::COST_IMPASSABLE
        || nTableIndex == 8) {
        LONG nAbsDeltaX = m_deltaX >= 0 ? m_deltaX : -m_deltaX;
        LONG nAbsDeltaY = m_deltaY >= 0 ? m_deltaY : -m_deltaY;
        if (nAbsDeltaX >= nAbsDeltaY) {
            // Would backing off x alone clear the cell?
            CPoint ptProbe(((m_posExactX - 2 * m_deltaX) >> CParticle::RESOLUTION_INC) / CPathSearch::GRID_SQUARE_SIZEX,
                m_pos.y / CPathSearch::GRID_SQUARE_SIZEY);
            if (m_pArea->m_search.GetLOSCost(ptProbe, m_terrainTable, nTableIndex, FALSE) != CPathSearch::COST_IMPASSABLE
                && nTableIndex != 8) {
                ReverseX();
            } else {
                ReverseY();

                // NOTE: Only the cost is re-probed here (0x57FBEF), unlike
                // the Y-major re-probe.
                ptProbe.x = m_pos.x / CPathSearch::GRID_SQUARE_SIZEX;
                ptProbe.y = m_pos.y / CPathSearch::GRID_SQUARE_SIZEY;
                if (m_pArea->m_search.GetLOSCost(ptProbe, m_terrainTable, nTableIndex, FALSE) == CPathSearch::COST_IMPASSABLE) {
                    ReverseX();
                }
            }
        } else {
            // Would backing off y alone clear the cell?
            CPoint ptProbe(m_pos.x / CPathSearch::GRID_SQUARE_SIZEX,
                ((((m_posExactY - 2 * m_deltaY) * 3) / 4) >> CParticle::RESOLUTION_INC) / CPathSearch::GRID_SQUARE_SIZEY);
            if (m_pArea->m_search.GetLOSCost(ptProbe, m_terrainTable, nTableIndex, FALSE) != CPathSearch::COST_IMPASSABLE
                && nTableIndex != 8) {
                ReverseY();
            } else {
                ReverseX();

                ptProbe.x = m_pos.x / CPathSearch::GRID_SQUARE_SIZEX;
                ptProbe.y = m_pos.y / CPathSearch::GRID_SQUARE_SIZEY;
                if (m_pArea->m_search.GetLOSCost(ptProbe, m_terrainTable, nTableIndex, FALSE) == CPathSearch::COST_IMPASSABLE
                    || nTableIndex == 8) {
                    ReverseY();
                }
            }
        }

        CPoint ptNext((m_posExactX + 3 * m_deltaX) >> CParticle::RESOLUTION_INC,
            (((m_posExactY + 3 * m_deltaY) * 3) / 4) >> CParticle::RESOLUTION_INC);
        m_nDirection = GetDirection(ptNext);
        m_targetPos = ptNext;
        m_nLegBudget = rand() % 50 + 50;
    }

    m_targetMap.Service();
    m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);

    if (m_targetPos.x < m_pos.x + 32
        && m_targetPos.x > m_pos.x - 32
        && m_targetPos.y < m_pos.y + 24
        && m_targetPos.y > m_pos.y - 24) {
        m_targetPos = PickWanderPoint(FALSE);
        m_nLegBudget = rand() % 50 + 50;
    }

    CProjectileSingleTarget::AIUpdate();
}

// Inlined into AIUpdate 0x57F8D0 (0x57FB39, 0x57FBF5, 0x57FC94): back off
// one step along x and reflect the x step.
void CProjectileWhirlwind::ReverseX()
{
    m_posExactX -= 2 * m_deltaX;
    m_deltaX = -m_deltaX;
    m_pos.x = m_posExactX >> CParticle::RESOLUTION_INC;
}

// Inlined into AIUpdate 0x57F8D0 (0x57FB6B, 0x57FD11): back off one step
// along y and reflect the y step.
void CProjectileWhirlwind::ReverseY()
{
    m_posExactY -= 2 * m_deltaY;
    m_deltaY = -m_deltaY;
    m_pos.y = ((m_posExactY * 3) / 4) >> CParticle::RESOLUTION_INC;
}

// Inlined into AIUpdate 0x57F8D0 (0x57F921): leave the area, and free this
// once the object array lets go of it.
void CProjectileWhirlwind::RemoveAndDelete()
{
    RemoveFromArea();
    if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
            CGameObjectArray::THREAD_ASYNCH,
            NULL,
            INFINITE)
        == CGameObjectArray::SUCCESS) {
        delete this;
    }
}

// 0x57FF80
// The tornado's own launch: it starts the ARE_P23 loop (fire-and-forget on
// channel 15 of the area, at the tornado's position) and goes through the
// base with INVALID_INDEX for the target — the tornado never homes.
void CProjectileWhirlwind::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    (void)target;

    m_loopSound.SetResRef(CResRef("ARE_P23"), TRUE, TRUE);
    m_loopSound.SetFireForget(TRUE);
    m_loopSound.SetChannel(15, reinterpret_cast<DWORD_PTR>(m_pArea));
    m_loopSound.Play(m_pos.x, m_pos.y, 0, FALSE);

    CProjectileSingleTarget::Fire(pArea, source, CGameObjectArray::INVALID_INDEX, targetPos, nHeight, nType);
}

// 0x5800E0
// The next wander point. The seeded roll reseeds the CRT generator from
// m_wanderSeed and stores the fresh rand() back (0x58010E..0x580122), so
// every pick advances one deterministic chain on all machines; bReverse ==
// TRUE (0x5800E0 compares the byte against 1) instead turns the heading
// toward the current target around, (GetDirection(m_targetPos) + 8) % 16
// (0x5800FA..0x580105). The step per rose heading is the exe's jump table
// at 0x58022C (0=south ... 4=west ... 8=north ... 12=east), and the point
// is 100 units out along it from the tornado (the radial step 0x5847B0 at
// 0x58021C). The heading is always 0..15 (GetDirection's rose, rand() is
// non-negative), so the exe's default arm — which feeds an unrelated stack
// slot as the step — is unreachable and is not mirrored.
CPoint CProjectileWhirlwind::PickWanderPoint(BOOLEAN bReverse)
{
    int nDirection;
    if (bReverse == TRUE) {
        nDirection = (GetDirection(m_targetPos) + 8) % 16;
    } else {
        srand(m_wanderSeed);
        m_wanderSeed = rand();
        nDirection = m_wanderSeed % 16;
    }

    int dx = 0;
    int dy = 0;
    switch (nDirection) {
    case 0:
        dx = 0;
        dy = 27;
        break;
    case 1:
        dx = -10;
        dy = 18;
        break;
    case 2:
        dx = -19;
        dy = 14;
        break;
    case 3:
        dx = -25;
        dy = 8;
        break;
    case 4:
        dx = -20;
        dy = 0;
        break;
    case 5:
        dx = -25;
        dy = -8;
        break;
    case 6:
        dx = -19;
        dy = -14;
        break;
    case 7:
        dx = -10;
        dy = -18;
        break;
    case 8:
        dx = 0;
        dy = -27;
        break;
    case 9:
        dx = 10;
        dy = -18;
        break;
    case 10:
        dx = 19;
        dy = -14;
        break;
    case 11:
        dx = 25;
        dy = -8;
        break;
    case 12:
        dx = 20;
        dy = 0;
        break;
    case 13:
        dx = 25;
        dy = 8;
        break;
    case 14:
        dx = 19;
        dy = 14;
        break;
    case 15:
        dx = 10;
        dy = 18;
        break;
    }

    return IcewindMisc::sub_5847B0(m_pos, dx, dy, 100); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
}

// 0x580270
// A wander leg arrived: the picked point becomes the target (+0xC8/+0xCC,
// 0x580284/0x58028D) and the next leg's budget is rand() % 50 + 50
// (0x580293..0x5802A2).
void CProjectileWhirlwind::OnArrival()
{
    m_targetPos = PickWanderPoint(FALSE);
    m_nLegBudget = rand() % 50 + 50;
}

// 0x5802B0
// The Wall of Moonlight's ctor: the WoMoonX wall goes through the base
// (the char* argument folds through a CResRef temp), then the wall tracker
// is constructed at +0x2B4 (the derived ctor 0x55AF40) and armed — this
// wall owns it, strikes each victim at most once, gathers within 70 feet,
// services every 5 ticks, wall length 20 — and the loop sound's CSound at
// +0x310. The retune gives the wall sixteen directions, triples the
// base's speed with a native WORD imul (20 -> 60), takes the back cells
// of the visual effect, clears both height gates along with field_1DE
// and the byte at +0x2A0, and loops the AFT_P21 fire sound.
CProjectileWallOfMoonlight::CProjectileWallOfMoonlight()
    : CProjectileSingleTarget(CResRef("WoMoonX"))
{
    m_nLifetime = 500;
    field_2B2 = 0;
    field_1D8 = 16;
    m_targetMap.m_pOwner = this;
    m_targetMap.m_maxStrikesPerTarget = 1;
    m_targetMap.m_nRange = 70;
    m_targetMap.field_34 = 0; // 0x58033A stores the range as one dword: its high half
    m_targetMap.field_36 = 20;
    m_targetMap.m_servicePeriod = 5;
    m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    field_1DE = FALSE;
    m_speed = static_cast<SHORT>(m_speed * 3);
    m_bHasHeight = FALSE;
    field_1C2 = FALSE;
    field_2A0 = 0;
    m_fireSoundRef = "AFT_P21";
    m_loopFireSound = TRUE;
}

// 0x5803E0
// NOTE: Only the counter is spelled here; the exe's member teardown is the
// compiler's.
CProjectileWallOfMoonlight::~CProjectileWallOfMoonlight()
{
    CInfGame::dword_8E52EC--;
    if (CInfGame::dword_8E52EC < 0) {
        CInfGame::dword_8E52EC = 0;
    }
}

// 0x580550
// The standing wall's tick: once it has arrived (field_2B2) it counts its 500
// ticks down and services the strike tracker, then runs the base tick. When
// the ticks or the tracker's strikes run out it takes itself away.
void CProjectileWallOfMoonlight::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_nLifetime <= 0 || m_targetMap.m_bDone == 1) {
        RemoveSelf();
        return;
    }

    if (field_2B2 == 1) {
        m_nLifetime--;
        m_targetMap.Service();
    }

    CProjectileSingleTarget::AIUpdate();
}

// 0x580600
// One wall at a time in the whole game (the counter at 0x8E52EC): a second
// cast does nothing. The corners lie across the line from the caster to the
// target point, and the wall is put on the target point at once.
void CProjectileWallOfMoonlight::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    if (CInfGame::dword_8E52EC >= 1) {
        // NOTE: The original leaks the projectile here and below. Counted
        // first, as the destructor takes one off.
        CInfGame::dword_8E52EC++;
        delete this;
        return;
    }

    CInfGame::dword_8E52EC++;

    CGameObject* pSource;
    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(source,
        CGameObjectArray::THREAD_ASYNCH,
        &pSource,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        delete this;
        return;
    }

    m_targetMap.SetCorners(pSource->GetPos(), targetPos);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(source,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    CProjectileSingleTarget::Fire(pArea, source, target, targetPos, nHeight, nType);
    m_pos = targetPos;
}

// 0x5820B0
// Vtable slot 0x70 of both walls (0x8514CC and 0x851664 hold this one
// function). The first arrival starts the wall's ARE_P22 loop: the resref
// goes through the sound helper's request path (TRUE, TRUE), then it is made
// fire-and-forget and bound to channel 15 of the area at the wall's
// position; the byte at +0x2B2 and field_1DE are latched TRUE. A later
// arrival takes the early exit, which only re-latches both flags — it does
// not touch the sound. The CResHelper::SetResRef request sequence lives in
// the sound helper (a private STL/CRT routine is not ported here).
void CProjectileWallOfMoonlight::OnArrival()
{
    if (field_2B2 != 0) {
        field_2B2 = 1;
        field_1DE = TRUE;
        return;
    }

    m_loopSound.SetResRef(CResRef("ARE_P22"), TRUE, TRUE);
    m_loopSound.SetFireForget(TRUE);
    m_loopSound.SetChannel(15, reinterpret_cast<DWORD_PTR>(m_pArea));
    m_loopSound.Play(m_pos.x, m_pos.y, 0, FALSE);

    field_2B2 = 1;
    field_1DE = TRUE;
}

// 0x5806C0
// The line-beam carrier's ctor: the spell's travel BAM goes through the
// base (the char* argument folds through a CResRef temp), then the strike
// tracker is constructed at +0x2B2 (its ctor 0x55ACC0) and armed — this
// projectile owns it, it services every 2 ticks and re-strikes each victim
// every 33 in-range passes — and the rake length is stamped to 400 (the
// disruption and breath entries retune it to 600).
CProjectileLightningBolt::CProjectileLightningBolt(const char* szResRef)
    : CProjectileSingleTarget(CResRef(szResRef))
{
    m_beamRange = 400;
    m_targetMap.m_pOwner = this;
    m_targetMap.m_strikeInterval = 33;
    m_targetMap.m_servicePeriod = 2;
}

// 0x5808A0
// The rake's flight tick. Frozen by Time Stop unless this is the caster's
// own shot (game +0x4B40/+0x4B44, 0x5808B2..0x5808C6). A strike tracker
// that spent its cap (+0x2E2, 0x5808CC) removes the bolt; so does leaving
// the area (0x58099F..0x5809BF) or entering a new search-map cell whose LOS
// cost is impassable (GetLOSCost 0x547A00 at 0x580A18 — only the cost, the
// table index is not consulted). Removal is RemoveFromArea (vtable +0x48),
// then Delete 0x59A530 and `delete this` on success. Otherwise the tracker
// is serviced (vtable slot 0 of +0x2B2, 0x580A82), the loop sound follows
// the bolt (0x580A96), and within 32 x 24 of the target point the bolt
// arrives (vtable +0x70); farther out the base tick runs (0x578AB0).
void CProjectileLightningBolt::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_targetMap.m_bDone == TRUE) {
        RemoveFromArea();
        if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
                CGameObjectArray::THREAD_ASYNCH,
                NULL,
                INFINITE)
            == CGameObjectArray::SUCCESS) {
            delete this;
        }
        return;
    }

    CPoint ptOldGrid(m_pos.x / CPathSearch::GRID_SQUARE_SIZEX, m_pos.y / CPathSearch::GRID_SQUARE_SIZEY);

    m_posExactX += m_deltaX;
    m_posExactY += m_deltaY;
    m_pos.x = m_posExactX >> CParticle::RESOLUTION_INC;
    m_pos.y = ((m_posExactY * 3) / 4) >> CParticle::RESOLUTION_INC;

    if (m_pos.x < 0
        || m_pos.y < 0
        || m_pos.x >= m_pArea->m_cInfinity.nAreaX
        || m_pos.y >= m_pArea->m_cInfinity.nAreaY) {
        RemoveFromArea();
        if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
                CGameObjectArray::THREAD_ASYNCH,
                NULL,
                INFINITE)
            == CGameObjectArray::SUCCESS) {
            delete this;
        }
        return;
    }

    CPoint ptGrid(m_pos.x / CPathSearch::GRID_SQUARE_SIZEX, m_pos.y / CPathSearch::GRID_SQUARE_SIZEY);
    if (ptGrid.x != ptOldGrid.x || ptGrid.y != ptOldGrid.y) {
        SHORT nTableIndex;
        if (m_pArea->m_search.GetLOSCost(ptGrid, m_terrainTable, nTableIndex, FALSE) == CPathSearch::COST_IMPASSABLE) {
            RemoveFromArea();
            if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Delete(m_id,
                    CGameObjectArray::THREAD_ASYNCH,
                    NULL,
                    INFINITE)
                == CGameObjectArray::SUCCESS) {
                delete this;
            }
            return;
        }
    }

    m_targetMap.Service();
    m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);

    if (m_targetPos.x < m_pos.x + 32
        && m_targetPos.x > m_pos.x - 32
        && m_targetPos.y < m_pos.y + 24
        && m_targetPos.y > m_pos.y - 24) {
        OnArrival();
    } else {
        CProjectileSingleTarget::AIUpdate();
    }
}

// 0x580B30
// Place the bolt's end m_beamRange from the CASTER along the caster->target
// heading (exe 0x580BA7 passes the shared object's GetPos point as
// sub_5847B0's base and the picked point only through dx/dy), then launch
// through the base.
void CProjectileLightningBolt::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    CGameObject* pSource;
    if (g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(
            source, CGameObjectArray::THREAD_ASYNCH, &pSource, INFINITE)
        == CGameObjectArray::SUCCESS) {
        const CPoint& casterPos = pSource->GetPos();
        CPoint endPoint = IcewindMisc::sub_5847B0(casterPos,
            targetPos.x - casterPos.x, targetPos.y - casterPos.y, m_beamRange);
        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(
            source, CGameObjectArray::THREAD_ASYNCH, INFINITE);
        CProjectileSingleTarget::Fire(pArea, source, target, endPoint, nHeight, nType);
    }
}

// 0x580C00
CProjectile851554::CProjectile851554()
    : CProjectileSingleTarget(CResRef("MFMissT"))
{
    field_1D8 = 1;
    m_speed = static_cast<SHORT>(m_speed << 1);
    m_targetMap.m_pOwner = this;
    m_targetMap.m_nRange = 70;
    m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    m_bHasHeight = TRUE;
    field_1C2 = TRUE;
    m_fireSoundRef = "TRA_55";
}

// 0x580E10
// A Force Missile lands: everything within 70 of it (m_nRange) takes 1 point
// of magic damage per level of the caster (saving throw bits 0x8), then the
// missile gives its own effects to its target. A target immune to the
// projectile takes the plain arrival and nobody is splashed.
// NOTE: With the target or the caster gone the original returns without
// removing the missile (0x580E5E, 0x580F72), and leaks its effects in the
// second case; ours frees them.
void CProjectile851554::OnArrival()
{
    CGameObjectArray* pObjects = g_pBaldurChitin->GetObjectGame()->GetObjectArray();

    CGameObject* pTarget;
    BYTE rc = pObjects->GetShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        &pTarget,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    BOOL bImmune = pTarget->GetObjectType() == CGameObject::TYPE_SPRITE
        && static_cast<CGameSprite*>(pTarget)->m_derivedStats.m_cImmunitiesProjectile.OnList(m_projectileType);

    pObjects->ReleaseShare(m_targetId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    if (bImmune) {
        CProjectile::OnArrival();
        return;
    }

    // The missile's own effects step aside while the tracker hands out the
    // splash.
    CTypedPtrList<CPtrList, CGameEffect*> effects(10);
    LONG nDamage = 7;
    POSITION pos = m_effectList.GetHeadPosition();
    while (pos != NULL) {
        CGameEffect* pEffect = m_effectList.GetNext(pos);
        nDamage = static_cast<BYTE>(pEffect->m_casterLevel);
        effects.AddTail(pEffect);
    }
    m_effectList.RemoveAll();

    CGameObject* pSource;
    rc = pObjects->GetShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        &pSource,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        while (!effects.IsEmpty()) {
            delete effects.RemoveHead();
        }
        return;
    }

    CGameEffect* pSplash = IcewindMisc::sub_585380(pSource, 0, 0, nDamage, 4, 0x8); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    pSplash->m_sourceRes = "SpWi422";
    AddEffect2(pSplash);

    pObjects->ReleaseShare(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    m_targetMap.Service();

    // NOTE: The original drops the splash effect without freeing it.
    m_effectList.RemoveAll();
    delete pSplash;

    pos = effects.GetHeadPosition();
    while (pos != NULL) {
#ifdef IWD2R_IWD2EE
        IWD2EE_SEAM(0x581025, "IEex_Projectile_Patch.lua:85", iwd2ee::OnAddEffectToProjectile(this, static_cast<CGameEffect*>(effects.GetAt(pos))));
#endif
        m_effectList.AddTail(effects.GetNext(pos));
    }

    CProjectile::OnArrival();
}

// 0x581060
CProjectile8515DC::CProjectile8515DC()
    : CProjectileSingleTarget(CResRef("AScorcT"))
{
    m_deltaZ = 0;
    m_bGlow = FALSE;
    m_animation->FrameSet(0);
    field_1C2 = 0;
    field_1D4 = 0;
    field_1D8 = 16;
    m_fireSoundRef = "TRA_M04";
    CSize size;
    m_animation->GetFrameSize(0, 0, size, FALSE);
    m_speed = static_cast<SHORT>(static_cast<LONG>(static_cast<DWORD>(size.cy) * 3) / 4);
    m_callBackProjectile = -1;
    m_sVisualEffect = "";
    field_182 = -1;
    m_bHasHeight = TRUE;
    field_1C2 = 1;
    m_nSegments = 0;
    m_lifeSpan = 10;
}

// 0x581170
void CProjectile8515DC::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    CProjectileSingleTarget::Fire(pArea, source, target, targetPos, nHeight, nType);
    DeliverEffects();
}

// 0x5811B0
// One tick of the beam: the Scorcher's (0x57B210) without its strikes. It ends
// with its ten ticks, follows the target, turns the caster to it and spans
// the segments from the caster's launch point.
void CProjectile8515DC::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_lifeSpan == 0) {
        RemoveSelf();
        return;
    }

    m_lifeSpan--;
    m_animation->FrameAdvance();

    if (m_targetId != CGameObjectArray::INVALID_INDEX) {
        CGameObject* pTarget;
        BYTE rc = pGame->GetObjectArray()->GetShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            &pTarget,
            INFINITE);
        if (rc != CGameObjectArray::SUCCESS) {
            RemoveSelf();
            return;
        }

        if (m_pArea != pTarget->m_pArea) {
            LONG nTargetId = m_targetId;
            RemoveSelf();
            pGame->GetObjectArray()->ReleaseShare(nTargetId,
                CGameObjectArray::THREAD_ASYNCH,
                INFINITE);
            return;
        }

        m_targetPos = pTarget->GetPos();
        m_deltaZ = pTarget->m_posZ - m_posZ;
        pGame->GetObjectArray()->ReleaseShare(m_targetId,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    } else {
        m_deltaZ = 0;
    }

    CGameObject* pSource;
    BYTE rc;
    do {
        rc = pGame->GetObjectArray()->GetDeny(m_sourceId,
            CGameObjectArray::THREAD_ASYNCH,
            &pSource,
            INFINITE);
    } while (rc == CGameObjectArray::SHARED);

    if (rc != CGameObjectArray::SUCCESS) {
        return;
    }

    if (pSource->GetObjectType() == CGameObject::TYPE_SPRITE) {
        CGameSprite* pSprite = static_cast<CGameSprite*>(pSource);
        m_nDirection = pSprite->GetDirection(m_targetPos);
        pSprite->SetDirection(m_nDirection);
    } else {
        m_nDirection = GetDirection(m_targetPos);
    }
    SetSequenceDirection(NULL);

    pGame->GetObjectArray()->ReleaseDeny(m_sourceId,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    GetSourcePosition(m_sourceId, m_pos, TRUE);

    m_posExactX = m_pos.x << CGameSprite::EXACT_SCALE;
    m_posExactY = ((m_pos.y << CGameSprite::EXACT_SCALE) << 2) / 3;

    LONG dx = m_targetPos.x - m_pos.x;
    LONG dy = (m_targetPos.y << 2) / 3 - (m_pos.y << 2) / 3;
    LONG nDistance = static_cast<LONG>(sqrt(static_cast<double>(dx * dx + dy * dy)) + 0.5);
    // NOTE: The original divides by m_speed (0x5814C2) and by the BYTE
    // segment count (0x5814DD, 0x5814F0) unchecked, as the Scorcher does.
    if (nDistance == 0 || m_speed == 0) {
        m_lifeSpan = 0;
        m_nSegments = 0;
    } else {
        m_nSegments = static_cast<BYTE>((m_speed + nDistance - 1) / m_speed);
        if (m_nSegments != 0) {
            m_deltaX = dx * (1 << CGameSprite::EXACT_SCALE) / m_nSegments;
            m_deltaY = dy * (1 << CGameSprite::EXACT_SCALE) / m_nSegments;
        }
    }

    m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ);
}

// 0x581520
// The Scorcher's Render (0x57B780) again, for this class.
void CProjectile8515DC::Render(CGameArea* pArea, CVidMode* pVidMode, int nSurface)
{
    // DEVIATION: Smooth Motion, drawn where it glides.
    const auto [m_pos, m_posZ] = render::smooth_motion::Drawn(*this);
    // __FILE__: C:\Projects\Icewind2\src\Baldur\IcewindCProjectiles.cpp
    // __LINE__: 3167
    if (pVidMode == NULL) {
        CUtil::UtilAssert(3167, "C:\\Projects\\Icewind2\\src\\Baldur\\IcewindCProjectiles.cpp", "pVidMode != NULL", NULL);
    }

    CInfinity* pInfinity = m_pArea->GetInfinity();
    // 0x581559, 0x5816AA: compared signed.
    const SHORT nDirection = static_cast<SHORT>(field_1DA);
    DWORD flags = 0x200;
    if (CGameSprite::DIR_N < nDirection) {
        flags |= CInfinity::MIRROR_FX;
    }
    if (CGameSprite::DIR_W < nDirection && nDirection < CGameSprite::DIR_E) {
        flags |= CInfinity::MIRROR_FX_UPDOWN;
    }
    CRect viewport(pInfinity->nCurrentX, pInfinity->nCurrentY,
        pInfinity->nCurrentX + pInfinity->rViewPort.Width(),
        pInfinity->nCurrentY + pInfinity->rViewPort.Height());
    CPoint point(m_pos.x, m_pos.y - m_posZ + m_pArea->GetHeightOffset(m_pos, m_listType));
    CPoint reference;
    CSize size;
    m_animation->GetCurrentCenterPoint(reference, FALSE);
    m_animation->GetCurrentFrameSize(size, FALSE);
    CRect bounds;
    bounds.SetRect(0, 0, size.cx, size.cy);
    for (BYTE index = 0; index < m_nSegments; ++index) {
        SHORT tile = static_cast<SHORT>(static_cast<SHORT>(point.y / CVisibilityMap::SQUARE_SIZEY)
                * m_pArea->m_visibility.m_nWidth
            + point.x / CVisibilityMap::SQUARE_SIZEX);
        if (!m_pArea->m_visibility.IsTileVisible(tile)) {
            continue;
        }
        CRect gcBounds;
        gcBounds.left = CGameSprite::DIR_N < nDirection
            ? reference.x - bounds.right + point.x + bounds.left
            : point.x - reference.x;
        gcBounds.top = CGameSprite::DIR_W < nDirection && nDirection < CGameSprite::DIR_E
            ? bounds.top - bounds.bottom + reference.y + point.y
            : point.y - reference.y;
        gcBounds.right = gcBounds.left + bounds.Width();
        gcBounds.bottom = gcBounds.top + bounds.Height();
        CRect intersection;
        intersection.IntersectRect(gcBounds, viewport);
        if (intersection.IsRectEmpty()) {
            continue;
        }
        flags |= CInfinity::FXPREP_COPYFROMBACK;
        pInfinity->FXPrep(bounds, flags, nSurface, point, reference);
        if (pInfinity->FXLock(bounds, flags)) {
            pInfinity->FXRender(m_animation, reference.x, reference.y, flags, 0);
            pInfinity->FXRenderClippingPolys(point.x, point.y, 0, reference, gcBounds, FALSE, flags);
            pInfinity->FXUnlock(flags, NULL, CPoint(0, 0));
            pInfinity->FXBltFrom(nSurface, bounds, point.x, point.y, reference.x, reference.y, flags);
        }
        INT step = index + 1;
        point.x = static_cast<LONG>(static_cast<DWORD>(m_deltaX) * step + static_cast<DWORD>(m_posExactX))
            >> CGameSprite::EXACT_SCALE;
        LONG scaledY = static_cast<LONG>((static_cast<DWORD>(m_deltaY) * step + static_cast<DWORD>(m_posExactY)) * 3);
        point.y = ((scaledY / 4) >> CGameSprite::EXACT_SCALE) - m_posZ
            + m_pArea->GetHeightOffset(m_pos, m_listType);
        if (m_deltaZ > 0) {
            point.y -= step < m_deltaZ ? step : m_deltaZ;
        } else if (m_deltaZ < 0) {
            LONG delta = static_cast<LONG>(0u - static_cast<DWORD>(m_deltaZ));
            point.y = static_cast<LONG>(static_cast<DWORD>(point.y)
                + static_cast<DWORD>(step < delta ? step : delta));
        }
    }
}

static void __stdcall SpawnCorcatCreature(CGameArea* pArea, const CPoint& pt, SHORT nDirection);

// 0x5818F0
// __stdcall: the exe returns `ret 0xC` (0x581C82), callee-cleaned three args.
// Type 352's Fire: a host-only routine that spawns five fixed "corcat"
// creature sprites at grid positions around 0xB00/0x800 with facings 14/14/
// 14/12/12. It ignores every argument but pArea. The exe's first check is
// `g_pChitin+0x1033 == 1` (CNetwork::m_bIsHost), so a client skips it; single
// player does host the null-provider session (CScreenConnection::
// OnNewGameButtonClick -> CNetwork::HostNewSession sets m_bIsHost), so the
// body runs in SP. This is not a CInfinity render path: the helper below is
// a creature-file/sprite/object-array routine (see 5819B0.md).
void CProjectile84DAD4::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    (void)source;
    (void)target;
    (void)targetPos;
    (void)nHeight;
    (void)nType;

    if (g_pChitin->cNetwork.GetSessionHosting() != TRUE) {
        return;
    }

    SpawnCorcatCreature(pArea, CPoint(0xB72, 0x737), 14);
    SpawnCorcatCreature(pArea, CPoint(0xAE1, 0x6FA), 14);
    SpawnCorcatCreature(pArea, CPoint(0xAE8, 0x772), 14);
    SpawnCorcatCreature(pArea, CPoint(0xA61, 0x7F5), 12);
    SpawnCorcatCreature(pArea, CPoint(0xB00, 0x814), 12);
}

// 0x5819B0
// The unnamed spawner Fire calls: it builds a throwaway CGameSprite from the
// fixed CRE "corcat" through a one-time CCreatureFile load, re-sets the
// resref, takes the sprite back from the object array by id, asserts its
// animation, adds it to the area on the given search-grid point with the
// animation list type, and sets the facing. The exe's static CString
// (0x8E52C0, guarded by 0x8E4EB0, destructor registered at 0x581C90) is the
// function-local `static CString` below.
void __stdcall SpawnCorcatCreature(CGameArea* pArea, const CPoint& pt, SHORT nDirection)
{
    static CString s_corcat = "corcat";

    CCreatureFile creatureFile;
    creatureFile.SetResRef(CResRef(s_corcat), TRUE, TRUE);

    // DEVIATION: neither game has the creature, and the exe stops at it
    // (0x581B25, the assertion in CGameSprite::Unmarshal 0x70CF90).
    if (creatureFile.pRes == NULL) {
        return;
    }

    CGameSprite* pNewSprite = new CGameSprite(creatureFile.GetData(),
        creatureFile.GetDataSize(),
        0,
        0,
        static_cast<DWORD>(-1),
        0,
        0,
        0x7FFFFFFF,
        CPoint(-1, -1),
        0);
    // NOTE: the exe's only null test sits between the allocation and the
    // ctor (0x581AF2: on NULL it skips the ctor but still runs the resref
    // setup below -- undefined behaviour on OOM), and its later test at
    // 0x581B61 (after SetResRef/ReleaseData) is dead: a NULL sprite already
    // crashed there.  The port checks once, here, cleanly (never copy the
    // UB) -- same reachable behaviour for any non-NULL allocation, which is
    // the only defined case.
    if (pNewSprite == NULL) {
        creatureFile.ReleaseData();
        return;
    }

    pNewSprite->SetResRef(CResRef(creatureFile.GetResRef().GetResRefStr()));
    creatureFile.ReleaseData();

    pNewSprite->SetResRef(CResRef(s_corcat));

    LONG nID = pNewSprite->m_id;
    CGameObject* pObject;
    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetDeny(nID,
        CGameObjectArray::THREAD_ASYNCH,
        &pObject,
        INFINITE);
    if (rc == CGameObjectArray::SUCCESS) {
        CGameSprite* pSprite = static_cast<CGameSprite*>(pObject);

        UTIL_ASSERT(pSprite->m_animation.m_animation != NULL);

        BYTE nListType = pSprite->m_animation.m_animation->GetListType();
        CPoint pos(pt.x * CPathSearch::GRID_SQUARE_SIZEX,
            pt.y * CPathSearch::GRID_SQUARE_SIZEY);

        pSprite->AddToArea(pArea, pos, 0, nListType);
        pSprite->SetFacing(nDirection);

        g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseDeny(nID,
            CGameObjectArray::THREAD_ASYNCH,
            INFINITE);
    }
}

// 0x581CA0
CProjectileWallOfFire::CProjectileWallOfFire()
    : CProjectileSingleTarget(CResRef("WoFireX"))
{
    m_nLifetime = 500;
    field_2B2 = 0;
    field_1D8 = 16;
    m_targetMap.m_pOwner = this;
    m_targetMap.m_nRange = 70;
    m_targetMap.field_36 = 20;
    m_targetMap.m_strikeInterval = 20;
    m_targetMap.m_servicePeriod = 5;
    m_visualEffect.sub_586A90(TRUE); // re-lint: disable RE004 (address-named in this tree; rename is Ghidra-first)
    field_1DE = FALSE;
    m_speed = static_cast<SHORT>(m_speed * 3);
    m_bHasHeight = FALSE;
    field_1C2 = FALSE;
    m_fireSoundRef = "AFT_P21";
    m_loopFireSound = TRUE;
}

// 0x581DD0
// NOTE: Only the counter is spelled here; the exe's member teardown is the
// compiler's.
CProjectileWallOfFire::~CProjectileWallOfFire()
{
    CInfGame::dword_8E52F0--;
    if (CInfGame::dword_8E52F0 < 0) {
        CInfGame::dword_8E52F0 = 0;
    }
}

// 0x581F40
// The moonlight wall's tick (0x580550), counter aside.
void CProjectileWallOfFire::AIUpdate()
{
    CInfGame* pGame = g_pBaldurChitin->GetObjectGame();
    if (pGame->m_nTimeStop != 0 && pGame->m_nTimeStopCaster != m_id) {
        return;
    }

    if (m_nLifetime <= 0 || m_targetMap.m_bDone == 1) {
        // NOTE: The destructor takes one off again and stops at 0. The
        // moonlight wall's tick has no such line.
        CInfGame::dword_8E52F0--;
        RemoveSelf();
        return;
    }

    if (field_2B2 == 1) {
        m_nLifetime--;
        m_targetMap.Service();
    }

    CProjectileSingleTarget::AIUpdate();
}

// 0x581FF0
// The moonlight wall's Fire (0x580600) with a counter of its own (0x8E52F0).
void CProjectileWallOfFire::Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType)
{
    if (CInfGame::dword_8E52F0 >= 1) {
        // NOTE: The original leaks the projectile here and below. Counted
        // first, as the destructor takes one off.
        CInfGame::dword_8E52F0++;
        delete this;
        return;
    }

    CInfGame::dword_8E52F0++;

    CGameObject* pSource;
    BYTE rc = g_pBaldurChitin->GetObjectGame()->GetObjectArray()->GetShare(source,
        CGameObjectArray::THREAD_ASYNCH,
        &pSource,
        INFINITE);
    if (rc != CGameObjectArray::SUCCESS) {
        delete this;
        return;
    }

    m_targetMap.SetCorners(pSource->GetPos(), targetPos);

    g_pBaldurChitin->GetObjectGame()->GetObjectArray()->ReleaseShare(source,
        CGameObjectArray::THREAD_ASYNCH,
        INFINITE);

    CProjectileSingleTarget::Fire(pArea, source, target, targetPos, nHeight, nType);
    m_pos = targetPos;
}

// 0x5820B0
// The Wall of Fire's copy of the shared arrival body (see
// CProjectileWallOfMoonlight::OnArrival; the exe holds one function at slot
// 0x70 of both 0x8514CC and 0x851664, which COMDAT folding reproduces here).
void CProjectileWallOfFire::OnArrival()
{
    if (field_2B2 != 0) {
        field_2B2 = 1;
        field_1DE = TRUE;
        return;
    }

    m_loopSound.SetResRef(CResRef("ARE_P22"), TRUE, TRUE);
    m_loopSound.SetFireForget(TRUE);
    m_loopSound.SetChannel(15, reinterpret_cast<DWORD_PTR>(m_pArea));
    m_loopSound.Play(m_pos.x, m_pos.y, 0, FALSE);

    field_2B2 = 1;
    field_1DE = TRUE;
}
