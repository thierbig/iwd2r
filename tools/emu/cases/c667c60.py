"""0x667C60 CUIControlScrollBarSinglePlayerParties::OnPageDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 7
basic blocks of the original.

4 sets written by hand:
  'lines-2'    nLines = 2: the 'jb' at 0x667C92 is taken, m_nTopParty
               goes up by 2.
  'lines-9'    nLines = 9: m_nTopParty goes up by 5.
  'lines-max'  nLines = 0xFFFFFFFF: the compare is unsigned, so 5.
  'no-screen'  g_pBaldurChitin->m_pEngineSinglePlayer is NULL: the
               assertion (original line 5441, call at 0x667C83) fires on
               both sides.

Together 6 of the 7 blocks. Not reached: 0x667C88, the dead tail behind
the noreturn assert.
Tested here: m_nTopParty (+0x1396) += min(nLines, 5), unsigned, then
InvalidateItems.
"""


import world

CASE = world.case(0x667C60, 75, 'CUIControlScrollBarSinglePlayerParties', 'CUIControlScrollBarSinglePlayerParties::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'lines-2': {'seed': 0, 'set': {'arg0': 2}},
    'lines-9': {'seed': 0, 'set': {'arg0': 9}},
    'lines-max': {'seed': 0, 'set': {'arg0': -1}},
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
