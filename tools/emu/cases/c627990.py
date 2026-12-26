"""0x627990 CScreenInventory::DismissPopup, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 46 of the 61
basic blocks of the original.
No set reaches the assertions at 0x6279C8, 0x6279F4, 0x627A58, 0x627A81,
0x627AD1, 0x627B0A, 0x627B7D.
"""
import world

CASE = world.case(0x627990, 579, 'CScreenInventory', 'CScreenInventory::DismissPopup')

SETS = {
    'draw-0': {'seed': 5, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 50,
        'this.m_lPopupStack.n2.data.m_nID': 8,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 4,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-2': {'seed': 8, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-3': {'seed': 11, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data.m_nID': 8,
        'this.m_lPopupStack.n2.data.m_nID': 7,
    }},
    'draw-4': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 4,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-5': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 9,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-6': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 4,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'this.m_lPopupStack.n2.data.m_nID': 10,
    }},
    'draw-7': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 9,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 50,
        'this.m_nNumErrorButtons': 2,
    }},
    'draw-8': {'seed': 12, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 9,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 6,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
