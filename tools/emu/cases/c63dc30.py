"""0x63DC30 CScreenLoad::SummonPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 33 of the 46
basic blocks of the original.
No set reaches the assertions at 0x63DC71, 0x63DC9B, 0x63DCD1, 0x63DD08,
0x63DD9C, 0x63DDC9. No set reaches 0x63DD1D.
"""
import world

CASE = world.case(0x63DC30, 441, 'CScreenLoad', 'CScreenLoad::SummonPopup')

SETS = {
    'draw-0': {'seed': 8, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-5': {'seed': 10, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
