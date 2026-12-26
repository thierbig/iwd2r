"""0x67CE40 CScreenStore::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 38 of the 40
basic blocks of the original.
No set reaches the assertion at 0x67CFE5.
"""
import world

CASE = world.case(0x67CE40, 489, 'CScreenStore', 'CScreenStore::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 14,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'this.field_14E6': 1,
        'this.field_14E2': 0,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
        'this.m_bInCancelEngine': 1,
    }},
    'draw-1': {'seed': 5, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'this.field_14E6': 0,
        'this.field_14E2': 0,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
        'this.m_bInCancelEngine': 1,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 14,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'this.field_14E6': 1,
        'this.field_14E2': 0,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
        'this.m_bInCancelEngine': 1,
    }},
    'draw-3': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 14,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'this.field_14E6': 1,
        'this.field_14E2': 0,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
        'this.m_bInCancelEngine': 1,
    }},
    'draw-4': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'this.field_14E6': 1,
        'this.field_14E2': 7,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
        'this.m_bInCancelEngine': 1,
    }},
    'draw-5': {'seed': 7, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 12,
        'this.field_14E6': 0,
        'this.field_14E2': 7,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
        'this.m_bInCancelEngine': 1,
    }},
    'draw-6': {'seed': 21, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 12,
        'this.field_14E6': 1,
        'this.field_14E2': 7,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
        'this.m_bInCancelEngine': 1,
    }},
    'draw-7': {'seed': 6, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'this.field_14E6': 0,
        'this.field_14E2': 1,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
        'this.m_bInCancelEngine': 1,
    }},
    'draw-8': {'seed': 8, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 10,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'this.field_14E6': 0,
        'this.field_14E2': 7,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
        'this.m_bInCancelEngine': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
