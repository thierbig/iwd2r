"""0x642130 CScreenMap::OnRestButtonClick, in a made-up world (tools/emu/world.py).

5 sets: 4 found by the search, 1 written by hand; together they reach 12 of the 13
basic blocks of the original.
draw-0..3 (search): pGame is set (chitin+0x1C54); manager lock (0x7E6CBB, 0x7E6CE2),
CanRestParty 0x5C1E30, both arms: error state 1 with the rest texts and SummonPopup(50)
0x641990, or error state 0 with the text CanRestParty returned and SummonPopup(3);
unlock 0x7E6CF7 twice (Unlock and the lock's destructor).
no-game (hand): chitin.m_pObjectGame is NULL; the assert 0x68A (line 1674) fires on
both sides (UtilAssert 0x780C00 at 0x64216B).
No set reaches 0x642170: the dead add esp,10h behind the assert, which does not return.
"""


import world

CASE = world.case(0x642130, 259, 'CScreenMap', 'CScreenMap::OnRestButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'no-game': {'seed': 1, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
