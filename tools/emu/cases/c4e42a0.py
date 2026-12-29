"""0x4E42A0 CUIControlLabel::~CUIControlLabel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.  'null-text' (added by hand) pins
m_pText (the CString* this class adds at exe +0x52) to 0 so the
je 0x4e42d0 is taken and the join 0x4e42f1 -- ~CVidFont 0x792d10
/+0x58, ~CString 0x7fcc1a /+0x4e, base vtable 0x84c8a0 -- counts as a
block.  On the other sets m_pText is non-NULL and 0x4e42f1 is entered
by fallthrough mid-TB, which the block counter never counts; those
sets cover the delete[] arm (cookie reload 0x4e42d2, vector-dtor
0x7e78de, operator delete[] 0x7fc984).
"""
import world

CASE = world.case(0x4E42A0, 132, 'CUIControlLabel', 'CUIControlLabel::~CUIControlLabel')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'null-text': {'seed': 0, 'set': {'this.m_pText': 0}, 'fix': {}},
    'draw-2': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-3': {'seed': 1, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
