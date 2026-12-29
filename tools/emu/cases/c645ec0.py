"""0x645EC0 CUIControlEditMultiLineMapNote::OnEditReturn, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; together they reach 5 of the 6
basic blocks of the original.
draw-0..2 (search): the map screen is set (chitin+0x1C74); OnDoneButtonClick 0x6424D0
runs on it, then the by-value CString argument is destroyed (0x7FCC1A).
no-map (hand): chitin.m_pEngineMap is NULL; the assert 0x111E (line 4382) fires on
both sides (UtilAssert 0x780C00 at 0x645EFD).
No set reaches 0x645F02: the dead add esp,10h behind the assert, which does not return.
"""


import world

CASE = world.case(0x645EC0, 111, 'CUIControlEditMultiLineMapNote', 'CUIControlEditMultiLineMapNote::OnEditReturn')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-map': {'seed': 0, 'set': {'chitin.m_pEngineMap': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
