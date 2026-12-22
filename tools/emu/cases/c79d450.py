"""CVidInf::FXRender (CPoint*, INT, const CRect&, COLORREF, BOOL) (0x79D450)
-- point list into the FX surface (fog-of-war dots).

Shapes
------
exe   (vanilla iwd2.exe 0x79D450): __thiscall, ret 0x14 (5 stack args).
      3d arm ([chitin+0x91C]): SAME six GL calls as the other FXRender
      overloads through .data function pointers (0x907634 glEnable(0xde1)
      @0x79d46b, 0x907528 glBindTexture(0xde1,2) @0x79d4a6, 0x9079cc
      glTexParameterf(0xde1, 0x2800/0x2801, 0x46180000) @0x79d4da/0x79d50f,
      0x907820 glPixelStorei(0xcf5,1) @0x79d53c, 0x90799c glTexEnvf
      (0x2300,0x2200,0x46040000) @0x79d570, 0x9075a8 glColor4f(1,1,1,1)
      @0x79d5a8), each followed by CVidMode::CheckResults3d(0) direct call
      0x7BEA80 with the inlined getter receiver ([chitin+0x3c4]); writes
      [chitin+0x928] = 2.  Then [chitin+0x924] branch: lPitch = 0x800
      (hardcoded 2048 = BYTES_PER_TEXEL * FX width) else
      ([rSurface.right]-[rSurface.left]) * 4 (BYTES_PER_TEXEL, .rdata
      0x85e838 = 4); dispatch is a VIRTUAL call through this-vtable slot
      0x90 (call [edx+0x90] @0x79d631/0x79d66f) -- CVidInf::DrawPoints
      (CPoint*, INT, WORD* pSurface, LONG lPitch, const CRect&, COLORREF,
      BOOL), 7 stack args, receiver this; FXRender's return is DrawPoints'
      return.  Software arm: [this+0x118] NULL -> FALSE, else DrawPoints
      (lpSurface, [this+0x104], ...).
ours  (src/CVidInf.cpp:1311 FXRender): ours-only render::Active() probe
      ([0xecf014], 0 in emu -> classic path; backend arm ret 0x14 at
      0x83488f never reached).  Same GL block through ours' own .data
      function pointers (0xef9d08 etc.), SAME float bits, getter via ILT
      0x406d25 -> ?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ and
      CheckResults3d via ILT 0x40c699 (exe inlines the getter; stubbed
      ours-only inline_ok ret 0 = exe inline path with [chitin+0x3c4]
      unplanted).  Same lPitch computations via ours' BYTES_PER_TEXEL
      [0xc7f244] (= 4, same as exe).  DrawPoints: SAME virtual dispatch
      call [edx+0x90] @0x834a04 / [eax+0x90] @0x834a41 -- so the case
      plants the SAME hook into slot 0x90 of the fake this-vtable on both
      sides and the DrawPoints records compare.

Fixture notes
-------------
* The compared flip is DrawPoints' BOOL ret: it IS the case return, so
  is3d-flip (ret 0 -> 1) flips both the record and the function result.
* DrawPoints' pSurface arg is the per-image &texImageData (exe 0x907b20
  vs ours 0xefa1f8) -> mask 0; lPitch stays live and proves the field_13A
  branch (0x800), the width branch (4*(60-2) = 0xe8) and the software
  path (planted 0x300).  nPoints/rgbColor/bClipped are 4-byte params,
  unmasked.
"""

from pathlib import Path

import layout
from machine import STUB_PAGE

TRIPWIRE = 0x51510010
LPSURF_TOK = 0x7000B200

_HK_DP = 0x190  # DrawPoints hook on STUB_PAGE, planted into vtable slot 0x90

# GL stub hook offsets on STUB_PAGE, planted into each side's GL pointer
_HK = {
    'glEnable': 0x130,
    'glBindTexture': 0x140,
    'glTexParameterf': 0x150,
    'glPixelStorei': 0x160,
    'glTexEnvf': 0x170,
    'glColor4f': 0x180,
}

