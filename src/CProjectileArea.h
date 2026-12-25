#ifndef CPROJECTILEAREA_H_
#define CPROJECTILEAREA_H_

#include "CAIObjectType.h"
#include "CProjectileSingleTarget.h"
#include "TString.h"
#include "compat/exe_container.h"

#include <list>
#include <map>
#include <set>
#include <vector>

// An animation and a sound the explosion object of an area projectile plays.
// The string members are TString (16 bytes), not std::string: the flat build
// sites 0x56FDC0/0x56FE30 write two {byte @0, dword @4/8/0xc} objects and the
// IcewindCVisualEffect at 0x20, and the dtor 0x56F1F0 runs TString::Tidy
// (0x448D50) over the m_sound copies at +0x4F2/+0x51E/+0x550.
// The whole projectile-area family is packed to 2: Explosion2 keeps BYTE
// field_2C at 0x2C with LONG field_2E right behind it (no 4-byte gap —
// `mov dword ptr [esi+0x2e], 0x7fffffff` at 0x56FE19), and Explosion3 runs
// to sizeof 0x46 — both impossible unpacked. (std:: headers above are
// outside the push; on x86 the std:: members here are all dword/pointer-
// sized, so pack(2) leaves them unchanged, cf. CDerivedStats.h.)
#pragma pack(push, 2)
class CProjectileAreaExplosion {
public:
    /* 0000 */ TString m_animation;
    /* 0010 */ TString m_sound;
    /* 0020 */ IcewindCVisualEffect m_visualEffect;
};

class CProjectileAreaExplosion2 : public CProjectileAreaExplosion {
public:
    // 0x56FDC0
    CProjectileAreaExplosion2();

    /* 002C */ BYTE field_2C;
    /* 002E */ LONG field_2E;
};

// The points an area projectile's explosion burned (the third
// description's, 0x14 bytes): the explosion adds one for each try at a
// lingering piece, taken (m_bTaken) where a piece was made; a wandering
// piece moves to a free one when its sequence ends. The pieces share it
// and the last one deletes it (m_nRefCount).
class CProjectileAreaPoints {
public:
    class Point {
    public:
        Point(LONG x, LONG y, BYTE bTaken);

        /* 0000 */ LONG x;
        /* 0004 */ LONG y;
        /* 0008 */ BYTE m_bTaken;
    };

    CProjectileAreaPoints();

    /* 0004 */ std::vector<Point> m_points;
    /* 0010 */ LONG m_nRefCount;
};

class CProjectileAreaExplosion3 : public CProjectileAreaExplosion {
public:
    // 0x56FE30
    CProjectileAreaExplosion3();

    LONG GetChanceRange();

    /* 002C */ CProjectileAreaPoints* m_pPoints;
    /* 0030 */ LONG field_30;
    /* 0034 */ BYTE field_34;
    /* 0035 */ BYTE field_35;
    /* 0036 */ BYTE field_36;
    /* 0038 */ LONG field_38;
    /* 003C */ LONG field_3C;
    /* 0040 */ LONG field_40;
    /* 0044 */ BYTE field_44;
};

// The projectile that affects everything in a radius around the point it
// reaches (vtable 0x84F1C4). Once it has exploded it fires its secondary
// projectile (type m_nSecondaryType + 1) with a copy of its effects at each
// target found, every m_nHitModulus-th time a target is found.
// 0x5705D0 (send factory for the screen-shake message), called by the Tremor's
// Fire (0x575C90); named after the message it queues.
void SendScreenShakeMessage(LONG nId);

