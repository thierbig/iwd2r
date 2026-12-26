"""0x66FB60 CScreenStart::SummonPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 31 of the 41
basic blocks of the original.
No set reaches the assertions at 0x66FBA1, 0x66FBCB, 0x66FC01, 0x66FC38,
0x66FCBC. No set reaches 0x66FC4D.
"""
import world

CASE = world.case(0x66FB60, 385, 'CScreenStart', 'CScreenStart::SummonPopup')

SETS = {
    'draw-0': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 8, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-5': {'seed': 10, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
