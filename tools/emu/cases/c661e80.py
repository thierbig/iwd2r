"""0x661E80 CScreenSinglePlayer::CheckEnableCharacters, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 13 of the 15
basic blocks of the original.

1 set written by hand:
  'no-panel'  m_cUIManager.GetPanel(0) answers NULL: the assertion
              (original line 1710, call at 0x661EAD) fires on both sides.

Together 14 of the 15 blocks. Not reached: 0x661EB2, the dead add esp
behind the noreturn assert.
The loop runs its six rounds (n = 0..5) in every draw set.
Not tested here: what CheckCharacterButtons (0x661F40) decides and what
SetActive / SetInactiveRender do. CheckCharacterButtons is a stub here (its
return and its three out parameters are drawn by the set), the buttons and
labels are made-up controls.
"""


import world

CASE = world.case(0x661E80, 190, 'CScreenSinglePlayer', 'CScreenSinglePlayer::CheckEnableCharacters')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-panel': {'seed': 0, 'set': {'this+0x30.GetPanel(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
