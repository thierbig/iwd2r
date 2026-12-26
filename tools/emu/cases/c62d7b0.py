"""0x62D7B0 CUIControlButtonInventorySlot::OnLButtonDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 12 of the 15
basic blocks of the original.
No set reaches the assertion at 0x62D821. No set reaches 0x62D843.
"""
import world

CASE = world.case(0x62D7B0, 218, 'CUIControlButtonInventorySlot', 'CUIControlButtonInventorySlot::OnLButtonDown')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 5, 'set': {'this.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
