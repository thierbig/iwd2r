"""0x667CB0 CUIControlScrollBarSinglePlayerParties::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 5
basic blocks of the original.

4 sets written by hand, the sign of the product and of the divisor:
  'count-neg'  m_nPartyCount = -1, field_144 = 3, field_142 = 2: the
               product -3 is clamped to 0 ('setle'/'dec'/'and' at
               0x667CEF..0x667CF3), m_nTopParty becomes 0.
  'div-neg'    4 * 3 = 12, field_142 = -2: idiv, m_nTopParty = -6.
  'zero'       m_nPartyCount = 0: m_nTopParty becomes 0.
  'no-screen'  g_pBaldurChitin->m_pEngineSinglePlayer is NULL: the
               assertion (original line 5456, call at 0x667CD3) fires on
               both sides.

Together 4 of the 5 blocks. Not reached: 0x667CD8, the dead tail behind
the noreturn assert.
Tested here: m_nTopParty (+0x1396) = max(m_nPartyCount * field_144, 0)
/ field_142 with sign-extended shorts and signed division, then
InvalidateItems. The sets give the same result on both sides.
"""


import world

CASE = world.case(0x667CB0, 95, 'CUIControlScrollBarSinglePlayerParties', 'CUIControlScrollBarSinglePlayerParties::OnScroll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'count-neg': {
        'seed': 0,
        'set': {
            'chitin.m_pEngineSinglePlayer.m_nPartyCount': -1,
            'this.field_144': 3,
            'this.field_142': 2,
        },
    },
    'div-neg': {
        'seed': 0,
        'set': {
            'chitin.m_pEngineSinglePlayer.m_nPartyCount': 4,
            'this.field_144': 3,
            'this.field_142': -2,
        },
    },
    'zero': {
        'seed': 0,
        'set': {
            'chitin.m_pEngineSinglePlayer.m_nPartyCount': 0,
            'this.field_144': 3,
            'this.field_142': 2,
        },
    },
    'no-screen': {'seed': 0, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
