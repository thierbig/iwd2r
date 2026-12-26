"""0x746480 CGameSprite::UseItem, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 146 of the 259
basic blocks of the original.
"""
import world

CASE = world.case(0x746480, 3889, 'CGameSprite', 'CGameSprite::UseItem', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), clean=True)

SETS = {
    'draw-0': {'seed': 30, 'set': {'arg0.m_objectType': 49}},
    'draw-1': {'seed': 4, 'set': {
        'arg0.m_objectType': 49,
        'this.m_actionCount': 0,
        'arg0.m_baseStats.m_generalState': 7289,
    }},
    'draw-2': {'seed': 4, 'set': {'arg0.m_objectType': 49, 'arg0.m_baseStats.m_generalState': 7289}},
    'draw-3': {'seed': 5, 'set': {'arg0.m_objectType': 49, 'this.m_curAction.m_specificID': 3}},
    'draw-4': {'seed': 4, 'set': {
        'arg0.m_objectType': 49,
        'this.m_actionCount': 0,
        'GetAbility#0.ret.0x24': 3,
    }},
    'draw-5': {'seed': 4, 'set': {'arg0.m_objectType': 49, 'GetAbility#0.ret': 0, 'this.m_curItem': 0}},
    'draw-6': {'seed': 4, 'set': {'arg0.m_objectType': 49, 'this.m_animation.m_animation': 0}},
    'draw-7': {'seed': 30, 'set': {
        'arg0.m_objectType': 49,
        'this.m_bStartedCasting': 0,
        'GetAbility#0.ret.0x24': 3,
    }},
    'draw-8': {'seed': 5, 'set': {
        'arg0.m_objectType': 49,
        'this.m_actionCount': 18816,
        'arg0.m_animation.m_animation': 0,
    }},
    'draw-9': {'seed': 4, 'set': {'arg0.m_objectType': 49}},
    'draw-10': {'seed': 23, 'set': {'arg0.m_objectType': 49}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
