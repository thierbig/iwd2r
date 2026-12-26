"""0x5BDFE0 CInfGame::sub_5BDFE0, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 96 of the 187
basic blocks of the original.
"""
import world

CASE = world.case(0x5BDFE0, 2112, 'CInfGame', 'CInfGame::sub_5BDFE0', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 4, 'set': {'arg0': 2, 'chitin.m_pObjectGame.m_nCharacters': 3}},
    'draw-1': {'seed': 3, 'set': {'arg0': 6, 'chitin.m_pObjectGame.m_nCharacters': 3}},
    'draw-2': {'seed': 0, 'set': {'arg0': 7, 'chitin.m_pObjectGame.m_nCharacters': 2}},
    'draw-3': {'seed': 4, 'set': {'arg0': 1, 'chitin.m_pObjectGame.m_nCharacters': 3}},
    'draw-4': {'seed': 7, 'set': {'arg0': 4, 'chitin.m_pObjectGame.m_nCharacters': 2}},
    'draw-5': {'seed': 0, 'set': {'arg0': 3, 'chitin.m_pObjectGame.m_nCharacters': 2}},
    'draw-6': {'seed': 3, 'set': {'arg0': 4, 'chitin.m_pObjectGame.m_nCharacters': 3}},
    'draw-7': {'seed': 0, 'set': {
        'arg0': 7,
        'chitin.m_pObjectGame.m_nCharacters': 2,
        'GetAC#0.ret': 6,
        'GetAC#1.ret': 8,
    }},
    'draw-8': {'seed': 0, 'set': {'arg0': 7, 'chitin.m_pObjectGame.m_nCharacters': 2, 'GetAC#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
