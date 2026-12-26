"""0x673170 CScreenStore::DismissPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 32 of the 38
basic blocks of the original.
No set reaches the assertions at 0x6731A8, 0x673215, 0x673272.
"""
import world

CASE = world.case(0x673170, 369, 'CScreenStore', 'CScreenStore::DismissPopup')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 11,
        'this.m_lPopupStack.n2.data.m_nID': 12,
    }},
    'draw-2': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 10,
    }},
    'draw-3': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-4': {'seed': 7, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 12,
    }},
    'draw-5': {'seed': 21, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 11,
        'this.m_lPopupStack.n2.data.m_nID': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
