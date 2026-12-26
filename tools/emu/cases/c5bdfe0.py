"""0x5BDFE0 CInfGame::sub_5BDFE0, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 135 of the 187
basic blocks of the original.
"""
import world

CASE = world.case(0x5BDFE0, 2112, 'CInfGame', 'CInfGame::sub_5BDFE0', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), self='chitin.m_pObjectGame', clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 21, 'set': {'GetClassMaskLevel#0.ret': 2336}},
    'draw-1': {'seed': 4, 'set': {
        'arg0': 2,
        'GetShare#1.ret': 0,
        'GetShare#0.out2.m_derivedStats.m_nLevel': 1,
        'GetClassMaskLevel#0.ret': 4294967295,
    }},
    'draw-2': {'seed': 13, 'set': {
        'arg0': 5,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'GetShare#1.ret': 0,
        'GetShare#1.out2.m_typeAI.m_nGender': 1,
        'GetShare#1.out2.m_derivedStats.m_nLevel': 0,
    }},
    'draw-3': {'seed': 3, 'set': {'arg0': 6, 'chitin.m_pObjectGame.m_nCharacters': 3}},
    'draw-4': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_nCharacters': 2}},
    'draw-5': {'seed': 7, 'set': {'arg0': 4}},
    'draw-6': {'seed': 0, 'set': {'arg0': 3, 'chitin.m_pObjectGame.m_nCharacters': 2}},
    'draw-7': {'seed': 13, 'set': {
        'arg0': 5,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'GetShare#1.ret': 0,
        'GetShare#1.out2.m_typeAI.m_nGender': 1,
    }},
    'draw-8': {'seed': 13, 'set': {'arg0': 5, 'chitin.m_pObjectGame.m_nCharacters': 1, 'GetShare#1.ret': 0}},
    'draw-9': {'seed': 3, 'set': {'arg0': 4, 'chitin.m_pObjectGame.m_nCharacters': 3}},
    'draw-10': {'seed': 0, 'set': {
        'arg0': 3,
        'chitin.m_pObjectGame.m_nCharacters': 2,
        'GetShare#0.out2.m_derivedStats.m_generalState': 2048,
    }},
    'draw-11': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_nCharacters': 2, 'GetShare#0.ret': 5}},
    'draw-12': {'seed': 13, 'set': {
        'arg0': 5,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'GetShare#1.ret': 0,
        'GetShare#1.out2.m_derivedStats.m_generalState': 2048,
    }},
    'draw-13': {'seed': 21},
    'draw-14': {'seed': 23},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
