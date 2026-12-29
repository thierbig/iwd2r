"""0x622430 CUIControlButtonCharGenBiography::~CUIControlButtonCharGenBiography, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach all 8 basic
blocks of the original.  draw-3 pins m_pText to NULL: the exe's
delete[] guard `test eax,eax; je 0x622484` then JUMPS into the tail
(~CVidFont 0x792d10, ~CVidCell 0x7ad0f0, base ~CString 0x7fcc1a), and
only a taken je counts that head as a TB start -- a non-NULL m_pText
falls through the free block into it mid-TB, which never counts.
"""
import world

CASE = world.case(0x622430, 151, 'CUIControlButtonCharGenBiography', 'CUIControlButtonCharGenBiography::~CUIControlButtonCharGenBiography')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0, 'set': {'this.m_pText': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
