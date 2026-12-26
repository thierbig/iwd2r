"""0x66C360 CScreenSpellbook::CancelEngine, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 6
basic blocks of the original.
No set reaches 0x66C363, 0x66C37B.
"""
import world

CASE = world.case(0x66C360, 31, 'CScreenSpellbook', 'CScreenSpellbook::CancelEngine', real=('CScreenSpellbook::OnCancelButtonClick', 'CScreenSpellbook::DismissPopup'))

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 3,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 3,
    }},
    'draw-1': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 50,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 3,
    }},
    'draw-2': {'seed': 7, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 50,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 5,
    }},
    'draw-3': {'seed': 8, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 5,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 4,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
