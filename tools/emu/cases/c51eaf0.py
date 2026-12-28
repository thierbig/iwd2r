"""0x51EAF0 CProjectile::DecodeProjectile(WORD, CGameAIBase*, BYTE) -- the
~130-arm projectile dispatch switch.

exe body (0x51EAF0, decompiled in docs/evidence/51EAF0.md and spot-
disassembled for the literals below): static cdecl (type, pSprite,
nUnknown).  Prologue plants a stack IcewindCVisualEffect (the only
prologue call: 0x51EB39 -> 0x586A40, SEH frame SEH_51EAF0); a type
above 0x1000 calls CProjectile_DecodeSpellHitProjectile(type - 0x1001,
NULL, 0) at 0x560310 (0x51EB45-0x51EB6A); otherwise a jump-table switch
on type dispatches each arm to operator new (0x7FC95B, seen in the
case-1 arm: push 0x192 / call 0x7FC95B @0x51EB98) followed by the
class constructor, then a common tail that re-stamps type-1 and
replaces NULL results with the instant projectile.  The default arm
0x528DEF asserts FALSE through CUtil::UtilAssert 0x780C00
UNCONDITIONALLY, then falls to that tail: it takes the out-of-range
types (`lea eax,[ecx-1]; cmp eax,0x181; ja` at 0x51EB77-0x51EB7F) and
the 12 in-range types 106, 107, 219-226, 259, 265, whose jump-table
entries at 0x528E7C point at 0x528DEF.  Twelve more entries (19, 39,
43, 44, 46, 58, 61, 62, 63, 99, 191, 348) are inline assert-only arms
with their own lines (0x171 .. 0xAD8).

ours (src/CProjectile.cpp DecodeProjectile): the same dispatch, fully
ported -- same >0x1000 gate with the same (type - 0x1001, NULL, FALSE)
constants (src line 150), same unconditional UtilAssert default, same
per-arm new-expression with the in-tree constructor.  Ours calls each
arm's constructor OUT OF LINE (verified against the build map: every
??0CProjectile*@@QAE@... below is a distinct call target of ours'
compiled DecodeProjectile at 0x6BEB70), like the exe (which inlines
only the type-1 arm's: base ctor 0x529490 + vtable stamp 0x84D8B8).

Why terminating stubs (fix 3) instead of a full comparison: the two
sides cannot be compared write-for-write here.  The exe allocates the
arm object and calls the class constructor out of line; stubbing that
constructor drops its writes, while letting it run would execute
26 pre-existing-parity-red callees (see this row's parity_waiver:
CProjectileBAM::SetColorRange, CVidCell::SetPalette, CString/CResRef
helpers, operator new's CRT heap...).  A full-run comparison would
compare the new'd heap object itself, whose members sit at drifted
offsets (CGameObject base size differs; field_map only reconciles the
'this' region, not heap blocks).  The honest run-based claim for a
dispatch function is the DISPATCH: both sides, fed the same type, must
terminate at the same arm constructor with the same arguments.

Stub plan (per set, the arm constructor is 'noreturn' on both sides
under the shared name 'arm_ctor'):
  operator new -- BOTH sides plain, cdecl nargs 1 pop 0, ret = one
    fixed newptr block, so the thiscall constructor's ecx (the new'd
    pointer) compares equal on both sides without pinning class size
    (exe 0x192 != ours).  exe 0x7FC95B, ours ?2@YAPAXI@Z on the map.
  IcewindCVisualEffect ctor -- exe-side only plain stub at 0x586A40
    (0x51EB39); ours folds the prologue default-construct inline (no
    call target on the map).  Single-side plain stubs are legal
    (inline_ok precedent); nothing before the switch is compared.
  arm ctors -- thiscall, nargs/pop per signature: XZ ctors nargs 0 pop
    0; PBD/G/GG ctors pop their pushed args.  Sub-dword args are
    compared at the byte (arg_masks 0xFF -- ours' codegen pushes upper
    garbage in sub-dword parameters, machine.py _rec_args precedent);
    the case-40 string literal is compared by CONTENT via arg_cstr
    ("LightnT" lives in each image's own .rdata; raw pointers can never
    compare across sides, machine.py arg_cstr precedent).
  UtilAssert (s06, s10) -- BOTH sides noreturn cdecl nargs 4, arg_masks all
    zero: the assert carries __FILE__ pointers and a source line, the
    file strings live in different images (c427b60 / c46a360 mask
    precedent).  The COMPARED fact is that both sides route the same
    out-of-range type (s06) and the same in-range default-target type
    (s10) to the assert seam at all.  Until 2026-12-28 ours asserted
    only out of range: s10 read `orig CUtil::UtilAssert  ours
    fallback_ctor` DIFF (fixed in e6b84a224).
  DecodeSpellHitProjectile (s07) -- BOTH sides noreturn cdecl nargs 3,
    args compared unmasked: (3, 0, 0) for type 0x1004 pins the
    type - 0x1001 derivation and the NULL/FALSE constants on both
    sides (ours passes NULL by the port's own text, src line 150; the
    exe decompile states the same call shape at 0x51EB45-0x51EB6A).

Sets drive the dispatch: type 1 (instant projectile, exe ctor 0x529490
-- case-1 arm disassembly: call 0x529490 @0x51EBB4 then the manual
0x84D8B8 vtable stamp; ours names the class after that vtable
CProjectile84D8B8), 40 (CProjectileLightningBolt, string-literal arm),
79 (CProjectile84DF1C, cited at 0x5300E0 in the row's prose), 68
(CProjectile84E0C4 magic missile, 0x531120, args type-67 and the
0x85E84A palette word -- both read their own image's .data, equal
zeros in the fixture), 218 (CProjectile8510A4, 0x57E030, arg 0 both
sides), an out-of-range type (default -> UtilAssert), and the >0x1000
spell-hit gate.  Task 259 added 47 (CProjectileSparkle, 0x52CA10, one
arg: the WORD the arm reads at 0x85E848 = CVidPalette::TYPE_RESOURCE,
0 -- zero in the fixture either way), 81 (CProjectileMAGMISS, 0x534600,
args type-80 and the WORD at 0x85E84A = CVidPalette::TYPE_RANGE) and
106 (in-range default target -> UtilAssert, fallback ctor 0x530790
stubbed to name the side that skips the assert).  Each set proves a
different jump-table entry routes to the same family on both sides.

Not covered here, by design: the constructor BODIES (each is its own
recovered function with its own evidence row) and the common tail
(type-1 restamp, NULL replacement, sound resrefs) -- the tail is
state-tested by the in-tree replay tests ("projectile: the decoder
builds the type-45 smoke jet" et al.) because it runs after every
decode.  Also not run: the stores an arm makes AFTER its constructor
(sound resrefs, speeds, flags) and the three local CString destructors
-- every set stops at the arm constructor.  All 386 jump-table entries
were read against the disassembly on 2026-12-28 (every string literal
of every arm, and instruction by instruction the families 24, 25, 40,
42, 47-55, 65, 68-78, 81-91, 96, 100, 110, 146, 147, 195): no other
difference found.  NOT read value for value: the numeric stores and
the non-literal constructor arguments of the other arms (they were
compared by event pattern only).  Only 10 entries are driven here.
"""

