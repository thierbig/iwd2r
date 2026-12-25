"""0x55E850 IcewindCGameEffectPrayer::ApplyEffect(this, CGameSprite*).

Flags 0: +1, flags 1: -1, to damage, attack and saves; the colours are
(215,182,0) and (128,0,192).

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x55E850, 'IcewindCGameEffectPrayer', ('assert', 'icon', 'color'))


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
