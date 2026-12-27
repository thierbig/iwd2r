"""0x7187E0 CGameSprite::GetLauncherSlot, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 37 of the 45
basic blocks of the original.
"""
import world

CASE = world.case(0x7187E0, 396, 'CGameSprite', 'CGameSprite::GetLauncherSlot')

SETS = {
    'draw-0': {'seed': 25},
    'draw-1': {'seed': 25, 'set': {'GetAbility#0.ret.0x10': 2}},
    'draw-2': {'seed': 25, 'set': {'GetAbility#0.ret.0x10': 3}},
    'draw-3': {'seed': 25, 'set': {'this.m_equipment.m_items[49]': None}},
    'draw-4': {'seed': 25, 'set': {
        'this.m_equipment.m_items[47]': 0,
        'this.m_equipment.m_items[50]': None,
        'arg0': 2,
    }},
    # The direct-hit arms: every quiver slot answers the launcherType's
    # wanted type (CItem::GetItemType is a PURE lookup, so the pin names the
    # question), items[2*m_nWeaponSet+43] holds under seed 25, so each arm
    # Releases and returns 2*m_nWeaponSet+43 (exe 0x71884b/0x7188b4/0x718919).
    'direct-1': {'seed': 25, 'set': {
        'GetAbility#0.ret.0x10': 1,
        **{f'this.m_equipment.m_items[{i}].GetItemType()': 15 for i in range(43, 51)},
    }},
    'direct-2': {'seed': 25, 'set': {
        'GetAbility#0.ret.0x10': 2,
        **{f'this.m_equipment.m_items[{i}].GetItemType()': 27 for i in range(43, 51)},
    }},
    'direct-3': {'seed': 25, 'set': {
        'GetAbility#0.ret.0x10': 3,
        **{f'this.m_equipment.m_items[{i}].GetItemType()': 18 for i in range(43, 51)},
    }},
    # Loop-found arm: the direct slot (2*m_nWeaponSet+43 is always odd)
    # answers a wrong type, the even slots answer the wanted one, so the
    # index-0..7 loop hits at 43+1 (exe 0x71895c).
    'loop-3': {'seed': 25, 'set': {
        'GetAbility#0.ret.0x10': 3,
        **{f'this.m_equipment.m_items[{i}].GetItemType()': (18 if i % 2 == 0 else 0) for i in range(43, 51)},
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
