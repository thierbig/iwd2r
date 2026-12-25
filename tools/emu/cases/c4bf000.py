"""0x4BF000 CGameEffectPhysicalSpeed::ApplyEffect(this, CGameSprite*).

Stores the amount's low byte, sign-extended (movsx ax,BYTE [ecx+18h]).

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4BF000, 'CGameEffectPhysicalSpeed', ('assert',))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = fx.scalar_sets(flags=(0,))
