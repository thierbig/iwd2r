"""0x79DE50 CVidInf::BKRender(pVidCell, x, y, rClip, bDemanded, dwFlags): a cell
drawn into the locked background.  In software it is the cell's virtual Render
on the locked surface; in 3d the shared texel buffer is cleared whole and the
position and the clip move by the locked rectangle's corner."""
import gfx_model as gm

STUBS = {'Render': (0x7AF060, '?Render@CVidCell@@UAEHPAGHHHABVCRect@@EIABVCPoint@@@Z', 'thiscall', 8),
         'Render3d': (0x7C4E20, '?Render3d@CVidCell@@QAEHHHABVCRect@@EI@Z', 'thiscall', 5)}
CASE = gm.case(0x79DE50, '?BKRender@CVidInf@@QAEHPAVCVidCell@@HHABVCRect@@EI@Z',
               'CVidInf::BKRender', 'u32', STUBS, dict(texels=gm.TEXELS, vt_cell=gm.VT_CELL))

_B = dict(is3d=0, x=7, y=-5, clip=(3, 4, 40, 30), dem=0, flags=0x200, locked=1)
SETS = {'soft': {}, 'soft-demanded': dict(dem=1, flags=0x80000101), 'not-locked': dict(locked=0),
        '3d': dict(is3d=1), '3d-demanded': dict(is3d=1, dem=1, flags=0x101, x=-9)}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=inp['is3d'], stubs=STUBS)
    cell = g.blob(g.a('vt_cell').to_bytes(4, 'little'), 0x200)
    desc = gm.MODE + g.off('CVidInf', 'm_SurfaceDesc')
    g.poke(desc + 0x10, 'i', g.pitch)
    g.poke(desc + 0x24, 'I', g.pixels(0) if inp['locked'] else 0)
    g.poke(gm.MODE + g.off('CVidInf', 'm_rLockedRect'), '4i', 100, 60, 148, 100)
    g.on('Render', lambda this, s, p, x, y, r, d, f, pt: (
        41, [this == cell, s - g.pixels(0), p, x, y, g.rd_rect(r), d & 0xFF, hex(f), g.read(pt, '2i')]))
    g.on('Render3d', lambda this, x, y, r, d, f: (
        42, [this == cell, x, y, g.rd_rect(r), d & 0xFF, hex(f)]))
    m = g.start([cell, inp['x'], inp['y'], g.rect(inp['clip']), inp['dem'], inp['flags']], this=gm.MODE)
    if inp['is3d']:
        g.clears(g.a('texels'), 0x100000, 'texImageData')
    return m
