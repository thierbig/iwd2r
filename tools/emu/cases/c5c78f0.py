"""0x5C78F0 CInfGame::GetWorldMap, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 12 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x5C78F0, 206, 'CInfGame', 'CInfGame::GetWorldMap', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
