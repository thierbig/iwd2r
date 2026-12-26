"""0x637CD0 CUIControlButtonJournalScroll::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 11 of the 14
basic blocks of the original.
No set reaches the assertion at 0x637CE3. No set reaches 0x637D1C.

Without the fix (commit fa26d04c9) the set draw-2 differs.
"""
import world

CASE = world.case(0x637CD0, 145, 'CUIControlButtonJournalScroll', 'CUIControlButtonJournalScroll::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 13},
    'draw-4': {'seed': 0, 'set': {'this.m_nID': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
