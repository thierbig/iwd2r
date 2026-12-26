"""0x5C79C0 CInfGame::sub_5C79C0, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 12 of the 15
basic blocks of the original.
"""
import world

CASE = world.case(0x5C79C0, 249, 'CInfGame', 'CInfGame::sub_5C79C0', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
