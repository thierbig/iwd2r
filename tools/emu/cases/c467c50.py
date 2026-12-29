"""CASE 0x467C50 CGameAIBase::FireSpell(const CResRef&, CGameObject*)
-> WORD -- cast a spell at a target OBJECT (vs ForceSpellPoint's action
point).  Gates: target == NULL -> return -2 with NO calls.  Otherwise
CopyToString(resRef) -> operator new the 0x10 CSpell blob -> CResRef
ctor pair + operator= + SetResRef(1,1) -> Demand -> the GetObjectType
VIRTUAL ON THIS (dispatched for real) -> sprite arm
GetCasterLevel(pSpell,0,0), non-sprite level = 1, both clamped <= 1
when < 1 -> the GetAbilityCount/GetAbility loop calling GetAbility
TWICE PER STEP (break BEFORE the step's second call -- ForceSpell
0x461190's shape) with GetAbilityCount re-read in the predicate ->
final GetAbility(nAbilities-1) NULL -> Release + the inlined ~CSpell +
operator delete -> -2.  Then the CAST: DecodeProjectile -> sprite only
sub_727720 (ret 1 stores the level byte at projectile+0x186) +
m_sourceRes = operator= -> the effect-type switch 1..8 (default
asserts) or the FeedBack arm for an empty ability -> operator
new(0x24) -> DetermineHeight -> the CMessageFireProjectile ctor (real,
both sides) -> whirlwind seed -> AddMessage -> the Fire vcall +0x6C
-> Release.
ours ?FireSpell@CGameAIBase@@QAEFABVCResRef@@PAVCGameObject@@@Z.

FIXED here (91b0ce6ec; same family as ForceSpell 972338547): ours
evaluated DetermineHeight into a local BEFORE operator new(0x24).  The
exe allocates the message first (push 0x24 / call at 0x468063 /
0x468065, NULL test 0x468071 -> 0x4680BB skips the height and the
ctor) and calls DetermineHeight as the ctor argument (0x468094).  The
30 sets that reach the fire tail were DIFF on the two call records
swapped.

EQUAL(state) causes, both understood: (a) the CPoint copy
pEffect->m_target = target->GetPos(): the exe stores x (0x467F08) then
y (0x467F15), ours y then x -- the same two writes in another order,
no call and no read of the field between them (as in c461190); (b)
the whirlwind seed: exe projectile+0x356 (0x4680E1), ours +0x34C
(BLOCKED-LAYOUT, as in c461b80); the seed VALUE compares through the
'final' record.

Fixture: this = CGameSprite blob (0x7300) in the BLK region (every
store into it compares; the function only reads it).  The type byte
m_objectType at this+4 (both sides) selects sprite (49) / non-sprite
(0) per set; [this] is a hand-planted vtable whose slot 1 is each
side's REAL GetObjectType body.  RESPAGE is the 8-byte CResRef
argument (its bytes are only handed to the CopyToString stub); the
spell page +8 holds "SPWI123", the 8 bytes CResRef.assign copies.
TARGETPAGE is the target page ([0] = mini-vtable: slot 4 GetAIType,
slot 7 GetPos; m_id / m_pos / m_nSpecific planted) or NULL.  ABIL+0x10
WORD = the minCasterLevel the loop compares, +0x1E WORD = the effect
count, +0x26 WORD = the missile type.  The effect, projectile and
message pages are BLK pages too (same allocation order both sides):
their stores compare in the write-seq and their END content rides the
stream as one 'final' record (the eight effect fields the loop stores,
the projectile's spell level, source resref and whirlwind seed, each
message's cells +4..+0x40).

Sets: the five gate sets (notarget, nonsprite, lowlevel, noability,
spriteok) and 33 cast sets: every effect arm 1..8 plus the two assert
arms (type 9 / 0), eight rounds (f_eff_all) and mixed rounds, the
sprite-only sub_727720 store, the three new-NULL arms (spell -> -2,
CMessageAddEffect -> AddMessage(NULL), fire message -> pFire NULL:
ctor and seed skipped), the whirlwind seed with a negative and a zero
rand, a negative and a zero DetermineHeight result, the signed level
compare at both edges (0x8001, 0xFFFF), negative and 0x8000 caster
levels, a negative ability count (loop skipped), GetAbility(NULL)
after the last step, target == caster, big target coordinates.  96 of
110 exe blocks over the whole case (33 before).  Missed, all read:
0x467C85 runs in `notarget` (fallthrough of the not taken jne
0x467C83 -- the hook counts block starts only); the two inlined ~CSpell
tails 0x467DD6..0x467DFC and 0x468145..0x46816B (CancelRequest
0x77E370 / ReleaseResObject 0x787CE0 behind a non-NULL pRes [ebp+4]:
the Demand stub writes nothing, so pRes stays NULL; line for line
ours' CResHelper::~CResHelper src/CRes.h:81, which ours calls out of
line); the dead add esp behind the noreturn assert (0x46800F).

Waivers (all confirmed against the two listings before writing this):
1. CString model: exe COW (local_44 initialized inline to the static
   empty-string PTR_DAT_008c1758 -- no ctor call fires on the exe) vs
   ours deep (its sResRef default ctor runs BEFORE the null gate --
   dt0, ours-only).  The CString/CResRef/CSpell plumbing is stubbed
   inline_ok PER SIDE: exe a97 0x78A970 CResRef ctor (rets TWOPTR --
   the caller derefs [it]/[+4] into the local CResRef copy), a96
   0x78A960 second ctor, ad4 0x78AD40 operator=, espc 0x4699F0
   SetResRef, s80 0x54A380 Demand, sc0 0x54A3C0 Release, a_b4
   0x78AB40 operator!= (short-circuited: piVar5[1]==0 on this path,
   stubbed anyway per the un-stubbed-callee-crash lesson), del
   0x7FC984 operator delete, x1a 0x7FCC1A CString dtor (exit tail);
   ours dt0/dt1, crr CResRef ctor (ret 'ecx'), spc CSpell ctor (ret
   'ecx'), dem Demand, osc0 Release, osdl deleting dtor, dl3 ??3,
   malloc/free/memcpy/memset imports.  The compared evidence for the
   construction is the COMPARED stub sequence itself.
2. Tail assembler: ours' shared tail runs its real
   __security_check_cookie (left un-stubbed: a stub would clobber EAX
   via _apply_stub's unconditional retval write AFTER ours' mov
   eax,-2) and materializes eax=0xFFFE in registers; the exe tail runs
   x1a (inline_ok) and loads the return from the local.
3. COMPARED stubs (identical spec shape both sides): cpt CopyToString,
   gcl GetCasterLevel, cnt GetAbilityCount, gab GetAbility (the loop
   INDEX compared at full width: -1 vs 0 proves the loop position each
   set reached), operator new (its SIZE argument compares: 0x10 CSpell,
   0x10 CMessageAddEffect, 0x24 CMessageFireProjectile, and its ORDER:
   the exe allocates the fire message BEFORE DetermineHeight),
   DecodeProjectile, sub_727720, CResRef.assign, GetAbilityEffect,
   AddEffect, ApplyEffectToParty, ApplyEffectToSprites, AddMessage,
   ~CGameEffect, the TARGET's GetAIType / GetPos virtuals, Fire,
   FeedBack, GetGenericName, DetermineHeight, rand, UtilAssert (the
   expression text compares).  rets are scripted PER SET from inp.
4. The GetObjectType virtual is NOT stubbed: [this] points at the
   hand-planted vtable whose slot 1 holds each side's REAL
   GetObjectType (exe 0x45B680, bytes `mov al,[ecx+4]; ret` verified
   in the vanilla .text; ours resolved from the map as
   ?GetObjectType@CGameObject@@UAEEXZ with the body bytes asserted at
   build).  m_objectType is asserted at +4 from the ours PDB.
5. Loop predicate: ours do-while (nIndex < GetAbilityCount()) vs the
   exe do-while over the same bounds -- TWO GetAbility calls per step
   on both sides, the break BEFORE the step's second call.
6. ours-only inline plumbing on the cast path: the exe inlines
   target->GetId (0x46807E and 0x468102 read [ebx+0x5C]) where ours
   calls the real leaf CGameObject::GetId; the exe inlines
   GetAIType()->m_nSpecific of the caster (0x467F9A reads [edi+0x33])
   where ours calls its GetAIType virtual (caster vtable slot 4); the
   exe inlines GetArea() (0x46812B reads [edi+0x12]) and
   g_pBaldurChitin->GetMessageHandler() (0x4680F7 lea ecx,
   [g_pBaldurChitin+0x4980]) where ours calls them.  Those four
   ours-only callees are stubbed inline_ok (gmh -> HANDLER, garea ->
   the area page, gat -> &m_typeAI).  The chitin cell is planted per
   side: the exe reads the handler at chitin+0x4980, ours'
   CBaldurChitin::m_cMessageHandler sits at +0x49A8 (layout offset,
   deliberately not asserted; ours' GetMessageHandler is stubbed).
   The CMessageAddEffect ctor is INLINED in the exe (0x467F3F..
   0x467F4E) and a real leaf call in ours (runs un-stubbed); its cells
   ride the 'final' record.
7. Not driven: operator new returning NULL for the fire message WHILE
   the projectile is a whirlwind (the exe then stores the seed through
   the NULL pointer, 0x4680E7, after the projectile store 0x4680E1 --
   UB ours shares (`pFire->field_20`); no set goes there).
"""
import struct
from pathlib import Path