class CProjectileArea : public CProjectileSingleTarget {
public:
    CProjectileArea(WORD nRadius);
    // 0x56F1F0
    /* 0000 */ ~CProjectileArea() override;
    /* 000C */ void AIUpdate() override;
    /* 004C */ void Render(CGameArea* pArea, CVidMode* pVidMode, int a3) override;
    /* 006C */ void Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType) override;
    /* 0070 */ void OnArrival() override;
    /* 0088 */ virtual void sub_88();
    /* 008C */ virtual LONG GetDuration(BYTE nUnknown);
    /* 0090 */ virtual std::list<LONG> GetTargets();
    /* 0094 */ virtual void ApplyToTargets(std::list<LONG>& targets);
    /* 0098 */ virtual void CreateSecondary(LONG nTargetId);

    void TargetEnemy(CGameAIBase* pCaster);
    void TargetFriend(CGameAIBase* pCaster);
    void SetTravelAnimation(CResRef resRef);

    /* 02AE */ WORD m_nRadius;
    // Two unnamed bytes: m_nSecondaryType sits at exe 0x2B2, and under
    // pack(2) natural padding cannot produce that gap — declare it.
    /* 02B0 */ BYTE field_2B0[2];
    /* 02B2 */ WORD m_nSecondaryType;
    /* 02B4 */ WORD field_2B4;
    /* 02B6 */ BOOL m_bExploded;
    /* 02BA */ WORD field_2BA;
    /* 02BC */ WORD field_2BC;
    /* 02BE */ CAIObjectType m_targetType;
    /* 02FA */ DWORD field_2FA;
    /* 02FE */ BYTE field_2FE;
    /* 02FF */ BYTE field_2FF;
    /* 0300 */ BOOL m_bCheckForNonSprites;
    /* 0304 */ BOOL m_bAnimation1;
    /* 0308 */ CVidCell m_animation1;
    /* 03E2 */ BOOL m_bAnimation2;
    /* 03E6 */ CVidCell m_animation2;
    /* 04C0 */ LONG m_nDuration;
    /* 04C4 */ ExeMap<LONG, LONG> m_targetHits;
    // The exe container at 0x4C4 occupies 0x10 (m_nTriggerInterval follows
    // at 0x4D4): the dtor 0x56F1F0 walks it with CircularLinkedList_GetLastNode
    // (0x5F9AA0) over a node array at +4 that it then operator-deletes, and
    // zeroes +0xC (0x56F33B-0x56F35D) — a node list, not a std::map. Ours is
    // a placeholder (ExeMap<LONG,LONG>: std::map, 8 bytes on every 32-bit
    // build, compat/exe_container.h); pad the stride until a real container
    // port replaces it.
    /* 04CC */ BYTE field_4CC[8];
    /* 04D4 */ LONG m_nTriggerInterval;
    /* 04D8 */ LONG m_nTriggerCountdown;
    /* 04DC */ LONG m_nHitModulus;
    /* 04E0 */ BOOLEAN m_bTravels;
    /* 04E2 */ CProjectileAreaExplosion m_explosion1;
    /* 050E */ CProjectileAreaExplosion2 m_explosion2;
    /* 0540 */ CProjectileAreaExplosion3 m_explosion3;
    /* 0586 */ CSound m_explosionSound;
    /* 05EA */ CSound m_loopingSound;
    /* 064E */ ExeSet<LONG> m_excludedTargets;
    // VC6's std::set<LONG> occupies 0x10 here (the exe struct runs to 0x65E
    // with the leaves' first member right behind it — IEexHelper shows
    // 0x64E..0x65D as unnamed padding); ours (ExeSet: MSVC STL x86, or the
    // 8-byte box on GCC/Clang i686) is 8 bytes, so
    // pad the tail to keep the derived classes' offsets at 0x65E.
    /* 0656 */ BYTE field_656[8];
};

// Acid Storm (vtable 0x84F274): the AStormX burst (no sound of its own),
// then the persistent AStormA cloud on ARE_M04, both copy-from-back. It is
// the one leaf setting both the +0x575 and +0x576 flips on the third
// explosion, striking every 10 ticks for 45 with the hit modulus pinned at
// 10000, 200 around. It adds no members of its own — the ctor writes only
// inherited fields.
class CProjectileAcidStorm : public CProjectileArea {
public:
    CProjectileAcidStorm();
};

// Fireball (projectile type 38, vtable 0x84F580): it flies as FirebaT to
// the target point and explodes there in FirebaX, throwing up to 20
// FirebaR flames and leaving FirebaA embers that wander over the burned
// points (CGameObject84F0DC), 200 around.
class CProjectileArea84F580 : public CProjectileArea {
public:
    CProjectileArea84F580();
};

// Cloudkill (projectile type 187, vtable 0x84F310): CloudKX, up to 13
// CloudKR clouds and lingering CloudKA ones, 150 around, 1000 ticks.
class CProjectileArea84F310 : public CProjectileArea {
public:
    CProjectileArea84F310();
};

// Acid Fog (projectile type 212, vtable 0x84F3AC): DFogX, up to 20 DFogR
// clouds and lingering DFogA ones, 150 around, 1100 ticks. Its secondary
// projectiles need the caster in the game and go to dead and excluded
// sprites too.
class CProjectileArea84F3AC : public CProjectileArea {
public:
    CProjectileArea84F3AC();
    // 0x5768A0
    /* 0000 */ ~CProjectileArea84F3AC() override;
    /* 0098 */ void CreateSecondary(LONG nTargetId) override;
};

