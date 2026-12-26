"""0x617D60 CScreenCreateChar::CancelEngine, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 6
basic blocks of the original.
No set reaches 0x617D63, 0x617D6D, 0x617D74
(CScreenCreateChar::OnCancelButtonClick), 0x617D7B.
"""
import world

CASE = world.case(0x617D60, 31, 'CScreenCreateChar', 'CScreenCreateChar::CancelEngine')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
