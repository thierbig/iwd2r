"""0x718B30 CGameSprite::ReadyCursor, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x718B30, 395, 'CGameSprite', 'CGameSprite::ReadyCursor')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 13},
    'draw-2': {'seed': 27},
    'draw-3': {'seed': 0, 'set': {'this.m_currentUseButton.m_abilityId.m_targetType': 5}},
    'draw-4': {'seed': 0, 'set': {'this.m_currentUseButton.m_abilityId.m_targetType': 3}},
    'draw-5': {'seed': 2, 'set': {'this.m_currentUseButton.m_abilityId.m_targetType': 2}},
    'draw-6': {'seed': 2, 'set': {'this.m_currentUseButton.m_abilityId.m_targetType': 5}},
    'draw-7': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
