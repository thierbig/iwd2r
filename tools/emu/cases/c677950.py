"""0x677950 CScreenStore::DestroySpellItems, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 5
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x677950, 46, 'CScreenStore', 'CScreenStore::DestroySpellItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
