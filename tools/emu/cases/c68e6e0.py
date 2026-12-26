"""0x68E6E0 CScreenWorld::ReadyMovie, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 35 of the 40
basic blocks of the original.
No set reaches 0x68E867, 0x68E893, 0x68E8B7, 0x68E8D9, 0x68E8F0.
"""
import world

CASE = world.case(0x68E6E0, 623, 'CScreenWorld', 'CScreenWorld::ReadyMovie')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
