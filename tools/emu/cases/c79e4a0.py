"""0x79E4A0 CVidInf::GetFogOWarTileRect.

Differential checks for the fog-of-war tile-rect selector (virtual, void):
  * the switch over the low byte of a2 (`and eax,0xff; cmp eax,7; ja` +
    jump table 0x79e524) must drive the same SetRect on both sides for
    every code: 0/4 -> (0,0,32,32) @0x79e4b5, 1/5 -> (32,0,64,32)
    @0x79e4cb, 2/6 -> (0,32,32,64) @0x79e4e1, 3/7 -> (32,32,64,64)
    @0x79e4f7, anything else -> (0,0,0,0) @0x79e50d.
  * `this` is dead on both sides (exe never reads ECX; ours' member is
    static-shaped) -- the case still drives thiscall with a fresh
    CVidInf-shaped block so the later CVidInf rows can clone the frame.

SetRect runs as a stub on the EXE side only (IAT 0x8474cc): the stub
replays SetRect's four dword stores through the rect pointer and returns
1.  Ours has no callee at all -- compat/win_types.h:344 inlines the
global SetRect, so ours stores the four fields directly (left, top,
right, bottom, same order the stub replays), and the compared write
sequence carries the selector's real work on both sides.  The rect is
seeded with sentinels so a missed or reordered store is visible in the
final state.

10 sets: every in-table code 0..7 (the four bodies, each reached twice
through different table entries) plus out-of-range 8 and 0xff for the
default arm.
"""

import struct
from pathlib import Path

pack = struct.pack

CASE = {
    'name': 'CVidInf::GetFogOWarTileRect',
    'short': 'fog tile rect: switch a2 -> SetRect, default zeroes',
    'exe': 0x79E4A0,
    'ours': 'CVidInf::GetFogOWarTileRect',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'setrect_orig': 0x8474CC,  # exe IAT SetRect (USER32)
    },
    'returns': 'void',
}

# fixture key: a2 (tile code).
SETS = {
    's1_code0':        dict(a2=0),
    's2_code1':        dict(a2=1),
    's3_code2':        dict(a2=2),
    's4_code3':        dict(a2=3),
    's5_code4':        dict(a2=4),
    's6_code5':        dict(a2=5),
    's7_code6':        dict(a2=6),
    's8_code7':        dict(a2=7),
    's9_code8':        dict(a2=8),
    's10_code_ff':     dict(a2=0xFF),
}

RECT_SEED = (0x11111111, 0x22222222, 0x33333333, 0x44444444)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    # unused `this`; sized past both layouts so nothing can fault on it.
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)

    # rect out-param: pushed by address, seeded so every one of the four
    # stores is observable.
    rect = blk_alloc(16)

    # a2 travels as a 'val' arg: the cell holds the byte code, and start()
    # pushes the dword read from it.
    a2cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('a2', a2cell, 4, 'val'), ('rTileRect', rect, 16, 'ref')])

    m.uc.mem_write(rect, pack('<4I', *RECT_SEED))
    m.uc.mem_write(a2cell, pack('<I', inp['a2']))

    # exe only: SetRect(rect, l, t, r, b) via its USER32 IAT slot.  Ours
    # has no call here (compat inlines it), so nothing to stub -- the
    # single-side stub drops out of the compared call stream and only its
    # stores carry over.
    if side == 'orig':
        m.add_stub({'name': 'SetRect', 'kind': 'iat',
                    'addr': addrs['setrect_orig'],
                    'conv': 'stdcall', 'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'ret': 1, 'inline_ok': True})
    return m
