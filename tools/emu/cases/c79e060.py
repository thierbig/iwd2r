"""CVidInf::BKRender (CParticle*, const CRect&, USHORT, USHORT) (0x79E060)
-- weather particle onto the background / FX surface.

Shapes
------
exe   (vanilla iwd2.exe 0x79E060): __thiscall, ret 0x10 (4 stack args).
      3d arm ([chitin+0x91C], @0x79e06b): CParticle::Render3d 0x7CC340
      @0x79e089 -- receiver pParticle, args (rClip, &this[0x160] rLockedRect,
      nFlag, nBlobSize) (mangle QAEXABVCRect@@0GG, void); then mov eax,1 /
      ret 0x10.  Software arm: [this+0x118] lpSurface NULL -> FALSE, else
      CParticle::Render 0x7C36A0 (receiver pParticle; lpSurface, [this+0x104]
      lPitch, rClip, nFlag, nBlobSize -- the row-6 callee) -> TRUE.  NO GL
      calls, NO field_13A branch, NO CheckResults3d in this overload.
ours  (src/CVidInf.cpp:1704 BKRender): ours-only render::Active() probe
      ([0xecf014], 0 in emu -> classic; backend arm computes rClip +
      rLockedRect corners and calls Backend::DrawParticle -- never reached).
      Classic 3d arm 0x831ce0: gate [0xecf2c0+0x91C]; Render3d via ILT
      0x41dc0f -> ?Render3d@CParticle@@QAEXABVCRect@@0GG@Z (map body), same
      push order, receiver pParticle ([ebp+8], untouched since 0x831c6b).
      Soft arm 0x831d12: same offsets 0x118/0x104, Render via ILT 0x411257
      (same target as row 6).  Epilogue uses __security_check_cookie with
      the ECX cookie (call 0x40c5cc) -- stubbed ours-only keep_eax.

Fixture notes
-------------
* Both callees are VOID, so the flip is a compared-ret flip only (the
  callee's recorded eax): is3d-flip flips Render3d's recorded ret 0 -> 1.
  The exe drops the value; the case return is always 1 on the 3d/soft
  paths and 0 on soft-null.
* The rLockedRect arg is &this+0x160 on both sides (same fake this
  address) -- compared unmasked.  The soft lpSurface arg is the planted
  LPSURF_TOK on both sides -- compared unmasked (stronger than row 6,
  where the per-image &texImageData forced a mask).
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
    'name': 'bkrender_particle',
    'short': 'BKRender',
    'exe': 0x79E060,
    'ours': ('map', '?BKRender@CVidInf@@QAEHPAVCParticle@@ABVCRect@@GG@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'r3d_ours': ('map', '?Render3d@CParticle@@QAEXABVCRect@@0GG@Z'),
        'render_ours': ('map', '?Render@CParticle@@QAEXPAXHABVCRect@@GG@Z'),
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
    },
    {
        'key': 'is3d-flip',
        'is3d': 1,
        'lpsurf': 1,
        'r3d_ret': 1,  # FLIP: Render3d's recorded eax ret 0 -> 1 (void callee)
    },
    {
        'key': 'soft',
        'is3d': 0,
        'lpsurf': 1,
        'r3d_ret': 0,
    },
    {
        'key': 'soft-null',
        'is3d': 0,
        'lpsurf': 0,  # lpSurface NULL -> no calls at all, FALSE
        'r3d_ret': 0,
    },
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'} for s in SET_LIST}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from struct import pack

    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)

    CH = blk_alloc(0x1000)  # fake CChitin
    this = blk_alloc(0x800)  # fake CVidInf (reads +0x104/+0x118, passes &this+0x160)
    part = blk_alloc(0x40)  # fake CParticle (receiver of both callees)
    fvt_this = blk_alloc(0x100)
    rb = blk_alloc(0x10)  # rClip CRect
    nfb = blk_alloc(4)
    bsb = blk_alloc(4)

    m = Machine(
        side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
        [
            ('ppart', part, 4, 'ref'),
            ('rclip', rb, 4, 'ref'),
            ('nflag', nfb, 4, 'val'),
            ('nbs', bsb, 4, 'val'),
        ],
    )

    # fake this-vtable: BKRender dispatches nothing through it; tripwire fill
    # so an accidental virtual dispatch is caught, not wild.
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt_this + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(this, pack('<I', fvt_this))

    # CVidInf members read by the software arm (rLockedRect lives at +0x160
    # and is only passed by address -- nothing planted there).
    m.uc.mem_write(this + offs['lpsurf'], pack('<I', LPSURF_TOK if inp['lpsurf'] else 0))
    m.uc.mem_write(this + offs['lpitch'], pack('<I', 0x300))
    for i, v in enumerate((2, 3, 60, 50)):  # rClip: left, top, right, bottom
        m.uc.mem_write(rb + 4 * i, pack('<I', v))
    m.uc.mem_write(CH + offs['is3d'], pack('<I', inp['is3d']))
    gp = addrs['gpchitin_orig'] if side == 'orig' else addrs['gpchitin_ours']
    m.uc.mem_write(gp, pack('<I', CH))

    m.uc.mem_write(nfb, pack('<I', 5))  # nFlag
    m.uc.mem_write(bsb, pack('<I', 9))  # nBlobSize

    is_orig = side == 'orig'

    # CParticle::Render3d (const CRect& rClip, const CRect& rLockedRect,
    # USHORT nFlag, USHORT nBlobSize) -- void thiscall, callee pops 16.
    # exe: direct call 0x7CC340; ours: ILT 0x41dc0f -> map body.  Receiver
    # pParticle ('arg:ppart') both sides; rLockedRect arg = &this+0x160 on
    # both sides (same fake this) -- compared unmasked; USHORTs masked at
    # their width.  Per-set ret drives the flip proof.
    m.add_stub({
        'name': 'CParticle::Render3d (const CRect&,const CRect&,ushort,ushort)',
        'kind': 'code',
        'addr': 0x7CC340 if is_orig else addrs['r3d_ours'],
        'conv': 'thiscall',
        'nargs': 4,
        'pop': 16,
        'arg_masks': [None, None, None, 0xFFFF, 0xFFFF],
        'default': {'ret': inp['r3d_ret']},
    })

    # CParticle::Render (void*, int, const CRect&, USHORT, USHORT) -- void
    # thiscall, callee pops 20.  exe: direct call 0x7C36A0; ours: ILT
    # 0x411257 -> map body.  lpSurface = planted LPSURF_TOK on both sides,
    # compared unmasked; lPitch 0x300; nFlag / nBlobSize masked.
    m.add_stub({
        'name': 'CParticle::Render (void*,int,const CRect&,ushort,ushort)',
        'kind': 'code',
        'addr': 0x7C36A0 if is_orig else addrs['render_ours'],
        'conv': 'thiscall',
        'nargs': 5,
        'pop': 20,
        'arg_masks': [None, None, None, None, 0xFFFF, 0xFFFF],
        'default': {'ret': 0},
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
