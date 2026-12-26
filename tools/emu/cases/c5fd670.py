"""0x5FD670 CScreenConnection::IsDoneButtonClickable, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 64 of the 89
basic blocks of the original.
No set reaches the assertions at 0x5FD723, 0x5FD785, 0x5FD854, 0x5FD8D8,
0x5FD95D, 0x5FDA00. No set reaches 0x5FD83B, 0x5FD9B8, 0x5FD9C7, 0x5FD9F1
(CUIPanel::GetControl), 0x5FD9FA, 0x5FDA18, 0x5FDA24, 0x5FDA33, 0x5FDA40,
0x5FDA49, 0x5FDA52, 0x5FDA61.
"""
import world

CASE = world.case(0x5FD670, 1122, 'CScreenConnection', 'CScreenConnection::IsDoneButtonClickable')

SETS = {
    'draw-0': {'seed': 158, 'set': {'this.m_lPopupStack.n2.data.m_nID': 8, 'this.m_nProtocol': 4294967295}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.n2.data.m_nID': 7}},
    'draw-2': {'seed': 3, 'set': {'this.m_lPopupStack.n2.data.m_nID': 14}},
    'draw-3': {'seed': 460, 'set': {'this.m_lPopupStack.n2.data.m_nID': 5}},
    'draw-4': {'seed': 158, 'set': {'this.m_lPopupStack.n2.data.m_nID': 8}},
    'draw-5': {'seed': 2, 'set': {'this.m_lPopupStack.n2.data.m_nID': 24}},
    'draw-6': {'seed': 9, 'set': {'this.m_lPopupStack.n2.data.m_nID': 6}},
    'draw-7': {'seed': 0, 'set': {'this.m_lPopupStack.n2.data.m_nID': 23, 'this.m_lPopupStack.count': 1}},
    'draw-8': {'seed': 11, 'set': {'this.m_lPopupStack.n2.data.m_nID': 8}},
    'draw-9': {'seed': 21, 'set': {'this.m_lPopupStack.n2.data.m_nID': 22}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
