"""0x5A9680 CInfGame::ProgressBarCallback, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original.
"""
import world

CASE = world.case(0x5A9680, 246, 'CInfGame', 'CInfGame::ProgressBarCallback', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
