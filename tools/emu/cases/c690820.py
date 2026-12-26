"""0x690820 CScreenWorld::ConfigureContainer, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 84 of the 118
basic blocks of the original.
"""
import world

CASE = world.case(0x690820, 1584, 'CScreenWorld', 'CScreenWorld::ConfigureContainer')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 15},
    'draw-2': {'seed': 18},
    'draw-3': {'seed': 997, 'set': {'GetContainerType#0.ret': 11}},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 0},
    'draw-7': {'seed': 21},
    'draw-8': {'seed': 3},
    'draw-9': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
