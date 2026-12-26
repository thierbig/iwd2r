"""0x447B00 CDerivedStats::sub_447B00, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x447B00, 94, 'CDerivedStats', 'CDerivedStats::sub_447B00', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
