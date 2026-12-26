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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
