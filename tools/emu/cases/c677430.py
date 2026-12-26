"""0x677430 CScreenStore::DestroyStoreItems, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x677430, 109, 'CScreenStore', 'CScreenStore::DestroyStoreItems')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
