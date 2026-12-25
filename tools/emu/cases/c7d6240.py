"""0x7D6240 CVidPalette::RealizeResource3d(pDest, dwFlags, pAffect, nTransVal).

Realizes a resource palette into 256 ARGB dwords for the 3D renderer.  Nothing
is stubbed: both sides run their own GetReservedEntries, SetAUCounter, GetTint,
GetAdd, GetLight, ApplyBrightnessContrast and ApplyFadeAmount on the same
objects, and all 256 output dwords are compared.

Read from the exe:
  0x7d6284  shifts R/G/B = byte [vidmode+0xAA/0xAE/0xB2]
  0x7d62d6  dwFlags & 2: alpha nTransVal << 24, else 0xFF
  0x7d6304  range tint 0: period 1 multiplies by the colour, else a triangle
            wave of m_nAUCounter over 2*period; shift +8, max *255
  0x7d6430  range add 0: periods 0 and 1 are steady.  Every complement is a
            byte (not dl / and edx,0xff at 0x7d64ca, 0x7d6477), and the steady
            branch leaves the add percentage at the period (0x7d6503)
  0x7d653d  range light 0: period 1 steady with percentage 1
  0x7d65fa  suppressTints bit 0: the tint moves towards its maximum by the
            larger percentage, then ApplyFadeAmount unless m_nFade is full
  0x7d66b4  reserved entries as they are, the shadow entry from
            ApplyBrightnessContrast(0) unless dwFlags & 0x4000000
  0x7d6776  m_nEntries colours: tint, add, light (clamped at 255)
  0x7d685d  dwFlags & 1: the clear entry loses its alpha if it is pure green
  0x7d6889  dwFlags & 4: the shadow entry gets nTransVal*128/255 or 0x7F
"""

import random
import struct

CASE = {
    'name': 'CVidPalette::RealizeResource3d',
    'short': 'RealizeResource3d: 3D resource palette, all colour effects',
    'exe': 0x7D6240,
    'ours': ('map', '?RealizeResource3d@CVidPalette@@QAEXPAIIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidPalette',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    p32 = lambda v: struct.pack('<I', v & 0xFFFFFFFF)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        off = {'eng': ch['pActiveEngine'][0], 'au': ch['nAUCounter'][0],
               '3d': ch['cVideo'][0] + layout.our_offsets(pdb, 'CVideo')['m_bIs3dAccelerated'][0],
               'mode': layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]}
        vo = {k: v[0] for k, v in layout.our_offsets(pdb, 'CVidMode').items()}
    else:
        off = {'eng': 0x3C4, 'au': 0x190E, '3d': 0x91C, 'mode': 4}
        vo = {'m_nFade': 0x49, 'rgbGlobalTint': 0xA4, 'm_nBrightnessCorrection': 0xA8,
              'm_nGammaCorrection': 0xA9, 'm_dwRBitShift': 0xAA,
              'm_dwGBitShift': 0xAE, 'm_dwBBitShift': 0xB2}
    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x2000)
    eng = blk_alloc(0x40)
    vm = blk_alloc(0x200)
    pal = blk_alloc(0x400)
    cols = blk_alloc(0x20)
    this = blk_alloc(0x24)
    dest = blk_alloc(0x400)
    aff = blk_alloc(0x78)
    fblk = blk_alloc(4)
    tblk = blk_alloc(4)
    ablk = blk_alloc(4)
    has = inp.get('affect', 1)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('pDest', dest, 0x400, 'ref'), ('dwFlags', fblk, 4, 'val'),
                 ('pAffect', aff, 0x78, 'ref') if has else ('pAffect', ablk, 4, 'val'),
                 ('nTransVal', tblk, 4, 'val')])
    w = m.uc.mem_write
    m.set_arg('dwFlags', 0, p32(inp['flags']))
    m.set_arg('nTransVal', 0, p32(inp.get('trans', 0x60)))
    w(addrs['chitin_' + side], p32(chitin))
    w(chitin + off['eng'], p32(eng))
    w(chitin + off['au'], p32(inp.get('au', 0)))
    w(chitin + off['3d'], p32(inp.get('is3d', 1)))
    w(eng + off['mode'], p32(vm))
    w(vm + vo['m_nFade'], bytes([inp.get('fade', 0x1E)]))
    w(vm + vo['rgbGlobalTint'], p32(inp.get('gtint', 0xFFFFFF)))
    w(vm + vo['m_nBrightnessCorrection'], bytes([inp.get('bright', 0)]))
    w(vm + vo['m_nGammaCorrection'], bytes([inp.get('gamma', 0)]))
    for k, v in zip('RGB', inp.get('shifts', (16, 8, 0))):
        w(vm + vo[f'm_dw{k}BitShift'], p32(v))
    rnd = random.Random(inp.get('seed', 1))
    words = [rnd.getrandbits(32) for _ in range(256)]
    words[0] = inp.get('clear', 0x0000FF00)
    words[4:7] = [0, 0x00FFFFFF, 0x00808080]
    w(pal, b''.join(p32(v) for v in words))
    m.set_this(4, p32(inp.get('aubase', 0)))
    m.set_this(8, p32(pal))
    m.set_this(0xC, p32(inp.get('entries', 256)))
    m.set_this(0x10, p32(inp.get('ptint', 0xFFFFFF)))
    if has:
        m.set_arg('pAffect', 0, struct.pack(
            '<III', inp.get('tint', 0xFFFFFF), inp.get('add', 0), inp.get('light', 0)))
        for i, (k, ptrs, pers) in enumerate((('rtint', 0x0C, 0x28), ('radd', 0x30, 0x4C),
                                             ('rlight', 0x54, 0x70))):
            if k in inp:
                color, period = inp[k]
                w(cols + 4 * i, p32(color))
                m.set_arg('pAffect', ptrs, p32(cols + 4 * i))
                m.set_arg('pAffect', pers, bytes([period]))
        m.set_arg('pAffect', 0x77, bytes([inp.get('suppress', 0)]))
    return m


