"""0x5FD670 CScreenConnection::IsDoneButtonClickable, in a made-up world (tools/emu/world.py).

19 sets, found by the search in that module; they reach 82 of the 89
basic blocks of the original.  All six arm asserts are fired by pinning
the PURE lookup this.m_lPopupStack.n0.data.GetControl(0xN) to NULL.
Unreached: 0x5FD6B4 is a dead add-esp tail behind the head UTIL_ASSERT
(noreturn).  0x5FD738, 0x5FD79A, 0x5FD869, 0x5FD8ED, 0x5FD972 and
0x5FDA15 are the second halves of the UTIL_ASSERT call sequences —
execution passes through but no basic block starts there (mid-TB
fall-through never fires UC_HOOK_BLOCK).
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
    # GetControl = 0x4D2CA0 is a PURE control lookup: NULL ret fires each arm's UTIL_ASSERT.
    'assert-5': {'seed': 33, 'set': {
        'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n0.data.GetControl(0x1)': 0,
    }},  # 0x5FD95D line 2657
    'cmp-5': {'seed': 16, 'set': {
        'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_nSessionIndex': -1,
    }},  # sAddress != "" compare 0x5FD9B8/0x5FD9C7
    'assert-6a': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n0.data.GetControl(0x0)': 0,
    }},  # 0x5FD723 line 2615
    'assert-6b': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n0.data.GetControl(0x1)': 0,
    }},  # 0x5FD785 line 2620
    'assert-7': {'seed': 16, 'set': {
        'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n0.data.GetControl(0x2)': 0,
    }},  # 0x5FD854 line 2639
    'assert-8': {'seed': 5, 'set': {
        'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 8,
        'this.m_lPopupStack.n0.data.GetControl(0x5)': 0,
    }},  # 0x5FD8D8 line 2648
    'assert-12': {'seed': 17, 'set': {
        'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n0.data.GetControl(0x1)': 0,
    }},  # 0x5FDA00 line 2670
    # m_nID not in any switch case (exe: dec eax, ja default) -> 0x5FDA73 return FALSE.
    'default-9': {'seed': 5, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
