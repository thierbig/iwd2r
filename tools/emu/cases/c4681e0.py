"""CASE 0x4681E0 CGameAIBase::FireSpellPoint(const CResRef&, const
CPoint&) -> WORD -- cast a spell at a POINT (vs FireSpell 0x467C50's
target OBJECT; the UseMagicOnGround 0x5BB980 caller).  Same construction
as FireSpell 0x467C50 MINUS the CopyToString: `resRef` is never read on
either side (exe 0x468211-0x46827A, ours' NOTE) -- the spell is built
from an empty string.  New the 0x10 CSpell blob -> CResRef ctor pair +
operator= + SetResRef(1,1) -> Demand -> the GetObjectType VIRTUAL ON THIS
(dispatched for real, waiver 4) -> sprite arm GetCasterLevel(pSpell,0,0),
non-sprite level = 1, both clamped to 1 when < 1 -> the GetAbilityCount
gate + GetAbility loop calling GetAbility ONCE PER STEP (ForceSpell's
shape calls it twice) with GetAbilityCount re-read in the do-while
predicate -> final GetAbility(nAbilities-1) NULL -> Release + the
inlined ~CSpell + operator delete -> -2.  Then the CAST (the f_* sets):
DecodeProjectile(missile, caster, 0) -> sprite only sub_727720 (ret 1
stores the level byte at projectile+0x186) + m_sourceRes = operator= ->
the effect loop: source = the caster's m_pos, sourceID = its m_id,
target = the POINT argument, then the target-type switch 1..8 (default
asserts) -> sprite only FeedBack -> operator new(0x24) -> DetermineHeight
-> the CMessageFireProjectile ctor (real, both sides) -> whirlwind seed
-> AddMessage -> the Fire vcall +0x6C -> Release + the inlined ~CSpell +
operator delete -> -1.
ours ?FireSpellPoint@CGameAIBase@@QAEFABVCResRef@@ABVCPoint@@@Z.

FIXED here (5dbae80ea): ours evaluated DetermineHeight into a local BEFORE
the fire message's operator new(0x24) -- every set that reaches the fire
message was DIFF on the two call records swapped.  The exe allocates
first (0x468569 / 0x46856B), NULL-tests (0x468579, je 0x4685B0 at
0x468580 skips the height AND the ctor) and evaluates the height argument
at 0x468592, ctor call 0x4685A7.  Same family as ForceSpell (972338547)
and FireSpell (91b0ce6ec).

Blocks 29/99 over the 5 original sets -> 86/99 over 36 sets.  The 13
missed leaders are the inlined ~CResHelper of `delete pSpell` (0x468326..
0x468347 after the -2 return, 0x468620..0x468646 after the cast: pRes
non-NULL AND a non-empty resref -> CancelRequest when bLoading, then
ReleaseResObject; ours' deleting dtor is the osdl stub, and a spell built
from "" never loads a resource -- waiver 8) and 0x468522, the instruction
after the UtilAssert call (both assert sets end inside that stub:
0x46850C is covered, 0x468522 is not).

Fixture: this = CGameSprite blob (0x7300) INSIDE the emulator STACK
region (the function only READS the caster; writes normalize to 'stack'
and drop).  The type byte m_objectType at this+4 (both sides) selects
sprite (49) / non-sprite (0) per set; [this] points at a hand-planted
mini-vtable whose slot 1 is each side's REAL GetObjectType body (slot 4,
ours only: the GetAIType stub).  m_id, m_pos, m_pArea and
m_typeAI.m_nSpecific are planted per side (exe literals / ours PDB, all
asserted).  RESPAGE plants the 8-byte CResRef passed as the resRef
argument (never derefed); POINTPAGE is the CPoint& argument (x, y per
set -- every effect's m_target and Fire's two point arguments read it);
ABIL+0x10 WORD = the minCasterLevel the loop compares, +0x1E WORD the
effect count, +0x26 WORD the missile type.  The projectile, the eight
effect pages, the area and the three vtables live in the BLK region
(same allocation order both sides): their stores compare in the
write-seq and their end content rides one compared 'final' record.
Operator new hands out the CSpell blob (SPL / SPLO), then one MSG page
per allocation in call order (effect loop first, fire message last).

Waivers (all confirmed against the two listings before writing this):
1. CString model: exe COW (the empty local initialized inline to the
   static empty-string PTR_DAT_008c1758 -- no ctor call fires on the
   exe) vs ours deep (its sResRef default ctor runs first -- dt0,
   ours-only).  The CString/CResRef/CSpell plumbing is stubbed inline_ok
   PER SIDE: exe a97 0x78A970 CResRef ctor (rets TWOPTR -- the caller
   derefs [it]/[+4] into the local CResRef copy), a96 0x78A960 second
   ctor, ad4 0x78AD40 operator= (the 461190 label's CSpell ctor), espc
   0x4699F0 SetResRef, s80 0x54A380 Demand, sc0 0x54A3C0 Release, a_b4
   0x78AB40 operator!= (short-circuited: piVar5[1]==0 on this path,
   stubbed anyway per the un-stubbed-callee-crash lesson), del 0x7FC984
   operator delete, x1a 0x7FCC1A CString dtor (exit tail); ours dt0/dt1,
   crr CResRef ctor (ret 'ecx'), spc CSpell ctor (ret 'ecx'), dem Demand,
   osc0 Release, osdl deleting dtor, dl3 ??3, malloc/free/memcpy/memset
   imports.  operator new itself is COMPARED (waiver 3).
2. Tail assembler: ours' shared tail runs its real
   __security_check_cookie (left un-stubbed: a stub would clobber EAX
   via _apply_stub's unconditional retval write AFTER ours' mov
   eax,-2) and materializes eax=0xFFFE in registers; the exe tail runs
   x1a (inline_ok) and loads the return from the local.
3. COMPARED stubs (identical spec shape both sides): gcl GetCasterLevel
   0x75E940 / map (this compared; the pSpell arg masked -- exe SPL vs
   ours SPLO pages), cnt GetAbilityCount 0x54A3E0, gab GetAbility
   0x54A4A0 (the loop INDEX compared at full width: -1 vs 0 proves the
   loop position each set reached), operator new (its SIZE argument
   compares: 0x10 CSpell, 0x10 CMessageAddEffect, 0x24
   CMessageFireProjectile, and its ORDER: the exe allocates the fire
   message BEFORE DetermineHeight), DecodeProjectile, sub_727720,
   CResRef.assign (0x4683EC -> projectile+0x18A), GetAbilityEffect,
   AddEffect, ApplyEffectToParty, ApplyEffectToSprites, AddMessage,
   ~CGameEffect, Fire, FeedBack, GetGenericName, DetermineHeight (the
   exe callee is `ret 4`: ONE argument -- the other three pushes
   0x46858D..0x468590 are the ctor's pre-pushed m_id, m_id, 0), rand,
   UtilAssert (the expression text compares).  rets are scripted PER SET
   from inp.  No CopyToString anywhere: the resRef argument is dead on
   both sides.
4. The GetObjectType virtual is NOT stubbed: [this] points at the
   hand-planted mini-vtable whose slot 1 holds each side's REAL
   GetObjectType (exe 0x45B680, bytes `mov al,[ecx+4]; ret` verified in
   the vanilla .text; ours resolved from the map as
   ?GetObjectType@CGameObject@@UAEEXZ with the body bytes asserted at
   build).  Both sides execute the real dispatch and real body three
   times per cast (0x46829C level arm, 0x468399 B3AUTO arm, 0x46853C
   FeedBack arm); the exe compares the result against ds:0x84C507
   (= 0x31, real image memory), ours against its literal 49.
   m_objectType is asserted at +4 from the ours PDB.
5. Loop shape: the outer `GetAbilityCount() > 0` gate (FireSpell
   0x467C50 has none) then a do-while calling GetAbility ONCE PER STEP
   with GetAbilityCount re-read in the predicate.  zeroabilities drives
   the gate-skip arm (cnt ret 0, final GetAbility(-1) is the FIRST
   GetAbility: [cnt,gab]); lowlevel drives the break arm (sprite, gcl
   ret 0 -> level 1 < planted minCasterLevel 2: [gcl,cnt,gab,gab]);
   nonsprite and spriteok drive the run-off arm (level >= minlevel:
   [cnt,gab,cnt,gab] / [gcl,cnt,gab,cnt,gab], the final GetAbility(0)
   is the LAST call and rets 0).
6. ours-only inline plumbing on the cast path: the exe inlines
   GetAIType()->m_nSpecific of the caster (0x4684DC reads [edi+0x33])
   where ours calls its GetAIType virtual (caster vtable slot 4); the
   exe inlines GetArea() (0x4684B5 / 0x4684F5 / 0x468608 read
   [edi+0x12]) and g_pBaldurChitin->GetMessageHandler() (0x46848D and
   0x4685E2: lea ecx,[g_pBaldurChitin+0x4980]) where ours calls them.
   Those three ours-only callees are stubbed inline_ok (gmh -> HANDLER,
   garea -> the area page, gat -> &m_typeAI).  The chitin cell is
   planted per side: the exe reads the handler at chitin+0x4980, ours'
   CBaldurChitin::m_cMessageHandler sits at +0x49A8 (layout offset,
   deliberately not asserted; ours' GetMessageHandler is stubbed).  The
   CMessageAddEffect ctor is INLINED in the exe (0x46846F..0x468481)
   and a real leaf call in ours (runs un-stubbed); its cells ride the
   'final' record.
7. BLOCKED-LAYOUT: the whirlwind seed.  The exe stores rand() % 1000000
   into projectile+0x356 (0x4685D0) and into the message at +0x20
   (0x4685D6); ours' CProjectileWhirlwind::m_wanderSeed sits at +0x34C
   (NOTE in src/CGameAIBase.cpp: no struct layout changes).  The seed
   cell is read per side; its VALUE rides the compared 'final' record.
8. Not driven, all read: operator new returning NULL for the fire
   message WHILE the projectile is a whirlwind (the exe then stores the
   seed through the NULL pointer at 0x4685D6, after the projectile store
   0x4685D0 -- UB ours shares, `pFire->field_20`; no set goes there);
   DecodeProjectile returning NULL (no NULL test on either side); the
   CancelRequest / ReleaseResObject branch behind the short-circuited
   operator!= (0x46832E / 0x468628: the Demand stub writes nothing, so
   pRes stays NULL); a negative effect count (the exe's loop bound
   0x46852B..0x468532 compares the index with EAX, whose upper half
   `mov ax` never clears).
"""
import struct
from pathlib import Path

