"""0x65E0C0 CScreenSave::CancelEngine, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 6
basic blocks of the original.
No set reaches 0x65E0C3, 0x65E0DB.
"""
import world

CASE = world.case(0x65E0C0, 31, 'CScreenSave', 'CScreenSave::CancelEngine', real=('CScreenSave::OnCancelButtonClick', 'CScreenSave::DismissPopup'))

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 2,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 1,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 2,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 3,
    }},
    'draw-2': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 1,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 2,
    }},
    'draw-3': {'seed': 5, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 3,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
