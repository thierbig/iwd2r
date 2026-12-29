"""0x6679C0 CUIControlButtonSinglePlayerPartyModify::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.

1 set written by hand:
  'no-screen'  g_pBaldurChitin->m_pEngineSinglePlayer is NULL: the
               assertion (original line 5357, call at 0x6679E3) fires on
               both sides.

Together 4 of the 5 blocks. Not reached: 0x6679E8, the dead add esp behind
the noreturn assert.
Tested here: field_139E (+0x139E) of the screen gets the button's id
before OnDoneButtonClick (0x6619C0) is called; what that does is not
tested, it is a stub here.
"""


import world

CASE = world.case(0x6679C0, 64, 'CUIControlButtonSinglePlayerPartyModify', 'CUIControlButtonSinglePlayerPartyModify::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
