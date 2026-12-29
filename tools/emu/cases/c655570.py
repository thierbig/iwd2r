"""0x655570 CScreenOptions::QuitGame, in a made-up world (tools/emu/world.py).

6 sets: 5 found by the search in that module, 1 written by hand ('no-game'). They
reach 11 of the 12 basic blocks of the original. The hand set reaches the assertion at
0x655583 (UtilAssert 0x64B: g_pBaldurChitin->GetObjectGame() is NULL).
No set reaches 0x655598, the dead add esp behind that assert, which does not return.
"""


import world

CASE = world.case(0x655570, 158, 'CScreenOptions', 'CScreenOptions::QuitGame')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 10},
    'no-game': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
