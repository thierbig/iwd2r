"""0x75E150 CGameSprite::EquipRanged, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 43 of the 43
basic blocks of the original.
"""
import world

CASE = world.case(0x75E150, 475, 'CGameSprite', 'CGameSprite::EquipRanged', pure=('CItem::GetAbility',))

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_equipment.m_items[42]': 0}},
    'draw-1': {'seed': 13, 'set': {
        'this.m_equipment.m_items[42]': 0,
        'this.m_equipment.m_items[13].GetAbility(0x0).0x0': 2,
    }},
    'draw-2': {'seed': 13, 'set': {'this.m_equipment.m_items[42]': 0}},
    'draw-3': {'seed': 13, 'set': {
        'this.m_equipment.m_items[42]': 0,
        'this.m_equipment.m_items[0].GetAbility(0x1).0x0': 2,
    }},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 1},
    'draw-6': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
