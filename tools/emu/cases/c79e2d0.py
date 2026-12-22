"""CVidInf::BKRenderConvexPoly (0x79E2D0)
-- (CVidPoly*, const CRect& rClipRect, DWORD dwColor, DWORD dwFlags,
   const CPoint& ptRef), BOOL.

Shapes
------
exe   (vanilla iwd2.exe 0x79E2D0): __thiscall, ret 0x14 (5 stack args).
      3d arm ([chitin+0x91C], @0x79e2df): CVidPoly::FillConvexPoly3d
      0x7C15F0 @0x79e2f7 -- receiver pPoly, args (rClip, dwColor, dwFlags,
      &ptRef) (mangle QAEHABVCRect@@IIABVCPoint@@); ret 0x14.  Software arm
      @0x79e2ff: [this+0x118] lpSurface NULL -> ret 0x14 with eax=0 (FALSE),
      else CVidPoly::FillConvexPoly 0x7C0F40 @0x79e32c (receiver pPoly;
      lpSurface, [this+0x104] lPitch, rClip, dwColor, dwFlags, &ptRef).
      BOTH arms pass the callee's BOOL straight through as this function's
      return -- no forced eax.
ours  (src/CVidInf.cpp:1769 BKRenderConvexPoly): SEH frame (fs:[0] node at
      [ebp-0xc]; the emu GDT maps fs -> TIB, and prior cases already run
      SEH-framed ours functions) + render::Active() probe ([0xecf014], 0 in
      emu -> classic; backend arm 0x8321ad builds a local CRect and calls
      Backend::DrawPoly -- never reached).  Classic 3d arm 0x832227: gate
      [0xecf2c0+0x91C]; FillConvexPoly3d via ILT 0x417e9a, same push order,
      receiver pPoly ([ebp+8]); eax passthrough; ret 0x14.  Soft arm
      0x83225e: same offsets 0x118/0x104, FillConvexPoly via ILT 0x4186ce;
      eax passthrough.  __security_check_cookie stubbed ours-only
      inline_ok (harmless if this body never calls it).

Fixture notes
-------------
* Unlike BKRender (row 8 / case c79e060), the callees' BOOL return is the
  case return -- so the is3d-flip set flips FillConvexPoly3d's ret 0 -> 1
  AND the case return 0 -> 1: a control-flow-driving flip, not a
  compared-ret-only flip.  No caveat needed.
* Every callee argument is identical on both sides (receiver 'arg:ppoly',
  'arg:rclip', planted dwColor, dwFlags, 'arg:ptref', planted lpSurface
  token, lPitch) -- all arg_masks None, full signal.
"""

from pathlib import Path

import layout

TRIPWIRE = 0x51510010
LPSURF_TOK = 0x7000B200

_EXE_OFFS = {
    'lpsurf': 0x118,
    'lpitch': 0x104,
    'is3d': 0x91C,
}

