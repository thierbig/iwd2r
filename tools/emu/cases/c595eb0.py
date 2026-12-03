"""0x595EB0 CInfButtonArray::sub_595EB0(pSprite) [static] — modal-combat feat probe.

Called from UpdateButtons (0x58CE0E).  Vanilla (cdecl, one ref arg):
NULL pSprite -> CUtil::UtilAssert(0x1be0, "objcreature.h",
"pSprite != NULL", 0) (InfButtonArray.cpp:7136) and fall through; then
five feat pairs in order 47/19/5/27/49:
`if (pSprite->sub_726270(feat) > 0 && pSprite->sub_763150(feat)) return 1`,
else 0.  Our port (src/CInfButtonArray.cpp sub_595EB0) is the same shape.

Pure stub case — no `this`, no member reads, so no layout dependence:
both sub_726270/sub_763150 (thiscall, this + UINT) and UtilAssert
(cdecl static) are stubbed with the same names on both sides
('orig' exe addresses vs ('map', ...) in our build).  The stub scripts
drive every arm: feat counts 0 / positive / negative / INT_MAX, and
use-flag 0 (count>0 but sub_763150 denies).  The null-sprite set lets
UtilAssert run as a returning stub on both sides and then compares the
five calls made with a null `this`; the two string-literal pointer args
of UtilAssert are masked (they are the same literals at image-local
addresses — address drift only, literals are identical).
"""

import struct

CASE = {
    'name': 'CInfButtonArray::sub_595EB0',
    'short': 'InfBtn::feat-probe',
    'exe': 0x595EB0,
    'ours': 'CInfButtonArray::sub_595EB0',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {'cnt_orig': 0x726270,
              'cnt_ours': ('map', '?sub_726270@CGameSprite@@QAEHI@Z'),
              'use_orig': 0x763150,
              'use_ours': ('map', '?sub_763150@CGameSprite@@QAEHI@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    spr = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x10,
                [('pSprite', spr, 4, 'val')])
    # 'val': the pushed dword is the block content — the sprite pointer
    # (0 for the null-sprite set).
    m.set_arg('pSprite', 0, struct.pack('<i', inp['sprite']))

    m.add_stub({'name': 'CGameSprite::sub_726270', 'kind': 'code',
                'addr': addrs['cnt_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'rets': list(inp['counts']), 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::sub_763150', 'kind': 'code',
                'addr': addrs['use_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'rets': list(inp['uses']), 'default': {'ret': 0}})
    # noreturn: the real 0x780C00 sprintfs, suspends the threads and
    # tail-jumps into the debugger path (annot-595EB0/0x780C00) — the
    # retail game halts there; the exe's `add esp,0x10` fall-through at
    # 0x595ecf is VC6 dead code after a halting call, and ours is the
    # int3 at 0x62b135 after the __declspec(noreturn) call.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                # mask line + both literals: ours asserts InfButtonArray.cpp
                # :1199 vs exe :7136, and the literal pointers are
                # image-local drift (the literal TEXT is identical).
                'arg_masks': [0, 0, 0, None],
                'default': {'ret': 0}})
    return m


SETS = {
    # no feat counts at all: five sub_726270 calls, all 0 -> FALSE
    'set1-none': dict(sprite=0x12000004, counts=[], uses=[]),
    # first pair hits: count>0 and use-flag set -> TRUE
    'set2-first': dict(sprite=0x12000004, counts=[1], uses=[1]),
    # POWER_ATTACK count 0, EXPERTISE count 3 + use -> TRUE
    'set3-mid': dict(sprite=0x12000004, counts=[0, 3], uses=[1]),
    # every count positive but every use-flag denied -> FALSE (ten calls)
    'set4-denied': dict(sprite=0x12000004, counts=[1, 1, 1, 1, 1],
                        uses=[0, 0, 0, 0, 0]),
    # only HAMSTRING (4th) passes both -> TRUE after full walk
    'set5-late': dict(sprite=0x12000004, counts=[0, 0, 0, 2],
                      uses=[0, 0, 0, 1]),
    # negative count skips the pair; INT_MAX count passes it -> TRUE
    'set6-edges': dict(sprite=0x12000004, counts=[-1, 0x7fffffff],
                       uses=[1]),
    # NULL sprite: UtilAssert fires on both sides, then the five calls
    # run with a null `this` -> FALSE
    'set7-null': dict(sprite=0, counts=[], uses=[]),
}
