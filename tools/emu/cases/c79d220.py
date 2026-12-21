"""CVidInf::FXRender (CParticle*, const CRect&, USHORT, USHORT) (0x79D220)
-- particle to the 3d texture / FX surface.

Shapes
------
exe   (vanilla iwd2.exe 0x79D220): __thiscall, ret 0x10 (4 stack args:
      pParticle, rClip, nFlag, nBlobSize).  3d arm ([chitin+0x91C], test
      @0x79d22b): six GL calls through .data function pointers
      (call [0x907634] glEnable(0xde1) @0x79d238, [0x907528]
      glBindTexture(0xde1, 2) @0x79d273, [0x9079cc] glTexParameterf
      (0xde1, 0x2800/0x2801, 0x46180000) @0x79d2a7/0x79d2dc, [0x907820]
      glPixelStorei(0xcf5, 1) @0x79d309, [0x90799c] glTexEnvf(0x2300,
      0x2200, 0x46040000) @0x79d33d, [0x9075a8] glColor4f(1,1,1,1)
      @0x79d375), each followed by CVidMode::CheckResults3d(0) direct
      call 0x7BEA80 with the inlined getter receiver ([chitin+0x3c4] ->
      [x+4], else 0); writes [chitin+0x928] = 2 @0x79d269.  Then
      [chitin+0x924] field_13A branch @0x79d3a8: lPitch =
      [0x85e838] << 9 (BYTES_PER_TEXEL * FX width, .rdata = 4 -> 0x800)
      else ([rClip.right]-[rClip.left]) * [0x85e838]; receiver pParticle;
      5 pushes end 0x907b20 (&CVideo3d::texImageData); call CParticle::
      Render 0x7C36A0 @0x79d3cc/0x79d400 (void, thiscall, pop 20);
      return TRUE.  Software arm ([this+0x118], @0x79d40d): NULL -> FALSE;
      Render(lpSurface, [this+0x104] lPitch, rClip, nFlag, nBlobSize) ->
      TRUE.
ours  (src/CVidInf.cpp:1259 FXRender): same 4 args.  Ours-only render-
      backend probe ([0xecf014], 0 in the emu -> classic path) precedes
      the gate.  3d arm 0x83461a-0x83477e: SAME six GL calls through
      ours' own .data function pointers (CVideo3d::glEnable at 0xef9d08
      etc., call [ptr] -- the pointers are unresolved in the emu and get
      planted), SAME float bits (0x46180000, 0x46040000, 4x 0x3f800000),
      CheckResults3d via ILT 0x40c699 -> map body with the getter through
      ILT 0x406d25 -> ?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ
      (the exe inlines this getter; ours calls it -- stubbed ours-only,
      inline_ok, ret 0, which matches the exe inline path's 0 for an
      unplanted [chitin+0x3c4]).  field_13A [chitin+0x924] (live pdb ==
      exe) -> [0xc7f244] << 9 (ours' BYTES_PER_TEXEL .rdata = 4, same
      0x800) else ([esi+8]-[esi]) * [0xc7f244]; Render through ILT
      0x411257 -> map body.  Software arm: same offsets 0x118/0x104.

Fixture notes
-------------
* No opengl32 in either binary's static imports -- both resolve GL at
  runtime, so the GL pointers are zero in both images.  The case plants
  per-side stub hook addresses into the six .data pointers (exe literals
  0x907634.., ours via map) and both sides call the SAME named stubs,
  so the GL stream is compared arg-for-arg including the float bits.
* CParticle::Render is void: no ret to flip.  The flip proof is
  CheckResults3d's int ret 0 -> 1 (is3d-flip, 7 call records each).
* Render's lpSurface arg is the per-image &texImageData (exe 0x907b20 vs
  ours 0xefa1f8) -> arg_mask 0; the lPitch arg stays live and proves the
  field_13A branch (0x800 vs 0xe8) and the software path (0x300).
  nFlag / nBlobSize masked at their USHORT width.
"""

from pathlib import Path

import layout
from machine import STUB_PAGE

TRIPWIRE = 0x51510010
LPSURF_TOK = 0x7000B200  # planted lpSurface value, equal both sides, never dereferenced

# stub hook offsets on STUB_PAGE, planted into each side's GL function pointer
_HK = {
    'glEnable': 0x130,
    'glBindTexture': 0x140,
    'glTexParameterf': 0x150,
    'glPixelStorei': 0x160,
    'glTexEnvf': 0x170,
    'glColor4f': 0x180,
}

# exe .data function pointers (cited in the docstring) / ours via map.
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
_GL_CONV = {  # (nargs, pop) -- GL is __stdcall (P6G), callee pops
    'glEnable': (1, 4),
    'glBindTexture': (2, 8),
    'glTexParameterf': (3, 12),
    'glPixelStorei': (2, 8),
    'glTexEnvf': (3, 12),
    'glColor4f': (4, 16),
}

# exe-side this-relative / chitin-relative offsets (cited in the docstring).
_EXE_OFFS = {
    'lpsurf': 0x118,
    'lpitch': 0x104,
    'is3d': 0x91C,
    'f13a': 0x924,
    'f13e': 0x928,
}

