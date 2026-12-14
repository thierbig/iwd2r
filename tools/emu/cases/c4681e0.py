"""CASE 0x4681E0 CGameAIBase::FireSpellPoint(const CResRef&, const
CPoint&) -> WORD -- cast a spell at a POINT (vs FireSpell's target
OBJECT; the UseMagicOnGround 0x5BB980 caller).  Same construction as
FireSpell 0x467C50 MINUS the CopyToString: `resRef` is never read on
either side (exe 0x468211-0x46827A, ours' NOTE) -- the spell is built
from an empty string, so it has no ability and the action fails.  New
the 0x10 CSpell blob -> CResRef ctor pair + operator= + SetResRef(1,1)
-> Demand -> the GetObjectType VIRTUAL ON THIS (dispatched for real,
see waiver 4) -> sprite arm GetCasterLevel(pSpell,0,0), non-sprite
level = 1, both clamped <= 1 when < 1 -> the GetAbilityCount gate +
GetAbility loop calling GetAbility ONCE PER STEP (ForceSpell's shape
calls it twice) with GetAbilityCount re-read in the do-while predicate
-> final GetAbility(nAbilities-1) NULL -> Release + operator!= gate
(short-circuited by the zeroed resid) + operator delete -> -2.  The
success FIRE arm is undriven (see waiver 6): every set's final
GetAbility returns 0 so the cast never starts and the ptTarget page is
never derefed.
ours ?FireSpellPoint@CGameAIBase@@QAEFABVCResRef@@ABVCPoint@@@Z.

Fixture: this = CGameSprite blob (0x7300) INSIDE the emulator STACK
region (writes normalize to 'stack' and drop).  The type byte
m_objectType at this+4 (both sides) selects sprite (49) / non-sprite
(0) per set; [this] points at a hand-planted mini-vtable whose slot 1
is each side's REAL GetObjectType body.  RESPAGE plants the 8-byte
CResRef passed as the resRef argument (never derefed); POINTPAGE is
the CPoint& argument (zeros; only the fire path would read it);
ABIL+0x10 WORD = the minCasterLevel the loop compares.

Waivers (all confirmed against the two listings before writing this):
1. CString model: exe COW (the empty local initialized inline to the
   static empty-string PTR_DAT_008c1758 -- no ctor call fires on the
   exe) vs ours deep (its sResRef default ctor runs first -- dt0,
   ours-only).  All CString/CResRef/CSpell plumbing is stubbed
   inline_ok PER SIDE: exe n 0x7FC95B operator new (rets SPL), a97
   0x78A970 CResRef ctor (rets TWOPTR -- the caller derefs [it]/[+4]
   into the local CResRef copy), a96 0x78A960 second ctor, a_c3
   0x78AC30 operator=, ad4 0x78AD40 (the operator= flavor the 461190
   doc labels CSpell ctor; same stub covers whichever fires), espc
   0x4699F0 SetResRef, s80 0x54A380 Demand, sc0 0x54A3C0 Release,
   a_b4 0x78AB40 operator!= (short-circuited: piVar5[1]==0 on this
   path, stubbed anyway per the un-stubbed-callee-crash lesson), del
   0x7FC984 operator delete, x1a 0x7FCC1A CString dtor (exit tail);
   ours dt0/dt1, crr CResRef ctor (ret 'ecx'), spc CSpell ctor (ret
   'ecx'), dem Demand, nw ??2 (rets SPLO), osc0 Release, osdl deleting
   dtor, dl3 ??3, malloc/free/memcpy/memset imports.  All object
   writes land in the STACK region and drop; the compared evidence for
   the construction is the COMPARED stub sequence itself.
2. Tail assembler: ours' shared tail runs its real
   __security_check_cookie (left un-stubbed: a stub would clobber EAX
   via _apply_stub's unconditional retval write AFTER ours' mov
   eax,-2) and materializes eax=0xFFFE in registers; the exe tail runs
   x1a (inline_ok) and loads the return from the local.
3. The COMPARED stub set (identical lists both sides) is exactly: gcl
   GetCasterLevel 0x75E940 / map (this compared; the pSpell arg masked
   -- exe SPL vs ours SPLO pages), cnt GetAbilityCount 0x54A3E0, gab
   GetAbility 0x54A4A0 (first arg compared at full width: the loop
   index -1 vs 0 PROVES the loop position each set reached).  rets are
   scripted PER SET from inp.  No CopyToString anywhere: the resRef
   argument is dead on both sides.
4. The GetObjectType virtual is NOT stubbed: [this] points at a
   hand-planted mini-vtable whose slot 1 holds each side's REAL
   GetObjectType (exe 0x45B680, bytes `mov al,[ecx+4]; ret` verified
   in the vanilla .text; ours resolved from the map as
   ?GetObjectType@CGameObject@@UAEEXZ with the body bytes asserted at
   build).  Both sides execute the real dispatch and real body; the
   exe compares the result against ds:0x84C507 (= 0x31, real image
   memory), ours against its literal 49.  m_objectType is asserted at
   +4 from the ours PDB.
5. Loop shape: the outer `GetAbilityCount() > 0` gate (FireSpell
   0x467C50 has none) then a do-while calling GetAbility ONCE PER STEP
   with GetAbilityCount re-read in the predicate.  zeroabilities drives
   the gate-skip arm (cnt ret 0, final GetAbility(-1) is the FIRST
   GetAbility: [cnt,gab]); lowlevel drives the break arm (sprite, gcl
   ret 0 -> level 1 < planted minCasterLevel 2: [gcl,cnt,gab,gab]);
   nonsprite and spriteok drive the run-off arm (level >= minlevel:
   [cnt,gab,cnt,gab] / [gcl,cnt,gab,cnt,gab], the final GetAbility(0)
   is the LAST call and rets 0).
6. Undriven arms (no set reaches them; the final GetAbility always
   returns 0 so the cast never starts): the FIRE path (exe
   DecodeProjectile 0x51EAF0 + the sprite B3AUTO helper + DecodeEffect
   0x54A510 switch 1-8 + CMessageFireProjectile + DetermineHeight +
   rand + the Fire vtable +0x6c call; ours the same through its
   map-named callees -- ptTarget is only read there), the new-null
   arm, the gcl level taken on the BREAK side (lowlevel breaks), and
   the CancelRequest/ReleaseResObject branch behind the short-circuited
   operator!=.
"""
import struct
from pathlib import Path

