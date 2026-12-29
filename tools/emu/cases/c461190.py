"""CASE 0x461190 CGameAIBase::ForceSpell(PAI CGameAIBase*) -> WORD --
cast spell at the PAI target.  Gates: the dead-action flag BYTE at
this+0x25 compared against the ds:0x847c48 image byte 0x03 (flag==3 ->
return -1 with NO calls); NULL PAI -> -2.  Otherwise resolve the spell:
string1 empty -> DecodeSpell 0x45D3E0 (empty result -> -2; the caster
level is then the sprite's derived-stats level BYTE +0x966 (0x461253),
1 for a non-sprite), else the CResRef-from-string1 path with the caster
level = m_specificID +0x52C; level < 2 -> 1 (0x461292); CSpell ctor
0x78AD40 / Demand 0x4699F0, new(0x10) NULL -> -2; the m_curAction
m_actionID WORD +0x476 == 0xB5 (181, ReallyForceSpell) SKIPS
CheckAppropriateTarget 0x45DED0 (0x46133A) and the whole casting time
(0x4614F4 je 0x461858: straight to the effects); the ability loop
(GetAbilityCount 0x54A3E0 / GetAbility 0x54A4A0, min level compare
0x4613CC) aborting on a NULL ability; EVERY failure arm destroys the
CSpell (exe operator delete 0x7FC984 / ours virtual ??_GCSpell) and
returns -2.  The success path is DRIVEN (build_fire, the f_* / d_*
sets): DecodeProjectile 0x51EAF0, sub_727720, the tick-0 messages, the
CONJURE / CAST arms (delete pProjectile, ACTION_NORMAL), the effect loop
over target types 1..8, the feedback line, the fire message (operator
new -> DetermineHeight -> ctor -> AddMessage) and CProjectile::Fire,
ACTION_DONE.  ours ?ForceSpell@CGameAIBase@@QAEFPAV1@@Z.

Fixture: this = CGameSprite blob (0x7300) INSIDE the emulator STACK
region (writes normalize to 'stack' and drop): dead-flag byte +0x25,
m_curAction.m_actionID WORD +0x476 = 0x130 (not 181), m_specificID DWORD
+0x52C = 2; the PAI argument is pushed BY VALUE from an arg block
holding its own page address (NULL for the nullarg set).  String pages
are planted with real bytes ("MAGICMISS" / "") AND MFC CStringData
headers at -12 so BOTH models read them (exe strcmp over bytes, ours
deep length at ptr-8).

Waivers (all confirmed against the two listings before writing this):
1. Dead-path local lifetime: ours declares CString locals whose default
   ctor runs BEFORE the gates (dt0, ours-only); the exe dtors the
   UNINITIALIZED [esp+0x14] CString on the dead/nullarg exit paths
   (exe UB -- x1a stub) while ours dtors its own constructed locals
   (dt1).  Both dtors stubbed inline_ok; no real free fires either side.
2. Tail assembler: ours' shared tail runs its real __security_check_cookie
   (left un-stubbed: a stub would clobber EAX via _apply_stub's
   unconditional retval write AFTER ours' mov eax,-2) and materializes
   eax=0xFFFF/0xFFFE in registers; the exe tail loads si from 0x8485C4
   (dead) / 0x8485CA (-2) and runs x1a.  inline_ok both sides.
3. CString model: exe COW (bare pchData writes; strcmp runs real over
   the planted byte pages) vs ours deep (CStringData headers planted so
   length reads see 0/9).  All CString/CResRef/CSpell plumbing is
   stubbed inline_ok PER SIDE: exe c7d 0x7FCD07 op=(CString), x1a
   0x7FCC1A dtor, a97 0x78A970 CResRef ctor (returns a ptr whose
   [0]/[+4] the caller derefs -- TWOPTR zero page), a96 0x78A960,
   ad4 0x78AD40 CSpell ctor, espc 0x4699F0, s80 0x54A380, sc0 0x54A3C0,
   n 0x7FC95B operator new (rets SPL) / del 0x7FC984 operator delete;
   ours dt0/dt1/eq, CResRef ctor crr (ret 'ecx'), CSpell ctor spc (ret
   'ecx'), Demand dem, Release osc0, deleting dtor osdl, nw ??2 (rets
   SPLO), malloc/free/memcpy/memset imports, ??3.  All object writes
   land in the STACK region and drop; the compared evidence for the
   construction is the COMPARED stub sequence itself.
4. The COMPARED stub set of the five original sets (identical lists both
   sides) is exactly:
   gs1 GetString1 0x41E1B0 (VC6 sret: rets_writes plants the pchData
   pointer into the temp, ret 'arg0'), gs2 DecodeSpell 0x45D3E0 (writes
   the always-empty page into the caller's out CString), sp
   CheckAppropriateTarget 0x45DED0 (rets inp['sp_ret']), cnt
   GetAbilityCount 0x54A3E0 (rets [1,1]), gab GetAbility 0x54A4A0 (rets
   [ABIL,ABIL,0] -- ABIL+0x10 WORD 1 planted for the level read).
5. Undriven arm: the exe [ebp+4]!=0 deferred-cleanup branch (0x46135C,
   0x461374, 0x461798, 0x461ADA: 0x78AB40 CancelRequest, 0x77E370,
   0x787CE0 -- the CSpell ctor stub ad4 writes nothing, so the spell's
   res object stays NULL on both sides).  The five old sets only drive
   the empty-name and NULL-ability tails; the fire fixture below drives
   the FIRE arm, the decode-hit continuation (d_hit_sprite_lo / hi /
   nonsprite: BYTE [this+0x966] caster level for a sprite, 1 for a
   non-sprite) and the new-null arms (f_null_spell -> -2; the tick-0,
   sequence and effect allocations; f_null_fire: the exe skips
   DetermineHeight and the ctor at 0x461A25 and still calls
   AddMessage(NULL) and Fire -- ours' records are the same).
6. Empty-string gate semantics: name=0 plants GetString1 = "" ->
   both sides take the DecodeSpell arm and exit -2 on the always-empty
   decode ([gs1,gs2]); name=1 plants "MAGICMISS" -> both take the
   CResRef path ([gs1,gs1,sp,...]).
7. Loop predicate: ours cmp [ebp-0x58],eax/jl vs exe cmp
   ecx,[esp+0x20]/jg over the same level < ability-count bound -- the
   aborting-on-NULL-ability loop performs cnt,gab,gab,cnt,gab on both
   sides before the delete/-2 tail.

Fire fixture (build_fire; the sets with fire=1): the caster is a 0x7300
BLK page (ours' layout offsets asserted equal to the exe literals), the
TARGET its own page with a mini-vtable (slot 4 GetAIType 0x461967, slot
7 GetPos 0x461527 / 0x4618AB; a callable action with rec None is
inline), the projectile a BLK page whose vtable has slot 0 = the
deleting dtor (0x461727 / 0x4617F6) and slot +0x6C = Fire (0x461ACD),
the effects BLK pages with vtable slot 0 = ~CGameEffect (0x46198F /
0x4619AD).  Every success-path callee is a COMPARED stub with the same
record shape on both sides (gs1, gs2, sp, cnt, gab, sub_755A70,
IsVisibleToCaller, ClearItemEffect, DecodeEffect, AddMessage,
ApplyCastingEffectPost, DecodeProjectile, sub_727720, CResRef.assign,
GetAbilityEffect, AddEffect, ApplyEffectToParty, ApplyEffectToSprites,
~CGameEffect, ~CProjectile, GetAITypeT, FeedBack, GetGenericName,
DetermineHeight, rand, Fire, UtilAssert) and so is operator new: its
results are the spell page, then one page per message; nullnew turns
the listed results to NULL.  The end content of the effect / projectile
/ message pages rides the stream as one 'final' record (the eight
effect fields the loop stores, the projectile's spell level, source
resref and whirlwind seed, each message's cells +4..+0x40).
EQUAL(state) causes, both understood: (a) the CPoint copy
pEffect->m_target = target->GetPos(): the exe stores x (0x4618B5) then
y (0x4618CD), ours y then x -- the same writes in another order; (b)
the whirlwind seed: exe projectile+0x356 (0x461A92), ours +0x34C
(BLOCKED-LAYOUT, as in c461b80).
"""
import struct
from pathlib import Path

