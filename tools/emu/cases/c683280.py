"""0x683280 CUIControlButtonStoreRentRoomRoomSelect::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 12 of the 16
basic blocks of the original.
No set reaches the assertion at 0x683293. No set reaches 0x68332F
(CScreenStore::UpdateMainPanel), 0x683341.
"""
import world

CASE = world.case(0x683280, 198, 'CUIControlButtonStoreRentRoomRoomSelect', 'CUIControlButtonStoreRentRoomRoomSelect::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 25},
    'draw-1': {'seed': 773},
    'draw-2': {'seed': 0, 'set': {'this.m_nID': 5}},
    'draw-3': {'seed': 0, 'set': {'this.m_nID': 4}},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 25, 'set': {'UpdateMainPanel#0.ret': 5}},
    'draw-6': {'seed': 25, 'set': {'this.m_nID': 4, 'UpdateMainPanel#0.ret': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
