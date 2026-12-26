"""0x627700 CScreenInventory::SummonPopup, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 45 of the 60
basic blocks of the original.
No set reaches the assertions at 0x627741, 0x62776B, 0x6277A8, 0x6277E8,
0x627838, 0x627871, 0x6278EA.
"""
import world

CASE = world.case(0x627700, 580, 'CScreenInventory', 'CScreenInventory::SummonPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 6, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 26, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 686, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-5': {'seed': 29, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-6': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-7': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0, 'this.m_nNumErrorButtons': 46}},
    'draw-8': {'seed': 5, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
