"""0x661B30 CScreenSinglePlayer::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 24 of the 26
basic blocks of the original.
Every block is reached.

Without the fix (commit 0bd7ce2c7) the set draw-4 differs.
"""
import world

CASE = world.case(0x661B30, 345, 'CScreenSinglePlayer', 'CScreenSinglePlayer::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_lPopupStack.n0.data.m_nID': 10,
    }},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.n2.data.m_nID': 5}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.n2.data.m_nID': 5}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.n2.data.m_nID': 6}},
    'draw-4': {'seed': 5, 'set': {'this.m_lPopupStack.n2.data.m_nID': 3}},
    'draw-5': {'seed': 3, 'set': {
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_lPopupStack.n0.data.m_nID': 10,
        'SummonPopup#0.ret': 2,
    }},
    'draw-6': {'seed': 37, 'set': {'this.m_lPopupStack.n2.data.m_nID': 8}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
