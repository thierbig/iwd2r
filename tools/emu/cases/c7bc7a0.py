"""0x7BC7A0 CVidMode::DrawRecticle3d(rd, rClip, rgbColor): the selection
circle with its four gaps and pie lines through OpenGL.  The lines run
for real down to OpenGL, each starting where its (stubbed) arc says it ended."""
import struct

import gfx_model as gm

STUBS = {k: (a, '?DrawEllipse%sOctant3d@CVidMode@@QAEHHHHHHPAEPBVCRect@@I@Z' % k, 'thiscall', 8)
         for k, a in (('H', 0x7BCBB0), ('V', 0x7BCE20))}
CASE = gm.case(0x7BC7A0, '?DrawRecticle3d@CVidMode@@QAEHABUCVIDMODE_RECTICLE_DESCRIPTION@@ABVCRect@@I@Z',
               'CVidMode::DrawRecticle3d', 'u32', STUBS, gl=True)
# rd: xAxis yAxis, pie point x y, pie piece x y, gap x y (SHORTs after the centre)
_B = dict(pt=(60, 50), rd=(20, 14, 7, 5, 2, 1, 4, 3), clip=(0, 0, 120, 100))
SETS = {'ground': {}, 'big': dict(rd=(40, 30, 12, 10, 4, 3, 9, 7)), 'no-gap': dict(rd=(20, 14, 0, 0, 0, 0, 0, 0)),
        'tall': dict(rd=(14, 20, 5, 7, 1, 2, 3, 4)), 'cut': dict(clip=(45, 40, 70, 57)),
        'outside': dict(pt=(300, 300))}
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
    rd = g.blob(b'', 0x40)
    g.poke(rd, '2i8h', *inp['pt'], *inp['rd'])
    return g.start([rd, g.rect(inp['clip']), 0x3264C8], this=gm.MODE)
