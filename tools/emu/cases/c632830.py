"""0x632830 CUIControlButtonInventoryColorChoice::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets: 4 found by the search, 1 written by hand; together they reach 10 of the 11
basic blocks of the original.
draw-0..3 (search): the inventory screen is set; m_bMultiPlayerViewable (+0x518)
arms: GetColorRange 0x632A70 gives a range (field_11F = range), or not and the id
is 0x23 (field_11F = field_11E, field_11E = 7), each with OnDoneButtonClick 0x6285B0,
or nothing happens (not viewable, or no range and another id).
no-inventory (hand): chitin.m_pEngineInventory is NULL; the assert 0x267A (line 9866)
fires on both sides (UtilAssert 0x780C00 at 0x632854).
No set reaches 0x632859: the dead `add esp, 10h` behind the assert, which does not return.
"""


import world

CASE = world.case(0x632830, 130, 'CUIControlButtonInventoryColorChoice', 'CUIControlButtonInventoryColorChoice::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 608},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 7},
    'no-inventory': {'seed': 0, 'set': {'chitin.m_pEngineInventory': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
