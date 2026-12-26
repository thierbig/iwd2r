"""0x640A70 CScreenMap::OnKeyDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 43 of the 63
basic blocks of the original.
No set reaches the assertions at 0x640BB8, 0x640BF2. No set reaches 0x640AF4,
0x640AFE, 0x640B03, 0x640B0D, 0x640B14 (CScreenMap::OnCancelButtonClick),
0x640B1B, 0x640B20, 0x640B35, 0x640B3A, 0x640B48, 0x640B53
(CScreenMap::OnDoneButtonClick), 0x640B5A, 0x640B81, 0x640B90 and 2 further
blocks.

Without the fix (commit f65b22356) the sets draw-0, draw-1, draw-2, draw-3,
draw-5, draw-6 differ.
"""
import world

CASE = world.case(0x640A70, 631, 'CScreenMap', 'CScreenMap::OnKeyDown')

SETS = {
    'draw-0': {'seed': 39, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'chitin.m_pObjectGame.m_pKeymap[4]': 3,
    }},
    'draw-1': {'seed': 845, 'set': {'this.m_lPopupStack.n0.data.m_nID': 29, 'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'chitin.m_pObjectGame.m_pKeymap[1]': 1,
    }},
    'draw-3': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'chitin.m_pObjectGame.m_pKeymap[2]': 1,
    }},
    'draw-4': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 29}},
    'draw-5': {'seed': 39, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 6}},
    'draw-6': {'seed': 23, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
