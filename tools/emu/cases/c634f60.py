"""0x634F60 CUIControlButtonInventoryHistoryUse::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; they reach 9 of the 10
basic blocks of the original.
draw-0, draw-1, draw-2 (search): the inventory screen is set (chitin+0x1C68);
OnUseButtonClick 0x629B90 is called on it under the manager lock
(virtual GetManager [edx+0xCC], field_36).
no-inventory (hand): chitin.m_pEngineInventory is NULL; the assert 0x2D9C
(line 11676) fires on both sides (UtilAssert 0x780C00 at 0x634F98).
No set reaches 0x634F9D: the dead `add esp, 10h` behind the assert, which does not return.
"""


import world

CASE = world.case(0x634F60, 159, 'CUIControlButtonInventoryHistoryUse', 'CUIControlButtonInventoryHistoryUse::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-inventory': {'seed': 0, 'set': {'chitin.m_pEngineInventory': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
