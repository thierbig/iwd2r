"""0x665690 CUIControlButtonSinglePlayerReady::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 4 of the 6
basic blocks of the original.

1 set written by hand:
  'no-game'  the game pointer is -0x1BB2. The original adds 0x1BB2 to it
             before it looks (add esi,0x1bb2 at 0x66569C), so only this
             value gives a NULL settings pointer: the assertion (original
             line 3919) fires on both sides. A NULL game does not assert
             there.

Together 5 of the 6 blocks. Not reached: 0x6656BE, the dead add esp behind
the noreturn assert.
Not tested here: what GetCharacterReady (0x518A30) and SetCharacterReady
(0x518A70) do, both are stubs in this case (multiplayer only).
"""


import world

CASE = world.case(0x665690, 79, 'CUIControlButtonSinglePlayerReady', 'CUIControlButtonSinglePlayerReady::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-game': {'seed': 0, 'set': {'chitin.m_pObjectGame': -7090}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
