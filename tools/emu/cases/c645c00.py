"""0x645C00 CUIControlButtonMapNoteCancel::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; together they reach 4 of the 5
basic blocks of the original.
draw-0..2 (search): the map screen is set (chitin+0x1C74); OnCancelButtonClick 0x642460.
no-map (hand): chitin.m_pEngineMap is NULL; the assert 0x10C2 (line 4290) fires on
both sides (UtilAssert 0x780C00 at 0x645C20).
No set reaches 0x645C25: the dead `add esp, 10h` behind the assert, which does not return.
"""


import world

CASE = world.case(0x645C00, 51, 'CUIControlButtonMapNoteCancel', 'CUIControlButtonMapNoteCancel::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-map': {'seed': 0, 'set': {'chitin.m_pEngineMap': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
