"""0x79DDE0 CVidInf::BKUnlock.

Differential check for the backbuffer unlock (thiscall, no args,
returns BOOL).  exe shape (0x79dde0-0x79de4b):

  * g_pChitin (0x8cf6d8) -> [chitin+0x91c] m_bIs3dAccelerated set
    -> return TRUE @0x79de45 WITHOUT clearing lpSurface (the 3d jump
    lands past the zeroing store).
  * clear path: m_SurfaceDesc.lpSurface ([this+0x118]) NULL ->
    UTIL_ASSERT push 0 / 0x8ba54c / 0x8ba324 / 0x2112 (line 8466,
    ChVideo.cpp) + call CUtil::UtilAssert 0x780c00 @0x79de0d, then
    FALLS THROUGH (the exe has no noreturn continuation guard).
  * inline of CVidMode::UnLockSurface(0, lpSurface): [this+0x9c]
    m_nSurfaces == 0 (test/jbe) or pSurfaces[0] ([this+0xa0][0]) NULL
    (test/je @0x79de29) -> skip the COM call; otherwise
    push lpSurface / push pSurfaces[0] / call [vtable+0x80] @0x79de35
    -- the real COM IDirectDrawSurface::Unlock, stdcall 2 raw slots,
    callee pops 8.
  * tail: [this+0x118] = 0 @0x79de3b (skipped on the 3d arm), eax = 1.

ours (src/CVidInf.cpp BKUnlock): same predicate order; the inline is
kept OUTLINED as CVidMode::UnLockSurface (bounds -> NULL ->
pSurface->Unlock(lpSurfaceData)), shim Unlock virtual at slot 3
(+0xC, platform/ddraw_shim.h) vs the exe's real COM slot +0x80 -- the
fake surface vtable plants the SAME hook at both offsets so each side
dispatches its own slot into one shared stub; Unlock's HRESULT is
discarded on both sides (BKUnlock ignores the result), stub returns
DD_OK.

Assert arm IS driven, per the same-class c799fa0 'assert-fire'
pattern: UtilAssert stubbed noreturn on BOTH sides (ours' real body
is __declspec(noreturn); the exe's post-call continuation is dead
code VC6 could not elide), arg_masks [0,0,0,None] mask the per-side
line/file/cond literals (0x2112 vs ours) and keep the NULL text arg
exact -- both sides terminate AT the call with equal masked args
(machine.py fix-3 EQUAL).  A polarity inversion on ours (asserting on
the non-NULL arm, or skipping it) shows as a DIFF/ERROR here.

Stub plan: COM Unlock via the shared fake-surface-vtable hook,
UtilAssert 0x780C00 / ?UtilAssert@CUtil@@SAXHPBD00@Z noreturn both
sides, g_pChitin via ?g_pChitin@@3PAVCChitin@@A.  CVidMode base
fields m_nSurfaces/pSurfaces and CVidInf m_SurfaceDesc.lpSurface from
layout on ours, 0x9C/0xA0/0x118 listing-pinned on the exe; chitin
m_bIs3dAccelerated 0x91C on the exe, nested cVideo.m_bIs3dAccelerated
on ours.
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::BKUnlock',
    'short': 'c79dde0',
    'exe': 0x79DDE0,
    'ours': 'CVidInf::BKUnlock',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

FAKELP = 0x51510010

_HK_UNLOCK = 0x210
_HK_SW0 = 0x220          # tripwire: surface vtable +0x0
_HK_SW8 = 0x230          # tripwire: surface vtable +0x8
_HK_SW10 = 0x240         # tripwire: surface vtable +0x10

# fixture keys: d3d (chitin 3d flag), lp (m_SurfaceDesc.lpSurface),
# nsurf (m_nSurfaces), s0 (pSurfaces[0] non-NULL).
SETS = {
    # normal: one COM Unlock(pSurfaces[0], lpSurface), lpSurface zeroed, TRUE.
    'unlock':      dict(d3d=0, lp=FAKELP, nsurf=2, s0=1),
    # m_nSurfaces == 0 -> bounds skip, still zeroes lpSurface, TRUE.
    'nsurf0':      dict(d3d=0, lp=FAKELP, nsurf=0, s0=1),
    # pSurfaces[0] NULL -> COM skip, still zeroes lpSurface, TRUE.
    's0null':      dict(d3d=0, lp=FAKELP, nsurf=2, s0=0),
    # 3d arm: TRUE with lpSurface LEFT UNTOUCHED (no zeroing store).
    'threed':      dict(d3d=1, lp=FAKELP, nsurf=2, s0=1),
    # lpSurface NULL: both sides terminate AT the UtilAssert call
    # (noreturn stubs, masked args -> EQUAL per fix 3; see docstring).
    'assert-fire': dict(d3d=0, lp=0, nsurf=2, s0=1),
}


def _nested(pdb, path):
    # m_SurfaceDesc lives on CVidMode (primary base at 0).
    try:
        return layout.nested_offset(pdb, 'CVidInf', path)
    except KeyError:
        return layout.nested_offset(pdb, 'CVidMode', path)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    chitin = blk_alloc(0x1000)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'], [])

    if side == 'orig':
        o = {'d3d': 0x91C, 'lpsurface': 0x118, 'nsurf': 0x9C, 'psurf': 0xA0}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        o = {
            'd3d': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'm_bIs3dAccelerated')),
            'lpsurface': _nested(pdb, ('m_SurfaceDesc', 'lpSurface')),
            'nsurf': layout.our_offsets(pdb, 'CVidMode')['m_nSurfaces'][0],
            'psurf': layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0],
        }

    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['d3d'], pack('<I', inp.get('d3d', 0)))
    m.uc.mem_write(vm + o['lpsurface'], pack('<I', inp.get('lp', 0)))
    m.uc.mem_write(vm + o['nsurf'], pack('<I', inp.get('nsurf', 0)))

    # pSurfaces array + one fake COM surface block.
    surf = blk_alloc(0x40)
    psarr = blk_alloc(16)
    m.uc.mem_write(vm + o['psurf'], pack('<I', psarr))
    m.uc.mem_write(psarr, pack('<I', surf if inp.get('s0') else 0))

    # Fake COM surface vtable: exe Unlock slot +0x80 AND ours shim slot
    # +0xC share one hook; neighbors are named tripwires.
    sfvt = blk_alloc(0x90)
    m.uc.mem_write(surf, pack('<I', sfvt))
    m.uc.mem_write(sfvt + 0x80, pack('<I', STUB_PAGE + _HK_UNLOCK))
    m.uc.mem_write(sfvt + 0x0C, pack('<I', STUB_PAGE + _HK_UNLOCK))
    m.uc.mem_write(sfvt + 0x00, pack('<I', STUB_PAGE + _HK_SW0))
    m.uc.mem_write(sfvt + 0x08, pack('<I', STUB_PAGE + _HK_SW8))
    m.uc.mem_write(sfvt + 0x10, pack('<I', STUB_PAGE + _HK_SW10))

    # Unlock: exe COM stdcall (this on the stack, 2 raw slots, pop 8);
    # ours thiscall (this in ECX, 1 stack arg, pop 4).  HRESULT
    # discarded by both sides.
    unlock = {
        'name': 'IDirectDrawSurface::Unlock', 'kind': 'func',
        'addr': STUB_PAGE + _HK_UNLOCK,
        'default': {'ret': 0},
        'arg_masks': [None, None],
    }
    if side == 'ours':
        unlock.update(conv='thiscall', nargs=1, pop=4)
    else:
        unlock.update(conv='stdcall', nargs=2, pop=8)
    m.add_stub(unlock)

    # UtilAssert: noreturn on BOTH sides; per-side literals masked.
    m.add_stub({
        'name': 'CUtil::UtilAssert', 'kind': 'func',
        'addr': addrs['ua_' + side], 'conv': 'cdecl', 'nargs': 4,
        'pop': 0, 'arg_masks': [0, 0, 0, None], 'noreturn': True,
    })
    # Tripwires: a wrong-slot dispatch reads a named stub and DIFFs.
    for hk, nm in ((_HK_SW0, 'IDirectDrawSurface::slot0'),
                   (_HK_SW8, 'IDirectDrawSurface::slot2'),
                   (_HK_SW10, 'IDirectDrawSurface::slot4')):
        m.add_stub({
            'name': nm, 'kind': 'func', 'addr': STUB_PAGE + hk,
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'default': {'ret': 0},
        })
    return m
