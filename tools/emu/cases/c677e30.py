"""0x677E30 CScreenStore::UpdateSpellCost, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x677E30, 48, 'CScreenStore', 'CScreenStore::UpdateSpellCost')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 10},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
