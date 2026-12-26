"""0x5E9BD0 CScreenCharacter::OnPortraitSmallItemSelect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 27 of the 35
basic blocks of the original.
No set reaches the assertions at 0x5E9BEC, 0x5E9CB0, 0x5E9CD7. No set reaches
0x5E9D42.
"""
import world

CASE = world.case(0x5E9BD0, 430, 'CScreenCharacter', 'CScreenCharacter::OnPortraitSmallItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pPortraits': 0}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
