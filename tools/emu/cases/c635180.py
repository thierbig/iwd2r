"""0x635180 CUIControlPortraitInventory::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; they reach 7 of the 7
basic blocks of the original.
draw-0, draw-1, draw-2 (search): the inventory screen has a temporary item
(m_pTempItem +0x110): BeginSwap 0x62F100, SwapWithPortrait(m_nID, TRUE) 0x6305B0,
EndSwap 0x62F230, field_666 = 1.
no-item (hand): m_pTempItem is NULL, the arm the search never reached: the base
CUIControlPortraitGeneral::OnLButtonClick 0x635200 gets CPoint(m_nID) (0x6351D2..0x6351EA:
x = LOWORD, y = HIWORD, both as shorts), not the click point; then field_666 = 0.
Until this set ours passed the click point on (DIFF: 0x1,0x7 against 0xffffffff,0xffffffff).
"""


import world

CASE = world.case(0x635180, 125, 'CUIControlPortraitInventory', 'CUIControlPortraitInventory::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-item': {'seed': 0, 'set': {'chitin.m_pEngineInventory.m_pTempItem': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
