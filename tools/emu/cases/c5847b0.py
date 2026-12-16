"""0x5847B0 IcewindMisc::sub_5847B0(pt, x, y, radius) -> CPoint [static].

Radial rescale: v = sqrt(r^2/(x^2+y^2)), out = pt + (x,y)*v; x==0&&y==0
copies pt.  ABI (verified from both binaries): CPoint has a base class,
so BOTH compilers return it through a hidden sret pointer -- the retbuf
is the FIRST stack arg ([esp+4]; exe verified at the 0x580BA7 caller:
retbuf pushed last, pt-copy/x/y/radius before it; ours' build prologue
reads retbuf at [ebp+8], pt at [ebp+0xc]) and eax returns the retbuf
pointer, so 'ptr' matches on both sides and the out bytes are compared
in the 'this' lane (out doubles as the Machine this-anchor; both arms
store exactly its 8 bytes).

Set3 is the documented x87 ONE-truncation corner (src/IcewindMisc.cpp:76):
the exe folds pt.x into the __ftol cast, so a fractional-negative delta
rounds into the base -- pt=(10,20), x=20, y=-20, radius=28 gives
(29,0), not (29,1); ours must reproduce it, not round away.

No stubs: the sqrt arm reaches only in-image CRT helpers on both sides
(exe 0x7e8034/0x7e812c twince; ours 0x86d036/0xbc41e7), so the FP math
runs for real under the emulator.
"""

import struct

CASE = {
    'name': 'IcewindMisc::sub_5847B0',
    'short': 'sub_5847B0',
    'exe': 0x5847B0,
    'ours': ('map', '?sub_5847B0@IcewindMisc@@SA?AVCPoint@@ABV2@HHH@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    out = blk_alloc(8)
    pt = blk_alloc(8)
    x = blk_alloc(4)
    y = blk_alloc(4)
    radius = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', out, 8,
                [('out', out, 8, 'ref'), ('pt', pt, 8, 'ref'),
                 ('x', x, 4, 'val'), ('y', y, 4, 'val'),
                 ('radius', radius, 4, 'val')])
    m.set_arg('pt', 0, struct.pack('<ii', *inp['pt']))
    m.set_arg('x', 0, struct.pack('<i', inp['x']))
    m.set_arg('y', 0, struct.pack('<i', inp['y']))
    m.set_arg('radius', 0, struct.pack('<i', inp['radius']))
    return m


SETS = {
    # x==0 && y==0: passthrough copy of pt, no math
    'set1-passthrough': dict(pt=(10, 20), x=0, y=0, radius=5),
    # exact-int arm: v == 2 exactly, no truncation on either axis
    'set2-exact': dict(pt=(100, 200), x=300, y=400, radius=1000),
    # THE corner: fractional-negative delta rounds INTO the base -> (29,0)
    'set3-one-corner': dict(pt=(10, 20), x=20, y=-20, radius=28),
    # same magnitudes, positive deltas: both axes truncate down -> (29,29)
    'set4-frac-pos': dict(pt=(10, 20), x=20, y=20, radius=28),
    # unit v with mixed-sign deltas, negative base on x
    'set5-neg-base': dict(pt=(5, -5), x=-30, y=40, radius=50),
    # long deltas, non-unity v: truncation toward zero on a negative result
    'set6-long-delta': dict(pt=(0, 0), x=1234, y=-4321, radius=12345),
    # v < 1: shrink toward pt, zero-x arm inside the sqrt branch
    'set7-shrink': dict(pt=(-100, 7), x=0, y=64, radius=8),
    # v << 1 with huge deltas: sub-pixel shift past truncation
    'set8-tiny-v': dict(pt=(1000, 2000), x=-5000, y=5000, radius=28),
}
