"""0x695650 CScreenWorld::sub_695650, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 15
basic blocks of the original.
No set reaches the assertions at 0x695665, 0x6956B7.
"""
import world

CASE = world.case(0x695650, 153, 'CScreenWorld', 'CScreenWorld::sub_695650')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
