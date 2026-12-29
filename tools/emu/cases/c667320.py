"""0x667320 CUIControlButtonSinglePlayerViewCharacterDone::CUIControlButtonSinglePlayerViewCharacterDone, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.

1 set written by hand:
  'no-screen'  g_pBaldurChitin->m_pEngineSinglePlayer is NULL: the
               assertion (original line 5201, call at 0x667386) fires on
               both sides.

Together 7 of the 8 blocks. Not reached: 0x66738B, the dead tail behind
the noreturn assert.
Tested here: the base CUIControlButton constructor with the LBUTTON
button id and 0, the vtable, then the text: FetchString(11973) and
SetText. Our constructor writes the body as Fetch + SetText(strRes.szText)
where the original calls CBaldurEngine::FetchString (0x427B60); a failed
Fetch leaves an empty string on both sides.
"""


import world

CASE = world.case(0x667320, 175, 'CUIControlButtonSinglePlayerViewCharacterDone', 'CUIControlButtonSinglePlayerViewCharacterDone::CUIControlButtonSinglePlayerViewCharacterDone', real=('CBaldurEngine::FetchString',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
