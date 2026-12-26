"""0x695570 CScreenWorld::sub_695570, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 17 of the 21
basic blocks of the original.
No set reaches the assertions at 0x695588, 0x6955DA.
"""
import world

CASE = world.case(0x695570, 211, 'CScreenWorld', 'CScreenWorld::sub_695570')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
