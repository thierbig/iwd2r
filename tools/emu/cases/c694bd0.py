"""0x694BD0 CScreenWorld::SetDialogTokens, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 97 of the 127
basic blocks of the original.
"""
import world

CASE = world.case(0x694BD0, 2423, 'CScreenWorld', 'CScreenWorld::SetDialogTokens')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 328},
    'draw-7': {'seed': 5},
    'draw-8': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
