"""0x79E0D0 CVidInf::BKRenderEllipse(ptCenter, axes, rClip, rgbColor): an
ellipse on the locked background.  In software DrawEllipse runs for real on
the locked surface; in 3d the centre and the clip move by the locked corner."""
import struct

import gfx_model as gm

STUBS = {'Ellipse3d': (0x7BC580, '?DrawEllipse3d@CVidMode@@QAEHABVCPoint@@ABVCSize@@ABVCRect@@I@Z',
                       'thiscall', 4)}
CASE = gm.case(0x79E0D0, '?BKRenderEllipse@CVidInf@@QAEHABVCPoint@@ABVCSize@@ABVCRect@@I@Z',
               'CVidInf::BKRenderEllipse', 'u32', STUBS)

_B = dict(is3d=0, bpp=32, pt=(24, 20), axes=(14, 9), clip=(0, 0, 48, 40), locked=1)
SETS = {'soft-32': {}, 'soft-24': dict(bpp=24), 'soft-16': dict(bpp=16),
        'soft-clip': dict(clip=(14, 13, 30, 27), pt=(20, 20)), 'tall': dict(axes=(8, 15)),
        'not-locked': dict(locked=0), '3d': dict(is3d=1)}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=inp['bpp'], is3d=inp['is3d'], stubs=STUBS)
    desc = gm.MODE + g.off('CVidInf', 'm_SurfaceDesc')
    g.poke(desc + 0x10, 'i', g.pitch)
    g.poke(desc + 0x24, 'I', g.pixels(0) if inp['locked'] else 0)
    g.poke(gm.MODE + g.off('CVidInf', 'm_rLockedRect'), '4i', 100, 60, 148, 100)
    g.on('Ellipse3d', lambda this, p, a, r, c: (
        1, [g.read(p, '2i'), g.read(a, '2i'), g.rd_rect(r), hex(c)]))
    two = lambda v: g.blob(struct.pack('<2i', *v))
    return g.start([two(inp['pt']), two(inp['axes']), g.rect(inp['clip']), 0x3264C8], this=gm.MODE)
