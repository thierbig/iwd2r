"""0x63EA20 CUIControlButtonLoadLoad::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; together they reach 4 of the 5
basic blocks of the original.
draw-0..2 (search): the load screen is set (chitin+0x1C70); LoadGame 0x63BE80 gets
m_nID - 55.
no-load (hand): chitin.m_pEngineLoad is NULL; the assert 0x9E7 (line 2535) fires on
both sides (UtilAssert 0x780C00 at 0x63EA43).
No set reaches 0x63EA48: the dead add esp,10h behind the assert, which does not return.
"""


import world

CASE = world.case(0x63EA20, 62, 'CUIControlButtonLoadLoad', 'CUIControlButtonLoadLoad::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-load': {'seed': 0, 'set': {'chitin.m_pEngineLoad': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
