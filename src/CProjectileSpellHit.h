#ifndef CPROJECTILESPELLHIT_H_
#define CPROJECTILESPELLHIT_H_

#include "CProjectileSingleTarget.h"

// The animation a spell plays on its target, built by
// DecodeSpellHitProjectile (vtable 0x851234). It delivers its effects the
// moment it is fired and only plays its animation and sound.
// Packed to 2 like its bases (exe sizeof 0x2BA: m_bPickRandomSequence and
// m_bDestroyOnEndOfSequence sit at 0x2B8/0x2B9 with no gap after the
// 0x2B4 LONG).
#pragma pack(push, 2)
class CProjectileSpellHit : public CProjectileSingleTarget {
public:
    CProjectileSpellHit(CString sResRef, const IcewindCVisualEffect& visualEffect);
    /* 000C */ void AIUpdate() override;
    /* 006C */ void Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType) override;

    /* 02AE */ BOOLEAN m_bDrawBehind;
    /* 02AF */ BOOLEAN m_bLoopingSequence;
    /* 02B0 */ DWORD m_nLoopingSequence;
    /* 02B4 */ LONG m_nLoopCount;
    /* 02B8 */ BOOLEAN m_bPickRandomSequence;
    /* 02B9 */ BOOLEAN m_bDestroyOnEndOfSequence;
};

/* exe sizeof 0x2BA (IEexHelper; the base fixes carry 0x19A/0x1DC here). */
static_assert(sizeof(void*) != 4 || offsetof(CProjectileSpellHit, m_bDrawBehind) == 0x2AE, "CProjectileSpellHit::m_bDrawBehind @0x2AE (first own member)");
static_assert(sizeof(void*) != 4 || offsetof(CProjectileSpellHit, m_bDestroyOnEndOfSequence) == 0x2B9, "CProjectileSpellHit::m_bDestroyOnEndOfSequence @0x2B9 (last member)");
static_assert(sizeof(void*) != 4 || sizeof(CProjectileSpellHit) == 0x2BA, "sizeof(CProjectileSpellHit) == 0x2BA");

#pragma pack(pop)

#endif /* CPROJECTILESPELLHIT_H_ */
