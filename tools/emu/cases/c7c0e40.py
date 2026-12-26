"""0x7C0E40 CVidPoly::IsPtInPoly(pPoly, nPoly, pt): a point is inside when it
lies on an edge, or an odd number of edges cross the vertical above it.  A
static function; CalculateLineVIntersection runs for real.  One set per point
of a grid laid over the polygons, corners and edges included."""
import struct

import gfx_model as gm

CASE = gm.case(0x7C0E40, '?IsPtInPoly@CVidPoly@@SAEPBVCPoint@@FABV2@@Z', 'CVidPoly::IsPtInPoly',
               'u8', convention='cdecl')
QUAD = ((10, 8), (30, 12), (27, 30), (8, 24))
STAR = ((20, 0), (25, 15), (40, 15), (28, 24), (33, 40), (20, 30), (7, 40), (12, 24), (0, 15), (15, 15))
BOX = ((0, 0), (20, 0), (20, 20), (0, 20))
SETS = {f'{n}-{x}-{y}': dict(p=p, pt=(x, y)) for n, p, xs, ys in (
    ('quad', QUAD, (7, 8, 10, 20, 27, 30), (7, 8, 10, 12, 24, 27)),
    ('star', STAR, (0, 7, 13, 20, 25), (0, 15, 20, 31)),
    ('box', BOX, (0, 10, 20, 21), (0, 10, 20, 21))) for x in xs for y in ys}
SETS.update({'one-hit': dict(p=QUAD[:1], pt=(10, 8)), 'one-x': dict(p=QUAD[:1], pt=(10, 9)),
             'one-y': dict(p=QUAD[:1], pt=(11, 8)), 'line-hit': dict(p=((0, 0), (20, 10)), pt=(10, 5)),
             'line-miss': dict(p=((0, 0), (20, 10)), pt=(10, 6)), 'line-off': dict(p=((0, 0), (20, 10)), pt=(30, 5)),
             'none': dict(p=QUAD, n=0, pt=(1, 1)), 'null': dict(p=QUAD, null=1, pt=(1, 1))})


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx)
    p = inp['p']
    pts = g.blob(struct.pack('<%di' % (2 * len(p)), *[v for q in p for v in q]))
    return g.start([0 if inp.get('null') else pts, inp.get('n', len(p)),
                    g.blob(struct.pack('<2i', *inp['pt']))], conv='cdecl')
