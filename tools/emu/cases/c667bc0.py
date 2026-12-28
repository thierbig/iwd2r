"""0x667BC0 CUIControlScrollBarSinglePlayerParties::OnScrollDown, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.

1 set written by hand:
  'no-screen'  g_pBaldurChitin->m_pEngineSinglePlayer is NULL: the
               assertion (original line 5415, call at 0x667BE3) fires on
               both sides.

Together 4 of the 5 blocks. Not reached: 0x667BE8, the dead add esp behind
the noreturn assert.
Tested here: m_nTopParty (+0x1396) of the screen grows by one, then
InvalidateItems (0x667D10) is called on the scroll bar (a stub here).
"""


import world

CASE = world.case(0x667BC0, 66, 'CUIControlScrollBarSinglePlayerParties', 'CUIControlScrollBarSinglePlayerParties::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
