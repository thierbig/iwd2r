"""0x654CB0 CScreenOptions::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 28 of the 38
basic blocks of the original.
No set reaches the assertions at 0x654CE7, 0x654D13, 0x654D75, 0x654D9E,
0x654DEE.
"""
import world

CASE = world.case(0x654CB0, 369, 'CScreenOptions', 'CScreenOptions::DismissPopup')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 11,
        'this.m_lPopupStack.n1.data.m_nID': 8,
        'this.m_lPopupStack.n2.data.m_nID': 9,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 9,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'this.m_lPopupStack.n2.data.m_nID': 7,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 12,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
