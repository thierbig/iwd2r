"""0x617D60 CScreenCreateChar::CancelEngine, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x617D60, 31, 'CScreenCreateChar', 'CScreenCreateChar::CancelEngine', real=('CScreenCreateChar::OnCancelButtonClick', 'CScreenCreateChar::DismissPopup'))

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 1,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 2,
    }},
    'draw-1': {'seed': 6, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 11,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 3,
    }},
    'draw-2': {'seed': 11, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 1,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 4,
    }},
    'draw-3': {'seed': 14, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 1,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
