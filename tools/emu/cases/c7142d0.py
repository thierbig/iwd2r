"""0x7142D0 CGameSprite::SetSelectedWeaponButton, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x7142D0, 305, 'CGameSprite', 'CGameSprite::SetSelectedWeaponButton', clean=True)

SETS = {
    'draw-0': {'seed': 935, 'set': {'arg0': 3, 'this.m_equipment.m_items[42]': 0}},
    'draw-1': {'seed': 0, 'set': {'arg0': 3, 'this.m_equipment.m_items[42]': 0}},
    'draw-2': {'seed': 0, 'set': {'arg0': 1, 'this.m_equipment.m_items[42]': 0}},
    'draw-3': {'seed': 0, 'set': {'arg0': 4}},
    'draw-4': {'seed': 1, 'set': {'arg0': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
