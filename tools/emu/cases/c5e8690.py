"""0x5E8690 CScreenCharacter::CancelEngine, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5E8690, 62, 'CScreenCharacter', 'CScreenCharacter::CancelEngine', real=('CScreenCharacter::OnCancelButtonClick', 'CScreenCharacter::DismissPopup'))

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 2,
        'this.m_lPopupStack.n1.data.m_nID': 19,
    }},
    'draw-1': {'seed': 4, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 23,
        'this.m_lPopupStack.n1.data.m_nID': 7,
    }},
    'draw-2': {'seed': 5, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 55,
        'this.m_lPopupStack.n1.data.m_nID': 6,
    }},
    'draw-3': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 2,
        'this.m_lPopupStack.n0.data.m_nID': 14,
        'this.m_lPopupStack.n1.data.m_nID': 55,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
