"""0x637CD0 CUIControlButtonJournalScroll::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets: 5 found by the search in that module plus draw-5, added by
hand; they reach 12 of the 14 basic blocks of the original.  draw-5
plants chitin.m_pEngineJournal = 0 to drive the assert arm (exe
0x637CE3, UtilAssert id 0x7c9 line 1993).  The last two blocks
(0x637CF8, 0x637D1C) are dead add esp,0x10 tails behind the noreturn
UtilAssert 0x780C00.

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
    # chitin.m_pEngineJournal = 0: pJournal == NULL drives the assert arm
    # (exe 0x637CE3, UtilAssert id 0x7c9 line 1993; ours UTIL_ASSERT).
    'draw-5': {'seed': 0, 'set': {'chitin.m_pEngineJournal': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
