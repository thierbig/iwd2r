"""0x4BD740 CGameEffectWebHold::ApplyEffect(this, CGameSprite*).

Attack -2 (0x4BD7D6), DEX -4, move scale 0, icon; ended during a cut scene,
skipped for a creature that is webbed already.  The sound (0x4BD766) and the
dropped-path messages (0x4BD818 inside the inlined Immobilize + 0x4BD8A6 tail,
so TWO DropPath posts per secondary application) fire on the pass that webs
the creature, only when m_secondaryType is set; every later pass short-
circuits on the spell state.

set4 pins m_secondaryType so the sound and both message sends finally run:
PlaySound is stubbed code on both sides (its CSound body is a world of its
own, c4a2e40 owns the real one) with arg_cstr on the CResRef& so the record
carries the pointed-to "CRE_M02" bytes, not the per-image temp pointer.  The
two CMessageDropPath ctors run for real over bump-parity blocks (c4bd900
proved them identical); vptr_norm folds the per-image vtbl stores.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x4BD740, 'CGameEffectWebHold', ('assert', 'icon', 'message'),
               vptr_norm=True,
               extra={'ps_orig': 0x4A2E40,
                      'ps_ours': ('map', '?PlaySoundA@CGameEffect@@QAEXABVCResRef@@'
                                  'PAVCGameSprite@@@Z')})
ANIM = {0x40: dict(name='GetMoveScale', nargs=0, pop=0),
        0x44: dict(name='SetMoveScale', nargs=1, pop=4, arg_masks=[None, 0xFF]),
        0x4C: dict(name='GetMoveScaleDefault', nargs=0, pop=0)}


def build(side, inp, pe, addrs, ctx):
    anim = {k: dict(v, default={'ret': 9}) for k, v in ANIM.items()}
    m = fx.build(CASE, side, inp, pe, addrs, anim=anim)
    m.uc.mem_write(m.game + fx.game_offset(pe, side, 0x43E6, 'm_gameSave', 'm_cutScene'),
                   struct.pack('<I', inp.get('cut', 0)))
    m.add_stub({'name': 'CGameEffect::PlaySound', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [0, None, None],
                'arg_cstr': [None, True, None], 'default': {'ret': 0}})
    return m


SETS = {
    'set1-web': dict(),
    'set2-already': dict(spr={('derived', 0xEC, 4): 1 << 27}),
    'set3-cutscene': dict(cut=1),
    'set4-secondary': dict(eff=dict(m_secondaryType=1)),
}
