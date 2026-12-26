"""0x6108D0 CScreenCreateChar::OnPortraitLargeItemSelect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 30
basic blocks of the original.
No set reaches the assertions at 0x610965, 0x61098C. No set reaches 0x6108DB
(CGameObjectArray::GetDeny), 0x6109F8.
"""
import world

CASE = world.case(0x6108D0, 355, 'CScreenCreateChar', 'CScreenCreateChar::OnPortraitLargeItemSelect')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pPortraits': 0}},
    'draw-3': {'seed': 4, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 5, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
