"""0x4215B0 CAIUtil::CountSquares(start, end) [static].

Chebyshev distance: |dx|=|sx-ex|, |dy|=|sy-ey| via signed jle/sub pairs
(0x4215BE / 0x4215D2), then max-reduce (cmp edx,eax 0x4215E0, jle
0x4215E9 -> eax-=edx else edx-=eax) and `add eax,edx` -- the survivor
plus the reduced one is max(|dx|,|dy|).  `ret` bare (cdecl, caller pops
8; vanilla call sites `add esp,8`).  Ours (src/CAIUtil.cpp CountSquares)
is the same arithmetic verbatim, return LONG in EAX -- compare 'u32'.
Pure leaf: no calls, no writes; the start block anchors the machine.
"""

import struct

CASE = {
    'name': 'CAIUtil::CountSquares',
    'short': 'CountSquares: Chebyshev max(|dx|,|dy|)',
    'exe': 0x4215B0,
    'ours': ('map', '?CountSquares@CAIUtil@@SAHABVCPoint@@0@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'extra': {},
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    start = blk_alloc(8)
    end = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'cdecl', start, 8,
                [('start', start, 8, 'ref'), ('end', end, 8, 'ref')])
    m.set_arg('start', 0, struct.pack('<ii', *inp['start']))
    m.set_arg('end', 0, struct.pack('<ii', *inp['end']))
    return m


SETS = {
    # identical points -> 0 (both jle arms, edx=eax=0)
    'same-point': dict(start=(100, 50), end=(100, 50)),
    # x-dominant: dx>dy survives (edx-=eax branch 0x4215E4)
    'x-dominant': dict(start=(0, 0), end=(7, 2)),
    # y-dominant: dy>dx survives (eax-=edx branch 0x4215E9)
    'y-dominant': dict(start=(0, 0), end=(2, 9)),
    # negative coordinates both axes, end < start (both jle-taken arms)
    'negatives': dict(start=(-10, -20), end=(-3, -25)),
    # exact diagonal -> 1
    'diagonal': dict(start=(5, 5), end=(12, 12)),
    # large spans, no signed-overflow inputs (UB otherwise)
    'large': dict(start=(-100000, 200000), end=(300000, -400000)),
}
