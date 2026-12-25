"""0x4BD740 CGameEffectWebHold::ApplyEffect(this, CGameSprite*).

Attack -2 (0x4BD7D6), DEX -4, move scale 0, icon; ended during a cut scene,
skipped for a creature that is webbed already.  Later passes only: the first
pass adds a sound and a dropped path.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x4BD740, 'CGameEffectWebHold', ('assert', 'icon'))
ANIM = {0x40: dict(name='GetMoveScale', nargs=0, pop=0),
        0x44: dict(name='SetMoveScale', nargs=1, pop=4, arg_masks=[None, 0xFF]),
        0x4C: dict(name='GetMoveScaleDefault', nargs=0, pop=0)}


def build(side, inp, pe, addrs, ctx):
    anim = {k: dict(v, default={'ret': 9}) for k, v in ANIM.items()}
    m = fx.build(CASE, side, inp, pe, addrs, anim=anim)
    m.uc.mem_write(m.game + fx.game_offset(pe, side, 0x43E6, 'm_gameSave', 'm_cutScene'),
                   struct.pack('<I', inp.get('cut', 0)))
    return m


SETS = {
    'set1-web': dict(),
    'set2-already': dict(spr={('derived', 0xEC, 4): 1 << 27}),
    'set3-cutscene': dict(cut=1),
}
