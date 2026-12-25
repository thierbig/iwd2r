"""0x7C6B80 CVidBitmap::Render3d(x, y, rClip, dwFlags, bDemanded): a bitmap in
512x512 textures, the last row first.  A tint OR a brightness setting picks the
tinted 24-bit blit; blitters and RenderTexture (0x7C6800) run for real."""
import struct

import gfx_model as gm

STUBS = {'Demand': (0x77EC60, '?Demand@CResBitmap@@QAEPAXXZ', 'thiscall', 0),
         'Release': (0x77F190, '?Release@CResBitmap@@QAEHXZ', 'thiscall', 0),
         'Clear': (0x79D030, '?FXClear@CVidInf@@SAXPAXH@Z', ('stdcall', 'cdecl'), 2)}
CASE = gm.case(0x7C6B80, '?Render3d@CVidBitmap@@QAEHHHABVCRect@@IE@Z', 'CVidBitmap::Render3d', 'u32', STUBS, gl=True,
               data={'texels': gm.TEXELS})
_B = dict(bits=8, size=(21, 14), at=(9, 7), clip=(0, 0, 64, 48), flags=0, tint=0xFFFFFF, add=0, demanded=0, bright=0, res=1,
          double=0, full=0)
SETS = {f'{n}-{bits}': dict(bits=bits, **k) for bits in (8, 24) for n, k in (
    ('whole', {}), ('even', dict(size=(20, 14))), ('window', dict(clip=(13, 10, 24, 16))), ('left-top', dict(at=(-6, -5))),
    ('right', dict(at=(65, 7))), ('left', dict(at=(-22, 7))), ('below', dict(at=(9, 49))), ('above', dict(at=(9, -15))),
    ('tint', dict(flags=0x20000, tint=0x4080C0)), ('add', dict(flags=0x40000, add=0x302010)),
    ('transparent', dict(flags=1)), ('transparent-tint', dict(flags=0x20001, tint=0x4080C0)), ('bright', dict(bright=30)),
    ('bright-tint', dict(bright=30, flags=0x20000, tint=0x4080C0)), ('double', dict(size=(9, 6), double=1)),
    ('wide', dict(size=(516, 3))), ('tall', dict(size=(3, 515))), ('demanded', dict(demanded=1)))}
SETS.update({'empty-clip': dict(clip=(5, 5, 5, 9)), 'no-res': dict(res=0), 'four-bit': dict(bits=4),
             'four-bit-demanded': dict(bits=4, demanded=1), 'full-texture': dict(full=1)})
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, w=64, h=48, is3d=1, stubs=STUBS, gl=True)
    g.brightness = inp['bright']
    w, h = inp['size']
    row = (w * inp['bits'] // 8 + 3) & ~3
    data = bytes((x * 3 + y * 17 + 5) & 0xFF if (x + y) % 5 else 0 for y in range(h) for x in range(row))
    pal = b'\0\xFF\0\0' + b''.join(struct.pack('4B', (i * 5) & 0xFF, (i * 3) & 0xFF, 255 - i, 0) for i in range(1, 256))
    info = g.blob(struct.pack('<IiiHHIIiiII', 40, w, h, 1, inp['bits'], 0, 0, 0, 0, 0, 0))
    res = g.res('CResBitmap', bParsed=1, pBitmapInfoHeader=info, pBitmapData=g.blob(data), pColorTable=g.blob(pal),
                nXWords=row // 4)
    v = g.vid_image('CVidBitmap', 0x200, tint=inp['tint'], add=inp['add'])
    g.poke(v + g.off('CVidBitmap', 'pRes'), 'I', res if inp['res'] else 0)
    g.poke(v + g.off('CVidBitmap', 'm_bDoubleSize'), 'I', inp['double'])
    g.poke(gm.CHITIN + g.off('CChitin', 'cVideo') + g.off('CVideo', 'field_13A'), 'I', inp['full'])
    g.on('Demand', lambda this: (1, [this == res]))
    g.on('Release', lambda this: (1, [this == res]))
    g.on('Clear', lambda p, n: (0, [p == g.a('texels'), n]))
    m = g.start([*inp['at'], g.rect(inp['clip']), inp['flags'], inp['demanded']], this=v)
    lo, hi = v - gm.HEAP, v - gm.HEAP + 0x200     # the palette object keeps a resource pointer
    m.heap_map = lambda off: gm.SCRATCH - gm.HEAP if lo <= off < hi else off
    return m
