"""0x68C1A0 CScreenWorld::OnMouseMove, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x68C1A0, 175, 'CScreenWorld', 'CScreenWorld::OnMouseMove')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
