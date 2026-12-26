"""0x694BD0 CScreenWorld::SetDialogTokens, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 122 of the 127
basic blocks of the original.
No set reaches 0x695016, 0x69501D, 0x69502B, 0x695032, 0x695039.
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
    'draw-6': {'seed': 427},
    'draw-7': {'seed': 359},
    'draw-8': {'seed': 5},
    'draw-9': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
