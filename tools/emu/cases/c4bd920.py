"""0x4BD920 CGameEffectGreasePool::ApplyEffect(this, CGameSprite*).

A creature that can move is slowed to move scale 1 (0x4BDA08), one that stands
still (scale 0) is left alone.  When m_secondaryType is set the first pass
builds a CResRef("CRE_M01") on the stack (0x4bd944-0x4bd94e), calls
CGameEffect::PlaySound (0x4bd956) and posts a dropped path (new 0xC at
0x4bda17, AddMessage 0x4bda47); every later pass leaves those out.

set4 pins m_secondaryType so that whole gate arm finally runs: PlaySound is
stubbed code on both sides (its CSound body is a world of its own, c4a2e40
owns the real one) with arg_cstr on the CResRef& so the record carries the
pointed-to "CRE_M01" bytes, not the per-image temp pointer; the message group
gives bump-parity new + AddMessage and vptr_norm folds the DropPath vtbl
store.  The malloc-fail arm (je 0x4bda23) stays unreachable: bump new never
returns NULL.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4BD920, 'CGameEffectGreasePool', ('assert', 'icon', 'message'),
               vptr_norm=True,
               extra={'ps_orig': 0x4A2E40,
                      'ps_ours': ('map', '?PlaySoundA@CGameEffect@@QAEXABVCResRef@@'
                                  'PAVCGameSprite@@@Z')})
ANIM = {0x40: dict(name='GetMoveScale', nargs=0, pop=0),
        0x44: dict(name='SetMoveScale', nargs=1, pop=4, arg_masks=[None, 0xFF]),
        0x4C: dict(name='GetMoveScaleDefault', nargs=0, pop=0)}


def build(side, inp, pe, addrs, ctx):
    anim = {k: dict(v, default={'ret': inp.get('scale', 9)}) for k, v in ANIM.items()}
    m = fx.build(CASE, side, inp, pe, addrs, anim=anim)
    m.add_stub({'name': 'CGameEffect::PlaySound', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [0, None, None],
                'arg_cstr': [None, True, None], 'default': {'ret': 0}})
    return m


SETS = {
    'set1-moving': dict(scale=9),
    'set2-standing': dict(scale=0),
    'set3-slowest': dict(scale=1),
    'set4-secondary': dict(eff=dict(m_secondaryType=1)),
}
