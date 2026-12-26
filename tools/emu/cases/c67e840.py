"""0x67E840 CScreenStore::CancelEngine, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 6
basic blocks of the original.
No set reaches 0x67E84A, 0x67E854, 0x67E85B
(CScreenStore::OnCancelButtonClick), 0x67E862.
"""
import world

CASE = world.case(0x67E840, 45, 'CScreenStore', 'CScreenStore::CancelEngine')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
