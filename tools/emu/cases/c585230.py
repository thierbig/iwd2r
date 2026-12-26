"""0x585230 IcewindMisc::sub_585230, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x585230, 97, None, 'IcewindMisc::sub_585230')

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 757},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
