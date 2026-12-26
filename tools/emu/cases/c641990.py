"""0x641990 CScreenMap::SummonPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 34 of the 47
basic blocks of the original.
No set reaches the assertions at 0x6419D1, 0x6419FB, 0x641A31, 0x641A66,
0x641B0A, 0x641B3E.
"""
import world

CASE = world.case(0x641990, 457, 'CScreenMap', 'CScreenMap::SummonPopup')

SETS = {
    'draw-0': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 8, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'arg0': 5}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'SetEnabled#1.ret': 3}},
    'draw-5': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1, 'InvalidateRect#0.ret': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
