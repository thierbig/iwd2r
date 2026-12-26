"""0x6765D0 CScreenStore::SetTopDrinkItem, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 5
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6765D0, 62, 'CScreenStore', 'CScreenStore::SetTopDrinkItem')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
