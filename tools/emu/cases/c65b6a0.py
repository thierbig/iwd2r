"""0x65B6A0 CScreenSave::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 45 of the 55
basic blocks of the original.
No set reaches the assertions at 0x65B75E, 0x65B795. No set reaches 0x65B72D,
0x65B7FA, 0x65B856, 0x65B860 (CScreenSave::SummonPopup), 0x65B873.
"""
import world

CASE = world.case(0x65B6A0, 630, 'CScreenSave', 'CScreenSave::OnDoneButtonClick')

SETS = {
    'draw-0': {'seed': 26, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'chitin.cVideo.m_bIs3dAccelerated': 0,
    }},
    'draw-1': {'seed': 5, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 3}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 2}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 1}},
    'draw-4': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 1}},
    'draw-5': {'seed': 10, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
