"""0x676D10 CScreenStore::DestroyGroupItems, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x676D10, 111, 'CScreenStore', 'CScreenStore::DestroyGroupItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
