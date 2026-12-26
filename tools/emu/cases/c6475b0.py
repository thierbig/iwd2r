"""0x6475B0 CScreenMovies::OnMovieItemSelect, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 20 of the 30
basic blocks of the original.
"""
import world

CASE = world.case(0x6475B0, 327, 'CScreenMovies', 'CScreenMovies::OnMovieItemSelect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