# STACK region (machine-mapped wholesale): fixture/object pages -- every
# write into them is recorded as 'stack' and drops from the compare.
THIS = 0x10040000  # the caster: CGameSprite blob 0x7300 (+4 type byte,
#                   # [this] -> VTPAGE); the function only READS it
RESPAGE = 0x10044000  # the const CResRef& argument (8 bytes, never read)
POINTPAGE = 0x10045000  # the const CPoint& argument (x, y per set)
VTPAGE = 0x10046000  # mini-vtable: +4 = the REAL GetObjectType,
#                     # +0x10 = ours' GetAIType (stub page)
TWOPTR = 0x10048000  # exe a97 ret: caller derefs [it]/[+4] (zeros)
SPL = 0x10049000  # exe operator-new result (the 0x10 CSpell blob)
SPLO = 0x1004A000  # ours ??2 result
ABIL = 0x1004B000  # GetAbility ret; WORD[+0x10] minCasterLevel,
#                   WORD[+0x1E] effect count, WORD[+0x26] missile type
MSG = [0x1004C000 + 0x100 * i for i in range(12)]  # operator-new 2..n
HANDLER = 0x1004D000  # g_pBaldurChitin->GetMessageHandler() result
RES = 0x2A  # CSpell::GetGenericName ret
CID = -0x1020304  # the caster's m_id

