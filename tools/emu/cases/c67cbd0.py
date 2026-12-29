"""0x67CBD0 CScreenStore::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

12 sets; they reach 54 of the 55 basic blocks of the original.
draw-11 makes the top popup m_nID 13, which is no case of the switch,
so both sides fire the UTIL_ASSERT(FALSE) at 0x67CC64 (InfScreenStore.cpp
line 7642) and end EQUAL(assert).
No set reaches 0x67CC79: it is only the add esp,0x10 / jmp tail behind the
noreturn CUtil::UtilAssert 0x780c00.

Without the fix (0x67CD43 to 0x67CD7C) the sets draw-0, draw-7 differ.
"""
import world

CASE = world.case(0x67CBD0, 623, 'CScreenStore', 'CScreenStore::OnDoneButtonClick')

SETS = {
    'draw-0': {'seed': 9, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'this.field_14E6': 0,
        'this.field_14E2': 1,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-1': {'seed': 14, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 10,
        'this.field_14E6': 1,
        'this.field_14E2': 0,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-2': {'seed': 4, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'this.field_14E6': 1,
        'this.field_14E2': 2,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-3': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 10,
        'this.field_14E6': 1,
        'this.field_14E2': 0,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-4': {'seed': 11, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'this.field_14E6': 0,
        'this.field_14E2': 7,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-5': {'seed': 21, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 12,
        'this.field_14E6': 1,
        'this.field_14E2': 7,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-6': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 12,
        'this.field_14E6': 1,
        'this.field_14E2': 1,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-7': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 12,
        'this.field_14E6': 0,
        'this.field_14E2': 2,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-8': {'seed': 6, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 10,
        'this.field_14E6': 1,
        'this.field_14E2': 1,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-9': {'seed': 13, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'this.field_14E6': 0,
        'this.field_14E2': 7,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-10': {'seed': 15, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 14,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'this.field_14E6': 1,
        'this.field_14E2': 1,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
    'draw-11': {'seed': 31, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 13,
        'this.field_14E6': 0,
        'this.field_14E2': 0,
        'this.m_lStoreItems.count': 3,
        'this.m_lGroupItems.count': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
