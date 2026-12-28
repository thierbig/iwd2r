"""0x665280 CScreenSinglePlayer::IsPortraitButtonClickable, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 15
basic blocks of the original.

1 set written by hand:
  'no-game'  g_pBaldurChitin->GetObjectGame() is NULL: the assertion
             (original line 3649, call at 0x6652A3) fires on both sides.

Together 14 of the 15 blocks. Not reached: 0x6652A8, the dead code behind
the noreturn assert.
Without the fix (commit 764efe37f) the set draw-0 differs.
"""


import world

CASE = world.case(0x665280, 187, 'CScreenSinglePlayer', 'CScreenSinglePlayer::IsPortraitButtonClickable')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'no-game': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