# STACK region (machine-mapped wholesale): fixture/object pages -- every
# write into them is recorded as 'stack' and drops from the compare.
THIS = 0x10040000  # sprite blob 0x7300 (+0x25 flag / +0x476 wType / +0x52C spec)
ARG = 0x10042000  # the PAI pointer VALUE ('val' arg block reads this)
NAMEPAGE = 0x10044000  # "MAGICMISS" bytes + CStringData header at -12
EMPTYPAGE = 0x10045000  # "" bytes + header (length 0) at -12
TWOPTR = 0x10048000  # exe a97 ret: caller derefs [it]/[+4] (zeros)
SPL = 0x10049000  # exe operator-new result (the CSpell blob)
SPLO = 0x1004A000  # ours ??2 result
ABIL = 0x1004B000  # GetAbility ret; WORD[+0x10] planted 1
# ---- FIRE-path fixture pages (the cast sets) ----
MSG = [0x10050000 + 0x100 * i for i in range(8)]  # operator-new results 2..n
HANDLER = 0x10058000  # CMessageHandler receiver (both sides)
RES = 0x1005A000  # GetGenericName result (a pointer in the exe, a
#                       strref int in ours: the same value both sides)
RESREF = b'SPWI123\x00'  # the 8 resref bytes at CSpell+8
TVT = 0x10046000  # mini-vtable of the TARGET: slot 4 GetAIType, slot 7 GetPos
TPAGE = 0x10047000  # the TARGET object page (the PAI argument value)
CID = -0x1020304  # the caster's m_id (planted); the target's id comes per set

