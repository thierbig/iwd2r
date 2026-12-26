"""0x7D6240 CVidPalette::RealizeResource3d(pDest, dwFlags, pAffects, nTransVal):
a resource palette with tint, add and light for the OpenGL renderer.  The
range adds invert a byte (`not al` 0x7D64C6, `and 0xff`), not an int.  The whole
destination table is compared, with the callees running for real."""
import struct

import gfx_model as gm

CASE = gm.case(0x7D6240, '?RealizeResource3d@CVidPalette@@QAEXPAIIPAUCVIDIMG_PALETTEAFFECT@@I@Z',
               'CVidPalette::RealizeResource3d', 'void', gl=True)
A, B, C = 0x4080C0, 0x20A060, 0x103050
_B = dict(flags=0, trans=255, entries=256, tint=0xFFFFFF, add=0, light=0x080808, rt=0, tp=1, ra=0, ap=1,
          rl=0, lp=1, suppress=0, au=7, fade=20, gtint=0xFFFFFF, bright=0, gamma=0, clear=0x00FF00, second=0x010203)
SETS = {
    'plain': {}, 'trans': dict(flags=2, trans=100), 'clear': dict(flags=1), 'clear-other': dict(flags=1, clear=0x123456),
    'shadow': dict(flags=4), 'shadow-trans': dict(flags=6, trans=90), 'no-shadow-entry': dict(flags=0x4000000),
    'three-entries': dict(entries=217), 'black-shadow': dict(second=0, bright=30), 'black-shadow-kept': dict(second=0, bright=30, flags=0x4000000),
    'reserve-one': dict(flags=0x400000, second=0, bright=30), 'reserve-none': dict(flags=0x800000, bright=30),
    'tint': dict(flags=0x20000, tint=A), 'global-tint': dict(flags=0x10000, gtint=B),
    'both-tints': dict(flags=0x30000, tint=A, gtint=B), 'add': dict(flags=0x40000, add=B),
    'light': dict(flags=0x200000, light=0x100C06), 'light-clamps': dict(flags=0x200000, light=0xFFFFFF),
    'range-tint': dict(rt=A), 'range-tint-pulse': dict(rt=A, tp=9), 'range-tint-falls': dict(rt=A, tp=5, au=8),
    'range-add': dict(ra=C), 'range-add-0': dict(ra=C, ap=0), 'range-add-pulse': dict(ra=B, ap=9),
    'range-add-falls': dict(ra=B, ap=5, au=8), 'range-add-and-add': dict(ra=C, flags=0x40000, add=A),
    'range-light': dict(rl=C), 'range-light-pulse': dict(rl=C, lp=9), 'range-light-falls': dict(rl=C, lp=5, au=8),
    'suppress-light': dict(rl=C, lp=9, ra=B, ap=30, rt=A, suppress=1), 'suppress-add': dict(ra=B, ap=9, rt=A, suppress=1),
    'suppress-larger-light': dict(rl=C, lp=30, ra=B, ap=5, rt=A, suppress=1, au=17),
    'suppress-add-only-fade': dict(ra=B, ap=9, rt=A, suppress=1, fade=6), 'suppress-none': dict(rt=A, suppress=1),
    'suppress-other-range': dict(ra=B, ap=9, rt=A, suppress=2),
    'brightness': dict(bright=30, gamma=2, flags=0x70000, tint=A, add=C),
}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, gl=True)
    if g.fade != inp['fade'] or g.global_tint != inp['gtint'] or g.brightness != inp['bright']:
        g.poke(gm.MODE + g.off('CVidMode', 'm_nFade'), 'B', inp['fade'])
        g.poke(gm.MODE + g.off('CVidMode', 'rgbGlobalTint'), 'I', inp['gtint'])
        g.poke(gm.MODE + g.off('CVidMode', 'm_nBrightnessCorrection'), 'B', inp['bright'])
        g.poke(gm.MODE + g.off('CVidMode', 'm_nGammaCorrection'), 'B', inp['gamma'])
    g.poke(gm.CHITIN + g.off('CChitin', 'nAUCounter'), 'I', inp['au'])
    pal = struct.pack('<2I', inp['clear'], inp['second']) + b''.join(
        struct.pack('4B', (i * 5) & 0xFF, (i * 3) & 0xFF, 255 - i, 0) for i in range(2, 256))
    p = g.blob(b'', 0x24)
    g.poke(p + g.off('CVidPalette', 'm_pPalette'), 'I', g.blob(pal))
    # the pulse is (base + counter) mod twice the period; 180 is 0 in all of them
    g.poke(p + g.off('CVidPalette', 'm_nAUCounterBase'), 'I', 180)
    g.poke(p + g.off('CVidPalette', 'm_nEntries'), 'I', inp['entries'])
    aff = g.vid_image('CVidTile', 0x200, tint=inp['tint'], add=inp['add'], light=inp['light'])
    aff += g.off('CVidImage', 'm_paletteAffects')
    for ptr, per, at, pat in (('rt', 'tp', 0x0C, 0x28), ('ra', 'ap', 0x30, 0x4C), ('rl', 'lp', 0x54, 0x70)):
        if inp[ptr]:
            g.poke(aff + at, 'I', g.blob(struct.pack('<I', inp[ptr])))
        g.poke(aff + pat, 'B', inp[per])
    g.poke(aff + 0x77, 'B', inp['suppress'])
    return g.start([g.blob(b'\xEE' * 1024), inp['flags'], aff, inp['trans']], this=p)
