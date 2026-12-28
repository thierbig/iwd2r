"""0x633840 CUIControlButtonInventoryRequesterCancel::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; they reach 4 of the 5
basic blocks of the original.
draw-0, draw-1, draw-2 (search): the inventory screen is set (chitin+0x1C68);
OnCancelButtonClick 0x628D20 is called on it.
no-inventory (hand): chitin.m_pEngineInventory is NULL; the assert 0x295D
(line 10589) fires on both sides (UtilAssert 0x780C00 at 0x633860).
No set reaches 0x633865: the dead `add esp, 10h` behind the assert, which does not return.
"""


import world

CASE = world.case(0x633840, 51, 'CUIControlButtonInventoryRequesterCancel', 'CUIControlButtonInventoryRequesterCancel::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-inventory': {'seed': 0, 'set': {'chitin.m_pEngineInventory': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
