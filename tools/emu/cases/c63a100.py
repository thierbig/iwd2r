"""0x63A100 CScreenKeymaps::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 29 of the 39
basic blocks of the original.
No set reaches the assertions at 0x63A137, 0x63A19B, 0x63A1DB, 0x63A238. No set
reaches 0x63A279.
"""
import world

CASE = world.case(0x63A100, 381, 'CScreenKeymaps', 'CScreenKeymaps::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-1': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 4,
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 4,
        'this.m_lPopupStack.n2.data.m_nID': 6,
    }},
    'draw-3': {'seed': 6, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 4,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
