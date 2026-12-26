"""0x44CBE0 CGameObject::OnSearchMap() -> BOOL.

Pure member predicate, both sides identical shape (exe listing
0x44cbe0-0x44cbfe): m_pArea [this+0x12] != NULL, then the two m_pos
dwords [this+6] (x) and [this+0xa] (y) each signed >= 0; every failure
falls to the shared `xor eax,eax / ret` tail 0x44cbfb.  ours
(src/CGameObject.cpp:245) is the same conjunction -- no calls on either
side, so the comparison surface is the u8 return plus the untouched
final state.  `this` is the exe's real CGameObject extent 0x6E
(pack(2), src/CGameObject.h static_asserts pin m_pos 0x06 / m_pArea
0x12).  Sets cover both NULL and non-NULL area, x/y at -1 (the jl arms),
0/0 (boundary), INT_MAX/INT_MIN, and the both-negative combination.
"""

import struct

CASE = {
    'name': 'CGameObject::OnSearchMap',
    'short': 'area-set and both m_pos coords non-negative',
    'exe': 0x44CBE0,
    'ours': 'CGameObject::OnSearchMap',
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x6E,
    'members': ('m_pArea', 'm_pos'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    area = 0 if inp['area'] is None else blk_alloc(0x10)
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_pos'], struct.pack('<ii', inp['x'], inp['y']))
    return m


SETS = {
    # no area: the first test fails -> FALSE regardless of the coords
    'no-area': dict(area=None, x=5, y=5),
    # area but x negative: first jl arm
    'x-negative': dict(area=1, x=-1, y=5),
    # y negative: second jl arm
    'y-negative': dict(area=1, x=5, y=-1),
    # both negative
    'both-negative': dict(area=1, x=-8, y=-8),
    # boundary 0,0 -> TRUE
    'origin-hit': dict(area=1, x=0, y=0),
    # large positives -> TRUE
    'far-hit': dict(area=1, x=0x7FFFFFFF, y=0x7FFFFFFF),
    # INT_MIN coords with an area -> FALSE
    'int-min-miss': dict(area=1, x=-0x80000000, y=-0x80000000),
    # mixed: x INT_MAX, y INT_MIN -> FALSE
    'mixed-edge': dict(area=1, x=0x7FFFFFFF, y=-0x80000000),
}
