"""CVidInf::RenderFlash (exe 0x79F520) vs ours.

exe decode (0x79F520, thiscall ret 0x10; args: UINT nSurface @0x84,
COLORREF rgbColor @0x88, unsigned char a4 @0x8C UNUSED, const CRect&
rClip @0x90):

- edi = [0x8CF6D8] g_pChitin (0x79F525), esi = this.
- 3d fast path 0x79F538: dword [edi+0x91C] != 0 -> cdecl
  CVidMode::RenderFlash3d 0x7BD5A0 (rgbColor, &rClip), add esp,8,
  ret 0x10.  Exe's +0x91C IS ours' cVideo.m_bIs3dAccelerated
  (cVideo@CChitin+0x7EA static_assert + m_bIs3dAccelerated +0x132);
  ours' inline Is3dAccelerated() reads the same dword.  Ours ADDS the
  documented render::Active() dispatch guard first (docs/evidence/
  79F520.md exemption): with no backend installed Active() is null and
  the guard falls through -- every set below runs the classic path on
  both sides, so the measured evidence upgrades the read-only doc
  WITHOUT emulating the backend branch.
- blt path: rClip copied to the stack ([esp+0xC..0x18], 0x79F540);
  ebp = nSurface; edx = [esi+0xA0] pSurfaces; 0x79F64B
  cmp [edx+ebp*4],0 / je 0x79F696 end (NULL surface -> NO calls).
- DDBLTFX on the stack: [esp+0x1C] = 0x64 dwSize (0x79F650); colour
  fill -> fx.dwFillColor [esp+0x6C] via the INLINED ConvertToSurfaceRGB:
  word [edi+0x7EA] == 0x10 (m_nBpp 16, 0x79F66E) picks the right-shift
  variant ((GetRValue >> [esi+0xC2]) << [esi+0xAA] | G via 0xC6/0xAE |
  B via 0xCA/0xB2; the 16bpp red path carries a movzx/shl/and-eax-quirk)
  else the plain shift variant.  The fx VALUE is each side's own stack
  (arg-masked at Blt) so value equality stays with
  tests/test_vid.cpp render_flash_fills_its_surface; the BRANCH itself
  is pinned by the m_nBpp seed per set.
- Blt 0x7B6840 (0x79F663): this = lea ecx,[edi+0x7F2] cVidBlitter
  (== ours' cVideo.cVidBlitter, 0x7EA+8); pushes right-to-left:
  &fx [esp+0x1C], dwFlags 0x1000400 (DDBLT_WAIT|DDBLT_COLORFILL), 0, 0,
  &destRect, pSurfaces[nSurface].  thiscall, callee pops 0x18.
- CheckResults 0x799F40 (0x79F68C): mov ecx,esi (this = CVidInf),
  push Blt-hr.  0x79F692/0x79F694: cmp hr,0x887601C2 (DDERR_SURFACELOST)
  / 0x8876021C (DDERR_WASSTILLDRAWING); while either AND dword
  [edi+0x1932] == 0 (edi reloaded from [0x8CF6D8] at 0x79F682) retry
  from the fx setup.  Ours' do-loop breaks on not-LOST/not-WASSTILL and
  whiles on !g_pChitin->field_1932 -- same predicate; the rets sequences
  below drive both through 1/2/3 Blt iterations and the flag==1 exit.

Stub plan: RenderFlash3d (cdecl both sides: exe `add esp,8` at 0x79F55B,
ours static __cdecl), CVidBlitter::Blt and CVidMode::CheckResults
(thiscall both sides) stubbed at the listing/map addresses.  g_pChitin
is seeded per side (exe literal 0x8CF6D8 in _EXE_OFFS, ours via map
symbol) to one shared chitin block whose threed/bpp/field_1932 offsets
come from _EXE_OFFS on the exe side and layout.nested_offset(CChitin ->
cVideo.m_bIs3dAccelerated / cVideo.m_nBpp / field_1932) on ours; exe
and ours agree on all three (probe-equal at 0x91C/0x7EA/0x1932), so one
seed write per side drives both binaries identically.  CVidInf's
inherited CVidMode members (pSurfaces 0xA0, shift words 0xAA-0xCA) come
from layout.our_offsets (walks the base class) on ours, _EXE_OFFS
literals on the exe side.  this = one 0x100 CVidInf block (exe reads
only pSurfaces + the six shift dwords); the fake surface pointer is a
BLK block handed to BOTH sides through the per-side pSurfaces array, so
Blt's `this`-adjacent surface argument compares exact.
"""

