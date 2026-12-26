"""0x672F50 CScreenStore::SummonPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 40 of the 53
basic blocks of the original.
No set reaches the assertions at 0x672F91, 0x672FBB, 0x672FF1, 0x673026,
0x6730D4. No set reaches 0x67306C (CScreenStore::sub_673740), 0x673074.
"""
import world

CASE = world.case(0x672F50, 503, 'CScreenStore', 'CScreenStore::SummonPopup')

SETS = {
    'draw-0': {'seed': 4, 'set': {'this.m_lPopupStack.count': 0, 'arg0': 12}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'arg0': 11}},
    'draw-2': {'seed': 24, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-4': {'seed': 14, 'set': {'this.m_lPopupStack.count': 1, 'arg0': 12}},
    'draw-5': {'seed': 4, 'set': {
        'this.m_lPopupStack.count': 0,
        'this+0x30.GetPanel(0x9).m_nID': 12,
        'this.m_cUIManager.m_pFocusedControl': None,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
