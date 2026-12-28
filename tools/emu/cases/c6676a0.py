"""0x6676A0 CUIControlButtonSinglePlayerPartyDone::CUIControlButtonSinglePlayerPartyDone, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.

1 set written by hand:
  'no-screen'  g_pBaldurChitin->m_pEngineSinglePlayer is NULL: the
               assertion (original line 5327, call at 0x667706) fires on
               both sides.

Together 7 of the 8 blocks. Not reached: 0x66770B, the dead tail behind
the noreturn assert.
Tested here: the base CUIControlButton constructor with the LBUTTON
button id and 0, the vtable, then the text: FetchString(11973) and
SetText. Our constructor writes the body as Fetch + SetText(strRes.szText)
where the original calls CBaldurEngine::FetchString (0x427B60); a failed
Fetch leaves an empty string on both sides.
"""


import world

CASE = world.case(0x6676A0, 175, 'CUIControlButtonSinglePlayerPartyDone', 'CUIControlButtonSinglePlayerPartyDone::CUIControlButtonSinglePlayerPartyDone', real=('CBaldurEngine::FetchString',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
