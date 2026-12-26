"""0x5E0E70 CScreenCharacter::SummonPopup, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 25 of the 34
basic blocks of the original.
No set reaches the assertions at 0x5E0EB7, 0x5E0EE1, 0x5E0F17, 0x5E0F97. No set
reaches 0x5E0E8E.
"""
import world

CASE = world.case(0x5E0E70, 350, 'CScreenCharacter', 'CScreenCharacter::SummonPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 6, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-3': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
