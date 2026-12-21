"""0x7ACCB0 CVidImage::BuildBlendTable -- differential emu case.

__cdecl static BOOL (void), 138 bytes (0x7ACCB0-0x7ACD39).  The exe:
operator_new(0x20000) into the blend-table global 0x9060F0; NULL ->
return 0 with the global left 0; otherwise three nested loops fill the
table -- outer i (weight) 0..31 with step 64,62,...,2; middle m 0..63
at byte stride 0x20 accumulating nRowStart by the step; inner k 0..63
at byte stride 0x800 adding 2*i per element -- storing
(nRowStart + 2*i*k) >> 6 as a byte at k*0x800 + m*0x20 + i; return 1.
The tree keeps the same body factored into CVidImage::BuildBlendTable
(src/CVidImage.cpp 45) and calls `new BYTE[0x20000]` (the UNSIZED array
new ??_U@YAPAXI@Z); the
fill loops run LIVE on both sides, so every table byte is compared in
the final state.

Statics -- m_pBlendTable (exe 0x9060F0 / ours map
?m_pBlendTable@CVidImage@@2PAEA, .bss zero-at-load) seeded per side via
CASE['extra']; the exe's dynamic initializers never run under
emulation.

Stub contract -- one operator-new stub per side, same NAME, ret the
same fixed heap address (HEAP_LO + HEAP_SZ - 0x30000: the 0x20000
table cannot fit the 64KB blk area): 'alloc-ok' ret block,
'alloc-fail' ret 0.  What a real heap
does is out of scope; the observed contract is the global store + the
0x20000 table bytes + the return.

Verdict ceiling EQUAL(state): the global write lands on per-image
addresses (image-region side-specific addresses in the write-seq).

Sets:
  alloc-ok    the full fill, global = block, return 1
  alloc-fail  new returns NULL: global stays 0, return 0, no fill
"""
from pathlib import Path
import struct

EXE_BLEND = 0x9060F0          # CVidImage::m_pBlendTable
EXE_NEW = 0x7FC95B            # operator new (VC6, one for all flavors)

CASE = {
    'name': 'CVidImage::BuildBlendTable',
    'short': '0x7ACCB0 BuildBlendTable',
    'exe': 0x7ACCB0,
    'ours': ('map', '?BuildBlendTable@CVidImage@@SAHXZ'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {
        'blend_orig': EXE_BLEND,
        'blend_ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'),
        'new_ours': ('map', '??_U@YAPAXI@Z'),   # UNSIZED array new[]
    },
    'image': [
        {'name': 'blend', 'orig': EXE_BLEND,
         'ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'), 'size': 4},
    ],
}

_SETS_BASE = {}

SETS = {
    'alloc-ok': dict(_SETS_BASE),
    'alloc-fail': dict(fail=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, HEAP_LO, HEAP_SZ, Machine
    BLK_PTR[0] = BLK_LO

    # The 0x20000 table cannot come from the 64KB blk area (c7acc40-sized
    # blocks only); it lives high in the 1MB heap region, mapped for every
    # machine -- same deterministic address both sides.
    table = HEAP_LO + HEAP_SZ - 0x30000
    assert table + 0x20000 <= HEAP_LO + HEAP_SZ
    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, [])

    # Hooked at the entry each side actually reaches (exe 0x7FC95B, one
    # operator new for all flavors; ours the UNSIZED array-new the
    # `new BYTE[0x20000]` call enters).  inline_ok like c7acc40's
    # deletes: the allocation call itself is fixture traffic, the
    # observed contract is the global store + table bytes + return.
    if side == 'orig':
        m.add_stub({'name': 'operator new', 'kind': 'func',
                    'addr': EXE_NEW, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0 if inp.get('fail') else table},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'func',
                    'addr': addrs['new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0 if inp.get('fail') else table},
                    'inline_ok': True})
    return m
