"""0x719CA0 CGameSprite::ReadyOffInternalList, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 33 of the 34
basic blocks of the original.
"""
import world

CASE = world.case(0x719CA0, 1081, 'CGameSprite', 'CGameSprite::ReadyOffInternalList')

SETS = {
    'draw-0': {'seed': 369},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 369, 'set': {'this.m_currentUseButton.m_abilityId.m_targetType': 6}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
