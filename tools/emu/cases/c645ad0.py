"""0x645AD0 CUIControlButtonMapNoteDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; together they reach 4 of the 5
basic blocks of the original.
draw-0..2 (search): the map screen is set (chitin+0x1C74); OnDoneButtonClick 0x6424D0.
no-map (hand): chitin.m_pEngineMap is NULL; the assert 0x1096 (line 4246) fires on
both sides (UtilAssert 0x780C00 at 0x645AF0).
No set reaches 0x645AF5: the dead `add esp, 10h` behind the assert, which does not return.
"""


import world

CASE = world.case(0x645AD0, 51, 'CUIControlButtonMapNoteDone', 'CUIControlButtonMapNoteDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-map': {'seed': 0, 'set': {'chitin.m_pEngineMap': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
