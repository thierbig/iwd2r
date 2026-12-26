"""0x54CCB0 CStore::InvalidateStore, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 57
basic blocks of the original.
"""
import world

CASE = world.case(0x54CCB0, 712, None, 'CStore::InvalidateStore', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
