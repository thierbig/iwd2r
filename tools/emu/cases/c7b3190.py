"""0x7B3190 CVidBitmap::RenderDirect(nSurface, x, y, rClip, dwFlags, bDemanded):
an 8 or 24-bit bitmap, stored bottom row first, clipped onto a locked surface.
Every blitter below runs for real on both sides at 16, 24 and 32 bits."""
import struct

import gfx_model as gm

STUBS = {'Demand': (0x77EC60, '?Demand@CResBitmap@@QAEPAXXZ', 'thiscall', 0),
         'Release': (0x77F190, '?Release@CResBitmap@@QAEHXZ', 'thiscall', 0),
         'Direct3d': (0x7C7070, '?RenderDirect3d@CVidBitmap@@QAEHHHABVCRect@@IE@Z', 'thiscall', 5),
         # the HD pack's portraits, off without a pack
         'Portrait': (None, '?Drawn@portrait_art@render@@YAXAAVCVidBitmap@@HHHABURECT@@I@Z', 'cdecl', 6)}
CASE = gm.case(0x7B3190, '?RenderDirect@CVidBitmap@@QAEHHHHABVCRect@@IE@Z', 'CVidBitmap::RenderDirect',
               'u32', STUBS)
IN = (0, 0, 64, 48)
_B = dict(bpp=32, bits=8, size=(21, 14), at=(9, 7), clip=IN, flags=0, tint=0xFFFFFF, demanded=0, is3d=0, res=1,
          double=0, bright=0, lock=(), add=0)
SETS = {f'{n}-{bits}to{b}': dict(bpp=b, bits=bits, **k) for b in (16, 24, 32) for bits in (8, 24) for n, k in (
    ('whole', {}), ('even', dict(size=(20, 14))), ('window', dict(clip=(13, 10, 24, 16))),
    ('right-bottom', dict(at=(0, 0), clip=(0, 0, 18, 11))), ('left-top', dict(at=(-6, -5), clip=(0, 0, 12, 8))),
    ('one-column', dict(clip=(13, 10, 14, 16))), ('tint', dict(flags=0x20000, tint=0x4080C0)),
    ('transparent', dict(flags=1)), ('add', dict(flags=0x40000, add=0x302010)), ('bright', dict(bright=30)),
    ('double', dict(size=(9, 6), double=1)))}
SETS.update({'larger-clip-outside': dict(at=(100, 100), clip=(0, 0, 5, 5)), 'empty-clip': dict(clip=(5, 5, 5, 9)),
             'no-res': dict(res=0), 'demanded': dict(demanded=1), 'four-bit': dict(bits=4),
             'four-bit-demanded': dict(bits=4, demanded=1), 'lock-fails': dict(lock=(0x88760096,)), 'in-3d': dict(is3d=1),
             'lock-fails-demanded': dict(lock=(0x88760096,), demanded=1)})
del SETS['larger-clip-outside']          # a negative blit size: the exe draws outside the surface
# The exe's blitter runs away on a one-pixel clip at three depth pairs (deterministic,
# ours terminates): 24to16 dies at 0x7b3769 (epilogue reads this+0xA4 through a cursor
# edi the loop left advanced, 115 writes), 8to24 spins 0x7ccdff-0x7cce2b for 1.07M
# instructions / 304k writes, 24to24 exhausts the 2M budget at 210k writes - for a
# 1x6-pixel clip.  Width-1 blits are proven where the exe handles them (8to16, 8to32,
# 24to32); the runaway pairs are unrunnable, see evidence Notes.
del SETS['one-column-24to16'], SETS['one-column-8to24'], SETS['one-column-24to24']
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=inp['bpp'], w=64, h=48, is3d=inp['is3d'], stubs=STUBS)
    g.lock_rc, g.brightness = list(inp['lock']), inp['bright']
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
    g.on('Demand', lambda this: (1, [this == res]))
    g.on('Release', lambda this: (1, [this == res]))
    g.on('Direct3d', lambda this, x, y, clip, fl, d: (7, [this == v, x, y, g.rd_rect(clip), hex(fl), d & 0xFF]))
    g.on('Portrait', lambda *_: (0, None))
    m = g.start([1, *inp['at'], g.rect(inp['clip']), inp['flags'], inp['demanded']], this=v)
    lo, hi = v - gm.HEAP, v - gm.HEAP + 0x200
    m.heap_map = lambda off: gm.SCRATCH - gm.HEAP if lo <= off < hi else off
    m.at_end.append(lambda: ['bits per pixel', g.read(v + g.off('CVidBitmap', 'm_nBitCount'), 'h')[0]])
    return m
