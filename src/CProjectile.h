#ifndef CPROJECTILE_H_
#define CPROJECTILE_H_

#include "CGameObject.h"
#include "CSound.h"
#include "mfc.h"

class CGameAIBase;
class CGameArea;
class CGameEffect;
class CGameSprite;

/* The VC6 original compiles the projectile family packed to 2 (ctor 0x529490
 * news sizeof(CProjectile) == 0x192 and constructs the effect list at 0x7E as
 * a plain CPtrList). Keep std:: templates OUTSIDE this push (ODR safety, see
 * CMessage.h). */
#pragma pack(push, 2)

class CProjectile : public CGameObject {
public:
    CProjectile();
    /* 0000 */ ~CProjectile() override;
    /* 002C */ BOOLEAN CompressTime(DWORD deltaTime) override;
    /* 0068 */ BOOLEAN IsProjectile() override;
    /* 006C */ virtual void Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType);
    /* 0070 */ virtual void OnArrival();
    /* 0074 */ virtual void RemoveSelf();
    /* 0078 */ virtual void DeliverEffects();
    /* 007C */ virtual void CallBack();

    static CProjectile* DecodeProjectile(WORD nProjectileType, CGameAIBase* pSprite, BYTE nUnknown);
    // NOTE: It returns NULL, after an assert, only for a type it does not
    // know; the original's callers (0x482073, 0x56024E, 0x5759FC, 0x586E1C,
    // 0x762526) use the result without a NULL check.
    static CProjectile* DecodeSpellHitProjectile(DWORD nType, CGameSprite* pSprite, BOOLEAN bPriest);

    void AddEffect(CGameEffect* pEffect);
    void AddEffect2(CGameEffect* pEffect);
    void ClearEffects();
    LONG DetermineHeight(CGameSprite* pSprite);
    SHORT GetDirection(CPoint target);
    BOOL IsTargetImmune(CGameSprite* pSprite);
    void PlaySound(CResRef resRef, BOOL loop, BOOL fireAndForget);
    static void GetSourcePosition(LONG nObjectId, CPoint& pt, BOOLEAN bLaunchOffset);
    static SHORT GetLaunchOffset(CGameSprite* pSprite);

    /* 006E */ WORD m_projectileType;
    /* 0070 */ SHORT m_speed;
    /* 0072 */ LONG m_sourceId;
    /* 0076 */ LONG m_targetId;
    /* 007A */ LONG m_callBackProjectile;
    /* 007E */ CTypedPtrList<CPtrList, CGameEffect*> m_effectList;
    /* 009A */ WORD m_nSparkleColour;
    /* 009C */ LONG m_posExactX;
    /* 00A0 */ LONG m_posExactY;
    /* 00A4 */ LONG m_deltaX;
    /* 00A8 */ LONG m_deltaY;
    /* 00AC */ LONG m_driftX;
    /* 00B0 */ LONG m_driftY;
    /* 00B4 */ LONG m_randomMinX;
    /* 00B8 */ LONG m_randomMinY;
    /* 00BC */ LONG m_randomMaxX;
    /* 00C0 */ LONG m_randomMaxY;
    /* 00C4 */ BOOL m_bTrackTargetHeight;
    /* 00C8 */ CPoint m_targetPos;
    /* 00D0 */ BYTE m_terrainTable[16];
    /* 00E0 */ WORD m_driftDecay;
    /* 00E2 */ BOOL m_bSparkle;
    /* 00E6 */ DWORD field_E6;
    /* 00EA */ CGameArea* m_pArea;
    /* 00EE */ CSound m_sound;
    /* 0152 */ CResRef m_fireSoundRef;
    /* 015A */ BOOL m_loopFireSound;
    /* 015E */ CResRef m_arrivalSoundRef;
    /* 0166 */ BOOL m_loopArrivalSound;
    /* 016A */ BOOLEAN m_bHasHeight;
    /* 016C */ SHORT m_nStartHeight;
    /* 016E */ SHORT m_nCurrentHeight;
    /* 0170 */ LONG m_nStartDistance;
    /* 0174 */ LONG field_174;
    /* 0178 */ LONG field_178;
    /* 017C */ BYTE field_17C;
    /* 017E */ CString m_sVisualEffect;
    /* 0182 */ LONG field_182;
    /* 0186 */ DWORD m_nSpellLevel;
    /* 018A */ CResRef m_sourceRes;
};

