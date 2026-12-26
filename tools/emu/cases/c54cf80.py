"""0x54CF80 CStore::sub_54CF80, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
"""
import world

CASE = world.case(0x54CF80, 85, 'CStore', 'CStore::sub_54CF80')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
