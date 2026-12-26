"""0x693520 CScreenWorld::StartRestMultiplayerHost, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 19
basic blocks of the original.
No set reaches 0x6935A4, 0x6935B6, 0x6935DA.
"""
import world

CASE = world.case(0x693520, 348, 'CScreenWorld', 'CScreenWorld::StartRestMultiplayerHost', real=('CInfGame::GetNumCharacters',))

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_nCharacters': 6}},
    'draw-1': {'seed': 1, 'set': {'chitin.m_pObjectGame.m_nCharacters': 6}},
    'draw-2': {'seed': 4, 'set': {'chitin.m_pObjectGame.m_nCharacters': 0}},
    'draw-3': {'seed': 12, 'set': {'chitin.m_pObjectGame.m_nCharacters': 6}},
    'draw-4': {'seed': 14, 'set': {'chitin.m_pObjectGame.m_nCharacters': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
