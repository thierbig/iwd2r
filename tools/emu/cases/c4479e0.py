"""0x4479E0 CDerivedStats::SetClassLevel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 7 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x4479E0, 142, 'CDerivedStats', 'CDerivedStats::SetClassLevel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
