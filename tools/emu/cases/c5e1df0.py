"""0x5E1DF0 CScreenCharacter::DismissPopup, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 26 of the 34
basic blocks of the original.
No set reaches the assertions at 0x5E1E2E, 0x5E1EAF, 0x5E1F0E. No set reaches
0x5E1E0E, 0x5E1E15.
"""
import world

CASE = world.case(0x5E1DF0, 341, 'CScreenCharacter', 'CScreenCharacter::DismissPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 5,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this.m_lPopupStack.n2.data.m_nID': 29,
    }},
    'draw-1': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 4,
        'this.m_lPopupStack.n1.data.m_nID': 9,
        'this.m_lPopupStack.n2.data.m_nID': 24,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 52,
        'this.m_lPopupStack.n1.data.m_nID': 24,
        'this.m_lPopupStack.n2.data.m_nID': 55,
    }},
    'draw-3': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 54,
        'this.m_lPopupStack.n1.data.m_nID': 15,
        'this.m_lPopupStack.n2.data.m_nID': 15,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