CASE = {
    'name': 'CGameAIBase::ForceSpell',
    'short': 'ForceSpell',
    'exe': 0x461190,
    'ours': ('map', '?ForceSpell@CGameAIBase@@QAEFPAV1@@Z'),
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
        'sp': 0x45DED0,  # CGameAIBase::CheckAppropriateTarget
        'sp_ours': ('map',
                    '?CheckAppropriateTarget@CGameAIBase@@QAEHPAVCSpell@@'
                    'PAV1@@Z'),
        'cnt': 0x54A3E0,  # CSpell::GetAbilityCount
        'cnt_ours': ('map', '?GetAbilityCount@CSpell@@QAEHXZ'),
        'gab': 0x54A4A0,  # CSpell::GetAbility(int)
        'gab_ours': ('map',
                     '?GetAbility@CSpell@@QBEPAUSpell_ability_st@@H@Z'),
        # FIRE-path compared stubs (ported from the ForceSpellPoint case
        # c461b80.py; same callees, exe addresses read off 0x461190)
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
        # ours-only callees the exe inlines (inline_ok; results pinned)
        'gmh_ours': ('map', '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
        'gds_ours': ('map', '?GetDerivedStats@CGameSprite@@QAEPAVCDerivedStats@@XZ'),
        'garea_ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
        # exe-only inline plumbing (inline_ok, never compared)
        'c7d': 0x7FCD07,  # CString::operator=(CString)
        'x1a': 0x7FCC1A,  # CString dtor (shared exit tail)
        'n': 0x7FC95B,  # operator new
        'a97': 0x78A970,  # CResRef ctor from CString
        'a96': 0x78A960,
        'ad4': 0x78AD40,  # CSpell ctor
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
    },
}

