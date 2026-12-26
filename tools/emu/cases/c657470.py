"""0x657470 CScreenOptions::CancelEngine, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 6
basic blocks of the original.
No set reaches 0x657473, 0x65747D, 0x657484
(CScreenOptions::OnCancelButtonClick), 0x65748B.
"""
import world

CASE = world.case(0x657470, 31, 'CScreenOptions', 'CScreenOptions::CancelEngine')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
