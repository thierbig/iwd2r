"""0x5C8190 CInfGame::FindItemInStore, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 61 of the 63
basic blocks of the original.
"""
import world

CASE = world.case(0x5C8190, 882, 'CInfGame', 'CInfGame::FindItemInStore', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 36},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 4, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 1}},
    'draw-6': {'seed': 38},
    'draw-7': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