TYPE_SPRITE = 49

CASE = {
    'name': 'CGameAIBase::FireSpellPoint',
    'short': 'FireSpellPoint',
    'exe': 0x4681E0,
    'ours': ('map',
             '?FireSpellPoint@CGameAIBase@@QAEFABVCResRef@@ABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x7300,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'image': [],
    'extra': {
        # COMPARED stubs (exe literal / ours map-resolved)
        'gcl': 0x75E940,  # CGameSprite::GetCasterLevel(CSpell*,BYTE,DWORD)
        'gcl_ours': ('map', '?GetCasterLevel@CGameSprite@@QAEFPAVCSpell@@EI@Z'),
        'cnt': 0x54A3E0,  # CSpell::GetAbilityCount
        'cnt_ours': ('map', '?GetAbilityCount@CSpell@@QAEHXZ'),
        'gab': 0x54A4A0,  # CSpell::GetAbility(int)
        'gab_ours': ('map',
                     '?GetAbility@CSpell@@QBEPAUSpell_ability_st@@H@Z'),
        'n': 0x7FC95B,  # operator new (ours: nw_ours ??2)
        # the REAL virtual GetObjectType body planted in the caster
        # vtable slot 1 (exe literal / ours map-resolved, bytes asserted)
        'got': 0x45B680,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'dproj': 0x51EAF0,  # CProjectile::DecodeProjectile (static)
        'dproj_ours': ('map',
                       '?DecodeProjectile@CProjectile@@SAPAV1@GPAVCGameAIBase@@E@Z'),
        's720': 0x727720,  # CGameSprite::sub_727720
        's720_ours': ('map',
                      '?sub_727720@CGameSprite@@QAEHABVCResRef@@AAEAAI1@Z'),
        'rrass': 0x78AC30,  # CResRef::operator=(const CResRef&)
        'rrass_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'gae': 0x54A510,  # CSpell::GetAbilityEffect
        'gae_ours': ('map',
                     '?GetAbilityEffect@CSpell@@QAEPAVCGameEffect@@HHPAVCGameObject@@EIE@Z'),
        'pae': 0x51EA90,  # CProjectile::AddEffect
        'pae_ours': ('map', '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
        'aep': 0x45E100,  # CGameAIBase::ApplyEffectToParty
        'aep_ours': ('map', '?ApplyEffectToParty@CGameAIBase@@QAEXPAVCGameEffect@@@Z'),
        'aes': 0x46E130,  # CGameArea::ApplyEffectToSprites
        'aes_ours': ('map',
                     '?ApplyEffectToSprites@CGameArea@@QAEXPAVCGameEffect@@HHEPAVCGameObject@@@Z'),
        'fb': 0x7349A0,  # CGameSprite::FeedBack
        'fb_ours': ('map', '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z'),
        'ggn': 0x54ACD0,  # CSpell::GetGenericName
        'ggn_ours': ('map', '?GetGenericName@CSpell@@QBEIXZ'),
        'dh': 0x529F40,  # CProjectile::DetermineHeight
        'dh_ours': ('map', '?DetermineHeight@CProjectile@@QAEHPAVCGameSprite@@@Z'),
        'rand': 0x7E8160,  # rand()
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'assert': 0x780C00,  # UtilAssert
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin': 0x8CF6DC,  # g_pBaldurChitin
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'addmsg': 0x4F7500,  # CMessageHandler::AddMessage
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        # exe-only inline plumbing (inline_ok, never compared)
        'a97': 0x78A970,  # CResRef ctor from CString (rets TWOPTR)
        'a96': 0x78A960,
        'a_b4': 0x78AB40,  # CResRef operator!= (short-circuited)
        'ad4': 0x78AD40,  # CResRef operator= / CSpell ctor (461190 label)
        'espc': 0x4699F0,  # CResHelper/CResSpell SetResRef(1,1)
        's80': 0x54A380,  # CSpell::Demand
        'sc0': 0x54A3C0,  # CSpell::Release
        'del': 0x7FC984,  # operator delete
        'x1a': 0x7FCC1A,  # CString dtor (exit tail)
        # ours-only inline plumbing (inline_ok, never compared)
        'dt0_ours': ('map', '??0CString@@QAE@XZ'),
        'dt1_ours': ('map', '??1CString@@QAE@XZ'),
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
        'gmh_ours': ('map', '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
        'garea_ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
    },
}


def NEWRETS(first, inp):
    """operator new rets: [0] = the CSpell blob, then one page per message
    allocation in call order (effect loop first, fire message last);
    nullnew zeroes the listed indices."""
    r = [first] + list(MSG)
    for k in inp['nullnew']:
        r[k] = 0
    return r


# type = the m_objectType byte at this+4 (49 = sprite arm, 0 = level-1
# arm); minlevel = the WORD at ABIL+0x10 the ability loop compares;
# gcl/cnt/gab = the per-set scripted rets pools for the three COMPARED
# CSpell/sprite stubs (rets are consumed per call in order).
W = dict(type=0, minlevel=1, gcl=[0] * 8, cnt=[0] * 8, gab=[0] * 8,
         # cast path
         tt=(),  # effect types, one per round of the effect loop
         ptype=0x64,  # projectile +0x6E WORD (0x130 = whirlwind)
         spc=0,  # sub_727720 ret (1 -> store the level)
         level=7,  # the level byte sub_727720 writes
         missile=1,  # ABIL+0x26 WORD -> DecodeProjectile's first arg
         height=5,  # DetermineHeight ret
         randv=(),  # rand() rets
         nullnew=(),  # operator new indices returning NULL
         px=300, py=-400)  # the CPoint& argument

# the cast base: sprite caster, level 5, one ability whose one effect
# (type 2) goes to the projectile
FF = dict(W, type=TYPE_SPRITE, gcl=[5] * 8, cnt=[1] * 8,
          gab=[ABIL] * 8, tt=[2])

SETS = {
    'zeroabilities': dict(W),  # cnt 0: gate-skip arm, [cnt,gab(-1)]
    'nonsprite': dict(W, cnt=[1] * 8,
                      gab=[ABIL] + [0] * 7),  # run-off arm
    'sprite': dict(W, type=TYPE_SPRITE, gcl=[0] * 8),  # gcl 0 -> level 1
    'lowlevel': dict(W, type=TYPE_SPRITE, gcl=[1] * 8, minlevel=2,
                     cnt=[2] * 8, gab=[ABIL] + [0] * 7),  # break arm
    'spriteok': dict(W, type=TYPE_SPRITE, gcl=[5] * 8, cnt=[1] * 8,
                     gab=[ABIL] + [0] * 7),  # level 5 taken, run-off
    # ---- the cast ----
    'f_add': dict(FF),  # effect 2: AddEffect on the projectile
    'f_add_spc': dict(FF, spc=1, level=0xFF),  # + level store +0x186
    'f_nonsprite': dict(FF, type=0),  # level 1, no s720 / assign / FeedBack
    'f_msg': dict(FF, tt=[1]),  # effect 1: message + AddMessage
    'f_msg_null': dict(FF, tt=[1, 1, 2], nullnew=[1]),  # AddMessage(NULL)
    'f_party': dict(FF, tt=[3]),  # effect 3
    'f_area4': dict(FF, tt=[4]),  # effects 4..8: ApplyEffectToSprites
    'f_area5': dict(FF, tt=[5]),
    'f_area6': dict(FF, tt=[6]),  # the caster's m_nSpecific
    'f_area7': dict(FF, tt=[7]),  # delete only
    'f_area8': dict(FF, tt=[8]),  # the caster as the exclude object
    'f_eff_all': dict(FF, tt=[1, 2, 3, 4, 5, 6, 7, 8], spc=1),  # 8 rounds
    'f_eff_mix': dict(FF, tt=[2, 2, 1, 7, 7], ptype=0x130,
                      randv=[1234567], missile=0xFFFF, spc=1),
    'f_assert9': dict(FF, tt=[9, 1]),  # default arm: UtilAssert
    'f_assert0': dict(FF, tt=[0]),
    'f_whirl_neg': dict(FF, type=0, ptype=0x130, randv=[-7]),
    'f_whirl_zero': dict(FF, ptype=0x130, randv=[0]),
    'f_nowhirl': dict(FF, tt=[1], ptype=0x12F),  # 0x12F: no seed
    'f_null_fire': dict(FF, nullnew=[1]),  # pFire NULL: ctor + seed skipped
    'f_null_spell': dict(FF, nullnew=[0]),  # -2 before the cast
    'f_loop3': dict(FF, cnt=[3] * 8, tt=[2, 2]),  # 3-round ability loop
    'f_break_cast': dict(FF, cnt=[2] * 8, minlevel=2, gcl=[1] * 8),
    # ^ the break with index -1, the gcl level taken on the BREAK side
    'f_biglevel': dict(FF, gcl=[300] * 8, minlevel=300),
    'f_min8001': dict(FF, minlevel=0x8001),  # signed: 5 < 32769 -> break
    'f_minFFFF': dict(FF, minlevel=0xFFFF),  # -1: 5 < -1 is false
    'f_gcl_neg': dict(FF, gcl=[-3] * 8),  # clamp to 1
    'f_gcl_8000': dict(FF, gcl=[0x8000] * 8),  # clamp to 1
    'f_height_neg': dict(FF, height=-3),
    'f_height_zero': dict(FF, height=0, ptype=0x130, randv=[999999],
                          tt=[1, 1]),
    'f_noeffect': dict(FF, tt=[]),  # the FeedBack arm only
    'f_pos_big': dict(FF, px=-123456, py=7654321),  # the point argument
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'ours':
        import layout
        go = layout.our_offsets(pdb, 'CGameObject')
        off_type = go['m_objectType'][0]
        assert off_type == 4, hex(off_type)
        off = {'id': go['m_id'][0], 'pos': go['m_pos'][0],
               'area': go['m_pArea'][0]}
        off['specif'] = (layout.our_offsets(pdb, 'CGameAIBase')['m_typeAI'][0]
                         + layout.our_offsets(pdb, 'CAIObjectType')['m_nSpecific'][0])
        off['mh'] = layout.our_offsets(pdb, 'CBaldurChitin')['m_cMessageHandler'][0]
        # (CBaldurChitin::m_cMessageHandler is NOT asserted: ours has it
        # at +0x49A8, the exe reads +0x4980 -- the chitin cell is planted
        # per side, and ours' GetMessageHandler is stubbed anyway)
        want = dict(id=0x5C, pos=6, area=0x12, specif=0x33)
        for k, v in want.items():
            assert off[k] == v, (k, hex(off[k]))
    else:
        # exe literals, each read off the vanilla listing: the
        # m_objectType BYTE at CGameObject+0x4 (the GetObjectType body
        # reads it), m_id +0x5C, m_pos +6, m_pArea +0x12, m_typeAI.
        # m_nSpecific +0x33, the chitin's handler +0x4980.
        off_type = 4
        off = {'id': 0x5C, 'pos': 6, 'area': 0x12, 'specif': 0x33,
               'mh': 0x4980}

    # arg_blocks: both arguments are REFs -- the dead resRef page and
    # the CPoint page (every effect's m_target and Fire read it)
    blocks = [('resref', RESPAGE, 8, 'ref'),
              ('point', POINTPAGE, 8, 'ref')]
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], THIS, 0x7300, blocks)

    # fixtures
    m.uc.mem_write(RESPAGE, b'MAGICMIS')
    m.uc.mem_write(POINTPAGE, pack('<ii', inp['px'], inp['py']))
    m.uc.mem_write(ABIL + 0x10, pack('<H', inp['minlevel']))
    m.uc.mem_write(ABIL + 0x1E, pack('<H', len(inp['tt'])))
    m.uc.mem_write(ABIL + 0x26, pack('<H', inp['missile']))
    # caster mini-vtable: slot 1 = GetObjectType (both sides, REAL
    # body, bytes asserted), slot 4 = GetAIType (ours' out-of-line
    # virtual in effect arm 6; the exe inlines the read)
    delfx, vfire = STUB_PAGE + 0x200, STUB_PAGE + 0x220
    gat = STUB_PAGE + 0x240
    area = blk_alloc(0x100)
    m.uc.mem_write(THIS, pack('<I', VTPAGE))
    m.uc.mem_write(THIS + off_type, pack('<B', inp['type']))
    m.uc.mem_write(VTPAGE + 4, pack('<I', a('got')))
    if side == 'ours':
        m.uc.mem_write(VTPAGE + 0x10, pack('<I', gat))
    body = bytes(m.uc.mem_read(a('got'), 3))
    assert body[:2] in (b'\x8a\x41', b'\x0f\xb6'), body.hex()
    m.uc.mem_write(THIS + off['id'], pack('<i', CID))
    m.uc.mem_write(THIS + off['pos'], pack('<ii', 77, -88))
    m.uc.mem_write(THIS + off['area'], pack('<I', area))
    m.uc.mem_write(THIS + off['specif'], pack('<B', 0x5A))
    # g_pBaldurChitin -> the chitin whose message handler is HANDLER
    m.uc.mem_write(a('chitin'), pack('<I', HANDLER - off['mh']))
    # the effects: vtable slot 0 = the deleting dtor, +0x10 the type,
    # +0x58 the flags (effect 1 ORs in 2)
    effvt = blk_alloc(0x10)
    m.uc.mem_write(effvt, pack('<I', delfx))
    assert len(inp['tt']) <= 8
    eff = [blk_alloc(0x200) for _ in range(8)]
    for i, t in enumerate(inp['tt']):
        m.uc.mem_write(eff[i], pack('<I', effvt))
        m.uc.mem_write(eff[i] + 0x10, pack('<I', t))
        m.uc.mem_write(eff[i] + 0x58, pack('<I', 0x100))
    # the projectile: vtable slot 0 = deleting dtor (unused here),
    # +0x6C = Fire; +0x6E the type WORD
    projvt = blk_alloc(0x80)
    m.uc.mem_write(projvt, pack('<I', delfx))
    m.uc.mem_write(projvt + 0x6C, pack('<I', vfire))
    proj = blk_alloc(0x400)
    m.uc.mem_write(proj, pack('<I', projvt))
    m.uc.mem_write(proj + 0x6E, pack('<H', inp['ptype']))

    tt = list(inp['tt'])

    def s32(v):
        return v - 0x100000000 if v & 0x80000000 else v

    # COMPARED stubs -- identical spec shape on both sides
    for spec in (
        {'name': 'gcl', 'addr': a('gcl'), 'conv': 'thiscall',
         'nargs': 3, 'pop': 12,
         # this = THIS compared; pSpell differs cross-side (SPL/SPLO);
         # the BYTE nClass upper bits are ours-codegen garbage.
         'arg_masks': [None, 0, 0, 0], 'rets': list(inp['gcl'])},
        {'name': 'cnt', 'addr': a('cnt'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0],
         'rets': list(inp['cnt'])},
        {'name': 'gab', 'addr': a('gab'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4,
         'arg_masks': [0, None],
         # the loop INDEX is compared at full width: -1 vs 0 proves
         # which arm each set reached (see waiver 5).
         'rets': list(inp['gab'])},
        # compared like any other call: the size argument and the ORDER
        # (the exe allocates the fire message 0x468569/0x46856B BEFORE
        # DetermineHeight 0x468592)
        {'name': 'operator new', 'addr': a('n') if side == 'orig' else a('nw'),
         'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
         'rets': NEWRETS(SPL if side == 'orig' else SPLO, inp)},
        {'name': 'DecodeProjectile', 'addr': a('dproj'), 'conv': 'cdecl',
         'nargs': 3, 'pop': 0, 'arg_masks': [0xFFFF, None, 0xFF],
         'rets': [proj, 0]},
        {'name': 'sub_727720', 'addr': a('s720'), 'conv': 'thiscall',
         'nargs': 4, 'pop': 16,
         # (resRef&, nClass&, nSpecialization&, nLevel&): the resref
         # pointer is compared; the three out-pointers are stack
         # addresses.
         'arg_masks': [None, 0, None, None, None],
         'default': {'ret': inp['spc'],
                     'writes': [(3, [(inp['level'], 1)])]}},
        {'name': 'CResRef.assign', 'addr': a('rrass'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'action': 'copy_ecx2',
         'arg_masks': [None, 0, None]},
        {'name': 'GetAbilityEffect', 'addr': a('gae'), 'conv': 'thiscall',
         'nargs': 6, 'pop': 24,
         'arg_masks': [None, None, None, None, None, 0xFF, 0xFF],
         'rets': eff[:len(tt)]},
        {'name': 'AddEffect', 'addr': a('pae'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, None]},
        {'name': 'ApplyEffectToParty', 'addr': a('aep'),
         'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'arg_masks': [None, None]},
        {'name': 'ApplyEffectToSprites', 'addr': a('aes'),
         'conv': 'thiscall', 'nargs': 5, 'pop': 20,
         # param 3 (m_nSpecific) is a BYTE pushed in a DWORD whose high
         # 3 bytes are dead on both sides (exe 0x4684DF..0x4684E9 `mov
         # BYTE [esp+0x34],al; mov ecx,[esp+0x34]; push ecx`)
         'arg_masks': [None, None, None, None, 0xFF, None]},
        {'name': 'AddMessage', 'addr': a('addmsg'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None]},
        # the effects' deleting dtor (vtable slot 0: `push 1; call
        # [eax]`, arms 3..8)
        {'name': '~CGameEffect', 'addr': delfx, 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, None]},
        {'name': 'FeedBack', 'addr': a('fb'), 'conv': 'thiscall',
         # (G type + 6 x int) = 7 args = 28 bytes
         'nargs': 7, 'pop': 28,
         'arg_masks': [None, 0xFFFF, None, None, None, None, None, None]},
        {'name': 'GetGenericName', 'addr': a('ggn'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None], 'ret': RES},
        {'name': 'DetermineHeight', 'addr': a('dh'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
         'rets': [inp['height']]},
        {'name': 'rand', 'addr': a('rand'), 'conv': 'cdecl', 'nargs': 0,
         'pop': 0, 'rets': list(inp['randv'])},
        {'name': 'Fire', 'addr': vfire, 'conv': 'thiscall', 'nargs': 7,
         'pop': 28,
         # (CGameArea*, LONG source, LONG target, x, y, int a5, int a6):
         # both sides push the POINT argument's two values (exe 0x4685ED
         # reads [pt]/[pt+4], ours the same CPoint&)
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

    if side == 'orig':
        for spec in (
            {'name': 'a97', 'addr': a('a97'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'rets': [TWOPTR for _ in range(8)], 'inline_ok': True},
            {'name': 'a96', 'addr': a('a96'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'a_b4', 'addr': a('a_b4'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True},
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
            {'name': 'x1a', 'addr': a('x1a'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
        ):
            m.add_stub(spec)
    else:
        for spec in (
            {'name': 'dt0', 'addr': a('dt0'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'dt1', 'addr': a('dt1'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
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
            {'name': 'GetMessageHandler', 'addr': a('gmh'),
             'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'default': {'ret': HANDLER}, 'inline_ok': True},
            {'name': 'GetArea', 'addr': a('garea'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'default': {'ret': area}, 'inline_ok': True},
            # ours' GetAIType() virtual (caster vtable slot 4) returns
            # m_typeAI; ours reads m_nSpecific at +0x13 -- the cell the
            # exe inlines as [edi+0x33]
            {'name': 'GetAIType', 'addr': gat,
             'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'default': {'ret': THIS + off['specif'] - 0x13},
             'inline_ok': True},
        ):
            m.add_stub(spec)

    # The effect, projectile and message pages are BLK pages (same
    # allocation order both sides): their stores compare in the
    # write-seq and their END content rides the stream as one compared
    # record: the eight effect fields the loop stores, the projectile's
    # spell level, source resref and whirlwind seed, then every message
    # object (cell 0 = the build's own vtable address, skipped).
    # m_wanderSeed is the documented BLOCKED-LAYOUT field (waiver 7):
    # exe +0x356 (0x4685D0), ours +0x34C.
    seed = 0x356 if side == 'orig' else 0x34C
    u32 = lambda p, n=1: list(struct.unpack('<%dI' % n, m.uc.mem_read(p, 4 * n)))

    def final():
        vals = []
        for i in range(len(tt)):
            for o in (0x10, 0x58, 0x7C, 0x80, 0x84, 0x88, 0xC4, 0x10C):
                vals += u32(eff[i] + o)
        vals += [bytes(m.uc.mem_read(proj + 0x186, 4)),
                 bytes(m.uc.mem_read(proj + 0x18A, 8))] + u32(proj + seed)
        for page in MSG:
            vals += u32(page + 4, 15)
        return ['final', vals]

    m.at_end.append(final)
    return m
