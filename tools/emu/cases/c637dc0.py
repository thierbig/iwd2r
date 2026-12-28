"""0x637DC0 CUIControlButtonJournalError::~CUIControlButtonJournalError, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; together they cover all 8
leader blocks of the original.
'no-text' pins this.m_pText to 0 to enter the je 637df3 target 637e14
(CVidFont::~CVidFont member dtor arm) directly; the plain draws take
the release path 637df5 (CString* m_pText delete) instead.
"""
import world

CASE = world.case(0x637DC0, 151, 'CUIControlButtonJournalError', 'CUIControlButtonJournalError::~CUIControlButtonJournalError')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-text': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
