"""0x5A9A30 CInfGame::LoadKey, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x5A9A30, 200, 'CInfGame', 'CInfGame::LoadKey')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 1, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {'arg0': b'CTRL-A'}, 'fix': {}},
    'draw-4': {'seed': 0, 'set': {'arg0': b';'}, 'fix': {}},
    'draw-5': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 2, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
