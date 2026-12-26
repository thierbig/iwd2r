"""0x4B7440 CGameEffectIntoxication::ApplyEffect(this, CGameSprite*).

Flags 0 adds, 1 sets, 2 takes a percentage; a permanent effect (duration type
1) changes the creature header and ends, a timed one changes the derived or
the bonus stats.  The timed "set" stores a
zero-extended byte, capped to 0..100; percentages read a signed word.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4B7440, 'CGameEffectIntoxication', ('assert',))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = fx.scalar_sets()
