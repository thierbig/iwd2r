"""0x670860 CUIControlButtonStart670770::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; together they reach 4 of the 5
basic blocks of the original.
draw-0..2 (search): the start screen is set (chitin+0x1C84) and sub_6702C0 is called
on it (0x67088A).
no-start (hand): chitin.m_pEngineStart is NULL; the assert 0x899 (line 2010) fires on
both sides (UtilAssert 0x780C00 at 0x670880).
No set reaches 0x670885: the dead add esp,10h behind the assert, which does not return.
"""


import world

CASE = world.case(0x670860, 51, 'CUIControlButtonStart670770', 'CUIControlButtonStart670770::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-start': {'seed': 0, 'set': {'chitin.m_pEngineStart': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
