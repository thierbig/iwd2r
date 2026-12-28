"""0x637E60 CUIControlButtonJournalError::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; together they reach 4 of
the 5 basic blocks of the original.
The 'no-journal' set pins chitin.m_pEngineJournal to 0 to drive the
pJournal != NULL assert arm at 0x637E73 (id 0x80a, __LINE__ 2058) the
draws never fired; last block 0x637E88 is the dead add esp,0x10 behind
the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x637E60, 59, 'CUIControlButtonJournalError', 'CUIControlButtonJournalError::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-journal': {'seed': 0, 'set': {'chitin.m_pEngineJournal': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
