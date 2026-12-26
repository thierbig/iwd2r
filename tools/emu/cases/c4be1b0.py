"""0x4BE1B0 CGameEffectRemoveInnateAbility::ApplyEffect(this, CGameSprite*).

Removes the ability named by m_res and ends (0x4BE1C5).

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4BE1B0, 'CGameEffectRemoveInnateAbility', ('assert', 'special'))


def build(side, inp, pe, addrs, ctx):
    return fx.build(CASE, side, inp, pe, addrs)


SETS = {
    'set1': dict(eff=dict(m_done=0)),
    'set2-done': dict(eff=dict(m_done=1)),
}
