"""0x5852A0 IcewindMisc::sub_5852A0, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x5852A0, 97, None, 'IcewindMisc::sub_5852A0')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 30},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
