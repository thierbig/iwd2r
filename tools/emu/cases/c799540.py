"""0x799540 CVidMode::OutlinePoly(pPoly, nVertices, rSurface, rgbColor,
ptOffset): the closed outline of a polygon given in world coordinates, drawn
relative to ptOffset + the surface rectangle's corner.  LockSurface and the
line drawers run for real, so the pixels are compared."""
import struct

import gfx_model as gm

STUBS = {'Poly3d': (0x7BD090, '?OutlinePoly3d@CVidMode@@QAEHPBVCPoint@@FABVCRect@@IABV2@@Z',
                    'thiscall', 5)}
CASE = gm.case(0x799540, '?OutlinePoly@CVidMode@@UAEHPBVCPoint@@FABVCRect@@IABV2@@Z',
               'CVidMode::OutlinePoly', 'u32', STUBS)

QUAD = ((110, 208), (130, 212), (127, 230), (108, 224))
CUT = ((90, 190), (140, 212), (170, 260), (104, 236), (95, 220))
_B = dict(bpp=32, is3d=0, poly=QUAD, rect=(0, 0, 48, 40), off=(100, 200), n=None, lock=())
SETS = {f'{n}-{b}': dict(bpp=b, **k) for b in (16, 24, 32) for n, k in (
    ('quad', {}), ('window', dict(rect=(6, 5, 44, 37))), ('cut', dict(poly=CUT, rect=(3, 2, 40, 36))),
    ('point', dict(poly=QUAD[:1])), ('line', dict(poly=QUAD[:2])))}
SETS.update({'no-vertices': dict(n=0), 'negative': dict(n=-1), 'empty': dict(rect=(5, 5, 5, 20)),
             '3d': dict(is3d=1), '555': dict(bpp=16, f565=False), 'lock-fails': dict(lock=(0x88760096,))})
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=inp['bpp'], is3d=inp['is3d'],
               fmt565=inp.get('f565', True), stubs=STUBS)
    g.lock_rc = list(inp['lock'])
    p = inp['poly']
    n = len(p) if inp['n'] is None else inp['n']
    pts = g.blob(struct.pack('<%di' % (2 * len(p)), *[v for q in p for v in q]))
    off = g.blob(struct.pack('<2i', *inp['off']))
    g.on('Poly3d', lambda this, pp, k, r, rgb, o: (
        5, [pp == pts, k & 0xFFFF, g.rd_rect(r), hex(rgb), g.read(o, '2i')]))
    return g.start([pts, n, g.rect(inp['rect']), 0xC86432, off], this=gm.MODE)