// Circle of Death (vtable 0x84F448): the DSpellX burst on EFF_M42, both
// copy-from-back; the trigger interval pinned at 10000 (one burst) with hit
// modulus 10, for 45 ticks, 300 around. It adds no members of its own — the
// ctor writes only inherited fields.
class CProjectileCircleOfDeath : public CProjectileArea {
public:
    CProjectileCircleOfDeath();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
    LONG sub_571A60(); // re-lint: disable RE004 (address-named; original name unknown)
};

// Entangle (projectile type 235, vtable 0x84F4E4): EntangX and lingering
// EntangA vines, 200 around, 1000 ticks.
class CProjectileArea84F4E4 : public CProjectileArea {
public:
    CProjectileArea84F4E4();
};

// Fire Seeds, Flaming Oil (projectile type 270, vtable 0x84F61C): flies as
// MagicStn and bursts in FSeedsX, 70 around.
class CProjectileArea84F61C : public CProjectileArea {
public:
    CProjectileArea84F61C();
};

// Fire Storm, Lightning Bolt (projectile type 92, vtable 0x84F6B8): FStormX
// and lingering FStormA flames, 200 around, 105 ticks.
class CProjectileArea84F6B8 : public CProjectileArea {
public:
    CProjectileArea84F6B8();
};

// Flame Strike (projectile type 67, vtable 0x84F754): a FStrikH column on the
// target point, then the area, 140 around.
class CProjectileArea84F754 : public CProjectileArea {
public:
    CProjectileArea84F754();
    /* 006C */ void Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType) override;
};

// Grease (projectile type 101, vtable 0x84F7F0): GreaseX and lingering
// GreaseA, 100 around, 1000 ticks.
class CProjectileArea84F7F0 : public CProjectileArea {
public:
    CProjectileArea84F7F0();
};

// Hold Animal (vtable 0x84F88C): the EnchanX burst on ARE_M21, both
// copy-from-back; the trigger interval pinned at 10000 (one burst) with hit
// modulus 10, for 45 ticks, 200 around — the same EnchanX shape Hold Person
// (0x84F9C4) shares. It adds no members of its own.
class CProjectileHoldAnimal : public CProjectileArea {
public:
    CProjectileHoldAnimal();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Hold Monster (vtable 0x84F928): the same EnchanX burst on ARE_M21, one
// burst with hit modulus 10, for 45 ticks, 200 around. It adds no members
// of its own.
class CProjectileHoldMonster : public CProjectileArea {
public:
    CProjectileHoldMonster();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Hold Person (projectile type 190, vtable 0x84F9C4): EnchanX, 150 around;
// it holds every sprite found up to 1 to 4 humanoids.
class CProjectileArea84F9C4 : public CProjectileArea {
public:
    CProjectileArea84F9C4();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Halt Undead (vtable 0x84FA60): the EnchanX burst on ARE_M21, both
// copy-from-back; one burst with hit modulus 10, for 45 ticks, 150 around.
// It adds no members of its own.
class CProjectileHaltUndead : public CProjectileArea {
public:
    CProjectileHaltUndead();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Ice Storm (vtable 0x84FAFC): the IStormX burst (no sound of its own),
// then the persistent IStormA cloud on ARE_M04, both copy-from-back, with
// the +0x574 and +0x575 flips on the third explosion — the same shape as
// Acid Storm but for 100 ticks instead of 45. It adds no members of its
// own — the ctor writes only inherited fields.
class CProjectileIceStorm : public CProjectileArea {
public:
    CProjectileIceStorm();
};

// Fiery Cloud (SPWI802, projectile type 214, vtable 0x84FB98): ICloudX burst,
// ICloudR ring and the persistent ICloudA fire cloud (EFF_M40 / ARE_M05), all
// copy-from-back; 100 around for 1050 ticks. Unique among the recovered cloud
// leaves in setting the +0x584 cloud flip (the ICloudA/ICloudB particle path),
// and in zeroing a DWORD at +0x65E right after the base ctor.
class CProjectileFieryCloud : public CProjectileArea {
public:
    CProjectileFieryCloud();
    /* 000C */ void AIUpdate() override; // 0x5737F0

