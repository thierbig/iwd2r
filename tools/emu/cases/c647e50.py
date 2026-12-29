"""0x647E50 CScreenMovies::OnCreditsButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; plus one hand set pinning
chitin.m_pEngineMovies = 0, which drives the assertion at 0x647E62
(UtilAssert id 0x45a / line 1114, EQUAL(assert)).
The only miss left is 0x647E78, the dead `add esp,0x10` behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x647E50, 127, 'CScreenMovies', 'CScreenMovies::OnCreditsButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-movies': {'seed': 0, 'set': {'chitin.m_pEngineMovies': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
