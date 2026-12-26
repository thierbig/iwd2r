"""0x637170 CScreenJournal::DismissPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 32 of the 45
basic blocks of the original.
No set reaches the assertions at 0x6371A7, 0x6371D3, 0x637235, 0x63725E,
0x6372AE, 0x6372E1.
"""
import world

CASE = world.case(0x637170, 448, 'CScreenJournal', 'CScreenJournal::DismissPopup')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-1': {'seed': 5, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 9,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 5,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-4': {'seed': 7, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 9,
        'this.m_lPopupStack.n1.data.m_nID': 9,
        'this.m_lPopupStack.n2.data.m_nID': 7,
    }},
    'draw-5': {'seed': 8, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 8,
        'this.m_lPopupStack.n1.data.m_nID': 50,
        'this.m_lPopupStack.n2.data.m_nID': 8,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