    /* 065E */ DWORD field_65E;
};

// Insect Plague (SPPR510, projectile type 216, vtable 0x84FC34): IPlaguX
// burst, IPlaguR ring and the persistent IPlaguA swarm (RNG_P01 / ARE_P02),
// all copy-from-back; strikes every 10 for 1500 ticks, 250 around. It adds no
// members of its own — the ctor writes only inherited fields.
class CProjectileInsectPlague : public CProjectileArea {
public:
    CProjectileInsectPlague();
};

// Corrosive Fog (vtable 0x84FCD0): the DFogX burst on RNG_M01, the DFogR
// ring and the persistent DFogA cloud (ARE_M02), all copy-from-back;
// strikes every 10 for 2000 ticks, 250 around, with the +0x574/+0x575
// flips and a 500 linger (+0x578) on the third explosion. It adds no
// members of its own.
class CProjectileCorrosiveFog : public CProjectileArea {
public:
    CProjectileCorrosiveFog();
};

// Power Word Kill (vtable 0x84FD6C): the PWKillX burst on EFF_M39, both
// copy-from-back; one burst with hit modulus 10, for 45 ticks, 150 around.
// It adds no members of its own.
class CProjectilePowerWordKill : public CProjectileArea {
public:
    CProjectilePowerWordKill();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Produce Fire (vtable 0x84FE08): the PFireX burst on EFF_P45, then the
// persistent PFireA fire on ARE_P03, both copy-from-back, with the +0x574
// and +0x575 flips and a 750 linger (+0x578) on the third explosion;
// strikes every 10 ticks for 100, 60 around. It adds no members of its
// own — the ctor writes only inherited fields.
class CProjectileProduceFire : public CProjectileArea {
public:
    CProjectileProduceFire();
};

// Sleep (projectile type 42, vtable 0x84FEA4): EnchanX, 150 around; it puts
// to sleep creatures below level 5, up to 2 to 8 levels.
class CProjectileArea84FEA4 : public CProjectileArea {
public:
    CProjectileArea84FEA4();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Snilloc's Snowball Swarm (SPWI220, projectile type 217, vtable 0x84FF40):
// it flies as SSSwarT (TRA_18, its speed doubled) and bursts SSSwarX on
// RNG_M02, throwing up to 26 SSSwarR balls; one burst with hit modulus 10,
// for 45 ticks, 250 around. It adds no members of its own — the ctor writes
// only inherited fields.
class CProjectileSnowballSwarm : public CProjectileArea {
public:
    CProjectileSnowballSwarm();
};

// Spike Stones (projectile type 213, vtable 0x84FFDC): SStoneA spikes and
// lingering SStoneA ones, 150 around, 1200 ticks.
class CProjectileArea84FFDC : public CProjectileArea {
public:
    CProjectileArea84FFDC();
};

// Stinking Cloud (projectile type 95, vtable 0x8501B0): SCloudX, up to 13
// SCloudR clouds and lingering SCloudA ones, 100 around, 1000 ticks.
class CProjectileArea8501B0 : public CProjectileArea {
public:
    CProjectileArea8501B0();
};

// The sunray carrier (projectile type 274, vtable 0x85024C): an invisible
// carrier — no cells, no sounds, only the 150-around, 325-tick lingering
// area with a ten-and-ten cadence. On arrival it builds the visible sunray
// itself (the SunrayX spell hit, transparent, full-bright) and fires it at
// its own position, then chains to the family teardown.
class CProjectileArea85024C : public CProjectileArea {
public:
    CProjectileArea85024C();
    /* 0070 */ void OnArrival() override;
};

// Web (projectile type 64, vtable 0x8502E8): WebX and lingering WebA
// strands, 150 around, 1500 ticks.
class CProjectileArea8502E8 : public CProjectileArea {
public:
    CProjectileArea8502E8();
};

// An aura carrier (projectile type 283, vtable 0x850384): stringless — no
// cell or sound name anywhere in the ctor. It follows its source, and on
// its first tick and every hundredth after it re-centres on the source and
// strikes every sprite newly come within its 250 around, one secondary
// each; it tears itself down when the source is gone or dead.
class CProjectileArea850384 : public CProjectileArea {
public:
    CProjectileArea850384();
    /* 000C */ void AIUpdate() override;

