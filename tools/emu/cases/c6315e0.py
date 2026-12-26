"""0x6315E0 CUIControlButtonInventoryWeaponSet::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.
No set reaches the assertion at 0x6315F3.
"""
import world

CASE = world.case(0x6315E0, 87, 'CUIControlButtonInventoryWeaponSet', 'CUIControlButtonInventoryWeaponSet::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 110}},
    'draw-1': {'seed': 4, 'set': {'this.m_nID': 111}},
    'draw-2': {'seed': 5, 'set': {'this.m_nID': 109}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
