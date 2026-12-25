"""0x4BD920 CGameEffectGreasePool::ApplyEffect(this, CGameSprite*).

A creature that can move is slowed to move scale 1 (0x4BDA08), one that stands
still (scale 0) is left alone.  Later passes only: the first pass adds a sound
and a dropped path.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x4BD920, 'CGameEffectGreasePool', ('assert', 'icon'))
ANIM = {0x40: dict(name='GetMoveScale', nargs=0, pop=0),
        0x44: dict(name='SetMoveScale', nargs=1, pop=4, arg_masks=[None, 0xFF]),
        0x4C: dict(name='GetMoveScaleDefault', nargs=0, pop=0)}


def build(side, inp, pe, addrs, ctx):
    anim = {k: dict(v, default={'ret': inp.get('scale', 9)}) for k, v in ANIM.items()}
    return fx.build(CASE, side, inp, pe, addrs, anim=anim)


SETS = {
    'set1-moving': dict(scale=9),
    'set2-standing': dict(scale=0),
    'set3-slowest': dict(scale=1),
}
