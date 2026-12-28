"""0x663810 CScreenSinglePlayer::CancelEngine, in a made-up world (tools/emu/world.py).

The loop `while (GetTopPopup() != NULL) OnCancelButtonClick();` takes the popup
from the TAIL of the stack (the last node).

6 sets: 4 found by the search, 2 written by hand; they reach 8 of the 8
basic blocks of the original.
draw-0, draw-2, draw-3 (search): the stack is empty, so the loop body never runs.
draw-1 (search): the search planted the id with `p0.m_nID`, which does not reach
the top popup; its id falls to the default assert 0x633 (line 1587) on both sides.
two-rounds (hand): stack [5, 8]; 8 is dismissed first, then 5, then the loop ends.
three-rounds (hand): stack [7, 3, 5]; 5, 3 and 7 are dismissed in that order.
Both hand sets then store GetSectionPlaying and GetMusicPosition in
chitin+0x4F38 and chitin+0x4F3C.
Not tested: id 0 or 6 on top (OnCancelButtonClick breaks without dismissing, so
the loop never ends on either side) and id 10 on top (OnLogoutButtonClick summons
popup 7, which is dismissed and brings 10 back: never ends on either side; both
sides stop at the instruction budget).
"""


import world

CASE = world.case(0x663810, 71, 'CScreenSinglePlayer', 'CScreenSinglePlayer::CancelEngine', real=('CScreenSinglePlayer::OnCancelButtonClick', 'CScreenSinglePlayer::DismissPopup'))

SETS = {
    'draw-0': {
        'seed': 6,
        'set': {
            'this.m_lPopupStack.count': 0,
            'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
            'p0.m_nID': 8,
            'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
            'p1.m_nID': 5,
        },
    },
    'draw-1': {
        'seed': 0,
        'set': {
            'this.m_lPopupStack.count': 1,
            'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
            'p0.m_nID': 8,
            'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
            'p1.m_nID': 8,
        },
    },
    'draw-2': {
        'seed': 7,
        'set': {
            'this.m_lPopupStack.count': 0,
            'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
            'p0.m_nID': 3,
            'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
            'p1.m_nID': 5,
        },
    },
    'draw-3': {
        'seed': 11,
        'set': {
            'this.m_lPopupStack.count': 0,
            'this.m_lPopupStack.n0.data': '&p0:CUIPanel*',
            'p0.m_nID': 5,
            'this.m_lPopupStack.n1.data': '&p1:CUIPanel*',
            'p1.m_nID': 8,
        },
    },
    'two-rounds': {
        'seed': 0,
        'set': {
            'this.m_lPopupStack.count': 2,
            'this.m_lPopupStack.n0.data.m_nID': 5,
            'this.m_lPopupStack.n1.data.m_nID': 8,
        },
    },
    'three-rounds': {
        'seed': 0,
        'set': {
            'this.m_lPopupStack.count': 3,
            'this.m_lPopupStack.n0.data.m_nID': 7,
            'this.m_lPopupStack.n1.data.m_nID': 3,
            'this.m_lPopupStack.n2.data.m_nID': 5,
        },
    },
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
