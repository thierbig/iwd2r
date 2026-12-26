"""0x750DA0 CGameSprite::Enemy, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x750DA0, 361, 'CGameSprite', 'CGameSprite::Enemy', clean=True)

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_timedEffectList.m_posCurrent': 0,
        'this.m_equipedEffectList.m_posCurrent': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
