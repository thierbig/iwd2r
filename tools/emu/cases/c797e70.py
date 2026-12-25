"""0x797E70 CVidMode::DarkenRect(r, nSurface, rClip): halves every pixel of the
rectangle, the 50% box under floating text.  LockSurface runs for real."""
import gfx_model as gm

CASE = gm.case(0x797E70, '?DarkenRect@CVidMode@@UAEHABVCRect@@I0@Z',
               'CVidMode::DarkenRect', 'u32')

_R = dict(bpp=32, r=(5, 6, 30, 28), clip=(0, 0, 48, 40), lock=())
SETS = {f'{n}-{b}': dict(bpp=b, r=r, clip=(4, 3, 40, 36)) for b in (16, 24, 32) for n, r in (
    ('inside', (5, 6, 30, 28)), ('left-top', (-3, -2, 20, 20)),
    ('right-bottom', (20, 20, 60, 60)), ('around', (0, 0, 47, 39)), ('one', (9, 9, 10, 10)))}
SETS.update({'555': dict(bpp=16, f565=False), 'apart': dict(r=(41, 5, 47, 9), clip=(4, 3, 40, 36)),
             'empty': dict(r=(9, 9, 9, 20)), 'lock-fails': dict(lock=(0x88760096,))})
SETS = {k: dict(_R, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=inp['bpp'], fmt565=inp.get('f565', True))
    g.lock_rc = list(inp['lock'])
    return g.start([g.rect(inp['r']), 0, g.rect(inp['clip'])], this=gm.MODE)
