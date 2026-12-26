"""0x68DE70 CInfGame::GetArea, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 3 of the 4
basic blocks of the original.
"""
import world

CASE = world.case(0x68DE70, 70, 'CInfGame', 'CInfGame::GetArea', ours=('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@F@Z'), self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 11}},
    'draw-1': {'seed': 3, 'set': {'arg0': 12}},
    'draw-2': {'seed': 1, 'set': {'arg0': 5}},
    'draw-3': {'seed': 2, 'set': {'arg0': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
