"""0x4BA6D0 CGameEffectHitPointsOnDeath::ApplyEffect(this, CGameSprite*).

Does nothing while the carrier lives.  Once it is dead, the protagonist gets
the message, the hit-point effect (18) and a damage effect (12), and this
effect ends (0x4BA90B), also when there is no protagonist.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4BA6D0, 'CGameEffectHitPointsOnDeath', ('assert', 'share', 'message', 'decode', 'text'),
               vptr_norm=True,
               # the dead path reads g_pBaldurChitin +0x1c54 (0x4ba70a) before
               # GetShare; plant the chitin lane without the portrait stubs.
               extra={'chitin_orig': 0x8CF6DC})


def build(side, inp, pe, addrs, ctx):
    m = fx.build(CASE, side, inp, pe, addrs, vt_sprite={0x1C: fx.get_pos()})
    fx.source(m, addrs, side, inp.get('share', 0))
    return m


SETS = {
    'set1-alive': dict(spr={('derived', 0, 4): 0}, eff=dict(m_done=1)),
    'set2-dead': dict(spr={('derived', 0, 4): 0x800},
                      eff=dict(m_effectAmount=-24, m_durationType=1)),
    'set3-dead-alone': dict(spr={('derived', 0, 4): 0x800}, share=2,
                            eff=dict(m_effectAmount=-24, m_durationType=1)),
}