# STACK region (machine-mapped wholesale): fixture/object pages -- every
# write into them is recorded as 'stack' and drops from the compare.
RESPAGE = 0x10044000  # the const CResRef& argument (8 bytes "SPWI123")
TARGETPAGE = 0x10045000  # the CGameObject* target page (null-gated)
TVT = 0x10046000  # target mini-vtable: +0x10 GetAIType, +0x1C GetPos
TWOPTR = 0x10048000  # exe a97 ret: caller derefs [it]/[+4] (zeros)
SPL = 0x10049000  # exe operator-new result (the 0x10 CSpell blob)
SPLO = 0x1004A000  # ours ??2 result
ABIL = 0x1004B000  # GetAbility ret; WORD[+0x10] minCasterLevel,
#                   WORD[+0x1E] effect count, WORD[+0x26] missile type
MSG = [0x1004C000 + 0x100 * i for i in range(12)]  # operator-new 2..n
HANDLER = 0x1004D000  # g_pBaldurChitin->GetMessageHandler() result
RES = 0x2A  # CSpell::GetGenericName ret
RESREF = b'SPWI123\x00'
CID = -0x1020304  # the caster's m_id

TYPE_SPRITE = 49

CASE = {
    'name': 'CGameAIBase::FireSpell',
    'short': 'FireSpell',
    'exe': 0x467C50,
    'ours': ('map', '?FireSpell@CGameAIBase@@QAEFABVCResRef@@PAVCGameObject@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x7300,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'image': [],
    'extra': {
        # COMPARED stubs (exe literal / ours map-resolved)
        'cpt': 0x78A9F0,  # CResRef::CopyToString(CString&)
        'cpt_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'gcl': 0x75E940,  # CGameSprite::GetCasterLevel(CSpell*,BYTE,DWORD)
        'gcl_ours': ('map', '?GetCasterLevel@CGameSprite@@QAEFPAVCSpell@@EI@Z'),
        'cnt': 0x54A3E0,  # CSpell::GetAbilityCount
        'cnt_ours': ('map', '?GetAbilityCount@CSpell@@QAEHXZ'),
        'gab': 0x54A4A0,  # CSpell::GetAbility(int)
        'gab_ours': ('map',
                     '?GetAbility@CSpell@@QBEPAUSpell_ability_st@@H@Z'),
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
        # exe-only inline plumbing (inline_ok, never compared)
        'n': 0x7FC95B,  # operator new (COMPARED, see waiver 3)
        'a97': 0x78A970,  # CResRef ctor from CString (rets TWOPTR)
        'a96': 0x78A960,
        'a_b4': 0x78AB40,  # CResRef operator!= (short-circuited)
        'ad4': 0x78AD40,  # CResRef operator= / CSpell ctor (461190 label)
        'espc': 0x4699F0,  # CResHelper/CResSpell SetResRef(1,1)
        's80': 0x54A380,  # CSpell::Demand
        'sc0': 0x54A3C0,  # CSpell::Release
        'del': 0x7FC984,  # operator delete
        'x1a': 0x7FCC1A,  # CString dtor (exit tail)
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


# tgt = pass TARGETPAGE (1) vs NULL (0) as the target argument;
# type = the m_objectType byte at this+4 (49 = sprite arm, 0 = level-1
# arm); minlevel = the WORD at ABIL+0x10 the ability loop compares;
# gcl/cnt/gab = the per-set scripted rets pools for the three CSpell /
# sprite stubs (rets are consumed per call in order).
W = dict(tgt=1, type=0, minlevel=1, gcl=[0] * 8, cnt=[0] * 8, gab=[0] * 8,
         # cast path
         tt=(),  # effect types, one per round of the effect loop
         ptype=0x64,  # projectile +0x6E WORD (0x130 = whirlwind)
         spc=0,  # sub_727720 ret (1 -> store the level)
         level=7,  # the level byte sub_727720 writes
         missile=1,  # ABIL+0x26 WORD -> DecodeProjectile's first arg
         height=5,  # DetermineHeight ret
         randv=(),  # rand() rets
         nullnew=(),  # operator new indices returning NULL
         tid=0x0BADF00D, tx=-5, ty=9)  # the target's m_id / m_pos

# the cast base: sprite caster, level 5, one ability whose one effect
# (type 2) goes to the projectile
FF = dict(W, type=TYPE_SPRITE, gcl=[5] * 8, cnt=[1] * 8,
          gab=[ABIL] * 8, tt=[2])

SETS = {
    'notarget': dict(W, tgt=0),  # -2/-2, no compared calls
    'nonsprite': dict(W),  # -2/-2, [cpt,cnt,gab(-1)]
    'lowlevel': dict(W, type=TYPE_SPRITE, minlevel=2,
                     cnt=[2] * 8, gab=[ABIL] + [0] * 7),  # break arm
    'noability': dict(W, minlevel=1, cnt=[1] * 8,
                      gab=[ABIL, ABIL] + [0] * 6),  # run-off arm
    'spriteok': dict(W, type=TYPE_SPRITE, gcl=[5] * 8, minlevel=1,
                     cnt=[1] * 8, gab=[ABIL, ABIL] + [0] * 6),  # level 5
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
    'f_area7': dict(FF, tt=[7]),  # the TARGET's GetAIType
    'f_area8': dict(FF, tt=[8]),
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
    'f_break_cast': dict(FF, cnt=[2] * 8, minlevel=2, gcl=[1] * 8),  # index -1
    'f_biglevel': dict(FF, gcl=[300] * 8, minlevel=300),
    'f_min8001': dict(FF, minlevel=0x8001),  # signed: 5 < 32769 -> break
    'f_minFFFF': dict(FF, minlevel=0xFFFF),  # -1: 5 < -1 is false
    'f_gcl_neg': dict(FF, gcl=[-3] * 8),  # clamp to 1
    'f_gcl_8000': dict(FF, gcl=[0x8000] * 8),  # clamp to 1
    'f_cnt_neg': dict(FF, cnt=[-1] * 8),  # loop skipped, GetAbility(-1)
    'f_tid_self': dict(FF, tid=CID, tt=[1]),  # target id == m_id
    'f_height_neg': dict(FF, height=-3),
    'f_height_zero': dict(FF, height=0, ptype=0x130, randv=[999999],
                          tt=[1, 1]),
    'f_noeffect': dict(FF, tt=[]),  # the FeedBack arm only
    'f_pos_big': dict(FF, tx=-123456, ty=7654321),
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

    # arg_blocks: the resRef argument is a REF to the RESPAGE fixture
    # (both sides deref the same planted 8 bytes); the target is a REF
    # to TARGETPAGE when planted, else a VAL block whose zero-init
    # first dword start() pushes as the NULL target.
    blocks = [('resref', RESPAGE, 8, 'ref'),
              ('target', TARGETPAGE, 4, 'ref' if inp['tgt'] else 'val')]
    # the caster lives in the BLK region (stores into it compare)
    this = blk_alloc(0x7300)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, 0x7300, blocks)

    # fixtures
    m.uc.mem_write(RESPAGE, b'MAGICMIS')
    m.uc.mem_write(SPL + 8, RESREF)
    m.uc.mem_write(SPLO + 8, RESREF)
    m.uc.mem_write(ABIL + 0x10, pack('<H', inp['minlevel']))
    m.uc.mem_write(ABIL + 0x1E, pack('<H', len(inp['tt'])))
    m.uc.mem_write(ABIL + 0x26, pack('<H', inp['missile']))
    # caster vtable 0x20: slot 1 = GetObjectType (both sides), slot 4 =
    # GetAIType (ours' out-of-line virtual in effect arm 6; the exe
    # inlines the read)
    delfx, vfire = STUB_PAGE + 0x200, STUB_PAGE + 0x220
    gat, vpos, gat2 = (STUB_PAGE + 0x240, STUB_PAGE + 0x260,
                       STUB_PAGE + 0x280)
    effvt, vtbl, projvt = (blk_alloc(0x10), blk_alloc(0x20),
                           blk_alloc(0x80))
    area = blk_alloc(0x100)
    proj = blk_alloc(0x400)
    assert len(inp['tt']) <= 8
    eff = [blk_alloc(0x200) for _ in range(8)]
    m.uc.mem_write(this, pack('<I', vtbl))
    m.uc.mem_write(this + off_type, pack('<B', inp['type']))
    m.uc.mem_write(vtbl + 4, pack('<I', a('got')))
    if side == 'ours':
        m.uc.mem_write(vtbl + 0x10, pack('<I', gat))
    body = bytes(m.uc.mem_read(a('got'), 3))
    assert body[:2] in (b'\x8a\x41', b'\x0f\xb6'), body.hex()
    m.uc.mem_write(this + off['id'], pack('<i', CID))
    m.uc.mem_write(this + off['pos'], pack('<ii', 77, -88))
    m.uc.mem_write(this + off['area'], pack('<I', area))
    m.uc.mem_write(this + off['specif'], pack('<B', 0x5A))
    # g_pBaldurChitin -> the chitin whose message handler is HANDLER
    m.uc.mem_write(a('chitin'), pack('<I', HANDLER - off['mh']))
    # the TARGET: m_id, m_pos, m_typeAI.m_nSpecific
    m.uc.mem_write(TVT + 0x10, pack('<I', gat2))
    m.uc.mem_write(TVT + 0x1C, pack('<I', vpos))
    m.uc.mem_write(TARGETPAGE, pack('<I', TVT))
    m.uc.mem_write(TARGETPAGE + off['id'], pack('<i', inp['tid']))
    m.uc.mem_write(TARGETPAGE + off['pos'],
                   pack('<ii', inp['tx'], inp['ty']))
    m.uc.mem_write(TARGETPAGE + off['specif'], pack('<B', 0x77))
    # the effects: vtable slot 0 = the deleting dtor, +0x10 the type,
    # +0x58 the flags (effect 1 ORs in 2)
    m.uc.mem_write(effvt, pack('<I', delfx))
    for i, t in enumerate(inp['tt']):
        m.uc.mem_write(eff[i], pack('<I', effvt))
        m.uc.mem_write(eff[i] + 0x10, pack('<I', t))
        m.uc.mem_write(eff[i] + 0x58, pack('<I', 0x100))
    # the projectile: vtable slot 0 = deleting dtor (unused here),
    # +0x6C = Fire; +0x6E the type WORD
    m.uc.mem_write(projvt, pack('<I', delfx))
    m.uc.mem_write(projvt + 0x6C, pack('<I', vfire))
    m.uc.mem_write(proj, pack('<I', projvt))
    m.uc.mem_write(proj + 0x6E, pack('<H', inp['ptype']))

    tt = list(inp['tt'])

    def s32(v):
        return v - 0x100000000 if v & 0x80000000 else v

    # COMPARED stubs -- identical spec shape on both sides
    for spec in (
        {'name': 'cpt', 'addr': a('cpt'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, None]},
        {'name': 'gcl', 'addr': a('gcl'), 'conv': 'thiscall',
         'nargs': 3, 'pop': 12,
         # pSpell is a stack page both sides (SPL / SPLO); the BYTE
         # nClass upper bits are ours-codegen garbage.
         'arg_masks': [None, None, 0xFF, None],
         'rets': list(inp['gcl'])},
        {'name': 'cnt', 'addr': a('cnt'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [None],
         'rets': list(inp['cnt'])},
        {'name': 'gab', 'addr': a('gab'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
         'rets': list(inp['gab'])},
        # compared like any other call: the size argument and the
        # ORDER (the exe allocates the fire message 0x468063/0x468065
        # BEFORE DetermineHeight 0x468094)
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
         # param 4 (m_nSpecific) is a BYTE pushed in a DWORD whose high
         # 3 bytes are dead on both sides (exe 0x467F9A..0x467F9D `mov
         # [esp+0x30],ecx; mov ecx,[esp+0x30]; push ecx`)
         'arg_masks': [None, None, None, None, 0xFF, None]},
        {'name': 'AddMessage', 'addr': a('addmsg'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None]},
        # the effects' deleting dtor (vtable slot 0: `push 1; call
        # [eax]`, arms 3..8)
        {'name': '~CGameEffect', 'addr': delfx, 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, None]},
        # the TARGET's GetAIType (vtable slot 4, 0x467FAB): returns
        # &m_typeAI, the caller reads m_nSpecific at +0x13
        {'name': 'GetAITypeT', 'addr': gat2, 'conv': 'thiscall',
         'nargs': 0, 'pop': 0,
         'action': lambda mm, raw: (raw[0] + off['specif'] - 0x13, [0])},
        # the TARGET's GetPos (vtable slot 7): the effect store
        # (0x467EFE) and Fire's point argument (0x468117) call it on
        # both sides
        {'name': 'GetPos', 'addr': vpos, 'conv': 'thiscall',
         'nargs': 0, 'pop': 0,
         'action': lambda mm, raw: (raw[0] + off['pos'], [0])},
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
         # both sides push the target point's two VALUES (exe 0x468117
         # GetPos vcall then push [eax+4] / push [eax], ours 0x50943E)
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
            # clobber the return lane.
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
             'default': {'ret': this + off['specif'] - 0x13},
             'inline_ok': True},
        ):
            m.add_stub(spec)
    else:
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

    def rd(mm, p):
        return struct.unpack('<i', mm.uc.mem_read(p, 4))[0]

    # The effect, projectile and message pages are BLK pages (same
    # allocation order both sides): their stores compare in the
    # write-seq -- only the two CPoint stores of m_target differ in
    # ORDER (docstring) -- and their END content rides the stream as
    # one compared record: the eight effect fields the loop stores, the
    # projectile's spell level, source resref and whirlwind seed, then
    # every message object (cell 0 = the build's own vtable address,
    # skipped).  m_wanderSeed is the documented BLOCKED-LAYOUT field:
    # exe +0x356 (0x4680E1), ours +0x34C.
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
