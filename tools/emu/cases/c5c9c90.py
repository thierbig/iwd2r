"""0x5C9C90 CInfGame::ChangeStoreMarkup, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 37 of the 47
basic blocks of the original.
"""
import world

CASE = world.case(0x5C9C90, 823, 'CInfGame', 'CInfGame::ChangeStoreMarkup', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 5, 'set': {'GetServerStore#0.ret': 0}},
    'draw-5': {'seed': 18},
    'draw-6': {'seed': 19},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
