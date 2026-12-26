"""0x55E9C0 IcewindCGameEffectRighteousWrathOfFaithful::ApplyEffect(this, CGameSprite*).

Flags 0 (ally): +1 attack and saves, +8 maximum hit points, no damage bonus.
Flags 1 (ally of the same alignment): +2 to damage, attack and saves, +8
maximum hit points, one more attack below 5.  Current hit points +8 on the
first pass.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x55E9C0, 'IcewindCGameEffectRighteousWrathOfFaithful', ('assert', 'icon', 'color'))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = {
    'set1-good': dict(eff=dict(m_dwFlags=0)),
    'set2-bad': dict(eff=dict(m_dwFlags=1)),
    'set3-other': dict(eff=dict(m_dwFlags=2)),
    'set4-good-first': dict(eff=dict(m_dwFlags=0, m_secondaryType=1)),
    'set5-bad-first': dict(eff=dict(m_dwFlags=1, m_secondaryType=1)),
    'set6-already': dict(eff=dict(m_dwFlags=0), clear_bits=False),
    'set7-attacks': dict(eff=dict(m_dwFlags=1), spr={('derived', 0x1A, 2): 5}),
    'set8-few-attacks': dict(eff=dict(m_dwFlags=1), spr={('derived', 0x1A, 2): 4}),
}
