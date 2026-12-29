"""0x647C80 CUIControlButtonMoviesPlay::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; plus one hand set pinning
chitin.m_pEngineMovies = 0, which drives the assertion at 0x647C90
(UtilAssert 0x422 = line 1058, EQUAL(assert)); together they reach 4 of
the 5 basic blocks of the original.
The only miss left is 0x647CA5, the dead `add esp,0x10` behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x647C80, 51, 'CUIControlButtonMoviesPlay', 'CUIControlButtonMoviesPlay::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-movies': {'seed': 0, 'set': {'chitin.m_pEngineMovies': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
