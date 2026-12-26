"""0x636EC0 CScreenJournal::SummonPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 38 of the 57
basic blocks of the original.
No set reaches the assertions at 0x636EFF, 0x636F29, 0x636F61, 0x636F97,
0x636FBE, 0x63702D, 0x63707D, 0x6370B1, 0x6370E5.
"""
import world

CASE = world.case(0x636EC0, 577, 'CScreenJournal', 'CScreenJournal::SummonPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 5, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 29, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-5': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'ResetErrorPanel#0.ret': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