import struct

ARMS = {
    't1-84d8b8': dict(exe=0x529490,
                      mangled='??0CProjectile84D8B8@@QAE@XZ',
                      nargs=0, pop=0),
    't40-lightnbolt': dict(exe=0x5806C0,
                           mangled='??0CProjectileLightningBolt@@QAE@PBD@Z',
                           nargs=1, pop=4, cstr=[None, True]),
    't79-84df1c': dict(exe=0x5300E0,
                       mangled='??0CProjectile84DF1C@@QAE@XZ',
                       nargs=0, pop=0),
    't68-84e0c4': dict(exe=0x531120,
                       mangled='??0CProjectile84E0C4@@QAE@GG@Z',
                       nargs=2, pop=8, masks=[None, 0xFF, 0xFF]),
    't218-8510a4': dict(exe=0x57E030,
                        mangled='??0CProjectile8510A4@@QAE@G@Z',
                        nargs=1, pop=4, masks=[None, 0xFF]),
    't47-sparkle': dict(exe=0x52CA10,
                        mangled='??0CProjectileSparkle@@QAE@F@Z',
                        nargs=1, pop=4, masks=[None, 0xFF]),
    't81-magmiss': dict(exe=0x534600,
                        mangled='??0CProjectileMAGMISS@@QAE@FG@Z',
                        nargs=2, pop=8, masks=[None, 0xFF, 0xFF]),
    # the common tail's fallback constructor (call 0x530790 at 0x520E11), NOT the type-1
    # arm's inlined one (base ctor 0x529490 + vtable stamp)
    'fb-84d8b8': dict(exe=0x530790,
                      mangled='??0CProjectile84D8B8@@QAE@XZ',
                      nargs=0, pop=0),
}

CASE = {
    'name': 'CProjectile_DecodeProjectile',
    'short': 'CProjectile::DecodeProjectile',
    'exe': 0x51EAF0,
    'ours': ('map', '?DecodeProjectile@CProjectile@@SAPAV1@GPAVCGameAIBase@@E@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'extra': {
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'dshp_ours': ('map',
                      '?DecodeSpellHitProjectile@CProjectile@@SAPAV1@IPAVCGameSprite@@E@Z'),
    },
    'returns': 'ptr',
}
for _k, _a in ARMS.items():
    CASE['extra'][_k + '_ours'] = ('map', _a['mangled'])

