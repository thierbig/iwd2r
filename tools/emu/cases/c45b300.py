"""0x45B300 sub_45B300(x1, y1, x2, y2) [static].

The squared distance between two grid points: (x1-x2)^2 + (y1-y2)^2,
31 bytes (0x45B300-0x45B31E), no callees.  Vanilla cdecl free function
(caller EvaluateStatusTrigger LOS arm 0x4013 at 0x4546A6, `add esp,10h`);
ours the map-named file-static in src/CGameAIBase.cpp
(?sub_45B300@@YAHHHHH@Z -- YA = cdecl, five H = int, int, int, int, int).

Returns 'u32' -- LONG in EAX.  Both differences are imul'd 32-bit
(0x45B316/0x45B319), so the SETS include differences whose 32-bit square
wraps (the high half is discarded by both sides identically), negatives,
and the zero case.
"""

CASE = {
    'name': 'sub_45B300',
    'short': 'sub_45B300',
    'exe': 0x45B300,
    'ours': 'sub_45B300',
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
    anchor = blk_alloc(8)
    x1 = blk_alloc(4)
    y1 = blk_alloc(4)
    x2 = blk_alloc(4)
    y2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', anchor, 8,
                [('x1', x1, 4, 'val'), ('y1', y1, 4, 'val'),
                 ('x2', x2, 4, 'val'), ('y2', y2, 4, 'val')])
    m.set_arg('x1', 0, struct.pack('<i', inp['x1']))
    m.set_arg('y1', 0, struct.pack('<i', inp['y1']))
    m.set_arg('x2', 0, struct.pack('<i', inp['x2']))
    m.set_arg('y2', 0, struct.pack('<i', inp['y2']))
    return m


import struct

SETS = {
    # identical points -> 0 (the LOS arm's jg 0x4546CB is strictly greater)
    'same-point': dict(x1=0, y1=0, x2=0, y2=0),
    # the test_ai.cpp dispatcher shape: cause (0,0) against object (320,0)
    'axis-x': dict(x1=0, y1=0, x2=320, y2=0),
    # y axis only, both signs
    'axis-y': dict(x1=0, y1=50, x2=0, y2=-50),
    # general quadrant mix
    'general': dict(x1=100, y1=200, x2=150, y2=-100),
    # negative coordinates (signed sub, imul squares it away)
    'negative': dict(x1=-3, y1=-4, x2=0, y2=0),
    # order of arguments must not matter (x1-x2, y1-y2 squared)
    'swapped': dict(x1=150, y1=-100, x2=100, y2=200),
    # 32-bit wraparound: (0x10001)^2 = 0x200020001 truncated to 0x20001,
    # plus (0x200)^2 = 0x40000 -> 0x60001; both sides must discard the
    # imul high half identically
    'wraparound': dict(x1=0x10001, y1=0x100, x2=0, y2=-0x100),
    # extreme signed operands: dx = 0x7FFFFFFF - (-0x80000000) overflows
    # the signed sub (0xFFFFFFFF), dy likewise; the squares must still
    # agree bit-for-bit
    'sub-overflow': dict(x1=0x7FFFFFFF, y1=-0x80000000,
                         x2=-0x80000000, y2=0x7FFFFFFF),
}
