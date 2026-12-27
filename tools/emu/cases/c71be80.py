"""0x71BE80 CGameSprite::CheckLoadState, in a made-up world (tools/emu/world.py).

7 sets: the 3 search draws plus steered ones pinning m_baseStats.m_generalState
to the death-state bits, which the corpus never draws; together they reach 34
of the 43 basic blocks of the original (the plain draws alone reach 31).
death-walk enters all three death halves (FLAME/STONE/FROZEN): both sides run
SetColorEffectAll(RGB(75,75,75)) and 2x7 new CColorRange + SetColorRange with
identical results. The *-null-anim sets fire the GetAnimation() null asserts
in the FLAME and STONE/FROZEN halves (EQUAL(assert), ours asserts too).
Still unreached: 0x71BF6A/0x71C03C (operator-new-returns-NULL guards, new
never fails in the emulator), the line-0x83F assert pairs at
0x71BF93/0x71BFA9 and 0x71C065/0x71C07B, and the assert tails after the
non-returning CUtil::UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x71BE80, 541, 'CGameSprite', 'CGameSprite::CheckLoadState', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 35},
    'draw-2': {'seed': 14},
    # Steered: the corpus never draws the death-state bits, so the FLAME/
    # STONE/FROZEN_DEATH halves and their GetAnimation() null asserts were
    # never entered (search with the bits pinned walks all three fully,
    # both sides identical: 3x7 new CColorRange + SetColorRange calls).
    'death-walk': {'seed': 0, 'set': {'this.m_baseStats.m_generalState': 0x2C0}},
    'flame-null-anim': {'seed': 0, 'set': {'this.m_baseStats.m_generalState': 0x200,
                                           'this.m_animation.m_animation': 0}},
    'stone-null-anim': {'seed': 0, 'set': {'this.m_baseStats.m_generalState': 0x80,
                                           'this.m_animation.m_animation': 0}},
    'frozen-null-anim': {'seed': 0, 'set': {'this.m_baseStats.m_generalState': 0x40,
                                            'this.m_animation.m_animation': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
