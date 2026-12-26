"""0x637EA0 CUIControlButtonJournalAnnotate::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 27 of the 33
basic blocks of the original.
No set reaches the assertions at 0x637EDB, 0x637F09. No set reaches 0x637F76
(CGameJournal::RevertEntry), 0x637F7E.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
