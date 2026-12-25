"""0x55EBB0 IcewindCGameEffectRecitation::ApplyEffect(this, CGameSprite*).

Flags 0: +2, flags 1: -2, to the attack and the three saves only; damage is
not touched (0x55ECC9-0x55ECDE).

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x55EBB0, 'IcewindCGameEffectRecitation', ('assert', 'icon', 'color'))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = {
    'set1-good': dict(eff=dict(m_dwFlags=0)),
    'set2-bad': dict(eff=dict(m_dwFlags=1)),
    'set3-other': dict(eff=dict(m_dwFlags=2)),
    'set4-good-first': dict(eff=dict(m_dwFlags=0, m_secondaryType=1)),
    'set5-bad-first': dict(eff=dict(m_dwFlags=1, m_secondaryType=1)),
    # SPLSTATE_BENEFICIAL_RECITATION (14) preset: the block must be skipped.
    # (A bare clear_bits=False does NOT do this -- fill word 118 = 0x38 has no
    # bit 14, so the set degenerated into a third copy of the run path.)
    'set6-already': dict(eff=dict(m_dwFlags=0), spr={('derived', 0xEC, 2): 0x4000}),
    'set7-attacks': dict(eff=dict(m_dwFlags=1), spr={('derived', 0x1A, 2): 5}),
    'set8-few-attacks': dict(eff=dict(m_dwFlags=1), spr={('derived', 0x1A, 2): 4}),
}
