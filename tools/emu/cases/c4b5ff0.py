"""0x4B5FF0 CGameEffectDisease::sub_4B5FF0(this, CGameSprite*).

One follow-up effect per point of the amount: copy, type 11, duration type 4,
duration 7, 14, 21..., amount counting down, flag bit 2 (0x4B6028-0x4B607B).

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4B5FF0, 'CGameEffectDisease', ('assert', 'isdead'), name='sub_4B5FF0',
               sig='QAEXPAVCGameSprite@@@Z', returns='void')


def build(side, inp, pe, addrs, ctx):
    m = fx.build(CASE, side, inp, pe, addrs,
                 vt_this={4: dict(name='Copy', nargs=0, pop=0,
                                  action=lambda mc, raw: (mc._bump(fx.THIS_SIZE), None))},
                 vt_sprite={0x78: dict(name='AddEffect', nargs=4, pop=16,
                                       arg_masks=[None, None, 0xFF, None, None],
                                       default={'ret': 0})})
    m.stubs[addrs['IsDead_' + side]]['default'] = {'ret': inp.get('dead', 0)}
    return m


SETS = {
    'set1-three': dict(eff=dict(m_effectAmount=3, m_casterLevel=9)),
    'set2-ten': dict(eff=dict(m_effectAmount=10, m_casterLevel=1)),
    'set3-none': dict(eff=dict(m_effectAmount=0)),
    'set4-negative': dict(eff=dict(m_effectAmount=-4)),
    'set5-dead': dict(eff=dict(m_effectAmount=3), dead=1),
}
