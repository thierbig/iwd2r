"""0x584FF0 IcewindMisc::IsLiving, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 18 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x584FF0, 120, None, 'IcewindMisc::IsLiving')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
