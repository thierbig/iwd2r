"""0x40D990 CAIObjectType::AddClass, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x40D990, 111, 'CAIObjectType', 'CAIObjectType::AddClass', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 6},
    'draw-6': {'seed': 8},
    'draw-7': {'seed': 14},
    'draw-8': {'seed': 26},
    'draw-9': {'seed': 14, 'set': {'arg0': 8}},
    'draw-10': {'seed': 0, 'set': {'arg0': 3}},
    'draw-11': {'seed': 2},
    'draw-12': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
