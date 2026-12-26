"""0x5FD670 CScreenConnection::IsDoneButtonClickable, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 73 of the 89
basic blocks of the original.
No set reaches the assertions at 0x5FD723, 0x5FD785, 0x5FD854, 0x5FD8D8,
0x5FD95D, 0x5FDA00. No set reaches 0x5FD9B8, 0x5FD9C7, 0x5FDA73.
"""
import world

CASE = world.case(0x5FD670, 1122, 'CScreenConnection', 'CScreenConnection::IsDoneButtonClickable')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-1': {'seed': 5, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 8}},
    'draw-2': {'seed': 16, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 7}},
    'draw-3': {'seed': 17, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 12}},
    'draw-4': {'seed': 33, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 5}},
    'draw-5': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_nProtocol': 0,
    }},
    'draw-6': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 3}},
    'draw-7': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 11}},
    'draw-8': {'seed': 22, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 3}},
    'draw-9': {'seed': 24, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-10': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