SETS = {
    # type 1: instant projectile (exe ctor 0x529490, case-1 arm disasm)
    's01-t1-instant': dict(type=0x1, arm='t1-84d8b8'),
    # type 40: CProjectileLightningBolt("LightnT")
    's02-t40-lightnbolt': dict(type=0x28, arm='t40-lightnbolt'),
    # type 79: CProjectile84DF1C (0x5300E0 per the row prose)
    's03-t79-84df1c': dict(type=0x4F, arm='t79-84df1c'),
    # type 68: magic missile CProjectile84E0C4(68-67, palette word)
    's04-t68-84e0c4': dict(type=0x44, arm='t68-84e0c4'),
    # type 218: one missile CProjectile8510A4(0)
    's05-t218-8510a4': dict(type=0xDA, arm='t218-8510a4'),
    # out of range 1-0x182 -> default assert path
    's06-t512-default-assert': dict(type=0x200, arm='assert'),
    # above 0x1000 -> DecodeSpellHitProjectile(3, NULL, FALSE)
    's07-t4100-spellhit': dict(type=0x1004, arm='spellhit'),
    # type 47: CProjectileSparkle(CVidPalette::TYPE_RESOURCE = 0), the
    # word the arm reads at 0x85E848 (push ecx @0x5202A9)
    's08-t47-sparkle': dict(type=0x2F, arm='t47-sparkle'),
    # type 81: CProjectileMAGMISS(81 - 80, TYPE_RANGE = 1), the word the
    # arm reads at 0x85E84A (push ecx @0x52104E)
    's09-t81-magmiss': dict(type=0x51, arm='t81-magmiss'),
    # type 106: IN range (jump table 0x528E7C entry -> default arm 0x528DEF),
    # which asserts before the fallback like any unknown type
    's10-t106-default-assert': dict(type=0x6A, arm='default-inrange'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # fixed-order allocation -> identical addresses on both sides
    newptr = blk_alloc(0x400)      # operator-new ret: the arm ctor's this
    psprite = blk_alloc(0x100)     # unused by these arms (SpellHit gets NULL)
    tval = blk_alloc(4)
    nuval = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, [
        ('nProjectileType', tval, 4, 'val'),
        ('pSprite', psprite, 0x100, 'ref'),
        ('nUnknown', nuval, 4, 'val')])
    m.uc.mem_write(tval, struct.pack('<I', inp['type']))
    m.uc.mem_write(nuval, struct.pack('<I', 0))

    # operator new: BOTH sides, ret = the same fixed block so the arm
    # constructor's ecx (the new'd pointer) compares equal without pinning
    # class size (exe 0x192 vs ours, layout drift is not the claim)
    m.add_stub({'name': 'opnew', 'kind': 'code',
                'addr': 0x7FC95B if side == 'orig' else addrs['opnew_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'action': 'plain', 'default': {'ret': newptr}})

    # exe prologue's stack IcewindCVisualEffect ctor (0x51EB39 ->
    # 0x586A40); ours folds it inline, so this stub is single-side.  The
    # run terminates at the arm ctor, so nothing it writes is compared.
    if side == 'orig':
        m.add_stub({'name': 'IcewindCVisualEffect::ctor', 'kind': 'code',
                    'addr': 0x586A40, 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'action': 'plain', 'default': {'ret': 0}})

    arm = inp['arm']
    if arm == 'assert':
        # out-of-range default: both sides end at the assert seam; the
        # __FILE__ pointers are per-image, so the args are fully masked
        # (the compared fact is the ROUTING, not the assert text)
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': 0x780C00 if side == 'orig' else addrs['ua_ours'],
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                    'action': 'plain', 'noreturn': True,
                    'arg_masks': [0, 0, 0, 0]})
    elif arm == 'default-inrange':
        # in-range default target: the assert seam (masked as above) comes
        # FIRST; the fallback constructor stub only ends the run on a side
        # that skips the assert (the compared fact is which stub is reached)
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': 0x780C00 if side == 'orig' else addrs['ua_ours'],
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                    'action': 'plain', 'noreturn': True,
                    'arg_masks': [0, 0, 0, 0]})
        m.add_stub({'name': 'fallback_ctor', 'kind': 'code',
                    'addr': 0x530790 if side == 'orig' else addrs['fb-84d8b8_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'action': 'plain', 'noreturn': True})
    elif arm == 'spellhit':
        # (type - 0x1001, NULL, FALSE) compared unmasked on both sides
        m.add_stub({'name': 'DecodeSpellHitProjectile', 'kind': 'code',
                    'addr': 0x560310 if side == 'orig' else addrs['dshp_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'plain', 'noreturn': True})
    else:
        a = ARMS[arm]
        spec = {'name': 'arm_ctor', 'kind': 'code',
                'addr': a['exe'] if side == 'orig' else addrs[arm + '_ours'],
                'conv': 'thiscall', 'nargs': a['nargs'], 'pop': a['pop'],
                'action': 'plain', 'noreturn': True}
        if a.get('masks'):
            spec['arg_masks'] = a['masks']
        if a.get('cstr'):
            spec['arg_cstr'] = a['cstr']
        m.add_stub(spec)
    return m
