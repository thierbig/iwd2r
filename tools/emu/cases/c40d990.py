"""0x40D990 CAIObjectType::AddClass, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original (draw-13 pins arg0=5 for the fighter arm
40d9d6, or 0x10, the one block the seed draws never picked).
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
    'draw-13': {'seed': 0, 'set': {'arg0': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
