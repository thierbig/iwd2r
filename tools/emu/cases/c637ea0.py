"""0x637EA0 CUIControlButtonJournalAnnotate::OnLButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module plus hand-steered
engine-null-assert (m_pEngineJournal NULL fires the 0x828 assertion at
0x637EDB, which ends the run in UtilAssert) and revert-entry (control ID
3 with a clear journal flag reaches the CGameJournal::RevertEntry call
at 0x4C70E0); they reach 30 of the 33 basic blocks of the original. The
rest are the dead assert tails 0x637EF0/0x637F1E and the dead-NULL
assertion 0x637F09 (a lea result tested for zero).
"""
import world

CASE = world.case(0x637EA0, 438, 'CUIControlButtonJournalAnnotate', 'CUIControlButtonJournalAnnotate::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 16},
    'draw-1': {'seed': 38, 'set': {'this.m_nID': 4}},
    'draw-2': {'seed': 23},
    'draw-3': {'seed': 38},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 33},
    'engine-null-assert': {'seed': 16, 'set': {'chitin.m_pEngineJournal': 0}},
    'revert-entry': {'seed': 33, 'set': {
        'this.m_nID': 3,
        'chitin.m_pEngineJournal.field_EA0': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
