"""0x657470 CScreenOptions::CancelEngine, in a made-up world (tools/emu/world.py).

6 sets: 4 keep the seeds the search found (its 'pN.m_nID' keys were never read, so the
panel ids are planted here as 'nN.data.m_nID'), 2 are written by hand. They reach 6 of
the 6 basic blocks of the original: with two popups OnCancelButtonClick returns, the
loop runs its second round (0x657473 behind the call) and leaves at 0x65748B/0x65748D.
"""
import world

CASE = world.case(0x657470, 31, 'CScreenOptions', 'CScreenOptions::CancelEngine', real=('CScreenOptions::OnCancelButtonClick', 'CScreenOptions::DismissPopup'))

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 5,
    }},
    'draw-1': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 0,
    }},
    'draw-2': {'seed': 6, 'set': {
        'this.m_lPopupStack.count': 0,
    }},
    'draw-3': {'seed': 13, 'set': {
        'this.m_lPopupStack.count': 0,
    }},
    'two-popups': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 5,
    }},
    'two-popups-13': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 4,
        'this.m_lPopupStack.n1.data.m_nID': 13,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
