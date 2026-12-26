"""0x671830 CScreenStore::~CScreenStore, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 37 of the 37
basic blocks of the original.
Every block is reached.

Without the fix (0x6718AD, DestroyGroupItems(FALSE)) the sets draw-0, draw-1,
draw-2, draw-3, draw-4 differ.
"""
import world

CASE = world.case(0x671830, 482, 'CScreenStore', 'CScreenStore::~CScreenStore')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3, 'set': {'this.m_pStore': 0}},
    'draw-3': {'seed': 39},
    'draw-4': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
