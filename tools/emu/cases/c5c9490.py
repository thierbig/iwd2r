"""0x5C9490 CInfGame::ResetMultiPlayerPermissions, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 30
basic blocks of the original.
"""
import world

CASE = world.case(0x5C9490, 645, 'CInfGame', 'CInfGame::ResetMultiPlayerPermissions', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 25},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
