"""0x5C1160 CInfGame::RestParty, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 29 of the 36
basic blocks of the original.
"""
import world

CASE = world.case(0x5C1160, 494, 'CInfGame', 'CInfGame::RestParty', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 5, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 5,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
    'draw-1': {'seed': 0, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 5,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 0,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
    }},
    'draw-3': {'seed': 987, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 5,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
    'draw-4': {'seed': 15, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
    }},
    'draw-5': {'seed': 34, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
