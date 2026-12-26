"""0x5653D0 IcewindCGameEffectForceMovementRate::ApplyEffect(this, CGameSprite*).

Flags 0 adds to the default speed, 1 sets it, 2 takes a percentage of it with
the whole dword amount (0x565470).  Later passes only.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).
"""
import effect_fixture as fx

CASE = fx.case(0x5653D0, 'IcewindCGameEffectForceMovementRate', ('assert',))
ANIM = {0x40: dict(name='GetMoveScale', nargs=0, pop=0),
        0x44: dict(name='SetMoveScale', nargs=1, pop=4, arg_masks=[None, 0xFF]),
        0x4C: dict(name='GetMoveScaleDefault', nargs=0, pop=0)}


def build(side, inp, pe, addrs, ctx):
    anim = {k: dict(v, default={'ret': inp.get('scale', 9)}) for k, v in ANIM.items()}
    return fx.build(CASE, side, inp, pe, addrs, anim=anim)


SETS = {
    f'set-f{f}-{a}{"-stop" if not s else ""}': dict(eff=dict(m_dwFlags=f, m_effectAmount=a), scale=s)
    for f in (0, 1, 2) for a in (50, 150, 200, 300, 1000, -50) for s in (9, 0)
}
