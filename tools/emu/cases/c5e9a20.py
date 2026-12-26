"""0x5E9A20 CScreenCharacter::OnPortraitLargeItemSelect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 27 of the 35
basic blocks of the original.
No set reaches the assertions at 0x5E9A3C, 0x5E9B00, 0x5E9B27. No set reaches
0x5E9B92.
"""
import world

CASE = world.case(0x5E9A20, 430, 'CScreenCharacter', 'CScreenCharacter::OnPortraitLargeItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pPortraits': 0}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