# STACK region (machine-mapped wholesale): fixture/object pages -- every
# write into them is recorded as 'stack' and drops from the compare.
THIS = 0x10040000  # sprite blob 0x7300 (+4 type byte; [this] -> VTPAGE)
RESPAGE = 0x10044000  # the const CResRef& argument (8 bytes, never read)
POINTPAGE = 0x10045000  # the const CPoint& argument (zeros, undriven)
VTPAGE = 0x10046000  # mini-vtable: [+4] = the REAL GetObjectType
TWOPTR = 0x10048000  # exe a97 ret: caller derefs [it]/[+4] (zeros)
SPL = 0x10049000  # exe operator-new result (the 0x10 CSpell blob)
SPLO = 0x1004A000  # ours ??2 result
ABIL = 0x1004B000  # GetAbility ret; WORD[+0x10] = minCasterLevel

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
        # ours-only: the real virtual GetObjectType body planted in the
        # mini-vtable slot 1 (resolved from the map, bytes asserted)
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        # exe-only inline plumbing (inline_ok, never compared)
        'n': 0x7FC95B,  # operator new
        'a97': 0x78A970,  # CResRef ctor from CString (rets TWOPTR)
        'a96': 0x78A960,
        'a_b4': 0x78AB40,  # CResRef operator!= (short-circuited)
        'a_c3': 0x78AC30,  # CResRef operator= (construction)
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
    },
}

# type = the m_objectType byte at this+4 (49 = sprite arm, 0 = level-1
# arm); minlevel = the WORD at ABIL+0x10 the ability loop compares;
# gcl/cnt/gab = the per-set scripted rets pools for the three COMPARED
# CSpell/sprite stubs (rets are consumed per call in order).
W = dict(type=0, minlevel=1, gcl=[0] * 8, cnt=[0] * 8, gab=[0] * 8)
SETS = {
    'zeroabilities': dict(W),  # cnt 0: gate-skip arm, [cnt,gab(-1)]
    'nonsprite': dict(W, cnt=[1] * 8,
                      gab=[ABIL] + [0] * 7),  # run-off arm
    'sprite': dict(W, type=TYPE_SPRITE, gcl=[0] * 8),  # gcl 0 -> level 1
    'lowlevel': dict(W, type=TYPE_SPRITE, gcl=[1] * 8, minlevel=2,
                     cnt=[2] * 8, gab=[ABIL] + [0] * 7),  # break arm
    'spriteok': dict(W, type=TYPE_SPRITE, gcl=[5] * 8, cnt=[1] * 8,
                     gab=[ABIL] + [0] * 7),  # level 5 taken, run-off
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        go = layout.our_offsets(pdb, 'CGameObject')
        off_type = go['m_objectType'][0]
        assert off_type == 4, hex(off_type)
    else:
        # exe literal, verified against the vanilla listing: the
        # m_objectType BYTE at CGameObject+0x4 (in_ECX[1], the virtual
        # GetObjectType 0x45B680 body reads exactly this).
        off_type = 4

    # arg_blocks: both arguments are REFs -- the dead resRef page and
    # the zeroed CPoint page (only the undriven fire path reads it).
    blocks = [('resref', RESPAGE, 8, 'ref'),
              ('point', POINTPAGE, 4, 'ref')]
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], THIS, 0x7300, blocks)

    # fixtures (STACK region: recorded as 'stack', drop from compare)
    m.uc.mem_write(RESPAGE, b'MAGICMIS')
    m.uc.mem_write(THIS + off_type, pack('<B', inp['type']))
    # mini-vtable: slot 1 = the REAL GetObjectType body on each side
    # (exe literal, `mov al,[ecx+4]; ret` verified in the vanilla
    # .text; ours map-resolved with the body bytes asserted below);
    # slot 0 is never touched on the driven path.
    vt1 = 0x45B680 if side == 'orig' else a('got')
    m.uc.mem_write(VTPAGE + 4, pack('<I', vt1))
    m.uc.mem_write(THIS, pack('<I', VTPAGE))
    body = bytes(m.uc.mem_read(vt1, 3))
    assert body[:2] in (b'\x8a\x41', b'\x0f\xb6'), body.hex()
    m.uc.mem_write(ABIL + 0x10, pack('<H', inp['minlevel']))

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
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         # the loop INDEX is compared at full width: -1 vs 0 proves
         # which arm each set reached (see waiver 5).
         'rets': list(inp['gab'])},
    ):
        m.add_stub(spec)

    if side == 'orig':
        for spec in (
            {'name': 'n', 'addr': a('n'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None],
             'rets': [SPL for _ in range(8)], 'inline_ok': True},
            {'name': 'a97', 'addr': a('a97'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'rets': [TWOPTR for _ in range(8)], 'inline_ok': True},
            {'name': 'a96', 'addr': a('a96'), 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True},
            {'name': 'a_b4', 'addr': a('a_b4'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True},
            {'name': 'a_c3', 'addr': a('a_c3'), 'conv': 'thiscall',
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
