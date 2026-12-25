"""0x4BF020 CGameEffectCastingLevelBonus::ApplyEffect(this, CGameSprite*).

Flags 0 sets the mage field, 1 the cleric one, both from the amount's low
byte, sign-extended; 2 does nothing.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4BF020, 'CGameEffectCastingLevelBonus', ('assert',))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = fx.scalar_sets()
