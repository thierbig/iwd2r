"""0x7BC580 CVidMode::DrawEllipse3d(ptCenter, axis, rClip, rgbColor): the
eight arcs of an ellipse through OpenGL.  GetEllipseArcPixelList runs
for real; the octants record their start, length, direction and pixel list."""
import struct

import gfx_model as gm

STUBS = {k: (a, '?DrawEllipse%sOctant3d@CVidMode@@QAEHHHHHHPAEPBVCRect@@I@Z' % k, 'thiscall', 8)
         for k, a in (('H', 0x7BCBB0), ('V', 0x7BCE20))}
CASE = gm.case(0x7BC580, '?DrawEllipse3d@CVidMode@@QAEHABVCPoint@@ABVCSize@@ABVCRect@@I@Z',
               'CVidMode::DrawEllipse3d', 'u32', STUBS, gl=True)
_B = dict(pt=(24, 20), axis=(14, 9), clip=(0, 0, 48, 40))
SETS = {'wide': {}, 'tall': dict(axis=(9, 14)), 'circle': dict(axis=(12, 12)),
        'cut': dict(clip=(14, 13, 30, 27)), 'outside': dict(pt=(200, 200)), 'small': dict(axis=(3, 2))}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, stubs=STUBS, gl=True)
    # The octants are compared by what they are asked to draw: ours centres
    # their points on the pixel (+0.5) on purpose, see the NOTE at 0x7BCBB0.
    seen = []

    def octant(k):
        def fn(this, x, y, n, dx, dy, pix, clip, rgb):
            seen.append(k)
            c = n if n < 0x80000000 else 0
            return len(seen) * 5 + 11, [x, y, n, dx, dy, g.read(pix, '%dB' % c), g.rd_rect(clip), hex(rgb)]
        return fn
    g.on('H', octant('H'))
    g.on('V', octant('V'))
    two = lambda v: g.blob(struct.pack('<2i', *v))
    return g.start([two(inp['pt']), two(inp['axis']), g.rect(inp['clip']), 0x3264C8], this=gm.MODE)
