"""0x655A70 CScreenOptions::OnRestButtonClick, in a made-up world (tools/emu/world.py).

5 sets: 4 found by the search in that module, 1 written by hand ('no-game'). They
reach 12 of the 13 basic blocks of the original. The hand set reaches the assertion at
0x655A9B (UtilAssert 0x75F: g_pBaldurChitin->GetObjectGame() is NULL).
No set reaches 0x655AB0, the dead add esp behind that assert, which does not return.
"""


import world

CASE = world.case(0x655A70, 259, 'CScreenOptions', 'CScreenOptions::OnRestButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'no-game': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
