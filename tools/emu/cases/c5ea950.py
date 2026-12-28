"""0x5EA950 CUIControlButtonCharacter5EA900::~CUIControlButtonCharacter5EA900, in a made-up world (tools/emu/world.py).

4 sets; they reach all 8 basic blocks of the original.
0x5EA9A4 is the je 0x5ea9a4 target behind the m_pText (CString* at
this+0x13a) null-check; with m_pText non-null the block only runs as
mid-TB fallthrough (never counts). text-null pins it NULL so the je is
taken: both sides then skip the delete and agree call-for-call.
"""
import world

CASE = world.case(0x5EA950, 151, 'CUIControlButtonCharacter5EA900', 'CUIControlButtonCharacter5EA900::~CUIControlButtonCharacter5EA900')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'text-null': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
