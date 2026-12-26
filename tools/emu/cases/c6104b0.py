"""0x6104B0 CScreenCreateChar::GetCurrentPortrait, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 9
basic blocks of the original.
No set reaches 0x6104E2, 0x6104F5.
"""
import world

CASE = world.case(0x6104B0, 140, 'CScreenCreateChar', 'CScreenCreateChar::GetCurrentPortrait')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
