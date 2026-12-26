"""0x56B710 IcewindCGameEffectBane::ApplyEffect(this, CGameSprite*).

On the first pass the message and the removal of effect 130 (Bless).

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x56B710, 'IcewindCGameEffectBane', ('assert', 'icon', 'color', 'display', 'removeall'))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = {
    'set1-first': dict(eff=dict(m_secondaryType=1)),
    'set2-later': dict(eff=dict(m_secondaryType=0)),
    'set3-already': dict(eff=dict(m_secondaryType=1), spr={('derived', 0xF8, 4): 8}),
}
