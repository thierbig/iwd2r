"""0x6671B0 CUIControlButtonSinglePlayerModify::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.

1 set written by hand:
  'no-screen'  g_pBaldurChitin->m_pEngineSinglePlayer is NULL: the
               assertion (original line 5120, call at 0x6671D0) fires on
               both sides.

Together 4 of the 5 blocks. Not reached: 0x6671D5, the dead tail behind
the noreturn assert.
Tested here: OnModifyButtonClick on the screen, nothing else.
"""


import world

CASE = world.case(0x6671B0, 51, 'CUIControlButtonSinglePlayerModify', 'CUIControlButtonSinglePlayerModify::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
