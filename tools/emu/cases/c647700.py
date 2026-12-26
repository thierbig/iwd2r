"""0x647700 CScreenMovies::OnPlayButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 19 of the 24
basic blocks of the original.
No set reaches the assertions at 0x6477AD, 0x6477D4.
"""
import world

CASE = world.case(0x647700, 352, 'CScreenMovies', 'CScreenMovies::OnPlayButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
