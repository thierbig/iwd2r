"""0x4E8DF0 CItem::Unequip, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 49 of the 73
basic blocks of the original.
"""
import world

CASE = world.case(0x4E8DF0, 994, 'CItem', 'CItem::Unequip', clean=True)

SETS = {
    'draw-0': {'seed': 27, 'set': {'sub_4E9250#0.ret': 4}},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 27},
    'draw-5': {'seed': 11},
    'draw-6': {'seed': 8},
    'draw-7': {'seed': 11, 'set': {'Demand#0.ret': 0}},
    'draw-8': {'seed': 18},
    'draw-9': {'seed': 2, 'set': {'arg3': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
