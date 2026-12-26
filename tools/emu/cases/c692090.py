"""0x692090 CScreenWorld::HandleDeathReaction, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 32 of the 36
basic blocks of the original.
"""
import world

CASE = world.case(0x692090, 498, 'CScreenWorld', 'CScreenWorld::HandleDeathReaction')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
