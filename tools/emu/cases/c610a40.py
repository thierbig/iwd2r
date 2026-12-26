"""0x610A40 CScreenCreateChar::OnPortraitSmallItemSelect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 30
basic blocks of the original.
No set reaches the assertions at 0x610AD5, 0x610AFC. No set reaches 0x610A4B
(CGameObjectArray::GetDeny), 0x610B68.
"""
import world

CASE = world.case(0x610A40, 355, 'CScreenCreateChar', 'CScreenCreateChar::OnPortraitSmallItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pPortraits': 0}},
    'draw-3': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