# flag = the dead-action gate byte (3 = dead like ds:0x847c48, 0 = live);
# arg = the PAI pointer value (0 = nullarg); name = plant "MAGICMISS" (1)
# or "" (0) as GetString1's result; spec = m_specificID; wtype = the
# m_curAction.m_actionID WORD (+0x476): 181 (0xB5, ReallyForceSpell)
# skips CheckAppropriateTarget (0x46133F), any other id asks it;
# sp_ret drives CheckAppropriateTarget.
W = dict(flag=0, arg=ARG, name=1, spec=2, wtype=0x130, sp_ret=1)
# ---- the cast (fire = 1: build_fire) ----
# wtype = m_curAction.m_actionID: 181 (0xB5, ReallyForceSpell) skips
# CheckAppropriateTarget (0x46133F) and the whole casting block
# (0x4614F4); minlevel = the WORD at ABIL+0x10 the ability loop compares;
# vis = IsVisibleToCaller; sanct = bit 20 of m_spellStates; cnt/seq =
# m_actionCount / m_nSequence; speed = speedFactor WORD (nTicks =
# speed*100/10); missile = missileType WORD; tt = the effect loop's
# target types (one round each; the effect pages carry them); ptype =
# projectile m_projectileType (0x130 = whirlwind); spc/level =
# sub_727720 ret and the level BYTE it writes; randv = rand results;
# height = DetermineHeight ret; type = m_objectType; lvl = BYTE
# [this+0x966] (sprite caster level of the decode-hit path); hit =
# DecodeSpell returns "MAGICMISS"; nab = GetAbilityCount (asked once per
# loop round); nullnew = the operator-new calls that return NULL, as
# indices into the call sequence (0 = the CSpell, then one per message
# allocation in order); tid/tx/ty = the TARGET's m_id / m_pos.
FF = dict(W, fire=1, arg=TPAGE, wtype=113, minlevel=1, vis=1, sanct=0,
          cnt=0, seq=0, speed=10, missile=1, tt=(), ptype=0x64, spc=0,
          level=7, randv=(), height=5, type=0x31, lvl=3, hit=0,
          nullnew=(), nab=1, tid=0x0BADF00D, tx=-5, ty=9)
LATE = dict(cnt=100, seq=2)  # last tick, sequence already CAST: fire now


def NEWRETS(first, inp):
    # operator-new results: the spell blob, then one page per message; the
    # NULL arms (exe: xor eax,eax / mov esi,0 after `test; je`, the NULL
    # goes on to AddMessage) come from the set
    r = [first] + list(MSG)
    for k in inp.get('nullnew', ()):
        r[k] = 0
    return r


SETS = {
    # ---- 181: CheckAppropriateTarget is not asked (no 'sp' call) ----
    'rfs': dict(W, wtype=181),  # -2/-2, [gs1, gs1, cnt, gab, gab, cnt, gab]
    'rfs_spfail': dict(W, wtype=181, sp_ret=0),  # same stream: sp not called
    # ---- the cast (build_fire) ----
    'f_tick0_invis_sanct': dict(FF, vis=0, sanct=1, tt=[4, 1], spc=1,
                                level=0xFF, height=-3),
    'f_tick0_invis_nosanct': dict(FF, vis=0, tt=[4]),
    'f_tick0_self': dict(FF, vis=0, sanct=1, tid=CID, tt=[1]),  # own id: no msg
    'f_tick0_vis': dict(FF, seq=3),  # no message at all
    'f_rfs': dict(FF, wtype=181, vis=0, sanct=1, sp_ret=0, tt=[3]),
    'f_rfs_nonsprite': dict(FF, wtype=181, type=0, tt=[1]),
    'f_conjure': dict(FF, cnt=95, tt=[3]),
    'f_cast': dict(FF, cnt=96, tt=[2]),
    'f_cast_seq': dict(FF, cnt=99, seq=2, tt=[5]),
    'f_last_msg': dict(FF, cnt=100, tt=[6]),
    'f_last_noseq': dict(FF, **LATE, tt=[7, 8]),
    'f_nonsprite': dict(FF, **LATE, type=0, tt=[1, 2]),
    'f_eff_all': dict(FF, **LATE, type=0, tt=[1, 2, 3, 4, 5, 6], height=0),
    'f_eff_mix': dict(FF, **LATE, tt=[2, 2, 1, 7, 7], ptype=0x130,
                      randv=[1234567], missile=0xFFFF),
    # target types 8 (the caster itself is the excluded object, 0x461993
    # push edi), 3 (ApplyEffectToParty 0x45E100 on the caster) and 6;
    # non-sprite caster
    'f_eff_type8': dict(FF, **LATE, tt=[8, 3, 6], type=0),
    'f_eff_none': dict(FF, **LATE, speed=0, spc=1),
    'f_eff_assert9': dict(FF, **LATE, tt=[9, 1]),
    'f_eff_assert0': dict(FF, **LATE, tt=[0]),
    'f_whirl_neg': dict(FF, **LATE, ptype=0x130, randv=[-7], type=0),
    'f_whirl_303': dict(FF, **LATE, ptype=0x12F, tt=[1]),
    'f_cnt0': dict(FF, **LATE, nab=0, tt=[1]),  # loop skipped, GetAbility(-1)
    # minCasterLevel with its sign bit: 0x4613CC `cmp ecx,level; jg`
    # is a SIGNED compare of the WORD
    'f_min8001': dict(FF, **LATE, minlevel=0x8001, tt=[2]),
    'f_loop3': dict(FF, **LATE, tt=[2, 2], nab=3),  # THREE-round ability loop
    'f_lowlevel_break': dict(FF, **LATE, spec=1, minlevel=2, tt=[2]),
    'f_biglevel': dict(FF, **LATE, spec=300, tt=[2]),
    'f_neglevel': dict(FF, **LATE, spec=-1, tt=[2]),
    'f_speed65535': dict(FF, speed=0xFFFF),
    'd_hit_sprite_lo': dict(FF, **LATE, name=0, hit=1, lvl=1, tt=[2]),
    'd_hit_sprite_hi': dict(FF, **LATE, name=0, hit=1, lvl=9, tt=[2]),
    'd_hit_nonsprite': dict(FF, **LATE, name=0, hit=1, type=0, lvl=9,
                            tt=[2]),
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
    'dead': dict(W, flag=3),  # -1/-1, no calls either side
    'nullarg': dict(W, arg=0),  # -2/-2, no calls either side
    'empty2': dict(W, name=0),  # -2/-2, [gs1, gs2]
    'spfail': dict(W, sp_ret=0),  # -2/-2, [gs1, gs1, sp]
    'noability': dict(W),  # -2/-2, [gs1, gs1, sp, cnt, gab, gab, cnt, gab]
}


