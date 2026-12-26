"""0x746480 CGameSprite::UseItem, in a made-up world (tools/emu/world.py).

21 sets, found by the search in that module; they reach 240 of the 259
basic blocks of the original.
"""
import world

CASE = world.case(0x746480, 3889, 'CGameSprite', 'CGameSprite::UseItem', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), clean=True, range={'CheckUseMagicDevice#\\d+\\.ret$': (0, 1), 'DecodeProjectile#\\d+\\.ret\\.m_projectileType$': (0, 1, 7, 303), '\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'arg0.m_objectType': 49,
        'arg0.m_baseStats.m_generalState': 7289,
        'this.m_castCounter': 2,
        'GetAbility#1.ret.0x1c': 4587521,
        'this.m_derivedStats.m_spellStates.0x0': 1048576,
    }},
    'draw-1': {'seed': 4, 'set': {
        'arg0.m_objectType': 49,
        'this.m_actionCount': 0,
        'GetAbility#0.ret.0x24': 3,
    }},
    'draw-2': {'seed': 30, 'set': {
        'arg0.m_objectType': 49,
        'GetAbility#0.ret.0x24': 3,
        'GetAbility#0.ret.0x20': 65541,
    }},
    'draw-3': {'seed': 30, 'set': {
        'arg0.m_objectType': 49,
        'CheckItemUsable#0.ret': 2,
        'CheckUseMagicDevice#0.ret': 0,
    }},
    'draw-4': {'seed': 30, 'set': {'arg0.m_objectType': 49, 'this.field_7118': 0}},
    'draw-5': {'seed': 30, 'set': {'arg0.m_objectType': 49, 'Demand#1.ret': 0, 'GetAbility#1.ret': 0}},
    'draw-6': {'seed': 5, 'set': {'arg0.m_objectType': 49, 'this.m_curAction.m_specificID': 3}},
    'draw-7': {'seed': 4, 'set': {
        'arg0.m_objectType': 49,
        'arg0.m_baseStats.m_generalState': 7289,
        'this.m_castCounter': 2,
        'GetAbility#1.ret.0x20': 65537,
        'GetCharacterPortraitNum#0.ret': 7288,
    }},
    'draw-8': {'seed': 4, 'set': {
        'arg0.m_objectType': 49,
        'this.m_actionCount': 0,
        'arg0.m_baseStats.m_generalState': 7289,
    }},
    'draw-9': {'seed': 4, 'set': {
        'arg0.m_objectType': 49,
        'arg0.m_baseStats.m_generalState': 7289,
        'this.m_castCounter': 2,
        'GetAbility#1.ret.0x1c': 4587521,
        'GetAbilityEffect#59.ret.m_targetType': 2,
        'GetAbilityEffect#45.ret.m_targetType': 4,
    }},
    'draw-10': {'seed': 30, 'set': {
        'arg0.m_objectType': 49,
        'CheckItemUsable#0.ret': 2,
        'CheckUseMagicDevice#0.ret': 0,
        'GetMaxEffectSpellLevel#0.ret': 0,
    }},
    'draw-11': {'seed': 4, 'set': {'arg0.m_objectType': 49, 'this.m_animation.m_animation': 0}},
    'draw-12': {'seed': 4, 'set': {'arg0.m_objectType': 49, 'GetAbility#0.ret': 0, 'this.m_curItem': 0}},
    'draw-13': {'seed': 5, 'set': {
        'arg0.m_objectType': 49,
        'this.m_actionCount': 18816,
        'arg0.m_animation.m_animation': 0,
    }},
    'draw-14': {'seed': 30, 'set': {
        'arg0.m_objectType': 49,
        'AddMessage#0.ret': 305,
        'CheckItemUsable#0.ret': 2,
    }},
    'draw-15': {'seed': 30, 'set': {
        'arg0.m_objectType': 49,
        'GetAbility#0.ret.0x24': 303,
        'this.field_7118': 0,
        'GetDirection#0.ret': 18816,
    }},
    'draw-16': {'seed': 30, 'set': {'arg0.m_objectType': 49, 'this.m_pos.4': 64516}},
    'draw-17': {'seed': 4, 'set': {
        'arg0.m_objectType': 49,
        'this.m_actionCount': 0,
        'arg0.m_baseStats.m_generalState': 7289,
        'this.m_castCounter': 65536,
    }},
    'draw-18': {'seed': 4, 'set': {
        'arg0.m_objectType': 49,
        'arg0.m_baseStats.m_generalState': 7289,
        'this.m_castCounter': 2,
        'GetAbility#1.ret.0x1c': 4587521,
        'this.m_curItem.GetItemType()': 9,
    }},
    'draw-19': {'seed': 4, 'set': {'arg0.m_objectType': 49, 'arg0.m_baseStats.m_generalState': 7289}},
    'draw-20': {'seed': 30, 'set': {'arg0.m_objectType': 49}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
