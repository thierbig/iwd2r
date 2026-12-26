"""0x722820 CGameSprite::sub_722820, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 67 of the 99
basic blocks of the original.
"""
import world

CASE = world.case(0x722820, 1296, 'CGameSprite', 'CGameSprite::sub_722820', clean=True)

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'Load#0.rows.count': 2,
        'this.m_startTypeAI.m_nRace': 2,
        'this.m_startTypeAI.m_nSubRace': 1,
    }},
    'draw-1': {'seed': 928},
    'draw-2': {'seed': 11, 'set': {'this.m_startTypeAI.m_nSubRace': 1}},
    'draw-3': {'seed': 14, 'set': {'this.m_startTypeAI.m_nRace': 5, 'this.m_startTypeAI.m_nSubRace': 3}},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 14, 'set': {'this.m_startTypeAI.m_nRace': 7}},
    'draw-6': {'seed': 14, 'set': {'this.m_startTypeAI.m_nRace': 3}},
    'draw-7': {'seed': 4, 'set': {'this.m_startTypeAI.m_nRace': 2, 'this.m_startTypeAI.m_nSubRace': 3}},
    'draw-8': {'seed': 0},
    'draw-9': {'seed': 11, 'set': {'this.m_startTypeAI.m_nSubRace': 2}},
    'draw-10': {'seed': 4, 'set': {'Load#0.rows.count': 2}},
    'draw-11': {'seed': 4, 'set': {'Load#0.rows.count': 2, 'this.m_startTypeAI.m_nLocationType': 33}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
