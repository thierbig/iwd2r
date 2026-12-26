"""0x447430 CDerivedStats::Marshal, in a made-up world (tools/emu/world.py).

Four draws of the stats; the function has one block, a copy of 0x188 bytes.
"""
import world

CASE = world.case(0x447430, 47, 'CDerivedStats', 'CDerivedStats::Marshal', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
