"""0x62DA20 CUIControlButtonInventorySlot::OnLButtonDblClk, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 25 of the 33
basic blocks of the original.
No set reaches the assertion at 0x62DA89. No set reaches 0x62DB6A, 0x62DB87,
0x62DB96, 0x62DBA9 (CScreenInventory::SummonPopup), 0x62DBB2, 0x62DBBB.
"""
import world

CASE = world.case(0x62DA20, 454, 'CUIControlButtonInventorySlot', 'CUIControlButtonInventorySlot::OnLButtonDblClk')

SETS = {
    'draw-0': {'seed': 3, 'set': {'chitin.m_pEngineInventory.m_bMultiPlayerViewable': 1}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 1, 'set': {
        'this.m_nMouseButtons': 3,
        'chitin.m_pEngineInventory.m_pTempItem.GetItemType()': 58,
    }},
    'draw-6': {'seed': 13},
    'draw-7': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
