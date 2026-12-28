"""0x63E850 CUIControlButtonLoadDelete::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; together they reach 4 of the 5
basic blocks of the original.
draw-0..2 (search): the load screen is set (chitin+0x1C70); OnDeleteButtonClick
0x63C3E0 gets m_nID - 60.
no-load (hand): chitin.m_pEngineLoad is NULL; the assert 0x9AF (line 2479) fires on
both sides (UtilAssert 0x780C00 at 0x63E873).
No set reaches 0x63E878: the dead add esp,10h behind the assert, which does not return.
"""


import world

CASE = world.case(0x63E850, 62, 'CUIControlButtonLoadDelete', 'CUIControlButtonLoadDelete::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-load': {'seed': 0, 'set': {'chitin.m_pEngineLoad': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
