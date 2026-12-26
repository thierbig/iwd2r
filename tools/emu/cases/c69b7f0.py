"""0x69B7F0 CScreenWorldMap::GetTravelTime, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 45 of the 49
basic blocks of the original.
No set reaches the assertion at 0x69B82B. No set reaches 0x69B9F4.
"""
import world

CASE = world.case(0x69B7F0, 625, 'CScreenWorldMap', 'CScreenWorldMap::GetTravelTime')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 16},
    'draw-5': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
