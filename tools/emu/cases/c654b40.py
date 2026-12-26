"""0x654B40 CScreenOptions::SummonPopup, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 36
basic blocks of the original.
No set reaches the assertions at 0x654B81, 0x654BAB, 0x654BE1, 0x654C21,
0x654C71.
"""
import world

CASE = world.case(0x654B40, 358, 'CScreenOptions', 'CScreenOptions::SummonPopup')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 6, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
