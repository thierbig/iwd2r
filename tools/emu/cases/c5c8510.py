"""0x5C8510 CInfGame::TakeItemFromStore, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 94 of the 118
basic blocks of the original.
"""
import world

CASE = world.case(0x5C8510, 1811, 'CInfGame', 'CInfGame::TakeItemFromStore', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 35},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4, 'set': {'arg2': 18569}},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 35, 'set': {'GetItemNumInStock#0.ret': 0}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 2},
    'draw-8': {'seed': 35, 'set': {'GetServerStore#0.ret': 0}},
    'draw-9': {'seed': 38},
    'draw-10': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
