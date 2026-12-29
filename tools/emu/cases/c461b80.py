"""CASE 0x461B80 CGameAIBase::ForceSpellPoint() -> WORD --
cast spell at the action's point (m_curAction.m_dest, read at the
prologue; no target check, no PAI argument -- unlike ForceSpell there is
no CheckAppropriateTarget 0x45DED0 gate at all).  Gates: the dead-action
flag BYTE at this+0x25 == 3 -> return -1 with NO calls.  Otherwise the
empty-string gate: GetString1 == "" -> DecodeSpell(m_specificID) ->
still "" -> -2 ([gs1, gs2]); non-empty -> op= the string, caster level =
(SHORT)m_specificID clamped < 2 -> 1, operator new the 0x10 CResHelper,
CResRef ctor + operator= + SetResRef(1,1), Demand, then the
GetAbilityCount/GetAbility loop calling GetAbility ONCE PER STEP
(unlike ForceSpell's twice); every failure arm Releases + deletes the
CSpell and returns -2.  The success arm runs the whole cast (see
"FIRE sets" below).  ours ?ForceSpellPoint@CGameAIBase@@QAEFXZ.

Fixture: this = CGameSprite blob (0x7300) in the emulator BLK region
(every store into it is COMPARED -- e.g. nothing before the cast, and the
whirlwind seed lands on the projectile): dead-flag byte +0x25,
m_specificID DWORD +0x52C (drives the caster level), m_dest x/y DWORDS
+0x540/+0x544 planted 0x11/0x22.  Ours' offsets come from the PDB and
are asserted equal to the exe's (CGameAIBase/CAIAction/CGameObject are
packed to the exe layout since the 2026-12-15 re-pack; the asserts of
this file used to pin the OLDER ours-only layout 0x480/0x29/0x538/0x54C
and made every set ERROR against a current build).  String pages are
planted with real bytes ("MAGICMISS" / "") AND MFC CStringData headers
at -12 so BOTH models read them (exe strcmp over bytes, ours deep
length at ptr-8).

Waivers (all confirmed against the two listings before writing this):
1. Dead-path local lifetime: ours declares CString locals whose default
   ctor runs BEFORE the gates (dt0, ours-only); the exe dtors the
   UNINITIALIZED [esp+...] CString on the dead exit path (exe UB -- x1a
   stub) while ours dtors its own constructed locals (dt1).  Both dtors
   stubbed inline_ok; no real free fires either side.
2. Tail assembler: ours' shared tail runs its real __security_check_cookie
   (left un-stubbed: a stub would clobber EAX via _apply_stub's
   unconditional retval write AFTER ours' mov eax,-2) and materializes
   eax=0xFFFF/0xFFFE in registers; the exe tail runs x1a (CString dtor,
   inline_ok) and loads the return from the local.  inline_ok both sides.
3. CString model: exe COW (bare pchData writes; strcmp runs real over
   the planted byte pages) vs ours deep (CStringData headers planted so
   length reads see 0/9).  All CString/CResRef/CSpell plumbing is
   stubbed inline_ok PER SIDE: exe c7d 0x7FCD07 op=(CString), x1a
   0x7FCC1A dtor, n 0x7FC95B operator new / del 0x7FC984 operator
   delete, a97 0x78A970 CResRef ctor (returns a ptr whose [0]/[+4] the
   caller derefs -- TWOPTR zero page), a96 0x78A960, a_c3 0x78AC30 /
   ad4 0x78AD40 (the two CResRef operator= flavors -- plain stubs in
   the four early-exit sets only), a_b4 0x78AB40 operator!= (callee of
   the inlined ~CSpell helper after Release), espc 0x4699F0, s80
   0x54A380, sc0 0x54A3C0; ours dt0/dt1/eq, CResRef ctor crr (ret
   'ecx'), CSpell ctor spc (ret 'ecx'), Demand dem, Release osc0,
   deleting dtor osdl, nw ??2, malloc/free/memcpy/memset imports, ??3.
   All object writes land in the STACK region and drop; the compared
   evidence for the construction is the COMPARED stub sequence itself.
4. The COMPARED stub set of the four early-exit sets (identical lists
   both sides) is exactly: gs1 GetString1 0x41E1B0 (VC6 sret:
   rets_writes plants the pchData pointer into the temp, ret 'arg0';
   TWO calls in the non-empty path -- strcmp then op=), gs2 DecodeSpell
   0x45D3E0 (writes the always-empty page into the caller's out
   CString), cnt GetAbilityCount 0x54A3E0 (rets [1,1]), gab GetAbility
   0x54A4A0 (first call rets ABIL, later calls NULL -- ABIL+0x10 WORD =
   the minCasterLevel the level compare reads).  NO sp: ForceSpellPoint
   has no CheckAppropriateTarget.
5. Undriven still: the [ebp+4] deferred-cleanup branch of the exe's
   inlined ~CResHelper (0x77E370 CancelRequest / 0x787CE0
   ReleaseResObject are reached, the bLoading==0 je arm at these sites
   is dead: SetResRef(TRUE,TRUE) leaves bLoading=1 and nothing before
   the dtor clears it); a NULL DecodeProjectile / NULL CMessageFire
   ctor result (the exe dereferences both unguarded too); the dead
   store of a zero BYTE to the exe's local [esp+0x90] before the Fire
   call (stack lane, dropped).

FIRE sets (every key of FF below; all stubs below are COMPARED with
their argument values on both sides, none inline_ok):
- sub_755A70 0x755A70 (tick 0; args [this, pSpell, pAbility BY VALUE,
  m_dest.x/.y dereferenced]), IsVisibleToCaller 0x727B80 (rets vis),
  ClearItemEffect 0x4A2E00 (cdecl; the flag compared at WORD width:
  0x88 FORCEVISIBLE / 0xA0 DISPELSANCTUARY -- the sanctuary arm reads
  bit 20 of the 256-bit m_spellStates at this+0xA0C, planted per set),
  DecodeEffect 0x48C800 (cdecl; STRICT record: effect slot masked,
  m_pos.x/.y, m_id and the CPoint(-1,-1) temp dereferenced; returns
  effect pages in the BLK region, so the message's effect pointer and
  every later store into the effect are compared),
  CMessageHandler::AddMessage 0x4F7500 (receiver exe g_pBaldurChitin
  +0x4980 vs ours' out-of-line GetMessageHandler -- ours-only stub, its
  result pinned to the same page; the message POINTER is compared, so
  which of the new'd messages goes out is compared),
  ApplyCastingEffectPost 0x7564E0, DecodeProjectile 0x51EAF0 (cdecl;
  missileType WORD / this masked / 0 BYTE; returns the projectile page
  in the BLK region: its vtable slot 0x6c is a Fire vstub, its
  m_projectileType WORD +0x6e, m_nSpellLevel +0x186, m_sourceRes
  +0x18a and the whirlwind seed +0x356 are compared stores),
  sub_727720 (specialization: rets spc and WRITES the level BYTE into
  the caller's nLevel out-param at each side's own slot -- exe arg 2,
  ours arg 4 -- so [proj+0x186] proves the value flowed through),
  CResRef operator= (exe 0x78AC30 vs ours ??4CResRef) emulated by the
  built-in 'copy_ecx2' primitive on BOTH sides (same two-stack-arg
  ret-8 ABI): the 8 resref bytes planted at CSpell+8 land in
  [proj+0x18a] and are compared,
  GetAbilityEffect 0x54A510 (nAbility, 0, 0, this, nEffect and the
  caster level BYTE all compared; rets one effect page per round),
  CProjectile::AddEffect 0x51EA90, ApplyEffectToParty 0x45E100,
  CGameArea::ApplyEffectToSprites 0x46E130 (receiver, effect, both
  flags, the 0 and the owner -- NULL or the caster -- compared; ours'
  out-of-line GetArea is a pinned ours-only stub),
  the effect's virtual deleting dtor (vtable slot 0 -> vstub, arg 1),
  FeedBack 0x7349A0 (5, 0, 0, name, 0, 0), GetGenericName 0x54ACD0,
  DetermineHeight 0x529F40 (rets height), rand 0x7E8160 (cdecl, rets
  per set), Fire (vstub: m_pArea, m_id, -1, m_dest.x/.y, 30, 0) and
  UtilAssert 0x780C00 (noreturn both sides, EQUAL(assert) verdict).
  Ours' three message ctors, its operator= and its CString Release run
  REAL (they only store into the STACK-region message pages).
- The GetObjectType virtual (decode-hit sets) is NOT stubbed: [this]
  points at a mini-vtable whose slot 1 holds each side's REAL
  GetObjectType body (exe 0x45B680, ours ?GetObjectType@CGameObject),
  m_objectType BYTE at this+4 selecting sprite (0x31) / other (0);
  the sprite arm's caster level is BYTE [this+0x966] on the exe side and
  ours' out-of-line GetDerivedStats result (pinned to this+0x920, the
  PDB/exe offset of m_derivedStats) on ours.
- Sets: tick 0 invisible + sanctuary (two AddEffect messages, then the
  conjure message), tick 0 visible with the sequence already CONJURE
  (no message at all), the three timing arms (actionCount = nTicks-5 /
  nTicks-4 / nTicks-1 / nTicks, each with and without the matching
  sequence), speedFactor 0 (nTicks 0) and 0xFFFF, a non-sprite caster
  (no tick-0 block at all), the effect loop with target types 1..8
  (one set each in a six-round loop, a mixed set with repeats, and
  five sets for the 1/2 arms), empty effect list, type 9 and type 0
  (assert arm), specialization TRUE/FALSE (level byte 7 / 0xFF),
  whirlwind projectile (seed 234567; a negative rand: remainder -7),
  operator new returning NULL (the CSpell, and each message arm -- item
  8), a THREE-round ability
  loop (GetAbilityCount 3), the break arm of the ability loop (level 1
  below minCasterLevel 2 -> nAbility -1), caster level 300 (WORD
  compare, BYTE to GetAbilityEffect, sign-extended DWORD store) and -1
  (clamped to 1), and the decode-hit path (GetString1 "" then a
  NON-EMPTY DecodeSpell result: sprite level 1 / 9, non-sprite level 1)
  running on into the cast.
6. Empty-string gate semantics: name=0 plants GetString1 = "" -> both
   sides take the DecodeSpell arm and exit -2 on the always-empty
   decode ([gs1,gs2]); name=1 plants "MAGICMISS" -> both take the op=
   path ([gs1,gs1,cnt,...]).
7. Loop predicate: ours do-while (nIndex < GetAbilityCount()) vs the
   exe do-while over the same bounds -- ONE GetAbility per step on both
   sides (unlike ForceSpell's two).  lowlevel drives the break arm
   (level 1 < planted minCasterLevel 2: [gs1,gs1,cnt,gab,gab], no
   second cnt); noability drives the run-off arm (level 2 >= 1:
   [gs1,gs1,cnt,gab,cnt,gab]) with the final GetAbility ret 0 ->
   Release/delete/-2 on both sides.
8. operator new -> NULL (nullspell and the f_null_* sets; cnt0 is the
   zero ability count): every allocation of the function has its
   `test; je` arm -- the CSpell
   (0x461d13 -> -2, no Demand, no Release), the two tick-0 AddEffect
   messages (0x461e86 / 0x461f0c), the three sequence messages (0x461f8d /
   0x46202e / 0x4620e9), the effect loop's AddEffect (0x46221f) and the
   fire message (0x462350: no DetermineHeight, no ctor).  The exe hands the
   NULL message on to AddMessage (both sides' AddMessage record carries
   the 0); ours' compiler-generated arms (the `test; je` after each of
   its operator new) do the same.  OOM only, nothing to copy either way.
   Undriven: a NULL fire message on the whirlwind arm (both sides then
   store the seed through NULL+0x20, 0x462379).
9. Results (2026-12-28, after fix 5bef8d0d5): 38 sets -- 21 EQUAL, 17
   EQUAL(state), 0 DIFF; union block coverage of the exe 151/177.
   - FIXED 5bef8d0d5: the exe allocates the fire message (operator new
     0x462307/0x462309, NULL test 0x462317) BEFORE it evaluates the height
     argument (DetermineHeight 0x462333, ctor 0x462347); ours computed
     nHeight into a local first.  Every FIRE set's call stream decides it
     (n before dh); they were DIFF on call records [17]/[18].
   - EQUAL(state), two causes, neither visible to a player:
     (a) 15 sets (every one that runs the effect loop): the exe stores
     m_target.x (+0x84, 0x4621c9), m_casterLevel (+0xC4, 0x4621d4), THEN
     m_target.y (+0x88, 0x4621e1); ours stores the whole CPoint and then
     the level.  Same records, adjacent pair swapped, independent plain
     stores into the fresh effect with no call between them.
     (b) f_eff_mix, f_whirl_neg: the whirlwind seed is stored at proj+0x356
     (0x462373) in the exe and at proj+0x34C in ours -- the declared
     layout drift of IcewindCProjectileTargetMap (src/IcewindCProjectile-
     TargetMap.h: VC6's std::map embed is 0x34 bytes, our ExeMap 0x2C, so
     m_loopSound / m_bFinishing / m_wanderSeed sit 10 bytes lower).  The
     seed VALUE is compared through the final record, each side read at
     its own offset.
   - Missed blocks (26), all callee bodies: the four inlined ~CSpell
     tails (0x461d91..0x461db1, 0x461fb4..0x461fdc, 0x46205f..0x462093,
     0x4623c3..0x4623e7: CancelRequest 0x77E370 / ReleaseResObject
     0x787CE0 behind a non-NULL CRes pointer, a non-empty resref and
     bLoading != 0; ours calls its out-of-line dtor there) and the dead
     `add esp` behind the noreturn assert (0x4622bf).
"""
import struct
from pathlib import Path