SETS = {
    'plain': dict(flags=0, affect=0),
    'plain-affect': dict(flags=0),
    'short-table': dict(flags=0, entries=217, affect=0),
    'clear-flag': dict(flags=1, affect=0),
    'clear-not-green': dict(flags=1, clear=0x0000FE00, affect=0),
    'shadow-opaque': dict(flags=4, affect=0),
    'shadow-trans': dict(flags=6, trans=0xC3, affect=0),
    'shadow-kept': dict(flags=0x4000000, affect=0, bright=0x30),
    'shadow-bright-gamma': dict(flags=0, affect=0, bright=0x30, gamma=3, is3d=0),
    'shifts-bgr': dict(flags=2, trans=0x80, shifts=(0, 8, 16), affect=0),
    'tint-add-light': dict(flags=0xF0000, tint=0x4080C0, add=0x302010, light=0x203040,
                           bright=0x18, gamma=2, gtint=0xC0D0E0, is3d=0),  # lint: ok (colour)
    'range-tint-steady': dict(flags=0, rtint=(0x4080C0, 1)),
    'range-tint-pulse': dict(flags=0, rtint=(0x4080C0, 10), au=7, aubase=100),
    'range-tint-down': dict(flags=0, rtint=(0x4080C0, 10), au=17, aubase=100),
    'range-add-steady': dict(flags=0, radd=(0x4080C0, 1)),
    'range-add-steady-0': dict(flags=0, radd=(0x4080C0, 0)),
    'range-add-pulse': dict(flags=0, radd=(0x4080C0, 12), au=5, aubase=120),
    'range-add-down': dict(flags=0x40000, add=0x112233, radd=(0x4080C0, 12), au=19, aubase=120),
    'range-light-steady': dict(flags=0, rlight=(0x050A14, 1)),
    'range-light-pulse': dict(flags=0, rlight=(0x5080A0, 9), au=5, aubase=180),
    'base-from-pointer': dict(flags=0, rtint=(0x102030, 50), au=3, aubase=0),
    # suppressTints: the add side with a steady period 1 moves the tint all
    # the way to its maximum (0x7d6503 keeps the percentage)
    'suppress-add-steady': dict(flags=0x20000, tint=0x204060, radd=(0x101010, 1), suppress=1),
    'suppress-add-pulse': dict(flags=0x20000, tint=0x204060, radd=(0x101010, 8), au=3,
                               aubase=160, suppress=1),
    'suppress-light-wins': dict(flags=0x20000, tint=0x204060, radd=(0x101010, 8),
                                rlight=(0x5080A0, 6), au=3, aubase=48, suppress=1),
    'suppress-fade-2d': dict(flags=0x20000, tint=0x204060, rlight=(0x5080A0, 6), au=3,
                             aubase=48, suppress=1, fade=7, is3d=0),
    'suppress-fade-3d': dict(flags=0x20000, tint=0x204060, rlight=(0x5080A0, 6), au=3,
                             aubase=48, suppress=1, fade=7),
    'suppress-other-range': dict(flags=0x20000, tint=0x204060, radd=(0x101010, 8), au=3,
                                 aubase=160, suppress=2),
    'negative-counter': dict(flags=0, rtint=(0x4080C0, 10), au=0, aubase=0x80000007),
}
