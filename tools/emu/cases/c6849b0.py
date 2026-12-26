"""0x6849B0 CScreenStore::GetDefaultMainPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 7 of the 9
basic blocks of the original.
No set reaches 0x6849CB.
"""
import world

CASE = world.case(0x6849B0, 74, 'CScreenStore', 'CScreenStore::GetDefaultMainPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 3, 'set': {'this.m_pStore.m_header.m_nStoreType': 3}},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
