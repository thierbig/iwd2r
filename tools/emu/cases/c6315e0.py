"""0x6315E0 CUIControlButtonInventoryWeaponSet::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets: 3 found by the search, 3 written by hand; they reach 7 of the 8
basic blocks of the original; no set reaches 0x631608, the add esp,0x10 behind
the assertion, which does not return.
draw-0, draw-1, draw-2 (search): ids 110, 111, 109; m_bMultiPlayerViewable (+0x518)
is set, so BeginSwap 0x62F100, SwapWithWeaponSet 0x6312D0, EndSwap 0x62F230.
no-inventory (hand): chitin.m_pEngineInventory is NULL; the assert 0x242E (line 9262)
fires on both sides (UtilAssert 0x780C00 at 0x631603).
id-below (hand): id 100: the exe subtracts 109 in the low byte only (sub cl, 0x6D at
0x631620) and pushes 0xF7; the callee takes a BYTE (mov al,[esp+4] at 0x6312D0).
While ours declared the parameter UINT it pushed 0xFFFFFFF7 (DIFF).
id-high (hand): id 365: both push 0x100 (the exe keeps the high byte of m_nID).
"""


import world

CASE = world.case(0x6315E0, 87, 'CUIControlButtonInventoryWeaponSet', 'CUIControlButtonInventoryWeaponSet::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_nID': 110}},
    'draw-1': {'seed': 4, 'set': {'this.m_nID': 111}},
    'draw-2': {'seed': 5, 'set': {'this.m_nID': 109}},
    'no-inventory': {'seed': 0, 'set': {'chitin.m_pEngineInventory': 0}},
    'id-below': {'seed': 0, 'set': {'this.m_nID': 100, 'chitin.m_pEngineInventory.m_bMultiPlayerViewable': 1}},
    'id-high': {'seed': 0, 'set': {'this.m_nID': 365, 'chitin.m_pEngineInventory.m_bMultiPlayerViewable': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
