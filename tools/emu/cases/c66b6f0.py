"""0x66B6F0 CScreenSpellbook::DismissPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 38 of the 56
basic blocks of the original.
No set reaches the assertions at 0x66B727, 0x66B799, 0x66B7F6, 0x66B845,
0x66B87B, 0x66B8A4, 0x66B8DF. No set reaches 0x66B70E, 0x66B8DB, 0x66B8F5,
0x66B902.
"""
import world

CASE = world.case(0x66B6F0, 563, 'CScreenSpellbook', 'CScreenSpellbook::DismissPopup')

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 8,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 6,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-3': {'seed': 8, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 5,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-4': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 50,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 5,
        'PlayGUISound#0.ret': 2,
        'SetInactiveRender#0.ret': 4,
    }},
    'draw-5': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 3,
        'this.m_lPopupStack.n0.data.m_nID': 4,
        'this.m_lPopupStack.n1.data.m_nID': 3,
        'this.m_lPopupStack.n2.data.m_nID': 5,
        'InvalidateRect#0.ret': 8,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
