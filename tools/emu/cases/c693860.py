"""0x693860 CScreenWorld::CancelEngine, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 17 of the 18
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x693860, 134, 'CScreenWorld', 'CScreenWorld::CancelEngine')

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 21},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 21, 'set': {'this.field_EA4': 6}},
    'draw-4': {'seed': 21, 'set': {'this.field_EA4': 17}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 0, 'set': {'this.field_EA4': 8}},
    'draw-7': {'seed': 12, 'set': {'this.field_EA4': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
