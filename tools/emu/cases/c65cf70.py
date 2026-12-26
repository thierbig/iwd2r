"""0x65CF70 CScreenSave::SummonPopup, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 41 of the 58
basic blocks of the original.
No set reaches the assertions at 0x65CFB1, 0x65CFDB, 0x65D011, 0x65D048,
0x65D0E2, 0x65D112, 0x65D141, 0x65D168. No set reaches 0x65D05D, 0x65D128.
"""
import world

CASE = world.case(0x65CF70, 550, 'CScreenSave', 'CScreenSave::SummonPopup')

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 8, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-2': {'seed': 3, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_cUIManager.m_pFocusedControl': 0,
        'this+0x30.GetPanel(0x7).m_nID': 1,
    }},
    'draw-5': {'seed': 10, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-6': {'seed': 13, 'set': {'this.m_lPopupStack.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
