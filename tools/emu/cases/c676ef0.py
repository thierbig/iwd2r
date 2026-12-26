"""0x676EF0 CScreenStore::UpdateStoreItems, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 97 of the 114
basic blocks of the original.
"""
import world

CASE = world.case(0x676EF0, 1340, 'CScreenStore', 'CScreenStore::UpdateStoreItems')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 384},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 777},
    'draw-6': {'seed': 10},
    'draw-7': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
