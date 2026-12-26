"""0x641BA0 CScreenMap::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 27 of the 35
basic blocks of the original.
No set reaches the assertions at 0x641BD7, 0x641C49, 0x641CA6, 0x641CD7.
"""
import world

CASE = world.case(0x641BA0, 339, 'CScreenMap', 'CScreenMap::DismissPopup')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 6,
        'this.m_lPopupStack.n2.data.m_nID': 50,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-2': {'seed': 4, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-3': {'seed': 6, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data.m_nID': 6,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