_GL_ORIG = {
    'glEnable': 0x907634,
    'glBindTexture': 0x907528,
    'glTexParameterf': 0x9079cc,
    'glPixelStorei': 0x907820,
    'glTexEnvf': 0x90799c,
    'glColor4f': 0x9075a8,
}
_GL_OURS_MAP = {
    'glEnable': '?glEnable@CVideo3d@@2P6GXI@ZA',
    'glBindTexture': '?glBindTexture@CVideo3d@@2P6GXII@ZA',
    'glTexParameterf': '?glTexParameterf@CVideo3d@@2P6GXIIM@ZA',
    'glPixelStorei': '?glPixelStorei@CVideo3d@@2P6GXIH@ZA',
    'glTexEnvf': '?glTexEnvf@CVideo3d@@2P6GXIIM@ZA',
    'glColor4f': '?glColor4f@CVideo3d@@2P6GXMMMM@ZA',
}
_GL_CONV = {
    'glEnable': (1, 4),
    'glBindTexture': (2, 8),
    'glTexParameterf': (3, 12),
    'glPixelStorei': (2, 8),
    'glTexEnvf': (3, 12),
    'glColor4f': (4, 16),
}

_EXE_OFFS = {
    'lpsurf': 0x118,
    'lpitch': 0x104,
    'is3d': 0x91C,
    'f13a': 0x924,
    'f13e': 0x928,
}

CASE = {
    'name': 'fxrender_points',
    'short': 'FXRender',
    'exe': 0x79D450,
    'ours': ('map', '?FXRender@CVidInf@@QAEHPAVCPoint@@HABVCRect@@IH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'check_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'getter_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
        **{('gl_%s_ours' % k): ('map', v) for k, v in _GL_OURS_MAP.items()},
    },
    'returns': 'u32',
    'vptr_norm': True,
}

_OFFS = {}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'orig':
        offs = dict(_EXE_OFFS)
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = {
            'lpsurf': layout.nested_offset(pdb, 'CVidInf', ('m_SurfaceDesc', 'lpSurface')),
            'lpitch': layout.nested_offset(pdb, 'CVidInf', ('m_SurfaceDesc', 'lPitch')),
            'is3d': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated')),
            'f13a': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_13A')),
            'f13e': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_13E')),
        }
    _OFFS[side] = offs
    return offs


