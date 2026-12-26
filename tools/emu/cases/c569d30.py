"""0x569D30 IcewindCGameEffectEntropyShield::ApplyEffect(this, CGameSprite*).

Resistances +10, the three saves +2, and the list of projectiles the shield
stops (the AddTail stream).

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x569D30, 'IcewindCGameEffectEntropyShield', ('assert', 'icon', 'color', 'display', 'projectiles'))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = {
    'set1-first': dict(eff=dict(m_secondaryType=1)),
    'set2-later': dict(eff=dict(m_secondaryType=0)),
    'set3-already': dict(eff=dict(m_secondaryType=1), clear_bits=False,
                         spr={('derived', 0xEC, 4): 1 << 30}),
}
