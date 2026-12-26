"""0x4AA6D0 CGameEffectDamage::sub_4AA6D0, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 99 of the 146
basic blocks of the original.
"""
import world

CASE = world.case(0x4AA6D0, 2500, 'CGameEffectDamage', 'CGameEffectDamage::sub_4AA6D0', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_effectAmount': 5,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 1,
        'this.m_sourceID': 7,
    }},
    'draw-1': {'seed': 19, 'set': {
        'this.m_effectAmount': 5,
        'arg1': 0,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 11,
        'this.m_sourceID': -1,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.m_effectAmount': 0,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 3,
        'arg0.m_baseStats.m_colors[2]': 1,
        'this.m_sourceID': 7,
    }},
    'draw-3': {'seed': 11, 'set': {
        'this.m_effectAmount': 9,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 3,
        'this.m_sourceID': 1,
    }},
    'draw-4': {'seed': 14, 'set': {
        'this.m_effectAmount': 5,
        'arg1': 0,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 4,
        'this.m_sourceID': 7,
    }},
    'draw-5': {'seed': 3, 'set': {
        'this.m_effectAmount': 9,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 0,
        'arg0.m_baseStats.m_colors[2]': 11,
        'this.m_sourceID': 7,
    }},
    'draw-6': {'seed': 9, 'set': {
        'this.m_effectAmount': 9,
        'arg1': 0,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 2,
        'this.m_sourceID': 7,
    }},
    'draw-7': {'seed': 18, 'set': {
        'this.m_effectAmount': 5,
        'arg1': -3,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 2,
        'arg0.m_baseStats.m_colors[2]': 5,
        'this.m_sourceID': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