// The projectile DecodeProjectile builds for type 1 and, as its fallback, for
// a type it does not know: it has no animation and delivers its effects the
// moment it is fired (vtable 0x84D8B8).
class CProjectile84D8B8 : public CProjectile {
public:
    CProjectile84D8B8();
    /* 006C */ void Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType) override;
};

// Type 352's projectile (vtable 0x84DAD4): a memberless direct CProjectile
// subclass — the decoder news exactly sizeof(CProjectile) (0x192), calls the
// constructor and nothing else. Its ctor stamps the base vtable 0x84D7B8
// mid-construction before installing its own. Against CProjectile's
// 32-entry vtable 0x84D7B8 it overrides only the deleting dtor (0x529E30,
// the compiler-generated half of an empty memberless dtor) and Fire
// (0x5818F0 — a host-only routine that spawns the fixed "corcat" creature
// sprites; ported as Fire/0x5818F0 and its helper 0x5819B0).
class CProjectile84DAD4 : public CProjectile {
public:
    CProjectile84DAD4();
    // Slot 0x6C: the host-only "corcat" spawner. Slot 0x00 stays the
    // compiler-generated scalar deleting destructor (the class has no
    // member of its own), so it is not declared.
    /* 006C */ void Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType) override;
};

// Type 261's projectile (vtable 0x85112C): a memberless direct
// CProjectile84D8B8 subclass — the decoder news exactly
// sizeof(CProjectile) (0x192) and calls the constructor and nothing
// else. Against the base's 32-entry vtable 0x84D8B8 it overrides only
// the deleting dtor (0x57F360 — the scalar half 0x57F380 is a jmp
// straight to CProjectile's 0x51E9B0; ours implicit, the
// CProjectile84DAD4 precedent) and DeliverEffects (0x57E1D0).
class CProjectile85112C : public CProjectile84D8B8 {
public:
    CProjectile85112C();
    /* 0078 */ void DeliverEffects() override; // 0x57E1D0
};

// Type 312's projectile (vtable 0x85133C): a memberless direct CProjectile
// subclass — the decoder news exactly sizeof(CProjectile) (0x192) and calls
// the constructor and nothing else. Its ctor has the base CProjectile
// constructor (0x529490) inlined whole, stamping the base vtable 0x84D7B8
// mid-construction before installing its own (the 0x530790 / 0x529CE0
// shape). Against CProjectile's 32-entry vtable 0x84D7B8 it overrides only
// the deleting dtor (0x57F360 — the ICF fold shares this thunk with
// CProjectile85112C's; the scalar half 0x57F380 is a jmp straight to
// CProjectile's 0x51E9B0; ours implicit, the CProjectile84DAD4 precedent)
// and Fire (0x57F390, the four-bolt spread declared below).
class CProjectile85133C : public CProjectile {
public:
    CProjectile85133C();
    // 0x57F390. Fires four LightningBolt carriers in a cross around the
    // source-to-target line: the target itself, then source + (-dy, dx),
    // source + (dy, -dx) (the two perpendiculars) and source + (-dx, -dy)
    // (straight behind the caster). Each carrier is retuned to a 300-long
    // rake (range 50, speed 20, 16 directions, TRA_09) and receives a copy
    // of this projectile's effects before it launches.
    /* 006C */ void Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType) override;
};

/* exe: ctor 0x529490 — `lea edi,[esi+0x7E]` then `push 0xA;
 * mov ecx,edi; call 0x7FB239 CPtrList_Construct`; the area decoders news
 * exactly sizeof(CProjectile) == 0x192. */
static_assert(sizeof(void*) != 4 || offsetof(CProjectile, m_effectList) == 0x7E, "CProjectile::m_effectList @0x7E (exe 0x529490 ctor)");
static_assert(sizeof(void*) != 4 || offsetof(CProjectile, m_sourceRes) == 0x18A, "CProjectile::m_sourceRes @0x18A (last member)");
static_assert(sizeof(void*) != 4 || sizeof(CProjectile) == 0x192, "sizeof(CProjectile) == 0x192 (exe ctor 0x529490 news 0x192)");

#pragma pack(pop)

#endif /* CPROJECTILE_H_ */
