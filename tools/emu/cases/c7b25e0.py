"""0x7B25E0 CVidTile::BltDualTile8To16(pSurface, lPitch, pData, pDualData,
pResDualTile, nDitherSeed, blitSize, nDataJump, dwFlags): blends this tile
with its dual at the phase the seed gives, each through its own palette,
channel by channel through the 64x64x32 blend table.  The table is built by the
exe inline (0x7B26E9) and by ours in BuildBlendTable; the pixels, the palettes
and the table itself are compared."""
import struct

import gfx_model as gm

CASE = gm.case(0x7B25E0, '?BltDualTile8To16@CVidTile@@QAEHPAGHPAE1PAVCResTile@@EABVCSize@@HI@Z',
               'CVidTile::BltDualTile8To16', 'u32')

_B = dict(f565=True, seed=0, size=(64, 24), jump=0, flags=0, tint=0xFFFFFF)
SETS = {'seed-0': {}, 'seed-7': dict(seed=7), 'seed-8': dict(seed=8), 'seed-128': dict(seed=128),
        'seed-255': dict(seed=255), 'odd-jump': dict(size=(37, 20), jump=27, seed=90),
        '555': dict(f565=False, seed=70), 'tint': dict(flags=0x20000, tint=0x4080C0, seed=33),
        'no-rows': dict(size=(20, 0)), 'one': dict(size=(1, 1), seed=100)}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=16, w=64, h=40, fmt565=inp['f565'])

    def tile(seed):
        pal = b''.join(struct.pack('4B', (i * 5 + seed) & 0xFF, (i * 3 + seed) & 0xFF, (255 - i + seed) & 0xFF, 0)
                       for i in range(256))
        vals = bytes((x * 3 + y * 7 + seed) & 0xFF for y in range(64) for x in range(64))
        res = g.blob(b'', 0x80)
        data = g.blob(pal + vals)
        g.poke(res + g.off('CResTile', 'm_bParsed'), 'I', 1)
        g.poke(res + g.off('CResTile', 'm_pPalette'), 'I', data)
        g.poke(res + g.off('CResTile', 'm_pTileData'), 'I', data + 1024)
        return res, data + 1024
    res, data = tile(3)
    dual, ddata = tile(101)
    t = g.vid_image('CVidTile', 0x200, tint=inp['tint'])
    g.poke(t + g.off('CVidTile', 'pRes'), 'I', res)
    m = g.start([g.pixels(0), g.pitch, data, ddata, dual, inp['seed'],
                 g.blob(struct.pack('<2i', *inp['size'])), inp['jump'], inp['flags']], this=t)
    lo, hi = t - gm.HEAP, t - gm.HEAP + 0x200
    m.heap_map = lambda off: gm.SCRATCH - gm.HEAP if lo <= off < hi else off
    return m
