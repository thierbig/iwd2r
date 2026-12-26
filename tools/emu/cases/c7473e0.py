"""0x7473E0 CGameSprite::UseItemPoint, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 75 of the 197
basic blocks of the original.
"""
import world

CASE = world.case(0x7473E0, 2939, 'CGameSprite', 'CGameSprite::UseItemPoint', real=('CGameObject::GetPos', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable'), clean=True)

SETS = {
    'draw-0': {'seed': 18},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 1, 'set': {'GetAbility#0.ret.0x24': 3}},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 710},
    'draw-6': {'seed': 1, 'set': {'this.m_animation.m_animation': 0}},
    'draw-7': {'seed': 18, 'set': {'this.m_actionCount': 3}},
    'draw-8': {'seed': 3, 'set': {
        'this.m_equipment.m_items[9]': 0,
        'GetString1#8.ret': 11,
        'CGameAnimationType->GetPersonalSpace#0.ret': 7,
    }},
    'draw-9': {'seed': 3, 'set': {
        'this.m_curItem': None,
        'this.m_equipment.m_items[7]': 0,
        'this.m_equipment.m_items[11]': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