    /* 065E */ ExeSet<LONG> m_struckTargets;
    /* 066E */ LONG m_nTicks;
};

// The portal animation flipping hack (projectile types 294 open and 297
// close, vtable 0x850420; SPIN979 and SPIN974): it swaps the open and the
// closed cells of the portal's static object in the area. The ctor runs the
// base at 2000 around and retargets to NOT_SPRITE only; no visuals, no
// members of its own.
class CProjectilePortalAnimFlip : public CProjectileArea {
public:
    // 0x5756C0
    CProjectilePortalAnimFlip();
    /* 000C */ void AIUpdate() override; // 0x575720
};

// Tremor (SPPR719, projectile type 306, vtable 0x850558): the family's
// most minimal spell leaf — beyond the base ctor at 0x100 around it only
// loads the looping area sound ARE_P27 into the first explosion and
// widens the radius to 0x15E, and its Fire shakes the screen. No members of
// its own.
class CProjectileTremor : public CProjectileArea {
public:
    // 0x575B90
    CProjectileTremor();
    /* 006C */ void Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType) override; // 0x575C90
};

// A breath (projectile type 349, vtable 0x85072C): it arrives on its
// seventh tick, DBreatH and lingering DBreatA, 200 around.
class CProjectileArea85072C : public CProjectileArea {
public:
    CProjectileArea85072C();
    /* 000C */ void AIUpdate() override;
    /* 0070 */ void OnArrival() override;

    /* 065E */ LONG m_nTicks;
};

// A one-shot area strike (projectile type 350, vtable 0x8507C8): fired, it
// registers and lands, then its first update gathers the dual find with no
// line-of-sight requirement and strikes only the first target the gather
// finds on the opposite side of the caster's allegiance from the source —
// one secondary, then it removes itself. 450 around; stringless, so the
// class is address-named after its vtable. No members of its own.
class CProjectileArea8507C8 : public CProjectileArea {
public:
    CProjectileArea8507C8();
    // 0x5768A0
    /* 0000 */ ~CProjectileArea8507C8() override;
    /* 000C */ void AIUpdate() override;
    /* 006C */ void Fire(CGameArea* pArea, LONG source, LONG target, CPoint targetPos, LONG nHeight, SHORT nType) override;
    /* 0090 */ std::list<LONG> GetTargets() override;
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// The warrior-gated one-shot strike (projectile type 355, vtable
// 0x850864): the one-shot area strike above with one vtable slot
// different — before the strike runs, its filter erases every gathered
// id that is not a sprite with at least one warrior class bit
// (Barbarian/Fighter/Paladin/Ranger, mask 0xD1). Stringless and
// memberless like its parent; address-named after its vtable.
class CProjectileArea850864 : public CProjectileArea8507C8 {
public:
    CProjectileArea850864();
    /* 0000 */ ~CProjectileArea850864() override;
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// The fighter-gated one-shot strike (projectile type 356, vtable
// 0x850900): the one-shot area strike with one vtable slot different —
// before the strike runs, its filter erases every gathered id that is
// not a sprite with the Fighter class bit (mask 0x10). Stringless and
// memberless like its parent; address-named after its vtable.
class CProjectileArea850900 : public CProjectileArea8507C8 {
public:
    CProjectileArea850900();
    /* 0000 */ ~CProjectileArea850900() override;
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Turn Undead (projectile type 376, vtable 0x850A38): 300 around; it turns
// or destroys the undead the caster's turning check beats.
class CProjectileArea850A38 : public CProjectileArea {
public:
    CProjectileArea850A38();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Big Boulder (vtable 0x850AD4): it travels to the point on BIGBOLDR
// (radius 100, speed 7) with the fire and arrival sounds AM6103e and
// AM5101e, and bursts with the +0x574 flip set and +0x575 clear, striking
// every 10th find (hit modulus 10). It adds no members of its own — the
// ctor writes only inherited fields.
class CProjectileBigBoulder : public CProjectileArea {
public:
    CProjectileBigBoulder();
    /* 000C */ void AIUpdate() override; // 0x5776E0
};

// Symbol of Death (SPPR726, projectile type 365, vtable 0x850B70): the
// SoPainX burst on the EFF_P49 sound, copy-from-back, 300 around. It adds
// no members of its own — the ctor writes only inherited fields.
class CProjectileSymbolOfDeath : public CProjectileArea {
public:
    CProjectileSymbolOfDeath();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Dispel Magic (projectile type 246, vtable 0x850C0C): AbjuraX, 150 around;
// it removes a sprite's Globe of Invulnerability (effect 450) before the
// secondary projectile.
class CProjectileArea850C0C : public CProjectileArea {
public:
    CProjectileArea850C0C();
    /* 0098 */ void CreateSecondary(LONG nTargetId) override;
};

// The area projectile of Static Charge (effect 264, vtable 0x850078): it
// strikes the first target found, else the caster's spell ends.
class CProjectileArea850078 : public CProjectileArea {
public:
    CProjectileArea850078();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// The area projectile of Call Lightning (effect 449, vtable 0x850114): it
// strikes the first target found outdoors, else the caster's spell ends.
class CProjectileArea850114 : public CProjectileArea {
public:
    CProjectileArea850114();
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// An area projectile that leaves its source out (Cloak of Fear, effect 265;
// vtable 0x8504BC).
class CProjectileArea8504BC : public CProjectileArea {
public:
    CProjectileArea8504BC(WORD nRadius);
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// The area projectile of Mold Touch's tick (CPersistantEffect84C484, vtable
// 0x8505F4): it strikes the first sprite not already in the Mold Touch state.
class CProjectileArea8505F4 : public CProjectileArea {
public:
    CProjectileArea8505F4(WORD nRadius);
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// The area projectile of Shroud of Flame's tick (CPersistantEffect84C4D4,
// vtable 0x850690): it strikes every sprite not in the Shroud of Flame state.
class CProjectileArea850690 : public CProjectileArea {
public:
    CProjectileArea850690(WORD nRadius);
    /* 0094 */ void ApplyToTargets(std::list<LONG>& targets) override;
};

// Delayed Blast Fireball (SPWI714, projectile type 360, vtable 0x85099C): a
// Fireball-shaped carrier whose landing does not detonate — its OnArrival
// (0x576CE0, batch i069) only latches the exploded flag, and this AIUpdate
// override waits until something comes within 100 of the resting bead before
// firing the base detonation. The dtor is the family's folded empty one
// (0x85099C slot 0 = 0x5768A0, anchored on the Acid Fog row; both members are
// trivial, so the body is unmarked empty braces).
class CProjectileDBFireball : public CProjectileArea {
public:
    CProjectileDBFireball();
    /* 0000 */ ~CProjectileDBFireball() override;
    /* 000C */ void AIUpdate() override;
    // 0x576CE0
    /* 0070 */ void OnArrival() override;

