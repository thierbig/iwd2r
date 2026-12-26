"""0x676300 CScreenStore::UpdateBuyDrinksPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 32 of the 38
basic blocks of the original.
"""
import world

CASE = world.case(0x676300, 649, 'CScreenStore', 'CScreenStore::UpdateBuyDrinksPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 367},
    'draw-2': {'seed': 656},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
