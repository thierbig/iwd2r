"""0x697C20 CUIControlButtonClock::~CUIControlButtonClock, in a made-up world (tools/emu/world.py).

4 sets: 3 draws found by the search in that module, plus one that pins
m_pText = 0. The delete[] arm 0x697C78..0x697C96 falls through into
0x697C97 (the join, whose first call is CVidFont::~CVidFont at
esi+0x13e) when m_pText is non-NULL, so that block runs mid-TB and
never counts; with m_pText = 0 the je at 0x697C76 is taken and
0x697C97 counts as a TB start. Between the draws and the pin they
reach all 10 basic blocks of the original.
"""
import world

CASE = world.case(0x697C20, 186, 'CUIControlButtonClock', 'CUIControlButtonClock::~CUIControlButtonClock')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-m_pText': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
