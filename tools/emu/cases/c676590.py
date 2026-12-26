"""0x676590 CScreenStore::SetTopSpellItem, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 5
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x676590, 56, 'CScreenStore', 'CScreenStore::SetTopSpellItem')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
