"""0x6709E0 CScreenStore::CScreenStore, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 113 of the 113
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6709E0, 3491, 'CScreenStore', 'CScreenStore::CScreenStore', real=('CKeyInfo::CKeyInfo',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
