"""0x7670D0 CMarker::SetType, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 8 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x7670D0, 94, 'CMarker', 'CMarker::SetType')

SETS = {
    'draw-0': {'seed': 10},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
