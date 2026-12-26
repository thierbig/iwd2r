"""0x5A9B00 CInfGame::SetKey, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x5A9B00, 146, 'CInfGame', 'CInfGame::SetKey', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
