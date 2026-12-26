"""0x681690 CUIControlButtonStoreStoreItem::OnRButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 16
basic blocks of the original.
No set reaches the assertions at 0x6816BB, 0x68170A. No set reaches 0x681720,
0x681736.
"""
import world

CASE = world.case(0x681690, 258, 'CUIControlButtonStoreStoreItem', 'CUIControlButtonStoreStoreItem::OnRButtonClick')

SETS = {
    'draw-0': {'seed': 18, 'set': {'this.m_pPanel.m_nID': 2}},
    'draw-1': {'seed': 21, 'set': {'this.m_pPanel.m_nID': 2}},
    'draw-2': {'seed': 29, 'set': {'this.m_pPanel.m_nID': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