CASE = {
    'name': 'fxrender_particle',
    'short': 'FXRender',
    'exe': 0x79D220,
    'ours': ('map', '?FXRender@CVidInf@@QAEHPAVCParticle@@ABVCRect@@GG@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'check_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'render_ours': ('map', '?Render@CParticle@@QAEXPAXHABVCRect@@GG@Z'),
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
        'nflag': 5,
        'nbs': 9,
    },
    {
        'key': 'is3d-flip',
        'is3d': 1,
        'f13a': 1,
        'lpsurf': 1,
        'check_ret': 1,  # FLIP: CheckResults3d ret 0 -> 1 (7 records each side)
        'nflag': 5,
        'nbs': 9,
    },
    {
        'key': 'is3d-w',
        'is3d': 1,
        'f13a': 0,  # width branch: lPitch = BPT * rClip.Width() = 0xe8
        'lpsurf': 1,
        'check_ret': 0,
        'nflag': 5,
        'nbs': 9,
    },
    {
        'key': 'soft',
        'is3d': 0,
        'f13a': 1,
        'lpsurf': 1,
        'check_ret': 0,
        'nflag': 5,
        'nbs': 9,
    },
    {
        'key': 'soft-null',
        'is3d': 0,
        'f13a': 1,
        'lpsurf': 0,  # lpSurface NULL -> no calls at all, FALSE
        'check_ret': 0,
        'nflag': 5,
        'nbs': 9,
    },
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'} for s in SET_LIST}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    from struct import pack

    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)

    CH = blk_alloc(0x1000)  # fake CChitin
    this = blk_alloc(0x800)  # fake CVidInf (exe reads +0x104/+0x118)
    part = blk_alloc(0x40)  # fake CParticle (only passed through as receiver)
    fvt_this = blk_alloc(0x100)
    rb = blk_alloc(0x10)  # rClip CRect
    nfb = blk_alloc(4)
    bsb = blk_alloc(4)

    m = Machine(
        side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
        [
            ('ppart', part, 4, 'ref'),  # push the fake CParticle object address
            ('rclip', rb, 4, 'ref'),
            ('nflag', nfb, 4, 'val'),
            ('nbs', bsb, 4, 'val'),
        ],
    )

    # fake this-vtable: FXRender dispatches nothing through it; filled with
    # tripwires so an accidental virtual dispatch is caught, not wild.
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt_this + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(this, pack('<I', fvt_this))

    # CVidInf members read by the software arm.
    m.uc.mem_write(this + offs['lpsurf'], pack('<I', LPSURF_TOK if inp['lpsurf'] else 0))
    m.uc.mem_write(this + offs['lpitch'], pack('<I', 0x300))
    for i, v in enumerate((2, 3, 60, 50)):  # rClip: left, top, right, bottom
        m.uc.mem_write(rb + 4 * i, pack('<I', v))
    m.uc.mem_write(CH + offs['is3d'], pack('<I', inp['is3d']))
    m.uc.mem_write(CH + offs['f13a'], pack('<I', inp['f13a']))
    gp = addrs['gpchitin_orig'] if side == 'orig' else addrs['gpchitin_ours']
    m.uc.mem_write(gp, pack('<I', CH))

    m.uc.mem_write(nfb, pack('<I', inp['nflag']))
    m.uc.mem_write(bsb, pack('<I', inp['nbs']))

    is_orig = side == 'orig'

    def gl_slot(name):
        # hook address planted into this side's .data function pointer
        ptr = _GL_ORIG[name] if is_orig else addrs['gl_%s_ours' % name]
        m.uc.mem_write(ptr, pack('<I', STUB_PAGE + _HK[name]))

    # six GL entry points -- __stdcall (callee pops), compared arg-for-arg
    # both sides, including the float bit patterns (docstring).
    for name in _GL_ORIG:
        nargs, pop = _GL_CONV[name]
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
        gl_slot(name)

    # CVidMode::CheckResults3d -- __thiscall(int), callee pops 4.  exe: direct
    # call 0x7BEA80; ours: ILT 0x40c699 -> map body (stubbing the body catches
    # it).  Receiver: exe inline getter reads 0 with [chitin+0x3c4] unplanted;
    # ours' real getter is stubbed (below) to the same 0.  Per-set ret drives
    # the flip proof.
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

    # ours-only: CChitin::GetCurrentVideoMode (exe inlines it).  Ret 0 matches
    # the exe inline path with [chitin+0x3c4] = 0; inline_ok excludes the call
    # from the stream compare.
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

    # CParticle::Render (void*, int, const CRect&, USHORT, USHORT) -- void
    # thiscall, callee pops 20.  exe: direct call 0x7C36A0; ours: ILT 0x411257
    # -> map body.  lpSurface is the per-image &texImageData -> mask 0;
    # lPitch stays live (proves the field_13A branch and the software path);
    # nFlag / nBlobSize masked at their USHORT width.
    m.add_stub({
        'name': 'CParticle::Render (void*,int,const CRect&,ushort,ushort)',
        'kind': 'code',
        'addr': 0x7C36A0 if is_orig else addrs['render_ours'],
        'conv': 'thiscall',
        'nargs': 5,
        'pop': 20,
        'arg_masks': [None, 0, None, None, 0xFFFF, 0xFFFF],
        'default': {'ret': 0},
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
