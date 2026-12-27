"""0x626940 CScreenInventory::FetchGroundPile, in a made-up world (tools/emu/world.py).

9 sets; they reach 25 of the 29 basic blocks of the original.  Missed:
0x626973/0x62699B (dead add esp,0x10 tails behind noreturn UtilAssert
0x780C00), and 0x626A61/0x626A76 (the query-path pGame assert) -- the
original re-reads chitin.m_pObjectGame for a second assert, and static pins
cannot make it NULL for the second read only, so that arm is unreachable in
the fixture.
"""
import world

CASE = world.case(0x626940, 401, 'CScreenInventory', 'CScreenInventory::FetchGroundPile')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 1, 'set': {'GetShare#0.ret': 5, 'chitin.m_pObjectGame.m_characterPortraits[1]': 2}},
    'draw-6': {'seed': 8},
    # pGame NULL -> assert at 0x626985 (line 1595)
    'assert-pgame': {'seed': 7, 'set': {'arg0': 0, 'chitin.m_pObjectGame': 0}},
    # pile not yet queried -> query path (GetShare#1, GetGroundPile, stores 0x458/0x470)
    'query': {'seed': 7, 'set': {'arg0': 0, 'arg1': 1,
                                 'this.m_nGroundPileQueried[0]': 0,
                                 'GetShare#0.ret': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
