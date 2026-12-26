"""0x663810 CScreenSinglePlayer::CancelEngine, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 4 of the 8
basic blocks of the original.
No set reaches 0x663814, 0x66381E, 0x663825
(CScreenSinglePlayer::OnCancelButtonClick), 0x66382C.
"""
import world

CASE = world.case(0x663810, 71, 'CScreenSinglePlayer', 'CScreenSinglePlayer::CancelEngine')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
