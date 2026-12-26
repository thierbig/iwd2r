"""0x757B40 CGameSprite::Hide, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 104 of the 128
basic blocks of the original. the enemy type and the sight range are asked in the other order; neither changes anything
"""
import world

CASE = world.case(0x757B40, 2300, 'CGameSprite', 'CGameSprite::Hide', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), skip=('CAIObjectType::GetEnemyOf',), clean=True)

SETS = {
    'draw-0': {'seed': 34},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 36},
    'draw-3': {'seed': 18},
    'draw-4': {'seed': 0, 'set': {'this.m_derivedStats.m_disabledButtons[0]': 0}},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
