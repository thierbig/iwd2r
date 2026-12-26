"""0x54D130 CStore::sub_54D130, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x54D130, 130, 'CStore', 'CStore::sub_54D130')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
