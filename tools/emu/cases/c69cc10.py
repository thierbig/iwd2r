"""0x69CC10 CScreenWorldMap::GetAreaRect, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 19 of the 21
basic blocks of the original.
No set reaches the assertion at 0x69CC53.
"""
import world

CASE = world.case(0x69CC10, 526, 'CScreenWorldMap', 'CScreenWorldMap::GetAreaRect')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
