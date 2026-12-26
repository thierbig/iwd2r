"""0x79B420 CVidInf::SetClipper.

Differential check for the front-surface clipper attach (thiscall,
IDirectDrawClipper* lpDirectDrawClipper @S+4, returns BOOLEAN in al).
exe shape (0x79b420-0x79b492):

  * [this+0xa0] pSurfaces -> [psurf+4] pSurfaces[1]
    (CVIDINF_SURFACE_FRONT, src/CVidInf.h:8-13: BACK=0, FRONT=1)
    @0x79b423-429; NULL -> UTIL_ASSERT (no short-circuit skip: the exe
    tests the pointer BEFORE touching g_pChitin).
  * g_pChitin (0x8cf6d8) -> byte [chitin+0xe1] m_bFullscreen
    @0x79b430-436; NONZERO -> UTIL_ASSERT.  Guard polarity:
    pSurfaces[FRONT] != NULL && !FullScreen() -- assert#1 fires when
    the pointer is NULL OR the game is fullscreen: push 0 / 0x8ba504
    ("pSurfaces[CVIDINF_SURFACE_FRONT] != NULL && !g_pChitin->"
     "FullScreen()") / 0x8ba324 (ChVideo.cpp) / 0x183b (line 6203) +
    call CUtil::UtilAssert 0x780c00 @0x79b451.
  * reload pSurfaces[1] @0x79b459-45f, then the COM attach: push
    lpDirectDrawClipper / push pSurfaces[1] / call [vtable+0x70]
    @0x79b46a -- the real COM IDirectDrawSurface::SetClipper, stdcall
    2 raw slots, callee pops 8.
  * HRESULT != DD_OK -> assert#2: push 0 / 0x8a636c ("FALSE") /
    0x8ba324 / 0x1840 (line 6208) + call UtilAssert @0x79b483; the exe
    then does xor al,al / ret 4 @0x79b48b-48d -- RETURNS FALSE after
    the DDERR assert.  ours (src/CVidInf.cpp SetClipper) falls through
    to `return TRUE` -- UNOBSERVABLE under the noreturn UTIL_ASSERT:
    both sides terminate AT the assert call, and a post-assert return
    is dead code on ours (c79c6d0: making UtilAssert returning costs
    51 C4715 in off-lanes).  Documented here, NOT fixed; the assert
    arm drives the observable prefix.
  * DD_OK -> mov al,1 / ret 4 @0x79b490-492.

ours: identical guard order and polarity; the attach is kept through
the shim IDirectDrawSurface::SetClipper virtual at slot 11 (+0x2C,
platform/ddraw_shim.h) vs the exe's real COM slot +0x70 -- the fake
surface vtable plants the SAME hook at both offsets so each side
dispatches its own slot into one shared stub whose recorded args pin
(this=pSurfaces[1], lpDirectDrawClipper) and whose HRESULT knob
drives the DD_OK / DDERR split.

Assert arms ARE driven, per the same-class c799fa0/c79dde0
'assert-fire' pattern: UtilAssert stubbed noreturn on BOTH sides
(ours' real body is __declspec(noreturn)), arg_masks [0,0,0,None]
mask the per-side line/file/cond literals and keep the NULL text arg
exact -- both sides terminate AT the call with equal masked args.
A polarity inversion on ours (asserting on the live arm, or skipping
the guard) shows as a DIFF/ERROR here.

Stub plan: COM SetClipper via the shared fake-surface-vtable hook,
UtilAssert 0x780C00 / ?UtilAssert@CUtil@@SAXHPBD00@Z noreturn both
sides, g_pChitin via ?g_pChitin@@3PAVCChitin@@A.  CVidMode base
m_nSurfaces/pSurfaces from layout on ours, 0x9C/0xA0 listing-pinned
on the exe; chitin m_bFullscreen 0xe1 (byte) on the exe, nested
CChitin::m_bFullscreen on ours.
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::SetClipper',
    'short': 'c79b420',
    'exe': 0x79B420,
    'ours': 'CVidInf::SetClipper',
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

FAKECLIP = 0x51510010  # non-NULL lpDirectDrawClipper sentinel

_HK_SETCLIP = 0x210     # shared hook: exe COM slot +0x70, ours +0x2C
_HK_SW0 = 0x220         # tripwire: surface vtable +0x0
_HK_SW8 = 0x230         # tripwire: surface vtable +0x8
_HK_SW10 = 0x240        # tripwire: surface vtable +0x10

# fixture keys: s1 (pSurfaces[1] = FRONT non-NULL), fs (chitin
# m_bFullscreen byte), hr (COM SetClipper HRESULT).
SETS = {
    # normal: guard passes, one COM SetClipper(pSurfaces[1],
    # FAKECLIP), DD_OK -> TRUE.
    'clip-ok':     dict(s1=1, fs=0, hr=0),
    # COM returns DDERR -> assert#2 (line 6208) termination; the COM
    # call itself IS recorded before it.
    'clip-fail':   dict(s1=1, fs=0, hr=0x887601C2),
    # pSurfaces[FRONT] NULL -> assert#1 (line 6203) termination.
    'guard-null':  dict(s1=0, fs=0, hr=0),
    # fullscreen -> assert#1 even with a live front surface.
    'guard-fs':    dict(s1=1, fs=1, hr=0),
    # both guard conditions violated -> still assert#1 (pointer test
    # comes first on both sides).
    'guard-both':  dict(s1=0, fs=1, hr=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    # CChitin stand-in: m_bFullscreen (exe +0xe1 byte); g_pChitin
    # points here.
    chitin = blk_alloc(0x1000)
    clipcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('lpDirectDrawClipper', clipcell, 4, 'val')])

    if side == 'orig':
        o = {'fs': 0xE1, 'nsurf': 0x9C, 'psurf': 0xA0}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        o = {
            'fs': layout.nested_offset(pdb, 'CChitin',
                                       ('m_bFullscreen',)),
            'nsurf': layout.our_offsets(pdb, 'CVidMode')['m_nSurfaces'][0],
            'psurf': layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0],
        }

    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['fs'], pack('<B', inp.get('fs', 0)))
    m.uc.mem_write(vm + o['nsurf'], pack('<I', 4))

    # pSurfaces array ([0] = BACK stays NULL, [1] = FRONT is the
    # attach target) + one fake COM surface block.
    surf = blk_alloc(0x40)
    psarr = blk_alloc(16)
    m.uc.mem_write(vm + o['psurf'], pack('<I', psarr))
    m.uc.mem_write(psarr,
                   pack('<II', 0, surf if inp.get('s1') else 0))

    # Fake COM surface vtable: exe SetClipper slot +0x70 AND ours shim
    # slot 11 (+0x2C) share one hook; neighbours are named tripwires.
    sfvt = blk_alloc(0x90)
    m.uc.mem_write(surf, pack('<I', sfvt))
    m.uc.mem_write(sfvt + 0x70, pack('<I', STUB_PAGE + _HK_SETCLIP))
    m.uc.mem_write(sfvt + 0x2C, pack('<I', STUB_PAGE + _HK_SETCLIP))
    m.uc.mem_write(sfvt + 0x00, pack('<I', STUB_PAGE + _HK_SW0))
    m.uc.mem_write(sfvt + 0x08, pack('<I', STUB_PAGE + _HK_SW8))
    m.uc.mem_write(sfvt + 0x10, pack('<I', STUB_PAGE + _HK_SW10))

    m.uc.mem_write(clipcell, pack('<I', FAKECLIP))

    # SetClipper: exe COM stdcall (this on the stack, 2 raw slots,
    # pop 8); ours thiscall (this in ECX, 1 stack arg, pop 4).
    # Recorded args pin (this=pSurfaces[1], FAKECLIP); 'hr' knob
    # drives the DD_OK / DDERR split.
    setclip = {
        'name': 'IDirectDrawSurface::SetClipper', 'kind': 'func',
        'addr': STUB_PAGE + _HK_SETCLIP,
        'default': {'ret': inp.get('hr', 0)},
        'arg_masks': [None, None],
    }
    if side == 'ours':
        setclip.update(conv='thiscall', nargs=1, pop=4)
    else:
        setclip.update(conv='stdcall', nargs=2, pop=8)
    m.add_stub(setclip)

    # UtilAssert: noreturn on BOTH sides; per-side literals masked
    # (line / file / cond), the NULL text arg exact.  Serves BOTH
    # assert sites (guard 0x183b, DDERR 0x1840) -- each set terminates
    # at whichever fires, and both sides fire the same site.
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
