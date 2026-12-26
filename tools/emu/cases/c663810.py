"""0x663810 CScreenSinglePlayer::CancelEngine, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.
No set reaches 0x663814, 0x66382C.
"""
import world

CASE = world.case(0x663810, 71, 'CScreenSinglePlayer', 'CScreenSinglePlayer::CancelEngine', real=('CScreenSinglePlayer::OnCancelButtonClick', 'CScreenSinglePlayer::DismissPopup'))

SETS = {
    'draw-0': {'seed': 6, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 8,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 5,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 8,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 8,
    }},
    'draw-2': {'seed': 7, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 3,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 5,
    }},
    'draw-3': {'seed': 11, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
        'p0.m_nID': 5,
        'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
        'p1.m_nID': 8,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