# STACK region (machine-mapped wholesale): fixture/object pages -- every
# write into them is recorded as 'stack' and drops from the compare.
MSG = [0x10050000 + 0x100 * i for i in range(8)]  # operator-new results 2..n
NAMEPAGE = 0x10044000  # "MAGICMISS" bytes + CStringData header at -12
EMPTYPAGE = 0x10045000  # "" bytes + header (length 0) at -12
VTPAGE = 0x10046000  # mini-vtable of the caster: slot 1 = REAL GetObjectType
TWOPTR = 0x10048000  # exe a97 ret: caller derefs [it]/[+4] (zeros)
SPL = 0x10049000  # operator-new result 1 (the CSpell / CResHelper blob)
SPLO = 0x1004A000  # ours ??2 result in the four early-exit sets
ABIL = 0x1004B000  # GetAbility ret; WORD[+0x10] = minCasterLevel
HANDLER = 0x10058000  # CMessageHandler receiver (both sides)
RES = 0x1005A000  # GetGenericName result (a pointer in the exe, a
#                       strref int in ours: the same value both sides)
RESREF = b'SPWI123\x00'  # the 8 resref bytes at CSpell+8

CASE = {
    'name': 'CGameAIBase::ForceSpellPoint',
    'short': 'ForceSpellPoint',
    'exe': 0x461B80,
    'ours': ('map', '?ForceSpellPoint@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x7300,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'image': [],
    'extra': {
        # COMPARED stubs (exe literal / ours map-resolved)
        'gs1': 0x41E1B0,  # CAIAction::GetString1 (VC6 sret CString)
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'gs2': 0x45D3E0,  # CGameAIBase::DecodeSpell(int, CString&)
        'gs2_ours': ('map', '?DecodeSpell@CGameAIBase@@QAEXHAAVCString@@@Z'),
        'cnt': 0x54A3E0,  # CSpell::GetAbilityCount
        'cnt_ours': ('map', '?GetAbilityCount@CSpell@@QAEHXZ'),
        'gab': 0x54A4A0,  # CSpell::GetAbility(int)
        'gab_ours': ('map',
                     '?GetAbility@CSpell@@QBEPAUSpell_ability_st@@H@Z'),
        # FIRE-path compared stubs
        's70': 0x755A70,  # CGameSprite::sub_755A70 (tick 0 casting setup)
        's70_ours': ('map', '?sub_755A70@CGameSprite@@QAEXPAVCSpell@@PBUSpell_ability_st@@ABVCPoint@@@Z'),
        'vis': 0x727B80,  # CGameSprite::IsVisibleToCaller
        'vis_ours': ('map', '?IsVisibleToCaller@CGameSprite@@QAEHH@Z'),
        'cle': 0x4A2E00,  # CGameEffect::ClearItemEffect
        'cle_ours': ('map', '?ClearItemEffect@CGameEffect@@SAXPAUItem_effect_st@@G@Z'),
        'dec': 0x48C800,  # CGameEffect::DecodeEffect
        'dec_ours': ('map', '?DecodeEffect@CGameEffect@@SAPAV1@PAUItem_effect_st@@ABVCPoint@@H1@Z'),
        'addmsg': 0x4F7500,  # CMessageHandler::AddMessage
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'acep': 0x7564E0,  # CGameSprite::ApplyCastingEffectPost
        'acep_ours': ('map', '?ApplyCastingEffectPost@CGameSprite@@QAEXPAVCSpell@@PBUSpell_ability_st@@@Z'),
        'dproj': 0x51EAF0,  # CProjectile::DecodeProjectile
        'dproj_ours': ('map', '?DecodeProjectile@CProjectile@@SAPAV1@GPAVCGameAIBase@@E@Z'),
        's720': 0x727720,  # CGameSprite::sub_727720 (specialization)
        's720_ours': ('map', '?sub_727720@CGameSprite@@QAEHABVCResRef@@AAEAAI1@Z'),
        'rrass': 0x78AC30,  # CResRef operator= (two-stack-arg ret-8 form)
        'rrass_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'gae': 0x54A510,  # CSpell::GetAbilityEffect
        'gae_ours': ('map', '?GetAbilityEffect@CSpell@@QAEPAVCGameEffect@@HHPAVCGameObject@@EIE@Z'),
        'pae': 0x51EA90,  # CProjectile::AddEffect
        'pae_ours': ('map', '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
        'aep': 0x45E100,  # CGameAIBase::ApplyEffectToParty
        'aep_ours': ('map', '?ApplyEffectToParty@CGameAIBase@@QAEXPAVCGameEffect@@@Z'),
        'aes': 0x46E130,  # CGameArea::ApplyEffectToSprites
        'aes_ours': ('map', '?ApplyEffectToSprites@CGameArea@@QAEXPAVCGameEffect@@HHEPAVCGameObject@@@Z'),
        'fb': 0x7349A0,  # CGameSprite::FeedBack
        'fb_ours': ('map', '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z'),
        'ggn': 0x54ACD0,  # CSpell::GetGenericName
        'ggn_ours': ('map', '?GetGenericName@CSpell@@QBEIXZ'),
        'dh': 0x529F40,  # CProjectile::DetermineHeight
        'dh_ours': ('map', '?DetermineHeight@CProjectile@@QAEHPAVCGameSprite@@@Z'),
        'rand': 0x7E8160,  # rand
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'got': 0x45B680,  # CGameObject::GetObjectType (real body, planted)
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'assert': 0x780C00,  # CUtil::UtilAssert
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin': 0x8CF6DC,  # exe g_pBaldurChitin cell (planted)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # exe-only inline plumbing (inline_ok, never compared)
        'c7d': 0x7FCD07,  # CString::operator=(CString)
        'x1a': 0x7FCC1A,  # CString dtor (shared exit tail)
        'n': 0x7FC95B,  # operator new
        'a97': 0x78A970,  # CResRef ctor from CString
        'a96': 0x78A960,
        'a_b4': 0x78AB40,  # CResRef operator!= (inlined ~CSpell helper)
        'a_c3': 0x78AC30,  # CResRef operator= (early-exit sets only)
        'ad4': 0x78AD40,  # CResRef operator= / CSpell ctor (461190 label)
        'espc': 0x4699F0,
        's80': 0x54A380,
        'sc0': 0x54A3C0,
        'del': 0x7FC984,  # operator delete
        # ours-only inline plumbing (inline_ok, never compared)
        'dt0_ours': ('map', '??0CString@@QAE@XZ'),
        'dt1_ours': ('map', '??1CString@@QAE@XZ'),
        'eq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'crr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'spc_ours': ('map', '??0CSpell@@QAE@VCResRef@@@Z'),
        'dem_ours': ('map', '?Demand@CSpell@@QAEHXZ'),
        'osc0_ours': ('map', '?Release@CSpell@@QAEHXZ'),
        'osdl_ours': ('map', '??_GCSpell@@QAEPAXI@Z'),
        'dl3_ours': ('map', '??3@YAXPAXI@Z'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
        # ours-only callees the exe inlines (inline_ok; results pinned)
        'gmh_ours': ('map', '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
        'gds_ours': ('map', '?GetDerivedStats@CGameSprite@@QAEPAVCDerivedStats@@XZ'),
        'garea_ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
    },
}

# flag = the dead-action gate byte (3 = dead like ds:0x847c48, 0 = live);
# name = plant "MAGICMISS" (1) or "" (0) as GetString1's result;
# spec = m_specificID (the caster level in the non-empty path, clamped
# < 2 -> 1); minlevel = the WORD at ABIL+0x10 the ability loop compares;
# dx/dy = m_dest.
W = dict(flag=0, name=1, spec=2, minlevel=1, dx=0x11, dy=0x22)
# FIRE-path keys: fire = build the cast fixture; vis = IsVisibleToCaller;
# sanct = bit 20 of m_spellStates; cnt/seq = m_actionCount / m_nSequence;
# speed = speedFactor WORD (nTicks = speed*100/10); missile = missileType
# WORD; tt = the effect loop's target types (one round each; the effect
# pages carry them); ptype = projectile m_projectileType (0x130 =
# whirlwind); spc/level = sub_727720 ret and the level BYTE it writes;
# randv = rand results; height = DetermineHeight ret; type = m_objectType;
# lvl = BYTE [this+0x966] (sprite caster level of the decode-hit path);
# hit = DecodeSpell returns "MAGICMISS"; nullnew = the operator-new calls
# that return NULL, as indices into the call sequence (0 = the CSpell, then
# one per message allocation in order); gab0 = every GetAbility -> NULL;
# nab = GetAbilityCount.
FF = dict(W, fire=1, vis=1, sanct=0, cnt=0, seq=0, speed=10, missile=1,
          tt=(), ptype=0x64, spc=0, level=7, randv=(), height=5,
          type=0x31, lvl=3, hit=0, nullnew=(), gab0=0, nab=1)

def NEWRETS(first, inp):
    # operator-new results: the spell blob, then one page per message; the
    # NULL arms (exe: xor eax,eax / xor esi,esi after `test; je`, the NULL
    # goes on to AddMessage) come from the set
    r = [first] + list(MSG)
    for k in inp.get('nullnew', ()):
        r[k] = 0
    return r
LATE = dict(cnt=100, seq=2)  # last tick, sequence already CAST: fire now
SETS = {
    'dead': dict(W, flag=3),  # -1/-1, no calls either side
    'empty2': dict(W, name=0),  # -2/-2, [gs1, gs2]
    'lowlevel': dict(W, spec=1, minlevel=2),  # -2/-2, [gs1,gs1,cnt,gab,gab]
    'noability': dict(W),  # -2/-2, [gs1,gs1,cnt,gab,cnt,gab]
    'nullspell': dict(W, nullnew=[0]),  # -2/-2: new CSpell -> NULL, no Demand
    'cnt0': dict(W, nab=0, gab0=1),  # -2/-2: count 0 skips the loop
    # ---- the cast ----
    'f_tick0_invis_sanct': dict(FF, vis=0, sanct=1, tt=[4, 1], spc=1,
                                level=0xFF, height=-3),
    'f_tick0_vis': dict(FF, seq=3),  # no message at all
    'f_conjure': dict(FF, cnt=95, tt=[3]),
    'f_cast': dict(FF, cnt=96, tt=[2]),
    'f_cast_seq': dict(FF, cnt=99, seq=2, tt=[5]),
    'f_last_msg': dict(FF, cnt=100, tt=[6]),
    'f_last_noseq': dict(FF, **LATE, tt=[7, 8]),
    'f_nonsprite': dict(FF, **LATE, type=0, tt=[1, 2]),
    'f_eff_all': dict(FF, **LATE, type=0, tt=[1, 2, 3, 4, 5, 6], height=0),
    'f_eff_mix': dict(FF, **LATE, tt=[2, 2, 1, 7, 7], ptype=0x130,
                      randv=[1234567], missile=0xFFFF),
    'f_eff_none': dict(FF, **LATE, speed=0, spc=1),
    'f_eff_assert9': dict(FF, **LATE, tt=[9, 1]),
    'f_eff_assert0': dict(FF, **LATE, tt=[0]),
    'f_whirl_neg': dict(FF, **LATE, ptype=0x130, randv=[-7], type=0),
    'f_whirl_303': dict(FF, **LATE, ptype=0x12F, tt=[1]),
    'f_loop3': dict(FF, **LATE, tt=[2, 2], nab=3),
    'f_lowlevel_break': dict(FF, **LATE, spec=1, minlevel=2, tt=[2]),
    'f_biglevel': dict(FF, **LATE, spec=300, tt=[2]),
    'f_neglevel': dict(FF, **LATE, spec=-1, tt=[2]),
    'f_speed65535': dict(FF, speed=0xFFFF),
    'd_hit_sprite_lo': dict(FF, **LATE, name=0, hit=1, lvl=1, tt=[2]),
    'd_hit_sprite_hi': dict(FF, **LATE, name=0, hit=1, lvl=9, tt=[2]),
    'd_hit_nonsprite': dict(FF, **LATE, name=0, hit=1, type=0, lvl=9, tt=[2]),
    # ---- operator new -> NULL (one arm per set, then all of the tick-0
    # ones at once): the NULL message goes on to AddMessage on both sides
    'f_null_spell': dict(FF, nullnew=[0]),  # -2/-2 before any cast work
    'f_null_add1': dict(FF, vis=0, sanct=1, tt=[4], nullnew=[1]),
    'f_null_add2': dict(FF, vis=0, sanct=1, tt=[4], nullnew=[2]),
    'f_null_conj': dict(FF, cnt=95, tt=[3], nullnew=[1]),
    'f_null_cast': dict(FF, cnt=96, tt=[2], nullnew=[1]),
    'f_null_lastseq': dict(FF, cnt=100, seq=3, tt=[2], nullnew=[1]),
    'f_null_eff': dict(FF, **LATE, tt=[1], nullnew=[1]),
    'f_null_fire': dict(FF, **LATE, tt=[2], nullnew=[1]),
    'f_null_all': dict(FF, vis=0, sanct=1, tt=[1], nullnew=[1, 2, 3, 4, 5]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')
    fire = bool(inp.get('fire'))  # cast fixture (the FIRE sets)
    off = {}

    if side == 'ours':
        import layout
        ai = layout.our_offsets(pdb, 'CGameAIBase')
        ca = layout.our_offsets(pdb, 'CAIAction')
        off_cur = ai['m_curAction'][0]
        off_flag = ai['m_typeAI'][0] + 5  # dead-gate byte (exe +0x25)
        off_spec = off_cur + ca['m_specificID'][0]
        off_dest = off_cur + ca['m_dest'][0]
        # packed to the exe layout (2026-12-15 re-pack, #246 B2)
        assert off_flag == 0x25, hex(off_flag)
        assert off_cur == 0x476, hex(off_cur)
        assert off_spec == 0x52C, hex(off_spec)
        assert off_dest == 0x540, hex(off_dest)
        if fire:
            gs = layout.our_offsets(pdb, 'CGameSprite')
            go = layout.our_offsets(pdb, 'CGameObject')
            ds = layout.our_offsets(pdb, 'CDerivedStats')
            off['seq'] = gs['m_nSequence'][0]
            off['acnt'] = ai['m_actionCount'][0]
            off['id'] = go['m_id'][0]
            off['pos'] = go['m_pos'][0]
            off['area'] = go['m_pArea'][0]
            off['ds'] = gs['m_derivedStats'][0]
            off['lvl'] = off['ds'] + ds['m_nLevel'][0]
            off['ss'] = off['ds'] + ds['m_spellStates'][0]
            off['specif'] = (ai['m_typeAI'][0]
                             + layout.our_offsets(pdb, 'CAIObjectType')['m_nSpecific'][0])
            off['mh'] = layout.our_offsets(pdb, 'CBaldurChitin')['m_cMessageHandler'][0]
            want = dict(seq=0x5348, acnt=0x474, id=0x5C, pos=6, area=0x12,
                        ds=0x920, lvl=0x966, ss=0xA0C, specif=0x33)
            for k, v in want.items():
                assert off[k] == v, (k, hex(off[k]))
    else:
        # exe literals, each verified against the vanilla listing: the
        # dead-gate flag BYTE at +0x25; m_specificID DWORD at +0x52C (the
        # caster level in the non-empty path); the m_dest DWORDS at
        # +0x540/+0x544 (read at the prologue into the point the spell is
        # fired at); the cast's readers listed in the want dict above.
        off_flag, off_spec, off_dest = 0x25, 0x52C, 0x540
        off.update(seq=0x5348, acnt=0x474, id=0x5C, pos=6, area=0x12,
                   ds=0x920, lvl=0x966, ss=0xA0C, specif=0x33, mh=0x4980)

    # the caster: inside the BLK region, so every store into it compares
    this = blk_alloc(0x7300)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, 0x7300, [])

    # string pages: real bytes AND MFC CStringData headers (-12) so the
    # exe strcmp reads bytes while ours' deep length reads see 9 / 0
    m.uc.mem_write(NAMEPAGE - 0xC, pack('<iii', 1, 9, 9))
    m.uc.mem_write(NAMEPAGE, b'MAGICMISS' + bytes(1))
    m.uc.mem_write(EMPTYPAGE - 0xC, pack('<iii', 1, 0, 0))
    m.uc.mem_write(EMPTYPAGE, bytes(1))
    m.uc.mem_write(ABIL + 0x10, pack('<HH', inp['minlevel'], inp.get('speed', 10)))
    m.uc.mem_write(SPL + 8, RESREF)
    m.uc.mem_write(SPLO + 8, RESREF)

    if fire:
        # compared object pages (BLK region): effects, projectile, area
        # caster vtable 0x20: slot 1 = GetObjectType (both sides), slot 4 =
        # GetAIType (ours' out-of-line virtual; the exe inlines it)
        effvt, vtbl, projvt = (blk_alloc(0x10), blk_alloc(0x20),
                               blk_alloc(0x80))
        area = blk_alloc(0x100)
        proj = blk_alloc(0x400)
        eff = [blk_alloc(0x200) for _ in range(6)]
        delfx, vfire = STUB_PAGE + 0x200, STUB_PAGE + 0x220
        gat = STUB_PAGE + 0x240
        m.uc.mem_write(this, pack('<I', vtbl))
        m.uc.mem_write(vtbl + 4, pack('<I', a('got')))
        if side == 'ours':
            m.uc.mem_write(vtbl + 0x10, pack('<I', gat))
        m.uc.mem_write(this + 4, pack('<B', inp['type']))
        m.uc.mem_write(effvt, pack('<I', delfx))
        m.uc.mem_write(projvt + 0x6C, pack('<I', vfire))
        m.uc.mem_write(proj, pack('<I', projvt))
        m.uc.mem_write(proj + 0x6E, pack('<H', inp['ptype']))
        for i, t in enumerate(inp['tt']):
            m.uc.mem_write(eff[i], pack('<I', effvt))
            m.uc.mem_write(eff[i] + 0x10, pack('<I', t))
            m.uc.mem_write(eff[i] + 0x58, pack('<I', 0x100))
        m.uc.mem_write(ABIL + 0x1E, pack('<H', len(inp['tt'])))
        m.uc.mem_write(ABIL + 0x26, pack('<H', inp['missile']))
        m.uc.mem_write(this + off['seq'], pack('<h', inp['seq']))
        m.uc.mem_write(this + off['acnt'], pack('<h', inp['cnt']))
        m.uc.mem_write(this + off['id'], pack('<i', -0x1020304))
        m.uc.mem_write(this + off['pos'], pack('<ii', 77, -88))
        m.uc.mem_write(this + off['area'], pack('<I', area))
        m.uc.mem_write(this + off['ss'], pack('<I', 0x100000 if inp['sanct'] else 0))
        m.uc.mem_write(this + off['specif'], pack('<B', 0x5A))
        m.uc.mem_write(this + off['lvl'], pack('<B', inp['lvl']))
        # g_pBaldurChitin -> the chitin whose message handler is HANDLER
        m.uc.mem_write(a('chitin'), pack('<I', HANDLER - off['mh']))

    m.uc.mem_write(this + off_flag, pack('<B', inp['flag']))
    m.uc.mem_write(this + off_spec, pack('<i', inp['spec']))
    m.uc.mem_write(this + off_dest, pack('<ii', inp['dx'], inp['dy']))

    def s32(v):
        return v - 0x100000000 if v & 0x80000000 else v

    def rd(mm, p):
        return struct.unpack('<i', mm.uc.mem_read(p, 4))[0]

    # COMPARED stubs -- identical spec shape on both sides
    gs2_page = NAMEPAGE if inp.get('hit') else EMPTYPAGE
    for spec in (
        {'name': 'gs1', 'addr': a('gs1'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'rets_writes': [[(0, [NAMEPAGE if inp['name'] else EMPTYPAGE])]
                         for _ in range(8)],
         'ret': 'arg0'},
        {'name': 'gs2', 'addr': a('gs2'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
         'rets_writes': [[(1, [gs2_page])] for _ in range(8)]},
        {'name': 'cnt', 'addr': a('cnt'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0],
         'rets': [inp.get('nab', 1)] * 2},
        {'name': 'gab', 'addr': a('gab'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         # early-exit sets: first call -> the ability stub (WORD[+0x10] =
         # minCasterLevel the compare reads), EVERY later call -> NULL (the
         # loop calls GetAbility once per step, so the final
         # GetAbility(level-1) is the SECOND call -- unlike ForceSpell
         # 0x461190, whose two-per-step loop made it the third).  FIRE
         # sets: every call -> the ability stub.
         'rets': ([0] * 8 if inp.get('gab0') else
                  [ABIL] * 8 if fire else [ABIL] + [0] * 8)},
    ):
        m.add_stub(spec)

    if fire:
        tt = list(inp['tt'])
        xfx = [0]

        def dec_act(mm, raw):
            k = xfx[0]
            xfx[0] += 1
            # (Item_effect_st*, const CPoint& source, int id, const CPoint&
            # dest): the two points by content, the id is a VALUE (0x461e3b
            # loads [edi+0x5c] = m_id and pushes it raw, never a pointer)
            return eff[k], [0, rd(mm, raw[1]), rd(mm, raw[1] + 4),
                            s32(raw[2]), rd(mm, raw[3]), rd(mm, raw[3] + 4)]

        for spec in (
            {'name': 'sub_755A70', 'addr': a('s70'), 'conv': 'thiscall',
             'nargs': 3, 'pop': 12,
             'action': lambda mm, raw: (0, [0, 0, raw[2], rd(mm, raw[3]),
                                            rd(mm, raw[3] + 4)])},
            {'name': 'IsVisibleToCaller', 'addr': a('vis'),
             'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'rets': [inp['vis']]},
            {'name': 'ClearItemEffect', 'addr': a('cle'), 'conv': 'cdecl',
             'nargs': 2, 'pop': 0, 'arg_masks': [0, 0xFFFF]},
            {'name': 'DecodeEffect', 'addr': a('dec'), 'conv': 'cdecl',
             'nargs': 4, 'pop': 0, 'action': dec_act},
            {'name': 'AddMessage', 'addr': a('addmsg'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None]},
            {'name': 'ApplyCastingEffectPost', 'addr': a('acep'),
             'conv': 'thiscall', 'nargs': 2, 'pop': 8,
             'arg_masks': [0, 0, None]},
            {'name': 'DecodeProjectile', 'addr': a('dproj'), 'conv': 'cdecl',
             'nargs': 3, 'pop': 0, 'arg_masks': [0xFFFF, 0, 0xFF],
             'rets': [proj, 0]},
            {'name': 'sub_727720', 'addr': a('s720'), 'conv': 'thiscall',
             'nargs': 4, 'pop': 16,
             # (resRef&, nClass&, nSpecialization&, nLevel&): the exe
             # pushes &nLevel first (0x462127) down to pSpell+8 (0x462139),
             # ours' header spells the same order.  The resref pointer is
             # compared; the three out-pointers are stack addresses.
             'arg_masks': [0, 0, None, None, None],
             'default': {'ret': inp['spc'],
                         'writes': [(3, [(inp['level'], 1)])]}},
            {'name': 'CResRef.assign', 'addr': a('rrass'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'action': 'copy_ecx2',
             'arg_masks': [0, 0, 0]},
            {'name': 'GetAbilityEffect', 'addr': a('gae'), 'conv': 'thiscall',
             'nargs': 6, 'pop': 24,
             'arg_masks': [0, None, None, None, None, 0xFF, 0xFF],
             'rets': eff[:len(tt)]},
            {'name': 'AddEffect', 'addr': a('pae'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None]},
            {'name': 'ApplyEffectToParty', 'addr': a('aep'),
             'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'arg_masks': [0, None]},
            {'name': 'ApplyEffectToSprites', 'addr': a('aes'),
             'conv': 'thiscall', 'nargs': 5, 'pop': 20,
             # param 4 (m_nSpecific) is a BYTE pushed in a DWORD whose high
             # 3 bytes are dead on both sides (exe 0x462279..0x462286
             # `mov cl,[edi+0x33]; mov [esp+0x38],ecx; .. edx=[esp+0x38]`)
             'arg_masks': [0, None, None, None, 0xFF, None]},
            {'name': '~CGameEffect', 'addr': delfx, 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None]},
            {'name': 'FeedBack', 'addr': a('fb'), 'conv': 'thiscall',
             # (G type + 6 x int) = 7 args = 28 bytes: 0x4622e4..0x462300
             # push 0, 0, strref, 0, 0, 0, FEEDBACK_SPELL before the call
             'nargs': 7, 'pop': 28,
             'arg_masks': [0, 0xFFFF, None, None, None, None, None, None]},
            {'name': 'GetGenericName', 'addr': a('ggn'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'ret': RES},
            {'name': 'DetermineHeight', 'addr': a('dh'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
             'rets': [inp['height']]},
            {'name': 'rand', 'addr': a('rand'), 'conv': 'cdecl', 'nargs': 0,
             'pop': 0, 'rets': list(inp['randv'])},
            {'name': 'Fire', 'addr': vfire, 'conv': 'thiscall', 'nargs': 7,
             'pop': 28,
             'action': lambda mm, raw: (0, [0, raw[1], s32(raw[2]), s32(raw[3]),
                                            s32(raw[4]), s32(raw[5]),
                                            s32(raw[6]), s32(raw[7])])},
            {'name': 'UtilAssert', 'addr': a('assert'), 'conv': 'cdecl',
             # (line, __FILE__, expr, NULL message): line/file are each
             # build's own literals (masked), the expression text compares
             'nargs': 4, 'pop': 0, 'noreturn': True,
             'arg_masks': [0, 0, None, 0],
             'arg_cstr': [False, False, True, False]},
        ):
            m.add_stub(spec)
        if side == 'ours':
            for spec in (
                {'name': 'GetMessageHandler', 'addr': a('gmh'),
                 'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                 'default': {'ret': HANDLER}, 'inline_ok': True},
                {'name': 'GetDerivedStats', 'addr': a('gds'),
                 'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                 'default': {'ret': this + off['ds']}, 'inline_ok': True},
                {'name': 'GetArea', 'addr': a('garea'), 'conv': 'thiscall',
                 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                 'default': {'ret': area}, 'inline_ok': True},
                # ours' GetAIType() virtual (caster vtable slot 4) returns
                # m_typeAI; ours reads m_nSpecific at +0x13 -- the cell the
                # exe inlines as [edi+0x33]
                {'name': 'GetAIType', 'addr': gat,
                 'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
                 'default': {'ret': this + off['specif'] - 0x13},
                 'inline_ok': True},
            ):
                m.add_stub(spec)

    if side == 'orig':
        for spec in (
            {'name': 'c7d', 'addr': a('c7d'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True},
            {'name': 'x1a', 'addr': a('x1a'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            # FIRE sets: compared like any other call -- the exe allocates
            # the 0x24-byte fire message (0x462309) BEFORE it evaluates the
            # height argument (DetermineHeight 0x462333)
            {'name': 'operator new' if fire else 'n', 'addr': a('n'),
             'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'rets': NEWRETS(SPL, inp), 'inline_ok': not fire},
            {'name': 'a97', 'addr': a('a97'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'rets': [TWOPTR for _ in range(8)], 'inline_ok': True},
            {'name': 'a96', 'addr': a('a96'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'a_b4', 'addr': a('a_b4'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True},
        ):
            m.add_stub(spec)
        if not fire:  # FIRE sets emulate 0x78AC30 for real ('copy_ecx2')
            m.add_stub({'name': 'a_c3', 'addr': a('a_c3'), 'conv': 'thiscall',
                        'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                        'inline_ok': True})
        for spec in (
            {'name': 'ad4', 'addr': a('ad4'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
             'inline_ok': True},
            {'name': 'espc', 'addr': a('espc'), 'conv': 'thiscall',
             'nargs': 3, 'pop': 12,
             'arg_masks': [0, None, None, None], 'inline_ok': True},
            {'name': 's80', 'addr': a('s80'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'sc0', 'addr': a('sc0'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'del', 'addr': a('del'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None], 'inline_ok': True},
        ):
            m.add_stub(spec)
    else:
        for spec in (
            {'name': 'dt0', 'addr': a('dt0'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'dt1', 'addr': a('dt1'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'eq', 'addr': a('eq'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'ret': 'arg0', 'inline_ok': True},
            {'name': 'operator new' if fire else 'nw', 'addr': a('nw'),
             'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'rets': NEWRETS(SPLO, inp), 'inline_ok': not fire},
            {'name': 'crr', 'addr': a('crr'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'ret': 'ecx', 'inline_ok': True},
            {'name': 'spc', 'addr': a('spc'), 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
             'ret': 'ecx', 'inline_ok': True},
            {'name': 'dem', 'addr': a('dem'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'rets': [1],
             'inline_ok': True},
            {'name': 'osc0', 'addr': a('osc0'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'osdl', 'addr': a('osdl'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True},
            # ck (@__security_check_cookie@4) is left UN-stubbed on
            # purpose: _apply_stub writes EAX=retval unconditionally and
            # ours' epilogue calls it AFTER mov eax,-2, so a stub would
            # clobber the return lane.  The real cookie check preserves
            # registers and is self-consistent (canary folded at the
            # prologue over the same frame pointer).
            {'name': 'dl3', 'addr': a('dl3'), 'conv': 'cdecl', 'nargs': 2,
             'pop': 0, 'arg_masks': [None, None], 'inline_ok': True},
            {'name': 'malloc', 'addr': a('malloc'), 'conv': 'cdecl',
             'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'rets': [SPLO for _ in range(8)], 'inline_ok': True},
            {'name': 'free', 'addr': a('free'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None], 'inline_ok': True},
            {'name': 'mcpy', 'addr': a('mcpyiat'), 'conv': 'cdecl',
             'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'inline_ok': True},
            {'name': 'mset', 'addr': a('msetiat'), 'conv': 'cdecl',
             'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'inline_ok': True},
        ):
            m.add_stub(spec)

    if fire:
        # The effect, projectile and message pages live outside the regions
        # the verdict replays (BLK pages / the stack), so their END content
        # rides the compared call stream as one record: the eight effect
        # fields the loop stores, the projectile's spell level / source resref
        # / whirlwind seed, then every message object (cell 0 = the build's
        # own vtable address, skipped).  m_wanderSeed is the documented
        # BLOCKED-LAYOUT field: exe +0x356, ours +0x34C (the
        # IcewindCProjectileTargetMap embed is 0x34 there, 0x2C here).
        seed = 0x356 if side == 'orig' else 0x34C
        u32 = lambda p, n=1: list(struct.unpack('<%dI' % n, m.uc.mem_read(p, 4 * n)))

        def final():
            vals = []
            for i in range(len(tt)):
                for o in (0x10, 0x58, 0x7C, 0x80, 0x84, 0x88, 0xC4, 0x10C):
                    vals += u32(eff[i] + o)
            vals += [bytes(m.uc.mem_read(proj + 0x186, 1)),
                     bytes(m.uc.mem_read(proj + 0x18A, 8))] + u32(proj + seed)
            for page in MSG[1:]:
                vals += u32(page + 4, 15)
            return ['final', vals]

        m.at_end.append(final)

    return m
