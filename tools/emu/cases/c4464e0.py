"""0x4464E0 CDerivedStats::operator+=, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x4464E0, 1027, 'CDerivedStats', 'CDerivedStats::operator+=', ours=('map', '??YCDerivedStats@@QAEAAV0@ABV0@@Z'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