    /* 065E */ BYTE m_bBlasted;
    /* 0660 */ LONG m_scanTimer;
};

/* exe: m_palette @0x19A comes with the base; CProjectileArea's own members
 * run 0x2AE.. — m_excludedTargets @0x64E, and the leaves carry members right
 * behind it (m_bBlasted @0x65E, m_scanTimer @0x660; IEex sizeof 0x65E). */
static_assert(sizeof(void*) != 4 || offsetof(CProjectileAreaExplosion2, field_2E) == 0x2E, "CProjectileAreaExplosion2::field_2E @0x2E (0x56FE19 stores 0x7fffffff at [esi+0x2e])");
static_assert(sizeof(void*) != 4 || offsetof(CProjectileAreaExplosion, m_sound) == 0x10, "CProjectileAreaExplosion::m_sound @0x10 (TString stride 0x10: dtor 0x56F1F0 Tidies m_sound at +0x4F2/+0x51E/+0x550)");
static_assert(sizeof(void*) != 4 || offsetof(CProjectileArea, m_nSecondaryType) == 0x2B2, "CProjectileArea::m_nSecondaryType @0x2B2 (field_2B0[2] gap)");
static_assert(sizeof(void*) != 4 || offsetof(CProjectileArea, m_explosion1) == 0x4E2, "CProjectileArea::m_explosion1 @0x4E2 (dtor Tidies its m_sound at 0x4F2)");
static_assert(sizeof(void*) != 4 || offsetof(CProjectileArea, m_excludedTargets) == 0x64E, "CProjectileArea::m_excludedTargets @0x64E (dtor 0x56F1F0 lea ecx,[esi+0x64e] at 0x56F217)");
static_assert(sizeof(void*) != 4 || sizeof(CProjectileArea) == 0x65E, "sizeof(CProjectileArea) == 0x65E (leaves start at 0x65E)");
static_assert(sizeof(void*) != 4 || sizeof(CProjectileArea) == 0x65E, "sizeof(CProjectileArea) == 0x65E (leaves start at 0x65E)");

#pragma pack(pop)

#endif /* CPROJECTILEAREA_H_ */
