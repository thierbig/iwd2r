"""0x691C70 CScreenWorld::GetNewViewSize, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 6
basic blocks of the original.
No set reaches 0x691CE2.
"""
import world

CASE = world.case(0x691C70, 159, 'CScreenWorld', 'CScreenWorld::GetNewViewSize')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
