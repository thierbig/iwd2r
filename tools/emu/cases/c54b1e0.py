"""0x54B1E0 CStore::~CStore, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x54B1E0, 182, 'CStore', 'CStore::~CStore', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0, 'set': {'this.m_pSpells': 0, 'this.m_pDrinks': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_pBuyTypes': 0, 'this.m_pDrinks': 0}},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
