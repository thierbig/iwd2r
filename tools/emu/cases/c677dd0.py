"""0x677DD0 CScreenStore::UpdateGroupCost, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x677DD0, 48, 'CScreenStore', 'CScreenStore::UpdateGroupCost')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
