"""0x602550 CScreenConnection::CancelEngine, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 13
basic blocks of the original.
No set reaches 0x60256C, 0x60257B (CScreenConnection::OnCancelButtonClick),
0x602582.
"""
import world

CASE = world.case(0x602550, 63, 'CScreenConnection', 'CScreenConnection::CancelEngine', real=('CScreenConnection::DismissPopup',))

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 21,
        'this.m_lPopupStack.n1.data.m_nID': 21,
        'this.m_lPopupStack.n0.data.m_nID': 19,
    }},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 19,
        'this.m_lPopupStack.n1.data.m_nID': 19,
        'this.m_lPopupStack.n0.data.m_nID': 19,
    }},
    'draw-2': {'seed': 11, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 19,
        'this.m_lPopupStack.n1.data.m_nID': 19,
        'this.m_lPopupStack.n0.data.m_nID': 21,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
