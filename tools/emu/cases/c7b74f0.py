"""0x7B74F0 CVidBlitter::SoftSrcKeyBlt(pDest, rDest, pSrc, rSrc, dwFlags, pFX):
the keyed software copy; a source pixel equal to the surface's colour key
leaves the destination alone, mirrored or not.  A third of the source is
painted with the key.  The row copies and the locks run for real."""
import struct

import gfx_model as gm

CASE = gm.case(0x7B74F0, '?SoftSrcKeyBlt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z',
               'CVidBlitter::SoftSrcKeyBlt', 'u32')

LR, UD, DDFX = 2, 4, 0x800
_B = dict(src=(5, 6, 25, 18), dst=(20, 9, 0, 0), flags=0, fx=0, lock=(), key=(0x1234, 0x1234))
SETS = {f'{n}-{o}': dict(flags=DDFX if fx else 0, fx=fx or 0, src=(5, 6, 5 + w, 18))
        for o, w in (('even', 20), ('odd', 21), ('one', 1))
        for n, fx in (('plain', None), ('mirror', LR), ('flip', UD), ('both', LR | UD))}
SETS.update({'fx-flag-without-effect': dict(flags=DDFX), 'effect-without-flag': dict(fx=LR),
             'no-rows': dict(src=(5, 6, 25, 6)),
             'dest-lost-then-ok': dict(lock=(gm.SURFACELOST, 0, gm.SURFACEBUSY, 0)),
             'dest-lock-fails': dict(lock=(0x8007000E,)), 'source-lock-fails': dict(lock=(0, 0x80070057)),
             'generic': dict(lock=(0x887600FF,)), 'drawing': dict(lock=(0x8876021C,)),
             'source-object': dict(lock=(0, 0x88760082))})
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, bpp=16)
    g.lock_rc = list(inp['lock'])
    fx = g.blob(struct.pack('<2I', 100, inp['fx']), 0x64)
    g.poke(fx + 0x50, 'I', 0xABCD1234)
    g.color_key = inp['key']
    blitter = gm.CHITIN + g.off('CChitin', 'cVideo', 'CVideo', 'cVidBlitter')
    # Both locked descriptions live in the blitter with side-specific padding;
    # what they hold shows in the pixels and the unlocks.
    m = g.start([gm.SURF_OBJ, g.rect(inp['dst']), gm.SURF_OBJ + 16, g.rect(inp['src']),
                 inp['flags'], fx], this=blitter)
    for i in range(0, 0x1000, 6):           # every third source pixel is the key
        g.write(g.pixels(1) + i, 'H', inp['key'][0])
    lo, hi = blitter - gm.HEAP, blitter - gm.HEAP + 0x120
    m.heap_map = lambda off: gm.SCRATCH - gm.HEAP if lo <= off < hi else off
    return m
