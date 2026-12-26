"""0x7C0DD0 CVidPoly::CalculateLineVIntersection(start, end, vertical, prev).

Static, cdecl (plain `ret` at 0x7C0DFF/0x7C0E32, ECX never read as
`this`): the polygon-point-in-poly edge interpolator.  Arm 1
(lineStart.x == vertical, exe cmp edx,ecx jne 0x7C0E00 at 0x7C0DE0):
both guard pairs (lineEnd.x <= vertical || linePrev.x <= vertical) and
(lineEnd.x >= vertical || linePrev.x >= vertical) must pass to return
lineStart.y (0x7C0DFA), else -1 (or eax,-1 at 0x7C0E2D).  Arm 2
(lineEnd.x != vertical, je 0x7C0E2D at 0x7C0E04): the mirrored pair
guards, then lineStart.y + (vertical - lineStart.x) * (lineEnd.y -
lineStart.y) / (lineEnd.x - lineStart.x) with the exe's cdq/idiv
truncation toward zero (imul 0x7C0E20, idiv 0x7C0E26).  Ours
src/CVidPoly.cpp:45 is the same four guards and the same expression in
the same order, so the negative-quotient truncation sets pin the idiv
semantics rather than a floor division.

Pure function: no stubs, no writes; the four CPoint refs are 8-byte
blocks the case seeds with the set's coordinates and `vertical` is a
val arg.  Returns 'u32' (LONG in EAX, -1 as 0xFFFFFFFF).
"""

import struct

CASE = {
    'name': 'CVidPoly::CalculateLineVIntersection',
    'short': 'VLine x-interp: 4 guards + trunc idiv',
    'exe': 0x7C0DD0,
    'ours': 'CVidPoly::CalculateLineVIntersection',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    start = blk_alloc(8)
    end = blk_alloc(8)
    vert = blk_alloc(4)
    prev = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'cdecl', start, 8,
                [('lineStart', start, 8, 'ref'), ('lineEnd', end, 8, 'ref'),
                 ('vertical', vert, 4, 'val'), ('linePrev', prev, 8, 'ref')])
    m.set_arg('lineStart', 0, struct.pack('<ii', *inp['start']))
    m.set_arg('lineEnd', 0, struct.pack('<ii', *inp['end']))
    m.set_arg('vertical', 0, struct.pack('<i', inp['v']))
    m.set_arg('linePrev', 0, struct.pack('<ii', *inp['prev']))
    return m


SETS = {
    # arm 1, both guards pass the easy way (end.x <= v, end.x >= v both true)
    'arm1-end-at-v': dict(start=(10, 42), end=(7, 0), v=10, prev=(3, 5)),
    # arm 1 guards: end.x > v saved only by prev.x <= v
    'arm1-prev-covers-lo': dict(start=(10, 42), end=(15, 0), v=10, prev=(9, 5)),
    # arm 1 guard pair 1 fails: end.x > v AND prev.x > v -> -1
    'arm1-fail-hi': dict(start=(10, 42), end=(15, 0), v=10, prev=(12, 5)),
    # arm 1 guard pair 2 fails: end.x < v AND prev.x < v -> -1
    'arm1-fail-lo': dict(start=(10, 42), end=(5, 0), v=10, prev=(4, 5)),
    # arm 1, end exactly at v both directions, prev far on either side
    'arm1-end-eq-v-prev-any': dict(start=(10, 7), end=(10, 3), v=10, prev=(99, 0)),
    # arm 2 plain interpolation: 10 + 3*10/6 = 15
    'arm2-interp': dict(start=(2, 10), end=(8, 20), v=5, prev=(0, 0)),
    # arm 2 with the line walked backwards: 20 + (-3*-10)/-6 = 15
    'arm2-interp-reverse': dict(start=(8, 20), end=(2, 10), v=5, prev=(9, 9)),
    # arm 2, end.x == v -> -1 regardless of the guards
    'arm2-end-at-v': dict(start=(2, 10), end=(5, 30), v=5, prev=(1, 1)),
    # arm 2 both guards fail: start.x < v and end.x < v -> -1
    'arm2-fail-lo': dict(start=(2, 10), end=(4, 30), v=5, prev=(1, 1)),
    # arm 2 both guards fail high: start.x > v and end.x > v -> -1
    'arm2-fail-hi': dict(start=(6, 10), end=(9, 30), v=5, prev=(1, 1)),
    # truncation toward zero: 21 + (-42)/4 = 21 - 10 = 11 (floor would say 10)
    'arm2-trunc-neg-pos': dict(start=(0, 21), end=(4, 0), v=2, prev=(8, 8)),
    # truncation with negative divisor: 3 + 50/-4 = 3 - 12 = -9 (floor -8)
    'arm2-trunc-neg-div': dict(start=(4, 3), end=(0, -22), v=2, prev=(7, 7)),
    # huge coordinates: 32-bit imul wrap and idiv overhang both sides
    'arm2-wrap': dict(start=(-100000, 2000000000), end=(900000, -2000000000),
                      v=777777, prev=(-1, 1)),
}
