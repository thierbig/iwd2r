"""0x637170 CScreenJournal::DismissPopup, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 32 of the 45
basic blocks of the original.
No set reaches the assertions at 0x6371A7, 0x6371D3, 0x637235, 0x63725E,
0x6372AE, 0x6372E1.
"""
import world

CASE = world.case(0x637170, 448, 'CScreenJournal', 'CScreenJournal::DismissPopup')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 3, 'set': {'this.m_cUIManager.m_pFocusedControl': 0, 'this.m_lPopupStack.count': 2}},
    'draw-3': {'seed': 3, 'set': {
        'this.m_cUIManager.m_pFocusedControl': 0,
        'CUIControlBase->KillFocus#0.ret': 1,
        'this.m_lPopupStack.count': 2,
    }},
    'draw-4': {'seed': 3, 'set': {
        'this.m_cUIManager.m_pFocusedControl': 0,
        'CUIControlBase->KillFocus#0.ret': 1,
        'this.m_lPopupStack.count': 2,
        'InvalidateRect#0.ret': 1,
        'SetInactiveRender#0.ret': 43,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
