"""0x6984F0 CScreenWorld::OnRestButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 20 of the 22
basic blocks of the original.
No set reaches the assertion at 0x698549.
"""
import world

CASE = world.case(0x6984F0, 419, 'CScreenWorld', 'CScreenWorld::OnRestButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
