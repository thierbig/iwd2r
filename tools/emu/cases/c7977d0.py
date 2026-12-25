"""0x7977D0 CVidMode::DrawPoints(pPoints, nPoints, pSurface, lPitch, rSurface,
rgbColor, bClipped): one pixel per point.  Points outside rSurface are skipped
unless bClipped.  ReduceColor (the mode's virtual at +0x118) runs for real."""
import struct

import gfx_model as gm

CASE = gm.case(0x7977D0, '?DrawPoints@CVidMode@@UAEHPAVCPoint@@HPAGHABVCRect@@IH@Z',
               'CVidMode::DrawPoints', 'u32')

PTS = ((0, 0), (5, 3), (47, 39), (10, 10), (11, 10), (4, 3), (40, 36), (39, 35), (20, 2))
OUT = PTS + ((-1, 5), (5, -1), (48, 5), (5, 40), (-30, -30))
SETS = {f'{n}-{b}': dict(bpp=b, pts=p, rect=r, clipped=c) for b in (16, 24, 32) for n, p, r, c in (
    ('whole', PTS, (0, 0, 48, 40), 0), ('window', OUT, (4, 3, 40, 36), 0),
    ('clipped', PTS, (4, 3, 40, 36), 1), ('none', (), (0, 0, 48, 40), 0),
    ('none-clipped', (), (0, 0, 48, 40), 1))}
SETS['depth-8'] = dict(bpp=8, pts=PTS, rect=(0, 0, 48, 40), clipped=0)


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=inp['bpp'])
    p = inp['pts']
    pts = g.blob(struct.pack('<%di' % (2 * len(p)), *[v for q in p for v in q]))
    return g.start([pts, len(p), g.pixels(0), g.pitch, g.rect(inp['rect']), 0x486432,
                    inp['clipped']], this=gm.MODE)
