"""0x5C8C30 CInfGame::RemoveItemFromBag, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 101 of the 118
basic blocks of the original.
"""
import world

CASE = world.case(0x5C8C30, 1736, 'CInfGame', 'CInfGame::RemoveItemFromBag', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 244},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 38},
    'draw-6': {'seed': 0},
    'draw-7': {'seed': 35},
    'draw-8': {'seed': 36},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
