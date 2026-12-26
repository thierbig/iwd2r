"""0x673170 CScreenStore::DismissPopup, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 28 of the 38
basic blocks of the original.
No set reaches the assertions at 0x6731A8, 0x673215, 0x673272. No set reaches
0x6732AC (CUIManager::GetPanel), 0x6732B5 (CUIPanel::GetControl), 0x6732BE,
0x6732CE.
"""
import world

CASE = world.case(0x673170, 369, 'CScreenStore', 'CScreenStore::DismissPopup')

SETS = {
    'draw-0': {'seed': 231},
    'draw-1': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0, 'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 231, 'set': {'this.m_lPopupStack.n2.data.m_nID': 1}},
    'draw-4': {'seed': 231, 'set': {'this.m_pMainPanel': None}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
