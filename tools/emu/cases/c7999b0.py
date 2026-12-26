"""CVidMode::EraseScreen (exe 0x7999B0) vs ours.

exe decode (0x7999B0, thiscall ret 8; args nSurface @S+4, rgbColor @S+8):

- bounds 0x7999B3: nSurface >= [this+0x9C] (m_nSurfaces) -> xor eax,eax,
  ret 8 (FALSE), no calls.
- surface walk: pSurfaces = [this+0xA0]; pSurface = [psarr+nSurface*4];
  NULL -> xor eax,eax, ret 8 (FALSE), no calls.
- color remap: byte 0 (R) >> [this+0xC2] << [this+0xAA], byte 1 (G) >>
  [this+0xC6] << [this+0xAE], byte 2 (B) >> [this+0xCA] << [this+0xB2]
  (COLORREF 0x00BBGGRR) -> dwFillColor.  Ours folds the same formula
  (GetRValue/G/B over field_C2/C6/CA and m_dwRBitShift/G/BBitShift).
- DDBLTFX local: [esp+0xC] = 0x64 (dwSize, sizeof==100), dwFillColor at
  +0x50 of the fx.  The fx lives in the callee's own frame on BOTH
  sides: its address normalizes per-side, so the Blt record MASKS it
  (arg_masks slot 6 -> 0), and stack-region writes are dropped from the
  compared write sequence -- the remapped dwFillColor VALUE is therefore
  not observable in the comparison (disclosed).  The remap inputs are
  still driven per set (rgb arg + the six shift fields) and the formula
  was verified instruction-by-instruction against the listing.
- Blt 0x7B6840, this = [g_pChitin]+0x7F2 (cVideo.cVidBlitter -- same
  identity c79c400 pinned): pushes right-to-left &fx, dwFlags
  0x1000400 (DDBLT_WAIT|DDBLT_COLORFILL), 0, 0, 0, pSurface.  Ours:
  g_pChitin->cVideo.cVidBlitter.Blt(pSurface, NULL, NULL, NULL,
  DDBLT_WAIT | DDBLT_COLORFILL, &fx).  g_pChitin is seeded per side to
  one shared chitin block (exe literal 0x8CF6D8; ours
  ?g_pChitin@@3PAVCChitin@@A); the blitter offset is _EXE_OFFS 0x7F2 on
  the exe side and layout.nested_offset(CChitin -> cVideo.cVidBlitter)
  on ours, so the Blt `this` compares exact (0x7F2 layout identity).
- CheckResults 0x799F40 (ecx = this, arg = Blt's return -- pins rets
  propagation through eax); return discarded by both wrappers.
- retry predicate: loop back unless hr is 0x887601C2 (DDERR_SURFACELOST)
  or 0x8876021C (DDERR_WASSTILLDRAWING).  Unlike WindowedFlip's loop
  there is NO field_1932-style cap, so retry sets exit only through a
  terminal DD_OK in the Blt 'rets' sequence (c79c400 mechanism): the
  lost/wasstill/3x arms drive 2, 2 and 3 Blt+CheckResults pairs and
  would DIFF immediately if either side's retry-constant set differed.
- tail 0x799A80: mov eax,1 (TRUE), pop edi/ebp, add esp,0x64, ret 8 --
  after the loop EraseScreen always reports success, like ours.
- ours-only pre-arm (src/CVidMode.cpp:1954): render::Active() guard
  before the bounds check.  detail::active is a plain NULL-initialized
  global in the emu (src/render/api.h: "with no backend installed
  Active() is null, every guard falls through"), so the arm is inert
  and the exe -- which has no such read -- agrees arm for arm.

Stub plan: CVidBlitter::Blt and CVidMode::CheckResults stubbed at the
listing/map addresses (same pair as c79c400/c799b40).  CVidMode fields
(m_nSurfaces 0x9C, pSurfaces 0xA0, m_dwRBitShift 0xAA, m_dwGBitShift
0xAE, m_dwBBitShift 0xB2, field_C2/C6/CA) from layout.our_offsets on
ours and _EXE_OFFS on the exe side.  Shift config defaults to 565-style
(left 11/5/0, right 3/2/3) with distinct per-channel values; the
color-variant set reconfigures to 32bpp-style (left 16/8/0, right 0s)
with a different rgb to exercise the field reads per set.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::EraseScreen',
    'short': 'c7999b0',
    'exe': 0x7999B0,
    'ours': '?EraseScreen@CVidMode@@UAEHII@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xD0,     # covers vtable +0, m_nSurfaces 0x9C,
                           # pSurfaces 0xA0, shifts 0xAA..0xCA+4
    'members': ('m_nSurfaces', 'pSurfaces', 'm_dwRBitShift',
                'm_dwGBitShift', 'm_dwBBitShift', 'field_C2',
                'field_C6', 'field_CA'),
    'field_mapped': False, # exe offsets frozen; ours via layout
    'extra': {
        'blt_orig': 0x7B6840,
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@'
                     '@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'cr_orig': 0x799F40,
        'cr_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',      # FALSE early-outs / mov eax,1 tail both sides
    'vptr_norm': True,     # fake vtable on `this` (parity with 799b40)
}

_OFFS = {}

_EXE_OFFS = {
    'nsurf': 0x9C,         # 0x7999B7 cmp eax,[edi+0x9C]
    'psurf': 0xA0,         # 0x7999BE mov ecx,[edi+0xA0]
    'rbit': 0xAA,          # R left shift
    'gbit': 0xAE,          # G left shift
    'bbit': 0xB2,          # B left shift
    'rsr': 0xC2,           # R right shift (field_C2)
    'gsr': 0xC6,           # G right shift (field_C6)
    'bsr': 0xCA,           # B right shift (field_CA)
    'blitter': 0x7F2,      # 0x7B6840 call site: this = [g_pChitin]+0x7F2
}

_LOST = 0x887601C2       # DDERR_SURFACELOST
_WASSTILL = 0x8876021C   # DDERR_WASSTILLDRAWING


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vm = layout.our_offsets(pdb, 'CVidMode')
        off = {
            'nsurf': vm['m_nSurfaces'][0],
            'psurf': vm['pSurfaces'][0],
            'rbit': vm['m_dwRBitShift'][0],
            'gbit': vm['m_dwGBitShift'][0],
            'bbit': vm['m_dwBBitShift'][0],
            'rsr': vm['field_C2'][0],
            'gsr': vm['field_C6'][0],
            'bsr': vm['field_CA'][0],
            'blitter': layout.nested_offset(
                pdb, 'CChitin', ('cVideo', 'cVidBlitter')),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    cns = blk_alloc(4)
    crgb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSurface', cns, 4, 'val'),
                 ('rgbColor', crgb, 4, 'val')])
    m.uc.mem_write(cns, pack('<I', inp['nsurface']))
    m.uc.mem_write(crgb, pack('<I', inp['rgb']))

    # g_pChitin -> one shared chitin block; only the blitter offset is
    # dereferenced by EraseScreen (computed as pointer arithmetic, never
    # loaded through -- the stub intercepts Blt before any deref).
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))

    # CVidMode fields + pSurfaces array + one fake surface block
    # (deterministic bump, same value both sides).  s0=0 seeds the
    # NULL-surface arm; the bounds set never reads the array.
    surf = blk_alloc(0x40)
    psarr = blk_alloc(16)
    m.uc.mem_write(this + off['nsurf'], pack('<I', inp['nsurf']))
    m.uc.mem_write(this + off['psurf'], pack('<I', psarr))
    for k, v in (('rbit', inp['rsl']), ('gbit', inp['gsl']),
                 ('bbit', inp['bsl']), ('rsr', inp['rsr']),
                 ('gsr', inp['gsr']), ('bsr', inp['bsr'])):
        m.uc.mem_write(this + off[k], pack('<I', v))
    m.uc.mem_write(psarr + 4 * inp['nsurface'],
                   pack('<I', surf if inp['s0'] else 0))

    # Fake CVidMode vtable (never dispatched through; norm parity).
    fvt = blk_alloc(0x100)
    m.uc.mem_write(this, pack('<I', fvt))

    # Blt: exe pushes right-to-left (&fx, flags, 0, 0, 0, pSurface), so
    # raw = [blitter-this, pSurface, 0, 0, 0, flags, &fx] -- six stack
    # args, callee pops 0x18.  The &fx slot is a per-side stack address
    # (masked to 0); every other slot is exact.  'rets' drives the retry
    # loop; 'default' (DD_OK) applies after the sequence ends.
    m.add_stub({
        'name': 'CVidBlitter::Blt', 'kind': 'func',
        'addr': addrs['blt_' + side], 'conv': 'thiscall', 'nargs': 6,
        'pop': 0x18,
        'arg_masks': [None, None, None, None, None, None, 0],
        'rets': list(inp['rets']),
        'default': {'ret': 0},
    })
    # CheckResults: this = CVidMode, hr = Blt's return (exact).
    m.add_stub({
        'name': 'CVidMode::CheckResults', 'kind': 'func',
        'addr': addrs['cr_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4,
        'arg_masks': [None, None],
        'default': {'ret': 0},
    })
    return m


_SETS_BASE = {
    'nsurface': 0,
    'nsurf': 2,             # m_nSurfaces
    's0': 1,                # pSurfaces[nSurface] non-NULL
    'rgb': 0x00102030,
    'rsl': 11, 'gsl': 5, 'bsl': 0,   # 565-style left shifts
    'rsr': 3, 'gsr': 2, 'bsr': 3,    # right shifts
    'rets': (0,),           # Blt return sequence (terminal DD_OK)
}

SETS = {
    # Happy path: remap + one Blt(0x1000400, &fx) + CheckResults, TRUE.
    'erase-ok':            dict(_SETS_BASE),
    # pSurfaces[0] NULL -> ret FALSE, no calls.
    'surface-null':        dict(_SETS_BASE, s0=0),
    # nSurface(2) >= m_nSurfaces(2) -> ret FALSE, no calls.
    'bounds':              dict(_SETS_BASE, nsurface=2),
    # DDERR_SURFACELOST then success: 2 Blt + 2 CheckResults.
    'lost-retry':          dict(_SETS_BASE, rets=(_LOST, 0)),
    # DDERR_WASSTILLDRAWING then success: 2 Blt + 2 CheckResults
    # (exercises the second retry constant; no cap field in this loop).
    'wasstill-retry':      dict(_SETS_BASE, rets=(_WASSTILL, 0)),
    # Lost twice then ok: 3 Blt + 3 CheckResults.
    'lost-3x':             dict(_SETS_BASE, rets=(_LOST, _LOST, 0)),
    # Argument/field variant: 32bpp-style shifts + a different rgb on
    # pSurfaces[1] (the remapped result itself is not observable --
    # disclosed in the module docstring).
    'color-variant-32bpp': dict(_SETS_BASE, nsurface=1,
                                rgb=0xFEDCBA98,
                                rsl=16, gsl=8, bsl=0,
                                rsr=0, gsr=0, bsr=0),
}
