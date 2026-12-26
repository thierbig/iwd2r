"""0x639F40 CScreenKeymaps::SummonPopup, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 29 of the 44
basic blocks of the original.
No set reaches the assertions at 0x639F9A, 0x639FD6, 0x639FF9, 0x63A030,
0x63A0B7, 0x63A0E2. No set reaches 0x639F7B, 0x639FC6, 0x63A045.
"""
import world

CASE = world.case(0x639F40, 446, 'CScreenKeymaps', 'CScreenKeymaps::SummonPopup')

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 14, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 10, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 13, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
