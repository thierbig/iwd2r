"""0x5BD530 CInfGame::ClearCharacterSlot, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 22 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x5BD530, 284, 'CInfGame', 'CInfGame::ClearCharacterSlot', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 18},
    'draw-4': {'seed': 37},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
