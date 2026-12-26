"""0x447460 CDerivedStats::Unmarshal, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 3
basic blocks of the original.
"""
import world

CASE = world.case(0x447460, 1116, 'CDerivedStats', 'CDerivedStats::Unmarshal', clean=True, plain=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
