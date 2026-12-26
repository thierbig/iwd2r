"""0x5C9720 CInfGame::GetNumberOfItemsInBag, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 53 of the 66
basic blocks of the original.
"""
import world

CASE = world.case(0x5C9720, 920, 'CInfGame', 'CInfGame::GetNumberOfItemsInBag', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 36},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 38},
    'draw-5': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
