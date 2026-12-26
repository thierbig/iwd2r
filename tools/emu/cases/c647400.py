"""0x647400 CScreenMovies::OnKeyDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 25
basic blocks of the original.
No set reaches the assertions at 0x64745E, 0x6474A2. No set reaches 0x647454,
0x647477, 0x647481, 0x647488, 0x6474BA, 0x6474C2, 0x6474CD, 0x6474DC, 0x6474E1,
0x6474E3.

Without the fix (commit 764efe37f) the sets draw-0, draw-2, draw-3 differ.
"""
import world

CASE = world.case(0x647400, 257, 'CScreenMovies', 'CScreenMovies::OnKeyDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 39},
    'draw-3': {'seed': 23},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
