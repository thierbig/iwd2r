"""0x4C1270 CPersistantEffectFireDeath::AIUpdate, in a made-up world (tools/emu/world.py).

10 sets; the search found the nine draw sets (22 of the 26 basic
blocks of the original), the neg-counter set was added by hand: a
planted negative m_counter turns the (m_counter & 1) parity check at
0x4C1410 into the negative-modulo fixup at 0x4C141B
(dec/or 0xFFFFFFFE/inc) on both sides.

Still missed, all dead tails: 4C1321 4C1390 4C13EF are the
add esp,0x10 after the noreturn UtilAssert 0x780C00 (id 0x83e, the
GetAnimation NULL-check; the assert blocks themselves are reached).
"""
import world

CASE = world.case(0x4C1270, 447, 'CPersistantEffectFireDeath', 'CPersistantEffectFireDeath::AIUpdate', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 9},
    'draw-4': {'seed': 2, 'set': {'arg0.m_animation.m_animation': 0}},
    'draw-5': {'seed': 321, 'set': {'arg0.m_animation.m_animation': 0}},
    'draw-6': {'seed': 9, 'set': {'arg0.m_animation.m_animation': 0}},
    'draw-7': {'seed': 3},
    'draw-8': {'seed': 4},
    'neg-counter': {'seed': 2, 'set': {'this.m_counter': -2, 'this.m_numDamage': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
