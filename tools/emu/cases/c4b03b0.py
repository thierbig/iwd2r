"""0x4B03B0 CGameEffectResistMagic::ApplyEffect(this, CGameSprite*).

Flags 0 adds to the bonus stats, but a negative amount leaves a creature that
is fully immune (temp stats 100) alone; 1 raises to the amount, stored as a
zero-extended byte; 2 stores a percentage of the TEMP stats value (+0x1830).

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4B03B0, 'CGameEffectResistMagic', ('assert',))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = fx.scalar_sets(derived={0xB8: 2}, temp={0xB8: 2})
SETS['set-immune-neg'] = dict(
    eff=dict(m_effectAmount=-20, m_dwFlags=0, m_done=7), spr={('temp', 0xB8, 2): 100})
