"""0x654960 CScreenOptions::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 30 of the 35
basic blocks of the original.
No set reaches 0x654A20, 0x654A29 (CScreenOptions::DismissPopup), 0x654A6B.
"""
import world

CASE = world.case(0x654960, 406, 'CScreenOptions', 'CScreenOptions::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_lPopupStack.n2.data.m_nID': 3}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.n2.data.m_nID': 6, 'this.m_lPopupStack.count': 3}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.n2.data.m_nID': 13, 'this.m_bFromMainMenu': 1}},
    'draw-3': {'seed': 2, 'set': {'this.m_lPopupStack.n2.data.m_nID': 6}},
    'draw-4': {'seed': 4, 'set': {'this.m_lPopupStack.n2.data.m_nID': 6}},
    'draw-5': {'seed': 32, 'set': {'this.m_lPopupStack.n2.data.m_nID': 11}},
    'draw-6': {'seed': 12, 'set': {'this.m_lPopupStack.n2.data.m_nID': 11}},
    'draw-7': {'seed': 15, 'set': {'this.m_lPopupStack.n2.data.m_nID': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
