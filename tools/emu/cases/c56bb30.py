"""0x56BB30 IcewindCGameEffectFeatArterialStrike::ApplyEffect(this, CGameSprite*).

With the feat on, state 86 is set, Hamstring (state 87, 0x56BB75) is reported
off when it was on, and cleared (0x56BBBB); state 27 (Web) plays no part.
With the feat off, state 86 is cleared and the effect ends.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x56BB30, 'IcewindCGameEffectFeatArterialStrike', ('assert', 'feat'))


def build(side, inp, pe, addrs, ctx):
    m = fx.build(CASE, side, inp, pe, addrs)
    m.stubs[addrs['sub_763150_' + side]]['default'] = {'ret': inp['has']}
    m.stubs[addrs['sub_726270_' + side]]['default'] = {'ret': inp['rank']}
    return m


SETS = {
    f'set-{n}-{s}': dict(has=h, rank=r, eff=dict(m_secondaryType=s, m_done=0),
                         spr={('derived', 0xEC, 4): web, ('derived', 0xF4, 4): st})
    for n, h, r, st, web in (
        ('no-feat', 0, 0, 0, 0), ('on', 1, 1, 0, 0), ('on-hamstring', 1, 1, 1 << 23, 0),
        ('on-web', 1, 1, 0, 1 << 27), ('on-both', 1, 1, 1 << 23, 1 << 27),
        ('off', 1, 0, 1 << 22, 0), ('off-hamstring', 1, 0, 3 << 22, 1 << 27))
    for s in (0, 1)
}