SET_LIST = [
    {
        'key': 'is3d',
        'is3d': 1,
        'f13a': 1,
        'lpsurf': 1,
        'check_ret': 0,
        'dp_ret': 0,
    },
    {
        'key': 'is3d-flip',
        'is3d': 1,
        'f13a': 1,
        'lpsurf': 1,
        'check_ret': 0,
        'dp_ret': 1,  # FLIP: DrawPoints ret drives the case return 0 -> 1
    },
    {
        'key': 'is3d-w',
        'is3d': 1,
        'f13a': 0,  # width branch: lPitch = 4 * rSurface.Width() = 0xe8
        'lpsurf': 1,
        'check_ret': 0,
        'dp_ret': 0,
    },
    {
        'key': 'soft',
        'is3d': 0,
        'f13a': 1,
        'lpsurf': 1,
        'check_ret': 0,
        'dp_ret': 0,
    },
    {
        'key': 'soft-null',
        'is3d': 0,
        'f13a': 1,
        'lpsurf': 0,  # lpSurface NULL -> no calls at all, FALSE
        'check_ret': 0,
        'dp_ret': 0,
    },
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'} for s in SET_LIST}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    from struct import pack

    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)

    CH = blk_alloc(0x1000)  # fake CChitin
    this = blk_alloc(0x800)  # fake CVidInf (reads +0x104/+0x118, vtable slot 0x90)
    pts = blk_alloc(0x40)  # fake CPoint array (passed through)
    fvt_this = blk_alloc(0x100)
    rb = blk_alloc(0x10)  # rSurface CRect
    npb = blk_alloc(4)
    rgbpb = blk_alloc(4)
    bcpb = blk_alloc(4)

    m = Machine(
        side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
        [
            ('ppoints', pts, 4, 'ref'),
            ('npoints', npb, 4, 'val'),
            ('rsurf', rb, 4, 'ref'),
            ('rgb', rgbpb, 4, 'val'),
            ('bclip', bcpb, 4, 'val'),
        ],
    )

    # fake this-vtable: tripwire everywhere, then the ONE live slot --
    # 0x90 = virtual CVidInf::DrawPoints, dispatched identically on both
    # sides (exe [edx+0x90] @0x79d631, ours [edx+0x90] @0x834a04).
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt_this + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(this, pack('<I', fvt_this))
    m.uc.mem_write(fvt_this + 0x90, pack('<I', STUB_PAGE + _HK_DP))

    # CVidInf/CVidMode members read by the software arm.
    m.uc.mem_write(this + offs['lpsurf'], pack('<I', LPSURF_TOK if inp['lpsurf'] else 0))
    m.uc.mem_write(this + offs['lpitch'], pack('<I', 0x300))
    for i, v in enumerate((2, 3, 60, 50)):  # rSurface: left, top, right, bottom
        m.uc.mem_write(rb + 4 * i, pack('<I', v))
    m.uc.mem_write(CH + offs['is3d'], pack('<I', inp['is3d']))
    m.uc.mem_write(CH + offs['f13a'], pack('<I', inp['f13a']))
    gp = addrs['gpchitin_orig'] if side == 'orig' else addrs['gpchitin_ours']
    m.uc.mem_write(gp, pack('<I', CH))

    m.uc.mem_write(npb, pack('<I', 7))  # nPoints
    m.uc.mem_write(rgbpb, pack('<I', 0x00C0C0C0))  # COLORREF # lint: ok (value, not address)
    m.uc.mem_write(bcpb, pack('<I', 1))  # bClipped

    is_orig = side == 'orig'

    # six GL entry points -- __stdcall (callee pops), compared arg-for-arg
    # both sides, including the float bit patterns (docstring).
    for name in _GL_ORIG:
        nargs, pop = _GL_CONV[name]
        ptr = _GL_ORIG[name] if is_orig else addrs['gl_%s_ours' % name]
        m.uc.mem_write(ptr, pack('<I', STUB_PAGE + _HK[name]))
        m.add_stub({
            'name': 'CVideo3d::%s' % name,
            'kind': 'func',
            'addr': STUB_PAGE + _HK[name],
            'conv': 'stdcall',
            'nargs': nargs,
            'pop': pop,
            'arg_masks': [None] * (nargs + 1),
            'default': {'ret': 0},
        })

    # CVidMode::CheckResults3d -- __thiscall(int), callee pops 4.  exe:
    # direct call 0x7BEA80; ours: ILT 0x40c699 -> map body.  Receiver 0
    # both sides (exe inline getter with [chitin+0x3c4] unplanted; ours'
    # real getter stubbed below to the same 0).
    m.add_stub({
        'name': 'CVidMode::CheckResults3d',
        'kind': 'code',
        'addr': 0x7BEA80 if is_orig else addrs['check_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None] * 2,
        'default': {'ret': inp['check_ret']},
    })

    # ours-only: CChitin::GetCurrentVideoMode (exe inlines it).  Ret 0 =
    # exe inline path with [chitin+0x3c4] = 0; inline_ok excludes it from
    # the stream compare.
    if not is_orig:
        m.add_stub({
            'name': 'CChitin::GetCurrentVideoMode',
            'kind': 'code',
            'addr': addrs['getter_ours'],
            'conv': 'thiscall',
            'nargs': 0,
            'pop': 0,
            'arg_masks': [None],
            'default': {'ret': 0},
            'inline_ok': True,
        })
        m.add_stub({
            'name': '__security_check_cookie',
            'kind': 'code',
            'addr': addrs['scc_ours'],
            'conv': 'cdecl',
            'nargs': 0,
            'pop': 0,
            'arg_masks': [None],
            'rets': [0],
            'keep_eax': True,
            'inline_ok': True,
        })

    # CVidInf::DrawPoints (virtual slot 0x90) -- __thiscall, 7 stack args
    # (pPoints, nPoints, pSurface, lPitch, rSurface, rgbColor, bClipped),
    # callee pops 28.  Both sides dispatch through the planted fake-vtable
    # slot -> the SAME kind-func hook on both sides.  pSurface is the
    # per-image &texImageData -> mask 0; lPitch stays live (proves the
    # field_13A branch, the width branch and the software path).  Its ret
    # IS FXRender's return -> per-set dp_ret drives the flip.
    m.add_stub({
        'name': 'CVidInf::DrawPoints (virtual 0x90)',
        'kind': 'func',
        'addr': STUB_PAGE + _HK_DP,
        'conv': 'thiscall',
        'nargs': 7,
        'pop': 28,
        'arg_masks': [None, None, None, 0, None, None, None, None],
        'default': {'ret': inp['dp_ret']},
    })

    m.add_stub({
        'name': 'TRIPWIRE (unseeded vtable slot)',
        'kind': 'func',
        'addr': TRIPWIRE,
        'conv': 'cdecl',
        'nargs': 0,
        'pop': 0,
        'default': {'ret': 0},
    })

    return m
