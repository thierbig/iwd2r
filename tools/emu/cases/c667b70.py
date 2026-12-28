"""0x667B70 CUIControlScrollBarSinglePlayerParties::OnScrollUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.

2 sets written by hand:
  'top-0'      m_nTopParty of the screen is 0 before the click: the
               original decrements it to -1 (no lower bound here), as
               ours does.
  'no-screen'  g_pBaldurChitin->m_pEngineSinglePlayer is NULL: the
               assertion (original line 5404, call at 0x667B93) fires on
               both sides.

Together 4 of the 5 blocks. Not reached: 0x667B98, the dead tail behind
the noreturn assert.
Tested here: m_nTopParty (+0x1396) is decremented, then InvalidateItems.
"""


import world

CASE = world.case(0x667B70, 66, 'CUIControlScrollBarSinglePlayerParties', 'CUIControlScrollBarSinglePlayerParties::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'top-0': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer.m_nTopParty': 0}},
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
