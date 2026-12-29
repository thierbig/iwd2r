"""0x619180 CUIControlButtonCharGenAbilitiesPlusMinus::~CUIControlButtonCharGenAbilitiesPlusMinus, in a made-up world (tools/emu/world.py).

4 sets.  draw-0..2 are the search's seeds; they reach 7 of the 8 basic
blocks of the original.  'null-text' (added by hand) pins m_pText
(the CString* this class adds at exe +0x13A) to 0 so the null check
je 0x6191b3 is TAKEN and the skipped block 0x6191D4 - the tail that
runs ~CVidFont 0x792d10, ~CVidCell 0x7ad0f0 and ~CString 0x7fcc1a -
counts as a block.  On the other sets m_pText is non-NULL and the
delete[] arm at 0x6191b5 (operator delete 0x7fc984) runs instead.
"""
import world

CASE = world.case(0x619180, 151, 'CUIControlButtonCharGenAbilitiesPlusMinus', 'CUIControlButtonCharGenAbilitiesPlusMinus::~CUIControlButtonCharGenAbilitiesPlusMinus')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-text': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
