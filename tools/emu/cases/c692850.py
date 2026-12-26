"""0x692850 CScreenWorld::UnhideInterface, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 16
basic blocks of the original.
No set reaches 0x692907.
"""
import world

CASE = world.case(0x692850, 446, 'CScreenWorld', 'CScreenWorld::UnhideInterface')

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 386},
    'draw-3': {'seed': 19},
    'draw-4': {'seed': 24},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
