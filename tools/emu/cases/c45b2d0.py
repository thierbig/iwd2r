"""0x45B2D0 sub_45B2D0(pDest, x, y) [static].

The world-to-grid conversion behind the LOS trigger's range test: both
coordinates divided, signed (cdq/idiv 0x45B2DC/0x45B2DE and
0x45B2EE/0x45B2EF), by the path-search grid's byte constants 0x84D6A0
(CPathSearch::GRID_SQUARE_SIZEX, 16) and 0x84D6A1 (SIZEY, 12), the two
quotients stored through pDest ([eax]/[eax+4] 0x45B2F7/0x45B2F9) and
pDest returned.  Vanilla cdecl free function (callers 0x454672/0x454697);
ours the map-named file-static in src/CGameAIBase.cpp
(?sub_45B2D0@@YAPAVCPoint@@PAV1@HH@Z).  Each side reads its own image's
byte constants (ours CPathSearch.cpp:15/18).

Returns 'ptr' -- pDest through region normalization (the 'ref' block is
'arg:pDest' on both sides).  The SETS pin signed division semantics:
truncation toward zero on both signs (321/16 -> 20, -321/12 -> -26 with
-25.08 -> -25, NOT floor), zero, and the 32-bit extremes.
"""

CASE = {
    'name': 'sub_45B2D0',
    'short': 'sub_45B2D0',
    'exe': 0x45B2D0,
    'ours': 'sub_45B2D0',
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
    anchor = blk_alloc(8)
    dest = blk_alloc(8)
    x = blk_alloc(4)
    y = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', anchor, 8,
                [('pDest', dest, 8, 'ref'), ('x', x, 4, 'val'),
                 ('y', y, 4, 'val')])
    m.set_arg('x', 0, struct.pack('<i', inp['x']))
    m.set_arg('y', 0, struct.pack('<i', inp['y']))
    return m


import struct

SETS = {
    # origin divides to (0, 0) on both axes
    'origin': dict(x=0, y=0),
    # positive multiples (the dispatcher's 320/16 and 96/12 shape)
    'positive': dict(x=320, y=96),
    # truncation toward zero, both signs (321/16 -> 20; -97/12 -> -8,
    # not -9; -321/16 -> -20, not -21)
    'truncation-pos': dict(x=321, y=97),
    'truncation-neg': dict(x=-321, y=-97),
    # negative dividend, positive truncation (-25.08 -> -25, not -26)
    'neg-mixed': dict(x=15, y=-143),
    # smallest nonzero magnitudes
    'unit': dict(x=1, y=-1),
    # INT_MAX / INT_MIN on both axes (signed idiv, no overflow: divisor 16/12)
    'extremes': dict(x=0x7FFFFFFF, y=-0x80000000),
}
