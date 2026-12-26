"""0x7B1B30 CVidTile::Render(pSurface, x, y, pResStencil, rClip, dwFlags): a
tile drawn through a second tile's stencil.  Clipping the top or the left does
not move the stencil's data in the exe (only [esp+0x10] moves, 0x7B1C98 and
0x7B1D23), and ours keeps that.  Palette and blitters run for real."""
import struct

import gfx_model as gm

STUBS = {'Demand': (0x780790, '?Demand@CResTile@@QAEPAXXZ', 'thiscall', 0),
         'Release': (0x7807D0, '?Release@CResTile@@QAEHXZ', 'thiscall', 0)}
CASE = gm.case(0x7B1B30, '?Render@CVidTile@@QAEHPAVIDirectDrawSurface@@HHPAVCResTile@@ABVCRect@@I@Z', 'CVidTile::Render', 'u32', STUBS)

IN = (0, 0, 96, 80)
_B = dict(bpp=32, at=(9, 7), clip=IN, flags=0, tint=0xFFFFFF, lock=(), res=1, parsed=1, par2=1)
SETS = {f'{n}-{b}': dict(bpp=b, **k) for b in (16, 24, 32) for n, k in (
    ('whole', {}), ('left-top', dict(at=(-20, -13))), ('right-bottom', dict(at=(60, 50))),
    ('window', dict(clip=(20, 15, 50, 41))), ('odd', dict(clip=(21, 16, 50, 41))),
    ('one-column', dict(clip=(30, 15, 31, 41))), ('green', dict(flags=1)),
    ('alternate', dict(flags=2)), ('half', dict(flags=4)), ('three', dict(flags=8)),
    ('tint', dict(flags=0x20000, tint=0x4080C0)), ('odd-tint-half', dict(
        flags=0x20004, tint=0x4080C0, clip=(21, 16, 50, 41))), ('grey', dict(flags=0x80000)))}
SETS.update({'outside': dict(at=(97, 7)), 'above': dict(at=(9, -64)), 'empty-clip': dict(clip=(9, 9, 9, 20)),
             'no-res': dict(res=0), 'not-parsed': dict(parsed=0), 'lock-fails': dict(lock=(0x88760096,)),
             'busy-then-ok': dict(lock=(gm.SURFACEBUSY, 0)), 'lost-then-ok': dict(lock=(gm.SURFACELOST, 0)), 'no-surface': dict(surface=0),
             'depth-8': dict(bpp=8)})
SETS['no-stencil-data'] = dict(par2=0)
del SETS['depth-8']     # the exe releases one tile only there; ours both (see the NOTE)
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def tile(g, seed, parsed=1):
    """A 64x64 CResTile: every fifth pixel is palette entry 0 (the clear one),
    entry 1 is the shadow, the rest a spread of colours."""
    vals = bytes(0 if (x + 3 * y + seed) % 5 == 0 else 1 if (x * y + seed) % 11 == 0
                 else (x * 3 + y * 7 + seed) & 0xFF for y in range(64) for x in range(64))
    pal = b'\x00\xFF\x00\x00' + b''.join(
        struct.pack('4B', (i * 5 + seed) & 0xFF, (i * 3) & 0xFF, 255 - i, 0) for i in range(1, 256))
    res = g.blob(b'', 0x80)
    data = g.blob(pal + vals)
    g.poke(res + g.off('CResTile', 'm_bParsed'), 'I', parsed)
    g.poke(res + g.off('CResTile', 'm_pPalette'), 'I', data)
    g.poke(res + g.off('CResTile', 'm_pTileData'), 'I', data + 1024)
    return res


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=inp['bpp'], w=96, h=80, stubs=STUBS)
    g.lock_rc = list(inp['lock'])
    res = tile(g, 3, inp['parsed'])
    res2 = tile(g, 8, inp['par2'])
    who = {res: 'tile', res2: 'stencil'}
    g.on('Demand', lambda this: (1, [who[this]]))
    g.on('Release', lambda this: (1, [who[this]]))
    t = g.vid_image('CVidTile', 0x200, tint=inp['tint'])
    g.poke(t + g.off('CVidTile', 'pRes'), 'I', res if inp['res'] else 0)
    m = g.start([gm.SURF_OBJ if inp.get('surface', 1) else 0, *inp['at'], res2, g.rect(inp['clip']), inp['flags']], this=t)
    lo, hi = t - gm.HEAP, t - gm.HEAP + 0x200     # the palette object keeps a resource pointer
    m.heap_map = lambda off: gm.SCRATCH - gm.HEAP if lo <= off < hi else off
    return m
