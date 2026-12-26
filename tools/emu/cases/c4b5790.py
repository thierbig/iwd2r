"""0x4B5790 CGameEffectDisease::ApplyEffect(this, CGameSprite*).

The ability cases of the disease effect: 4 STR, 5 DEX, 6 CON, 7 INT, 8 WIS
(0x4B59CD), 9 CHR; later passes only.  The other cases have their own rows.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4B5790, 'CGameEffectDisease', ('assert', 'icon'))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = {
    f'set-type{f}-{a}': dict(eff=dict(m_dwFlags=f, m_effectAmount=a))
    for f in range(4, 10) for a in (1, 5, -3)
}
