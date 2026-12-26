"""CVidMode::ApplyFadeAmount(CVIDPALETTE_COLOR*) (exe 0x795F10) vs ours.

exe decode (0x795F10..0x795F9F, thiscall ret 4, void; 1 stack arg
pColor at [esp+0xC] with push edi live):
- 3D gate 0x795F10..20: eax=[g_pChitin 0x8CF6D8], ecx=[eax+0x91C]
  (m_bIs3dAccelerated), `test ecx,ecx` / `jne 0x795F9E` -> early ret 4
  with pColor UNTOUCHED.
- esi = pColor 0x795F23.  CVIDPALETTE_COLOR is three INTs (arg+0/+4/+8).
- red 0x795F27..3F: eax = zero-ext byte [this+0x49] (m_nFade) * dword
  [esi]; ecx = zero-ext byte [0x8BA322] (CVidMode::NUM_FADE_FRAMES);
  `cdq` / `idiv ecx` (SIGNED, truncates toward zero); store dword [esi].
- green 0x795F41..6A: RE-READS [eax+0x91C] (0x795F46..4E, the inlined
  ternary) -- nonzero -> eax = old [esi+4] via 0x795F65 passthrough;
  zero -> same mul/idiv; store [esi+4].
- blue 0x795F6D..90: same pattern again (re-read 0x795F73..7B,
  passthrough 0x795F98), store [esi+8].

Fixture mirrors c795d50/c799cb0: `this` = CVidMode blob with m_nFade
seeded (ctx['off'], byte width both sides); chitin block with
m_bIs3dAccelerated (exe literal +0x91C; ours layout.nested_offset
CChitin cVideo); NUM_FADE_FRAMES seeded per side from the image (exe
literal 0x8BA322; ours ('map', '?NUM_FADE_FRAMES@CVidMode@@2EA') --
both files natively hold 20, so the nff-variant set overwrites it to
pin that the divisor is genuinely read).  The passthrough arms
(0x795F65/0x795F98) need a chitin value that CHANGES mid-call -- not
drivable with static seeds on either side; noted in the report.

The color block lives on the heap (blk_alloc), so the three dword
stores are compared by final_state.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::ApplyFadeAmount(CVIDPALETTE_COLOR*)',
    'short': 'c795f10',
    'exe': 0x795F10,
    'ours': '?ApplyFadeAmount@CVidMode@@QAEXPAUCVIDPALETTE_COLOR@@@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,
    'members': ('m_nFade',),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'nff_orig': 0x8BA322,   # mov cl, byte [0x8ba322] 0x795F33
        'nff_ours': ('map', '?NUM_FADE_FRAMES@CVidMode@@2EA'),
    },
}

_OFFS = {}

_EXE_OFFS = {
    'is3d': 0x91C,  # mov ecx,[eax+0x91c] 0x795F18 (and re-reads 46/73)
    'fade': 0x49,   # mov al, byte [edi+0x49] 0x795F2D
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'is3d': layout.nested_offset(pdb, 'CChitin',
                                         ('cVideo', 'm_bIs3dAccelerated')),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)
    toff = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    cells = blk_alloc(12)   # the CVIDPALETTE_COLOR (3 x INT)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pColor', cells, 4, 'ref')])
    m.uc.mem_write(cells, pack('<iii', *inp['rgb']))

    # g_pChitin -> chitin block; seed the 3D flag (gates the early-out).
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['is3d'], pack('<I', inp['is3d']))

    # `this`: m_nFade (BYTE both sides).
    m.uc.mem_write(this + toff['m_nFade'], pack('<B', inp['fade']))

    # image: CVidMode::NUM_FADE_FRAMES (BYTE; idiv divisor).
    m.uc.mem_write(addrs['nff_' + side], pack('<B', inp['nff']))
    return m


_BASE = dict(is3d=0, nff=20, fade=128, rgb=(100, -200, 300))

SETS = {k: dict(_BASE, **v) for k, v in {
    # base: 100*128/20=640, -200*128/20=-1280, 300*128/20=1920.
    'fade-base':     dict(),
    # zero fade: all three results 0.
    'fade-zero':     dict(fade=0, rgb=(100, 200, 300)),
    # 3D early-out: pColor untouched, void return.
    'is3d-early':    dict(is3d=1, rgb=(7, 8, 9)),
    # negative dividends: signed cdq/idiv truncation toward zero
    # (-100*33=-3300/7 -> -471, etc.) with divisor 7.
    'neg-dividend':  dict(fade=33, nff=7, rgb=(-100, -200, -300)),
    # divisor variant: pins that NUM_FADE_FRAMES is read, not baked
    # (100*255/7 -> 364; 200*255/7 -> 728; 300*255/7 -> 1092).
    'nff-variant':   dict(nff=7, fade=255, rgb=(100, 200, 300)),
}.items()}
