"""0x79E1D0 CVidInf::BKRenderLine(nXFrom, nYFrom, nXTo, nYTo, rSurface,
rgbColor): a line on the locked background.  In software DrawLine runs for
real and clips (its bClipped argument is 0); in 3d both ends and the clip
move by the locked corner."""
import gfx_model as gm

STUBS = {'Line3d': (0x7BC250, '?DrawLine3d@CVidMode@@QAEHHHHHABVCRect@@I@Z', 'thiscall', 6)}
CASE = gm.case(0x79E1D0, '?BKRenderLine@CVidInf@@QAEHHHHHABVCRect@@I@Z',
               'CVidInf::BKRenderLine', 'u32', STUBS)

_B = dict(is3d=0, bpp=32, ends=(3, 4, 40, 30), clip=(0, 0, 48, 40), locked=1)
SETS = {'soft-32': {}, 'soft-24': dict(bpp=24), 'soft-16': dict(bpp=16),
        'soft-cut': dict(ends=(-9, 2, 60, 35), clip=(5, 6, 40, 30)),
        'soft-outside': dict(ends=(-9, -2, -3, 35)), 'not-locked': dict(locked=0),
        '3d': dict(is3d=1), '3d-back': dict(is3d=1, ends=(40, 30, -3, 4), clip=(5, 6, 40, 30))}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=inp['bpp'], is3d=inp['is3d'], stubs=STUBS)
    desc = gm.MODE + g.off('CVidInf', 'm_SurfaceDesc')
    g.poke(desc + 0x10, 'i', g.pitch)
    g.poke(desc + 0x24, 'I', g.pixels(0) if inp['locked'] else 0)
    g.poke(gm.MODE + g.off('CVidInf', 'm_rLockedRect'), '4i', 100, 60, 148, 100)
    g.on('Line3d', lambda this, a, b, c, d, r, rgb: (9, [a, b, c, d, g.rd_rect(r), hex(rgb)]))
    return g.start([*inp['ends'], g.rect(inp['clip']), 0x3264C8], this=gm.MODE)
