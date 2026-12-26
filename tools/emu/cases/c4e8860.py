"""0x4E8860 CItem::Equip, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 82 of the 124
basic blocks of the original.
"""
import world

CASE = world.case(0x4E8860, 1396, 'CItem', 'CItem::Equip', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0, 'set': {'sub_4E9250#0.ret': 4, 'arg1': 44}},
    'draw-2': {'seed': 0, 'set': {'sub_4E9250#0.ret': 4, 'arg1': 47}},
    'draw-3': {'seed': 0, 'set': {
        'sub_4E9250#0.ret': 4,
        'arg1': 44,
        'arg0.m_equipment.m_selectedWeaponAbility': 1,
    }},
    'draw-4': {'seed': 11},
    'draw-5': {'seed': 15},
    'draw-6': {'seed': 27},
    'draw-7': {'seed': 0, 'set': {'sub_4E9250#0.ret': 4}},
    'draw-8': {'seed': 1, 'set': {'sub_4E9250#0.ret': 45, 'DecodeEffect#1.ret.m_durationType': 2}},
    'draw-9': {'seed': 0, 'set': {'Demand#0.ret': 0}},
    'draw-10': {'seed': 0, 'set': {'this.pRes': 0}},
    'draw-11': {'seed': 0, 'set': {'sub_4E9250#0.ret': 4, 'arg1': 44, 'Demand#1.ret': 0}},
    'draw-12': {'seed': 26},
    'draw-13': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
