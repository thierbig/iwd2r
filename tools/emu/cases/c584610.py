"""0x584610 IcewindMisc::sub_584610, in a made-up world (tools/emu/world.py).

16 sets, found by the search in that module; they reach 16 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x584610, 348, None, 'IcewindMisc::sub_584610')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 5},
    'draw-6': {'seed': 6},
    'draw-7': {'seed': 8},
    'draw-8': {'seed': 14},
    'draw-9': {'seed': 26},
    'draw-10': {'seed': 33},
    'draw-11': {'seed': 2, 'set': {'arg0': 11}},
    'draw-12': {'seed': 3, 'set': {'arg0': 5}},
    'draw-13': {'seed': 8, 'set': {'arg0': 10}},
    'draw-14': {'seed': 7},
    'draw-15': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
