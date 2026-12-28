"""0x667B00 CUIControlButtonSinglePlayerPartySelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 4
basic blocks of the original.

1 set written by hand:
  'no-screen'  g_pBaldurChitin->m_pEngineSinglePlayer is NULL: the
               assertion (original line 5376, call at 0x667B23) fires on
               both sides.

Together 3 of the 4 blocks. Not reached: 0x667B28, the dead tail behind
the noreturn assert.
Tested here: m_nParty (+0x139A) of the screen gets the button's id.
"""


import world

CASE = world.case(0x667B00, 71, 'CUIControlButtonSinglePlayerPartySelection', 'CUIControlButtonSinglePlayerPartySelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
