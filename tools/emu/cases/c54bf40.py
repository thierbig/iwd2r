"""0x54BF40 CStore::GetItemBuyValue, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 22 of the 22
basic blocks of the original.
"""
import world

CASE = world.case(0x54BF40, 224, 'CStore', 'CStore::GetItemBuyValue')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 703},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