CASE = {
    'name': 'bkrenderconvexpoly',
    'short': 'BKRenderConvexPoly',
    'exe': 0x79E2D0,
    'ours': ('map', '?BKRenderConvexPoly@CVidInf@@QAEHPAVCVidPoly@@ABVCRect@@IIABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'fcp3d_ours': ('map', '?FillConvexPoly3d@CVidPoly@@QAEHABVCRect@@IIABVCPoint@@@Z'),
        'fcp_ours': ('map', '?FillConvexPoly@CVidPoly@@QAEHPAGHABVCRect@@IIABVCPoint@@@Z'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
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
        }
    _OFFS[side] = offs
    return offs


SET_LIST = [
    {
        'key': 'is3d',
        'is3d': 1,
        'lpsurf': 1,
        'r3d_ret': 0,
        'soft_ret': 1,
    },
    {
        'key': 'is3d-flip',
        'is3d': 1,
        'lpsurf': 1,
        'r3d_ret': 1,  # FLIP: passthrough -> case return flips 0 -> 1 too
        'soft_ret': 1,
    },
    {
        'key': 'soft',
        'is3d': 0,
        'lpsurf': 1,
        'r3d_ret': 0,
        'soft_ret': 1,
    },
    {
        'key': 'soft-null',
        'is3d': 0,
        'lpsurf': 0,  # lpSurface NULL -> no calls, FALSE
        'r3d_ret': 0,
        'soft_ret': 1,
    },
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'} for s in SET_LIST}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from struct import pack

    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)

    CH = blk_alloc(0x1000)   # fake CChitin
    this = blk_alloc(0x800)  # fake CVidInf
    poly = blk_alloc(0x40)   # fake CVidPoly (receiver of both callees)
    rb = blk_alloc(0x10)     # rClip CRect
    cb = blk_alloc(4)        # dwColor
    fb = blk_alloc(4)        # dwFlags
    ptb = blk_alloc(8)       # ptRef CPoint

    m = Machine(
        side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
        [
            ('ppoly', poly, 4, 'ref'),
            ('rclip', rb, 4, 'ref'),
            ('color', cb, 4, 'val'),
            ('flags', fb, 4, 'val'),
            ('ptref', ptb, 8, 'ref'),
        ],
    )

    # fake this-vtable: nothing dispatches through it; tripwire fill so an
    # accidental virtual dispatch is caught, not wild.
    fvt_this = blk_alloc(0x100)
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt_this + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(this, pack('<I', fvt_this))

    m.uc.mem_write(this + offs['lpsurf'], pack('<I', LPSURF_TOK if inp['lpsurf'] else 0))
    m.uc.mem_write(this + offs['lpitch'], pack('<I', 0x300))
    for i, v in enumerate((2, 3, 60, 50)):  # rClip: left, top, right, bottom
        m.uc.mem_write(rb + 4 * i, pack('<I', v))
    m.uc.mem_write(CH + offs['is3d'], pack('<I', inp['is3d']))
    gp = addrs['gpchitin_orig'] if side == 'orig' else addrs['gpchitin_ours']
    m.uc.mem_write(gp, pack('<I', CH))

    m.uc.mem_write(cb, pack('<I', 0x80402010))  # dwColor (outside image range)
    m.uc.mem_write(fb, pack('<I', 0x2))         # dwFlags: CUIPanel translucent
    m.uc.mem_write(ptb, pack('<II', 10, 20))    # ptRef (x, y)

    is_orig = side == 'orig'

    # CVidPoly::FillConvexPoly3d (const CRect&, DWORD, DWORD, const CPoint&)
    # -- BOOL thiscall, callee pops 16.  exe: direct call 0x7C15F0; ours:
    # ILT 0x417e9a -> map body.  All args identical both sides -> unmasked.
    # Per-set ret passes straight through BKRenderConvexPoly's return.
    m.add_stub({
        'name': 'CVidPoly::FillConvexPoly3d (rect,color,flags,ptref)',
        'kind': 'code',
        'addr': 0x7C15F0 if is_orig else addrs['fcp3d_ours'],
        'conv': 'thiscall',
        'nargs': 4,
        'pop': 16,
        'arg_masks': [None, None, None, None, None],
        'default': {'ret': inp['r3d_ret']},
    })

    # CVidPoly::FillConvexPoly (WORD*, LONG, const CRect&, DWORD, DWORD,
    # const CPoint&) -- BOOL thiscall, callee pops 24.  exe: direct call
    # 0x7C0F40; ours: ILT 0x4186ce -> map body.  lpSurface = planted
    # LPSURF_TOK, lPitch 0x300 -- identical both sides, unmasked.
    m.add_stub({
        'name': 'CVidPoly::FillConvexPoly (surf,pitch,rect,color,flags,ptref)',
        'kind': 'code',
        'addr': 0x7C0F40 if is_orig else addrs['fcp_ours'],
        'conv': 'thiscall',
        'nargs': 6,
        'pop': 24,
        'arg_masks': [None, None, None, None, None, None, None],
        'default': {'ret': inp['soft_ret']},
    })

    if not is_orig:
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
