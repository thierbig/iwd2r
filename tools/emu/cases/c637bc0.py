"""0x637BC0 CScreenJournal::CancelEngine, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 6
basic blocks of the original.
No set reaches 0x637BC3, 0x637BCD, 0x637BD4
(CScreenJournal::OnCancelButtonClick), 0x637BDB.
"""
import world

CASE = world.case(0x637BC0, 31, 'CScreenJournal', 'CScreenJournal::CancelEngine')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
