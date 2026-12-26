"""0x79DF60 CVidInf::BKRender(pVidCell, x, y, dwFlags, nTransVal): the unclipped
form.  In 3d it clears as many texels as the locked rectangle needs: full
512-texel rows when the driver packs rows (CVideo +0x13A), tight rows if not."""
import gfx_model as gm

STUBS = {'Render': (0x7AE5D0, '?Render@CVidCell@@UAEHPAGHHHIH@Z', 'thiscall', 6),
         'Render3d': (0x7C4960, '?Render3d@CVidCell@@QAEHHHIH@Z', 'thiscall', 4)}
CASE = gm.case(0x79DF60, '?BKRender@CVidInf@@QAEHPAVCVidCell@@HHIH@Z',
               'CVidInf::BKRender', 'u32', STUBS, dict(texels=gm.TEXELS, vt_cell=gm.VT_CELL))

_B = dict(is3d=0, x=7, y=-5, flags=0x200, trans=77, locked=1, rows=0)
SETS = {'soft': {}, 'soft-negative': dict(trans=-1, flags=0x80000101), 'not-locked': dict(locked=0),
        '3d-tight': dict(is3d=1), '3d-rows': dict(is3d=1, rows=1, flags=0x101, x=-9)}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=inp['is3d'], stubs=STUBS)
    cell = g.blob(g.a('vt_cell').to_bytes(4, 'little'), 0x200)
    desc = gm.MODE + g.off('CVidInf', 'm_SurfaceDesc')
    g.poke(desc + 0x10, 'i', g.pitch)
    g.poke(desc + 0x24, 'I', g.pixels(0) if inp['locked'] else 0)
    g.poke(gm.MODE + g.off('CVidInf', 'm_rLockedRect'), '4i', 100, 60, 148, 97)
    g.poke(gm.CHITIN + g.off('CChitin', 'cVideo', 'CVideo', 'field_13A'), 'I', inp['rows'])
    g.on('Render', lambda this, s, p, x, y, f, t: (
        41, [this == cell, s - g.pixels(0), p, x, y, hex(f), t]))
    g.on('Render3d', lambda this, x, y, f, t: (42, [this == cell, x, y, hex(f), t]))
    m = g.start([cell, inp['x'], inp['y'], inp['flags'], inp['trans']], this=gm.MODE)
    if inp['is3d']:
        g.clears(g.a('texels'), 0x100000, 'texImageData')
    return m
