"""0x719860 CGameSprite::ReadyItem, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 33 of the 34
basic blocks of the original.
"""
import world

CASE = world.case(0x719860, 1074, 'CGameSprite', 'CGameSprite::ReadyItem', clean=True)

SETS = {
    'draw-0': {'seed': 7, 'set': {'arg0': 0, 'this.m_currentUseButton.m_abilityId.m_targetType': 5}},
    'draw-1': {'seed': 7, 'set': {'arg0': 0}},
    'draw-2': {'seed': 7, 'set': {'arg0': 0, 'this.m_currentUseButton.m_abilityId.m_targetType': 6}},
    'draw-3': {'seed': 0, 'set': {'arg0': 1}},
    'draw-4': {'seed': 1, 'set': {'arg0': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