def build(side, inp, pe, addrs, ctx):
    if inp.get('fire'):
        return build_fire(side, inp, pe, addrs, ctx)

    from machine import BLK_LO, BLK_PTR, Machine

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        ai = layout.our_offsets(pdb, 'CGameAIBase')
        ca = layout.our_offsets(pdb, 'CAIAction')
        off_cur = ai['m_curAction'][0]
        off_flag = ai['m_typeAI'][0] + 5  # dead-gate byte (exe +0x25)
        off_spec = off_cur + ca['m_specificID'][0]
        assert off_flag == 0x25, hex(off_flag)
        assert off_cur == 0x476, hex(off_cur)
        assert off_spec == 0x52C, hex(off_spec)
    else:
        # exe literals, each verified against the vanilla listing: the
        # dead-gate flag BYTE at +0x25 is compared to ds:0x847c48 (byte
        # 3, image bytes 03 04 05 06); the wType WORD at +0x476 is the
        # [esi] fetch feeding cmp 0xB5; m_specificID DWORD at +0x52C.
        off_flag, off_cur, off_spec = 0x25, 0x476, 0x52C

    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], THIS, 0x7300, [('arg', ARG, 4, 'val')])

    # fixtures (STACK region: recorded as 'stack', drop from compare)
    m.uc.mem_write(THIS + off_flag, pack('<B', inp['flag']))
    m.uc.mem_write(THIS + off_cur, pack('<H', inp['wtype']))
    m.uc.mem_write(THIS + off_spec, pack('<I', inp['spec']))
    m.uc.mem_write(ARG, pack('<I', inp['arg']))
    # string pages: real bytes AND MFC CStringData headers (-12) so the
    # exe strcmp reads bytes while ours' deep length reads see 9 / 0
    m.uc.mem_write(NAMEPAGE - 0xC, pack('<iii', 1, 9, 9))
    m.uc.mem_write(NAMEPAGE, b'MAGICMISS' + bytes(1))
    m.uc.mem_write(EMPTYPAGE - 0xC, pack('<iii', 1, 0, 0))
    m.uc.mem_write(EMPTYPAGE, bytes(1))
    m.uc.mem_write(ABIL + 0x10, pack('<H', 1))

    # COMPARED stubs -- identical spec shape on both sides
    for spec in (
        {'name': 'gs1', 'addr': a('gs1'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'rets_writes': [[(0, [NAMEPAGE if inp['name'] else EMPTYPAGE])]
                         for _ in range(8)],
         'ret': 'arg0'},
        {'name': 'gs2', 'addr': a('gs2'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
         'rets_writes': [[(1, [EMPTYPAGE])] for _ in range(8)]},
        {'name': 'sp', 'addr': a('sp'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
         'rets': [inp['sp_ret']]},
        {'name': 'cnt', 'addr': a('cnt'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0], 'rets': [1, 1]},
        {'name': 'gab', 'addr': a('gab'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'rets': [ABIL, ABIL, 0]},
    ):
        m.add_stub(spec)

    if side == 'orig':
        for spec in (
            {'name': 'c7d', 'addr': a('c7d'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True},
            {'name': 'x1a', 'addr': a('x1a'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'n', 'addr': a('n'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None],
             'rets': [SPL for _ in range(8)], 'inline_ok': True},
            {'name': 'a97', 'addr': a('a97'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'rets': [TWOPTR for _ in range(8)], 'inline_ok': True},
            {'name': 'a96', 'addr': a('a96'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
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
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None],
             'rets': [SPLO for _ in range(8)], 'inline_ok': True},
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
            {'name': 'free', 'addr': a('free'), 'conv': 'cdecl',
             'nargs': 1, 'pop': 0, 'arg_masks': [None], 'inline_ok': True},
            {'name': 'mcpy', 'addr': a('mcpyiat'), 'conv': 'cdecl',
             'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'inline_ok': True},
            {'name': 'mset', 'addr': a('msetiat'), 'conv': 'cdecl',
             'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'inline_ok': True},
        ):
            m.add_stub(spec)

    return m


def build_fire(side, inp, pe, addrs, ctx):
    """The cast fixture (sets with fire=1), ported from the ForceSpellPoint
    case c461b80.py: the caster lives in the BLK region (every store into
    it compares), every callee of the success arm is a COMPARED stub, and
    the TARGET is its own page (mini-vtable: slot 4 GetAIType at 0x461967,
    slot 7 GetPos at 0x461527 / 0x4618AB)."""
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')
    off = {}
    if side == 'ours':
        import layout
        ai = layout.our_offsets(pdb, 'CGameAIBase')
        ca = layout.our_offsets(pdb, 'CAIAction')
        assert ca['m_actionID'][0] == 0
        off['cur'] = ai['m_curAction'][0]
        off['flag'] = ai['m_typeAI'][0] + 5  # dead-gate byte (exe +0x25)
        off['spec'] = off['cur'] + ca['m_specificID'][0]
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
        want = dict(cur=0x476, flag=0x25, spec=0x52C, seq=0x5348, acnt=0x474,
                    id=0x5C, pos=6, area=0x12, ds=0x920, lvl=0x966,
                    ss=0xA0C, specif=0x33)
        for k, v in want.items():
            assert off[k] == v, (k, hex(off[k]))
    else:
        # exe literals, each read off the vanilla listing: the dead-gate
        # flag BYTE at +0x25; the m_curAction.m_actionID WORD at +0x476
        # (cmp 0xB5 at 0x46133A and 0x4614F4); m_specificID DWORD at
        # +0x52C (the caster level of the non-empty path); m_nSequence
        # +0x5348, m_actionCount +0x474, m_id +0x5C, m_pos +6, m_pArea
        # +0x12, m_derivedStats +0x920 (level byte +0x966, spell states
        # +0xA0C), m_typeAI.m_nSpecific +0x33, handler +0x4980.
        off.update(cur=0x476, flag=0x25, spec=0x52C, seq=0x5348, acnt=0x474,
                   id=0x5C, pos=6, area=0x12, ds=0x920, lvl=0x966,
                   ss=0xA0C, specif=0x33, mh=0x4980)

    # the caster: inside the BLK region, so every store into it compares
    this = blk_alloc(0x7300)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, 0x7300, [('arg', ARG, 4, 'val')])

    # string pages: real bytes AND MFC CStringData headers (-12) so the
    # exe strcmp reads bytes while ours' deep length reads see 9 / 0
    m.uc.mem_write(NAMEPAGE - 0xC, pack('<iii', 1, 9, 9))
    m.uc.mem_write(NAMEPAGE, b'MAGICMISS' + bytes(1))
    m.uc.mem_write(EMPTYPAGE - 0xC, pack('<iii', 1, 0, 0))
    m.uc.mem_write(EMPTYPAGE, bytes(1))
    m.uc.mem_write(ABIL + 0x10, pack('<HH', inp['minlevel'], inp['speed']))
    m.uc.mem_write(SPL + 8, RESREF)
    m.uc.mem_write(SPLO + 8, RESREF)

    # compared object pages (BLK region): effects, projectile, area
    # caster vtable 0x20: slot 1 = GetObjectType (both sides), slot 4 =
    # GetAIType (ours' out-of-line virtual; the exe inlines it)
    effvt, vtbl, projvt = (blk_alloc(0x10), blk_alloc(0x20),
                           blk_alloc(0x80))
    area = blk_alloc(0x100)
    proj = blk_alloc(0x400)
    eff = [blk_alloc(0x200) for _ in range(6)]
    delfx, vfire = STUB_PAGE + 0x200, STUB_PAGE + 0x220
    gat, vpos, gat2 = (STUB_PAGE + 0x240, STUB_PAGE + 0x260,
                       STUB_PAGE + 0x280)
    vdel = STUB_PAGE + 0x2A0
    m.uc.mem_write(this, pack('<I', vtbl))
    m.uc.mem_write(vtbl + 4, pack('<I', a('got')))
    if side == 'ours':
        m.uc.mem_write(vtbl + 0x10, pack('<I', gat))
    m.uc.mem_write(this + 4, pack('<B', inp['type']))
    m.uc.mem_write(effvt, pack('<I', delfx))
    # projectile vtable: slot 0 = deleting dtor (the conjure/cast arms'
    # `delete pProjectile`: 0x461727 / 0x4617F6 `push 1; call [eax]`),
    # slot +0x6C = Fire
    m.uc.mem_write(projvt, pack('<I', vdel))
    m.uc.mem_write(projvt + 0x6C, pack('<I', vfire))
    m.uc.mem_write(proj, pack('<I', projvt))
    m.uc.mem_write(proj + 0x6E, pack('<H', inp['ptype']))
    for i, t in enumerate(inp['tt']):
        m.uc.mem_write(eff[i], pack('<I', effvt))
        m.uc.mem_write(eff[i] + 0x10, pack('<I', t))
        m.uc.mem_write(eff[i] + 0x58, pack('<I', 0x100))
    m.uc.mem_write(ABIL + 0x1E, pack('<H', len(inp['tt'])))
    m.uc.mem_write(ABIL + 0x26, pack('<H', inp['missile']))
    m.uc.mem_write(this + off['cur'], pack('<H', inp['wtype']))
    m.uc.mem_write(this + off['seq'], pack('<h', inp['seq']))
    m.uc.mem_write(this + off['acnt'], pack('<h', inp['cnt']))
    m.uc.mem_write(this + off['id'], pack('<i', CID))
    m.uc.mem_write(this + off['pos'], pack('<ii', 77, -88))
    m.uc.mem_write(this + off['area'], pack('<I', area))
    m.uc.mem_write(this + off['ss'], pack('<I', 0x100000 if inp['sanct'] else 0))
    m.uc.mem_write(this + off['specif'], pack('<B', 0x5A))
    m.uc.mem_write(this + off['lvl'], pack('<B', inp['lvl']))
    # g_pBaldurChitin -> the chitin whose message handler is HANDLER
    m.uc.mem_write(a('chitin'), pack('<I', HANDLER - off['mh']))
    # the TARGET (the PAI argument): m_id, m_pos, m_typeAI.m_nSpecific
    m.uc.mem_write(ARG, pack('<I', inp['arg']))
    m.uc.mem_write(TVT + 0x10, pack('<I', gat2))
    m.uc.mem_write(TVT + 0x1C, pack('<I', vpos))
    m.uc.mem_write(TPAGE, pack('<I', TVT))
    m.uc.mem_write(TPAGE + off['id'], pack('<i', inp['tid']))
    m.uc.mem_write(TPAGE + off['pos'], pack('<ii', inp['tx'], inp['ty']))
    m.uc.mem_write(TPAGE + off['specif'], pack('<B', 0x77))
    m.uc.mem_write(this + off['flag'], pack('<B', inp['flag']))
    m.uc.mem_write(this + off['spec'], pack('<i', inp['spec']))

    def s32(v):
        return v - 0x100000000 if v & 0x80000000 else v

    def rd(mm, p):
        return struct.unpack('<i', mm.uc.mem_read(p, 4))[0]

    # COMPARED stubs -- identical spec shape on both sides
    gs2_page = NAMEPAGE if inp['hit'] else EMPTYPAGE
    for spec in (
        {'name': 'gs1', 'addr': a('gs1'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'rets_writes': [[(0, [NAMEPAGE if inp['name'] else EMPTYPAGE])]
                         for _ in range(8)],
         'ret': 'arg0'},
        {'name': 'gs2', 'addr': a('gs2'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
         'rets_writes': [[(1, [gs2_page])] for _ in range(8)]},
        {'name': 'sp', 'addr': a('sp'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
         'rets': [inp['sp_ret']]},
        # one entry per call: the loop asks the count again every round
        {'name': 'cnt', 'addr': a('cnt'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0],
         'rets': [inp['nab']] * 8},
        {'name': 'gab', 'addr': a('gab'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'rets': [ABIL] * 8},
    ):
        m.add_stub(spec)

    tt = list(inp['tt'])
    xfx = [0]

    def dec_act(mm, raw):
        k = xfx[0]
        xfx[0] += 1
        # (Item_effect_st*, const CPoint& source, int id, const CPoint&
        # dest): the two points by content, the id is a VALUE (0x4615xx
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
         # (resRef&, nClass&, nSpecialization&, nLevel&): the resref
         # pointer is compared; the three out-pointers are stack addresses.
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
         # 3 bytes are dead on both sides (exe 0x461975..0x461978
         # `mov [esp+0x2c],ecx; mov ecx,[esp+0x2c]; push ecx`)
         'arg_masks': [0, None, None, None, 0xFF, None]},
        {'name': '~CGameEffect', 'addr': delfx, 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None]},
        # the TARGET's GetAIType (vtable slot 4, 0x461967): returns
        # &m_typeAI, the caller reads m_nSpecific at +0x13
        {'name': 'GetAITypeT', 'addr': gat2, 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0],
         'action': lambda mm, raw: (raw[0] + off['specif'] - 0x13, [0])},
        # the TARGET's GetPos (vtable slot 7): tick 0 (0x461527) and the
        # effect store (0x4618AB) call it on both sides; the fire message
        # takes &m_pos directly in the exe (0x461A55 lea edx,[esi+6]) while
        # ours calls GetPos there, and Fire's point argument is &m_pos in
        # the exe (0x461AC0 push [esi+6]) and a GetPos call in ours.  A
        # callable action with rec None is inline on both sides, so these
        # call-count differences do not count.  The point's CONTENT compares
        # through the consumers (sub_755A70 / DecodeEffect records,
        # +0x84/+0x88, the Fire record and the fire message cells).
        {'name': 'GetPos', 'addr': vpos, 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0],
         'action': lambda mm, raw: (raw[0] + off['pos'], None)},
        # the conjure/cast arms' `delete pProjectile` (0x461727 / 0x4617F6:
        # push 1; call [vtable+0]); both sides dispatch through the vtable
        {'name': '~CProjectile', 'addr': vdel, 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'rets': [proj, proj]},
        {'name': 'FeedBack', 'addr': a('fb'), 'conv': 'thiscall',
         # (G type + 6 x int) = 7 args = 28 bytes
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
            # compared like any other call: the exe allocates the 0x24-byte
            # fire message (0x461A19) BEFORE it evaluates the height
            # argument (DetermineHeight 0x461A41)
            {'name': 'operator new', 'addr': a('n'),
             'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'rets': NEWRETS(SPL, inp)},
            {'name': 'a97', 'addr': a('a97'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'rets': [TWOPTR for _ in range(8)], 'inline_ok': True},
            {'name': 'a96', 'addr': a('a96'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
        ):
            m.add_stub(spec)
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
            {'name': 'operator new', 'addr': a('nw'),
             'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'rets': NEWRETS(SPLO, inp)},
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

    # The effect, projectile and message pages live outside the regions
    # the verdict replays (BLK pages / the stack), so their END content
    # rides the compared call stream as one record: the eight effect
    # fields the loop stores, the projectile's spell level / source resref
    # / whirlwind seed, then every message object (cell 0 = the build's
    # own vtable address, skipped).  m_wanderSeed is the documented
    # BLOCKED-LAYOUT field: exe +0x356 (0x461A92), ours +0x34C.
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
