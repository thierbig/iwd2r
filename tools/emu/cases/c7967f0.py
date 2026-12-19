"""CVidMode::DrawLightingEffect (exe 0x7967F0) vs ours.

exe decode (0x7967F0, thiscall ret 0x14; args: ddsd&, CPoint&, CSize&,
a5, a6):

- gate 0x7967F6: eax = [0x8CF6D8] (g_pChitin); `mov eax,[edx+0x91c];
  test` -> early `pop esi; ret 0x14` when nonzero
  (m_bIs3dAccelerated).  Ours: g_pChitin->cVideo.m_bIs3dAccelerated
  (src/CVidMode.cpp DrawLightingEffect).
- bpp switch 0x796800..: `mov ax,word [edx+0x7ea]` (m_nBpp, 16-bit);
  0x10 -> 0x79688F, 0x18 -> 0x796866, 0x20 -> 0x79683A; any other
  value -> UTIL_ASSERT(FALSE) arm (push 0x722; call 0x780c00; ret).
- 32bpp arm 0x79683A (decoded): eax = [esp+0x18] walk pushes a6/a5/
  CSize&/CPoint&; esi = [ddsd+0x10] (lPitch) `sar esi,2`;
  eax = [ddsd+0x24] (lpSurface); `mov edx,[ecx]`;
  `call dword ptr [edx+0x30]` -- VIRTUAL dispatch on `this`'s vtable,
  slot +0x30, 6 stack args (lpSurface, lPitch>>2, CPoint&, CSize&,
  a5, a6), thiscall (callee pops 0x18).  Ours: same slot per
  src/CVidMode.h `/* 0030 */ virtual void DrawLightingEffect32(...)`
  -- the 16/24 arms are slots +0x28/+0x2C (header lines 111-113).
- wrapper tail `pop esi; ret 0x14`; returns 'void'.

Stub plan: the three per-bpp helpers hooked through the fake vtable
on `this` at slots 0x28/0x2C/0x30 (STUB_PAGE hooks, SAME layout both
sides, distinct names per slot -- a wrong-slot or wrong-arm call
records a DIFFERENT stub name and DIFFs, never masks).  lpSurface
points at a real scratch block (wrapper only passes the pointer).
ddsd seeded per side: exe literals lPitch +0x10 / lpSurface +0x24;
ours via layout.nested_offset DDSURFACEDESC lPitch/lpSurface.
Chitin block seeded with m_bIs3dAccelerated (exe +0x91C, 4 bytes)
and m_nBpp (exe +0x7EA word, 2 bytes); ours via
layout.nested_offset CChitin cVideo paths.  g_pChitin seeded per
side.  No CVidMode fields are read off `this` -- this_size 0x20
covers the vptr only.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::DrawLightingEffect',
    'short': 'c7967f0',
    'exe': 0x7967F0,
    'ours': '?DrawLightingEffect@CVidMode@@UAEXABUDDSURFACEDESC@@ABVCPoint@@ABVCSize@@KK@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x20,     # vptr only; no this-fields are read
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',     # pop esi; ret 0x14 -- eax garbage
    'vptr_norm': True,     # fake vtable on `this` for the +28/+2C/+30 calls
}

_OFFS = {}

_EXE_OFFS = {
    'is3d': 0x91C,         # mov eax,[edx+0x91c] gate
    'bpp': 0x7EA,          # mov ax,word [edx+0x7ea]
    'pitch': 0x10,         # mov esi,[eax+0x10] (ddsd.lPitch)
    'lpsurf': 0x24,        # mov eax,[eax+0x24] (ddsd.lpSurface)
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
            'bpp': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp')),
            'pitch': layout.nested_offset(pdb, 'DDSURFACEDESC', ('lPitch',)),
            'lpsurf': layout.nested_offset(pdb, 'DDSURFACEDESC',
                                           ('lpSurface',)),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


# Fake-vtable hook pages (shared addresses both sides).
_HK_16 = 0x240
_HK_24 = 0x250
_HK_32 = 0x260


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    ddsd = blk_alloc(0x80)
    pt = blk_alloc(8)
    size = blk_alloc(8)
    surf = blk_alloc(0x1000)
    cells = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('ddsd', ddsd, 0x80, 'ref'), ('pt', pt, 8, 'ref'),
                 ('size', size, 8, 'ref'),
                 ('a5', cells, 4, 'val'), ('a6', cells + 4, 4, 'val')])
    m.uc.mem_write(cells, pack('<II', inp['a5'], inp['a6']))

    # g_pChitin -> one shared chitin block; seed the gate + bpp.
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['is3d'], pack('<I', inp['is3d']))
    m.uc.mem_write(chitin + off['bpp'], pack('<H', inp['bpp']))

    # ddsd: lPitch + lpSurface (lpSurface -> real scratch block).
    m.uc.mem_write(ddsd + off['pitch'], pack('<i', inp['pitch']))
    m.uc.mem_write(ddsd + off['lpsurf'], pack('<I', surf))

    # Fake CVidMode vtable: the three per-bpp slots, each its own hook.
    fvt = blk_alloc(0x100)
    m.uc.mem_write(this, pack('<I', fvt))
    for slot, hk in ((0x28, _HK_16), (0x2C, _HK_24), (0x30, _HK_32)):
        m.uc.mem_write(fvt + slot, pack('<I', STUB_PAGE + hk))

    for hk, name in ((_HK_16, 'CVidMode::DrawLightingEffect16'),
                     (_HK_24, 'CVidMode::DrawLightingEffect24'),
                     (_HK_32, 'CVidMode::DrawLightingEffect32')):
        m.add_stub({
            'name': name, 'kind': 'func',
            'addr': STUB_PAGE + hk, 'conv': 'thiscall', 'nargs': 6,
            'pop': 0x18,
            'arg_masks': [None] * 7,
            'default': {'ret': 0},
        })
    return m


_SETS_BASE = {
    'is3d': 0,
    'pitch': 0x100,
    'a5': 0x11,
    'a6': 0x22,
}

SETS = {
    # 16bpp: slot +0x28, pitch arg = lPitch>>1 = 0x80.
    'bpp16':        dict(_SETS_BASE, bpp=16),
    # 24bpp: slot +0x2C, pitch arg = lPitch = 0x100.
    'bpp24':        dict(_SETS_BASE, bpp=24),
    # 32bpp: slot +0x30, pitch arg = lPitch>>2 = 0x40.
    'bpp32':        dict(_SETS_BASE, bpp=32),
    # 32bpp variant: different pitch/a5/a6 -> 0x180>>2 = 0x60.
    'bpp32-v2':     dict(_SETS_BASE, bpp=32, pitch=0x180, a5=7, a6=9),
    # 3d-accelerated gate: straight exit, no vtable call at all.
    'is3d':         dict(_SETS_BASE, bpp=32, is3d=1),
}
