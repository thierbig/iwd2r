"""0x63DB40 CScreenLoad::EnableMainPanel, in a made-up world (tools/emu/world.py).

4 sets: 3 found by the search, 1 written by hand; together they reach 16 of the 17
basic blocks of the original.
draw-0..2 (search): GetPanel(0) 0x4D4000 gives a panel; SetEnabled 0x4D29D0 with bEnable,
then, unless CVideo::SCREENWIDTH / (field_4A28 ? 2 : 1) is the default width, the same
for the panels -5..-4 (ours asks GetPanel twice for each: iwd2r guards against a missing
border panel); bEnable plays the window-close sound (0x4281B0).
no-panel (hand): GetPanel(0) answers NULL; the assert 0x6CC (line 1740) fires on both
sides (UtilAssert 0x780C00 at 0x63DB68).
No set reaches 0x63DB6D: the dead add esp,10h behind the assert, which does not return.
"""


import world

CASE = world.case(0x63DB40, 198, 'CScreenLoad', 'CScreenLoad::EnableMainPanel')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 13},
    'no-panel': {'seed': 2, 'set': {'this+0x30.GetPanel(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