from struct import pack

CASE = {
    'name': 'CVidInf::RenderFlash',
    'short': 'c79f520',
    'exe': 0x79F520,
    'ours': 'CVidInf::RenderFlash',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,    # covers pSurfaces 0xA0 + shift dwords ..0xCA+4
    'members': [],
    'field_mapped': False,
    'extra': {
        'rf3d_orig': 0x7BD5A0,
        'rf3d_ours': ('map', '?RenderFlash3d@CVidMode@@'
                      'SAXIABVCRect@@@Z'),
        'blt_orig': 0x7B6840,
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@'
                     '@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'cr_orig': 0x799F40,
        'cr_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    'gpchitin': 0x8CF6D8,  # 0x79F525 mov edi,[0x8cf6d8]
    'threed': 0x91C,       # 0x79F538 cmp dword [edi+0x91c],0
    'bpp': 0x7EA,          # word; 0x79F66E cmp word [edi+0x7ea],0x10
    'blitter': 0x7F2,      # 0x79F657 lea ecx,[edi+0x7f2]
    'flag1932': 0x1932,    # 0x79F69A cmp dword [edi+0x1932],0
    'psurf': 0xA0,         # 0x79F649 mov edx,[esi+0xa0]
    'rsh': 0xAA,           # m_dwRBitShift (left)
    'gsh': 0xAE,           # m_dwGBitShift (left)
    'bsh': 0xB2,           # m_dwBBitShift (left)
    'rc2': 0xC2,           # field_C2 (16bpp red right-shift)
    'gc6': 0xC6,           # field_C6 (16bpp green right-shift)
    'bca': 0xCA,           # field_CA (16bpp blue right-shift)
}

_LOST = 0x887601C2       # DDERR_SURFACELOST
_WASSTILL = 0x8876021C   # DDERR_WASSTILLDRAWING

_SETS_BASE = {
    'nsurface': 0,
    'rgb': 0x804020,
    'a4': 0,
    'threed': 0,
    'bpp': 16,
    'flag1932': 0,
    's0': 1,              # pSurfaces[0] = fake surface
    's1': 1,              # pSurfaces[1] = fake surface
    'rl': 10, 'rt': 20, 'rr': 300, 'rb': 200,
    'rets': (0,),         # Blt return sequence
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vi = layout.our_offsets(pdb, 'CVidInf')
        off = {
            'threed': layout.nested_offset(
                pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated')),
            'bpp': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp')),
            'flag1932': layout.nested_offset(pdb, 'CChitin', ('field_1932',)),
            'blitter': layout.nested_offset(
                pdb, 'CChitin', ('cVideo', 'cVidBlitter')),
            'psurf': vi['pSurfaces'][0],
            'rsh': vi['m_dwRBitShift'][0],
            'gsh': vi['m_dwGBitShift'][0],
            'bsh': vi['m_dwBBitShift'][0],
            'rc2': vi['field_C2'][0],
            'gc6': vi['field_C6'][0],
            'bca': vi['field_CA'][0],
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
    rclip = blk_alloc(0x10)
    nsurf_b = blk_alloc(4)
    rgb_b = blk_alloc(4)
    a4_b = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nsurface', nsurf_b, 4, 'val'),
                 ('rgb', rgb_b, 4, 'val'),
                 ('a4', a4_b, 4, 'val'),
                 ('rclip', rclip, 0x10, 'ref')])
    m.uc.mem_write(rclip, pack('<iiii', inp['rl'], inp['rt'],
                               inp['rr'], inp['rb']))
    m.uc.mem_write(nsurf_b, pack('<I', inp['nsurface']))
    m.uc.mem_write(rgb_b, pack('<I', inp['rgb']))
    m.uc.mem_write(a4_b, pack('<I', inp['a4']))

    # One chitin block serves the g_pChitin deref on both sides; exe and
    # ours agree on threed/bpp/blitter/field_1932 offsets (see module
    # docstring), so the same seeds drive both binaries.
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['threed'],
                   pack('<I', 1 if inp['threed'] else 0))
    m.uc.mem_write(chitin + off['bpp'], pack('<H', inp['bpp']))
    m.uc.mem_write(chitin + off['flag1932'], pack('<I', inp['flag1932']))

    # pSurfaces array + one fake surface block, identical value on both
    # sides (deterministic BLK bump) so Blt's surface arg compares exact.
    surf = blk_alloc(0x40)
    psarr = blk_alloc(8)
    m.uc.mem_write(this + off['psurf'], pack('<I', psarr))
    m.uc.mem_write(psarr + 0, pack('<I', surf if inp['s0'] else 0))
    m.uc.mem_write(psarr + 4, pack('<I', surf if inp['s1'] else 0))

    # RGB conversion shift fields (values not compared -- fx/destRect are
    # per-side stack, masked at Blt -- but the 16bpp branch selection IS
    # observable through m_nBpp above).
    m.uc.mem_write(this + off['rsh'], pack('<I', 11 if inp['bpp'] == 16 else 16))
    m.uc.mem_write(this + off['gsh'], pack('<I', 5 if inp['bpp'] == 16 else 8))
    m.uc.mem_write(this + off['bsh'], pack('<I', 0))
    m.uc.mem_write(this + off['rc2'], pack('<I', 3 if inp['bpp'] == 16 else 0))
    m.uc.mem_write(this + off['gc6'], pack('<I', 2))
    m.uc.mem_write(this + off['bca'], pack('<I', 3))

    m.add_stub({
        'name': 'CVidMode::RenderFlash3d', 'kind': 'func',
        'addr': addrs['rf3d_' + side], 'conv': 'cdecl', 'nargs': 2,
        'pop': 0,
        # cdecl: raw = stack args only, and the CALLER pops (exe
        # `add esp,8` at 0x79F55B / ours' compiler-generated epilogue) --
        # stub pop stays 0 or the ret eats the caller's frame.
        'arg_masks': [None, None],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidBlitter::Blt', 'kind': 'func',
        'addr': addrs['blt_' + side], 'conv': 'thiscall', 'nargs': 6,
        'pop': 0x18,
        # raw: this = chitin blitter (exact both sides), surface (exact,
        # same fake block), &destRect = per-side stack (masked), src =
        # NULL (exact 0), &srcRect = NULL (exact 0), dwFlags 0x1000400
        # (exact shape pin), &fx = per-side stack (masked).
        'arg_masks': [None, None, 0, None, None, None, 0],
        'rets': list(inp['rets']),
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidMode::CheckResults', 'kind': 'func',
        'addr': addrs['cr_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4,
        # this = CVidInf (exact), hr = Blt's return (exact -- pins the
        # rets propagation through eax).
        'arg_masks': [None, None],
        'default': {'ret': 0},
    })
    return m


SETS = {
    # 16bpp colour fill: one Blt(0x1000400) + one CheckResults, no retry.
    'blt-ok-16': dict(_SETS_BASE),
    # Non-16bpp variant of the inlined conversion branch (bpp 32, plain
    # shifts): same one-shot Blt shape.
    'blt-ok-32': {**_SETS_BASE, 'bpp': 32},
    # DDERR_SURFACELOST then success: 2 Blt + 2 CheckResults, flag == 0
    # lets the retry run.
    'blt-lost-retry': {**_SETS_BASE, 'rets': (_LOST, 0)},
    # DDERR_WASSTILLDRAWING with field_1932 set: the flag short-circuits
    # the loop after ONE Blt.
    'blt-wasstill-flag': {**_SETS_BASE, 'rets': (_WASSTILL,),
                          'flag1932': 1},
    # Lost twice then ok: 3 Blt + 3 CheckResults.
    'blt-lost-3x': {**_SETS_BASE, 'rets': (_LOST, _LOST, 0)},
    # pSurfaces[nSurface] == NULL: no calls at all, straight ret 0x10.
    'surface-null': {**_SETS_BASE, 's0': 0},
    # 3d accelerated: RenderFlash3d(rgbColor, &rClip) ONLY -- no blt,
    # no CheckResults, no fx setup.
    'render3d': {**_SETS_BASE, 'threed': 1},
    # nSurface = 1: pSurfaces[1] is the deref (ebp*4 indexing).
    'blt-ok-idx1': {**_SETS_BASE, 'nsurface': 1},
}
