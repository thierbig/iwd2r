"""0x7980E0 CVidMode::DrawRect(r, nSurface, rClip, rgbColor): the four edge
lines of a rectangle on a locked surface, clipped to rClip.

Everything below it runs for real on both sides (LockSurface, DrawLine16/24/32
and the clipper), so the pixels are compared.  The exe unlocks surface 0
whatever was locked (0x79873C-0x798763, the inlined UnLockSurface); every
caller locks surface 0, and so do the sets.
"""
import gfx_model as gm

STUBS = {'DrawRect3d': (0x7BC500, '?DrawRect3d@CVidMode@@QAEHABVCRect@@0I@Z', 'thiscall', 3)}
CASE = gm.case(0x7980E0, '?DrawRect@CVidMode@@UAEHABVCRect@@I0I@Z',
               'CVidMode::DrawRect', 'u32', STUBS)

_B = dict(bpp=32, is3d=0, r=(5, 6, 30, 28), clip=(0, 0, 48, 40), rgb=0x3264C8, lock=())
SETS = {
    'inside-32': {}, 'inside-24': dict(bpp=24), 'inside-16': dict(bpp=16),
    'inside-555': dict(bpp=16, f565=False),
    **{f'{n}-{b}': dict(bpp=b, r=r, clip=(4, 3, 40, 36)) for b in (16, 24, 32)
       for n, r in (('left-top', (-3, -2, 20, 20)), ('right-bottom', (20, 20, 60, 60)),
                    ('around', (0, 0, 47, 39)), ('exact', (4, 3, 40, 36)))},
    'no-such-depth': dict(bpp=8), 'lock-fails': dict(lock=(0x88760096,)),
    'lost-then-ok': dict(lock=(gm.SURFACELOST, 0)), '3d': dict(is3d=1),
}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=inp['bpp'], is3d=inp['is3d'],
               fmt565=inp.get('f565', True), stubs=STUBS)
    g.lock_rc = list(inp['lock'])
    g.on('DrawRect3d', lambda this, r, c, rgb: (77, [g.rd_rect(r), g.rd_rect(c), hex(rgb)]))
    return g.start([g.rect(inp['r']), 0, g.rect(inp['clip']), inp['rgb']], this=gm.MODE)
