"""CVidMode::ApplyFadeAmount(COLORREF) (exe 0x795FB0) vs ours.

exe decode (0x795FB0..0x79601F, thiscall ret 4, COLORREF; 1 stack arg
rgb at [esp+4]):
- 3D gate 0x795FB0..BF: eax=[g_pChitin 0x8CF6D8] 0x795FB0, edx=[eax+0x91C]
  (m_bIs3dAccelerated) 0x795FB5, `test edx,edx` / `jne 0x796018` ->
  passthrough 0x796018: `mov eax,[esp+4]` / `ret 4` 0x79601B -- the FULL
  dword (top byte included) comes back untouched.
- body: dl = byte [ecx+0x49] (m_nFade) 0x795FC3; al = byte [0x8BA322]
  (NUM_FADE_FRAMES) 0x795FC6; ecx = rgb 0x795FCA; edi = NFF, esi = fade.
- channel blocks, each zero-extends its byte, `imul esi` / `cdq` /
  `idiv edi`, keeps the LOW byte of the quotient:
  [23:16] from (rgb>>16)&0xff 0x795FD4..E8, [15:8] from (rgb>>8)&0xff
  0x795FEA..F9, [7:0] from rgb&0xff 0x795FFB..0x796006.
- compose 0x796008..12: `shl ebx,8` / `and eax,0xff` / `or eax,ebx` ->
  0x00BBGGRR; `ret 4` 0x796015.

Fixture mirrors c795f10 (the CVIDPALETTE_COLOR* overload): `this` =
CVidMode blob with m_nFade seeded (ctx['off'], byte width both sides);
chitin block with m_bIs3dAccelerated (exe literal +0x91C; ours
layout.nested_offset CChitin cVideo); NUM_FADE_FRAMES seeded per side
(exe literal 0x8BA322; ours ('map', '?NUM_FADE_FRAMES@CVidMode@@2EA')).
The by-value COLORREF rides a 4-byte cell ('val').  NO stubs: neither
side calls anything.  Quotients >255 truncate to the channel's low byte
on both sides (exe keeps al/bl/bh; ours RGB() casts to BYTE).
"""

from struct import pack

CASE = {
    'name': 'CVidMode::ApplyFadeAmount(COLORREF)',
    'short': 'c795fb0',
    'exe': 0x795FB0,
    'ours': '?ApplyFadeAmount@CVidMode@@QAEII@Z',  # COLORREF mangles as 'I'
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,
    'members': ('m_nFade',),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': True,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'nff_orig': 0x8BA322,   # mov al, byte [0x8ba322] 0x795FC6
        'nff_ours': ('map', '?NUM_FADE_FRAMES@CVidMode@@2EA'),
    },
}

_OFFS = {}

_EXE_OFFS = {
    'is3d': 0x91C,  # mov edx,[eax+0x91c] 0x795FB5
    'fade': 0x49,   # mov dl, byte [ecx+0x49] 0x795FC3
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
    cell = blk_alloc(4)   # the by-value COLORREF arg
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('rgb', cell, 4, 'val')])
    m.uc.mem_write(cell, pack('<I', inp['rgb']))

    # g_pChitin -> chitin block; seed the 3D flag (gates the early-out).
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['is3d'], pack('<I', inp['is3d']))

    # `this`: m_nFade (BYTE both sides).
    m.uc.mem_write(this + toff['m_nFade'], pack('<B', inp['fade']))

    # image: CVidMode::NUM_FADE_FRAMES (BYTE; idiv divisor).
    m.uc.mem_write(addrs['nff_' + side], pack('<B', inp['nff']))
    return m


_BASE = dict(is3d=0, nff=20, fade=128, rgb=0x002AC864)

SETS = {k: dict(_BASE, **v) for k, v in {
    # base: 100*128/20=640->0x80, 200*128/20=1280->0x00, 42*128/20=268->0x0C.
    'fade-base':        dict(),
    # zero fade: all three channels 0.
    'fade-zero':        dict(fade=0, rgb=0x00FEDCBA),  # lint: ok RGB
    # 3D passthrough: the FULL dword (top byte included) returns untouched.
    'is3d-passthrough': dict(is3d=1, rgb=0xAB123456),
    # top byte dropped, per-channel byte extraction (0x56/0x34/0x12 with
    # fade 51, NFF 13 -> 0x51/0xCC/0x46), input top byte 0x97 discarded.
    'high-byte':        dict(fade=51, nff=13, rgb=0x97123456),
    # divisor variant + quotient truncation: 255*255/7=9291 per channel,
    # low byte 0x8B -- pins that NUM_FADE_FRAMES is read, not baked.
    'nff-variant':      dict(nff=7, fade=255, rgb=0x00FFFFFF),
}.items()}
