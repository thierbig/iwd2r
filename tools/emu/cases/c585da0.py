"""0x585DA0 IcewindMisc::sub_585DA0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x585DA0, 88, None, 'IcewindMisc::sub_585DA0')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 39},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
