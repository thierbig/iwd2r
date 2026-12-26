"""0x7473E0 CGameSprite::UseItemPoint, in a made-up world (tools/emu/world.py).

18 sets, found by the search in that module; they reach 175 of the 197
basic blocks of the original.
"""
import world

CASE = world.case(0x7473E0, 2939, 'CGameSprite', 'CGameSprite::UseItemPoint', real=('CGameObject::GetPos', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable'), clean=True, range={'CheckUseMagicDevice#\\d+\\.ret$': (0, 1), 'DecodeProjectile#\\d+\\.ret\\.m_projectileType$': (0, 1, 7, 303), '\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 18, 'set': {'this.m_actionCount': 7287, 'GetAbility#0.ret.0x1c': 67174401}},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1, 'set': {
        'GetAbility#0.ret.0x24': 3,
        'GetUsageCount#0.ret': 0,
        'GetAbility#0.ret.0x20': 65564,
    }},
    'draw-3': {'seed': 18, 'set': {'this.m_actionCount': 7287, 'CheckItemUsable#0.ret': 2}},
    'draw-4': {'seed': 18},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 18, 'set': {'this.m_actionCount': 7287}},
    'draw-7': {'seed': 18, 'set': {'GetAbility#0.ret': 0}},
    'draw-8': {'seed': 710},
    'draw-9': {'seed': 1, 'set': {'GetAbility#0.ret.0x24': 3}},
    'draw-10': {'seed': 1, 'set': {'this.m_animation.m_animation': 0}},
    'draw-11': {'seed': 18, 'set': {'this.m_castCounter': 4294967295}},
    'draw-12': {'seed': 3, 'set': {'GetAbility#0.ret': 0}},
    'draw-13': {'seed': 18, 'set': {'this.m_actionCount': 7287, 'GetAbility#0.ret.0x24': 4294901761}},
    'draw-14': {'seed': 18, 'set': {
        'this.m_actionCount': 7287,
        'CheckItemUsable#0.ret': 2,
        'CheckUseMagicDevice#0.ret': 1,
    }},
    'draw-15': {'seed': 18, 'set': {
        'this.m_actionCount': 7287,
        'CheckItemUsable#0.ret': 2,
        'GetMaxEffectSpellLevel#0.ret': 1,
    }},
    'draw-16': {'seed': 3, 'set': {
        'this.m_equipment.m_items[9]': 0,
        'GetString1#8.ret': 11,
        'CGameAnimationType->GetPersonalSpace#0.ret': 7,
    }},
    'draw-17': {'seed': 3, 'set': {
        'this.m_curItem': None,
        'this.m_equipment.m_items[7]': 0,
        'this.m_equipment.m_items[11]': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
