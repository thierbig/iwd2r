"""0x69CE20 CScreenWorldMap::FindAreaHit, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 17 of the 20
basic blocks of the original.
No set reaches the assertion at 0x69CE53. No set reaches 0x69CF54.
"""
import world

CASE = world.case(0x69CE20, 354, 'CScreenWorldMap', 'CScreenWorldMap::FindAreaHit')

SETS = {
    'draw-0': {'seed': 22},
    'draw-1': {'seed': 38},
    'draw-2': {'seed': 29},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
