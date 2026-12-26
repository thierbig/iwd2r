"""0x67CE40 CScreenStore::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 40
basic blocks of the original.
No set reaches 0x67CED3, 0x67CEE6, 0x67CEEA, 0x67CEF2, 0x67CEFE, 0x67CF0D,
0x67CF1D, 0x67CF25, 0x67CF2E, 0x67CF34, 0x67CF36, 0x67CF3A, 0x67CF42, 0x67CF4E
and 11 further blocks.
"""
import world

CASE = world.case(0x67CE40, 489, 'CScreenStore', 'CScreenStore::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lStoreItems.count': 9,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'this.m_lPopupStack.count': 7,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lStoreItems.count': 9,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 21,
        'this.m_lPopupStack.count': 7,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_lStoreItems.count': 9,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'this.m_lPopupStack.count': 9,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_lStoreItems.count': 20,
        'this.m_lPopupStack.n1.data.m_nID': 11,
        'this.m_lPopupStack.n2.data.m_nID': 12,
        'this.m_lPopupStack.count': 9,
    }},
    'draw-4': {'seed': 4, 'set': {
        'this.m_lStoreItems.count': 7,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'this.m_lPopupStack.n2.data.m_nID': 10,
        'this.m_lPopupStack.count': 7,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
