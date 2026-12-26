"""0x646A40 CScreenMovies::CScreenMovies, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 55 of the 55
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x646A40, 1603, 'CScreenMovies', 'CScreenMovies::CScreenMovies')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
