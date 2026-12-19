"""CVidMode::LockSurface (exe 0x799FA0) vs ours.

exe decode (0x799FA0, thiscall ret 0xC; args nIndex @S+4, pSurfaceDesc
@S+8, const CRect& rect @S+0xC):

- bounds 0x799FB6ish: nIndex >= [this+0x9C] (m_nSurfaces) -> xor eax,eax,
  ret 0xC (FALSE), no calls.
- pSurfaces = [this+0xA0]; pSurface = [psarr+nIndex*4]; NULL -> FALSE,
  no calls.
- loop head 0x799FFB: [ebx] = 0x6C (pSurfaceDesc->dwSize = sizeof
  DDSURFACEDESC -- a write through the CALLER's pointer, so it lands in
  the compared block region and IS observable) then COM Lock via
  vtable slot 0x64: push 0 (hEvent), push 1 (DDLOCK_WAIT),
  &local-rect-copy, pSurfaceDesc, pSurface(this), call [edx+0x64] --
  stdcall COM, this on the stack, callee pops 0x14.
- hr == 0x887601C2 (DDERR_SURFACELOST): RestoreSurfaces through the
  CVidMode vtable slot 0x100 (mov ecx,ebp; call [edx+0x100] -- verified
  in BOTH binaries: exe vtable 0x85DE58+0x100 -> 0x799CA0; ours
  ??_7CVidMode@@6B@+0x100 -> 0x841100) and back to the loop head.
- otherwise CheckResults 0x799F40 (push esi; mov ecx,ebp; call) runs for
  EVERY non-lost result INCLUDING success, then hr == 0x887601AE
  (DDERR_SURFACEBUSY) loops back to the head (dwSize rewritten each
  iteration).
- assert arm 0x79A038: word [g_pChitin+0x7EA] == 0x18 (bpp == 24) skips;
  else byte [pSurfaceDesc+0x24] & 1 (lpSurface odd) fires
  CUtil::UtilAssert 0x780C00 (push 0/push cond/push file/push 0x13CF --
  cdecl 4 args, caller cleans 0x10).  Ours (src/CVidMode.cpp LockSurface)
  is the same predicate compiled from
  UTIL_ASSERT(GetBitsPerPixels() == 24 || !(pSurfaceDesc->lpSurface & 1)):
  ours reads word [g_pChitin+0x7EA] / byte [ebx+0x24] IDENTICALLY
  (CChitin::cVideo is static_assert-pinned at 0x7EA, CVideo::m_nBpp at
  0x0), pushes its own line 0x86B + string literals.
- tail: xor eax,eax; test esi,esi; sete al -- returns hr == DD_OK.

Known binary-level divergence, disclosed: ours declares UtilAssert
__declspec(noreturn), so MSVC emits `call; int3` after the assert arm
(0x83FEE4/0x83FEE9), while the exe emits a live `add esp,0x10` + return
tail after its call (0x79A05E/0x79A063).  In a real process UtilAssert
never returns on either side (fatal dialog), so the observable endpoint
is the CALL, not the continuation -- the assert-fire set stubs
UtilAssert noreturn on BOTH sides and compares the termination records
(machine.py fix-3 semantics: both sides stopping at the same callee
with equal args is EQUAL).  Line/string args are masked (0x13CF vs
0x86B, per-side literals); the NULL text arg stays exact.

Also disclosed: ours' IDirectDrawSurface is the platform shim
(platform/ddraw_shim.h), whose Lock virtual sits at interface slot +8
(mov ecx,edi; call [eax+8], 0x83FE46) vs the exe's real COM slot +0x64
-- the fake surface vtable plants the SAME hook at both offsets, so
each side dispatches its own slot into one shared stub; the record is
identical either way (this, &local-rect -> STACK*, pSurfaceDesc -> same
deterministic block, DDLOCK_WAIT, NULL).  The rect CONTENT is copied
into a callee-local on both sides (stack writes, dropped from the
comparison); the pRect argument itself normalizes to STACK* per side,
so the rect bytes are not observable (the block is still seeded with
distinctive values to keep both sides' reads honest).

Stub plan: Lock via the shared fake-surface-vtable hook (stdcall 5
stack args pop 0x14 on the exe, thiscall 4 stack args pop 0x10 on
ours), RestoreSurfaces via CVidMode fake-vtable slot 0x100, CheckResults
0x799F40 / ?CheckResults@CVidMode@@QAEHH@Z (same pair as c79c400/
c799b40/c7999b0), UtilAssert 0x780C00 /
?UtilAssert@CUtil@@SAXHPBD00@Z noreturn both sides.  Neighbor slots
carry distinct tripwire hooks: a wrong-slot dispatch reads a named stub
and DIFFs instead of faulting.  CVidMode fields m_nSurfaces/pSurfaces
from layout.our_offsets on ours, _EXE_OFFS (0x9C/0xA0, listing-pinned)
on the exe; bpp via CChitin->cVideo->m_nBpp on ours, 0x7EA literal on
the exe.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::LockSurface',
    'short': 'c799fa0',
    'exe': 0x799FA0,
    'ours': '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@ABVCRect@@@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xD0,     # covers vtable +0, m_nSurfaces 0x9C,
                           # pSurfaces 0xA0
    'members': ('m_nSurfaces', 'pSurfaces'),
    'field_mapped': False, # exe offsets frozen; ours via layout
    'extra': {
        'cr_orig': 0x799F40,
        'cr_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',      # FALSE early-outs / sete al tail both sides
    'vptr_norm': True,     # fake vtable on `this` (parity with 799b40)
}

_OFFS = {}

_EXE_OFFS = {
    'nsurf': 0x9C,         # m_nSurfaces
    'psurf': 0xA0,         # pSurfaces
    'bpp': 0x7EA,          # word [g_pChitin+0x7EA] == 0x18 (cVideo.m_nBpp)
}

_LOST = 0x887601C2       # DDERR_SURFACELOST
_BUSY = 0x887601AE       # DDERR_SURFACEBUSY

# Fake-vtable hook pages (shared addresses both sides; parity with
# c795c70's per-slot planting).  The Lock hook is planted at BOTH the
# exe COM slot 0x64 and the ours shim slot 0x8 of the fake surface
# vtable; neighbors carry named tripwires.
_HK_LOCK = 0x210
_HK_RESTORE = 0x220
_HK_SW0 = 0x230          # tripwire: surface vtable +0x0
_HK_SW4 = 0x240          # tripwire: surface vtable +0x4
_HK_SWC = 0x250          # tripwire: surface vtable +0xC
_HK_TR = 0x260           # tripwire: CVidMode vtable +0xFC
_HK_TR2 = 0x270          # tripwire: CVidMode vtable +0x104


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
            'bpp': layout.nested_offset(
                pdb, 'CChitin', ('cVideo', 'm_nBpp')),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    cn = blk_alloc(4)
    ddsd = blk_alloc(0x6C)
    rect = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nIndex', cn, 4, 'val'),          # UINT by value
                 ('pSurfaceDesc', ddsd, 4, 'ref'),  # DDSURFACEDESC*
                 ('rect', rect, 4, 'ref')])         # const CRect&
    m.uc.mem_write(cn, pack('<I', inp['nsurface']))
    m.uc.mem_write(ddsd, pack('<I', inp['ddsd_ptr'] or ddsd))
    m.uc.mem_write(ddsd + 0x24, pack('<I', inp['lpsurf']))
    for k, v in ((0x00, 0x10), (0x04, 0x20), (0x08, 0x30), (0x0C, 0x40)):
        m.uc.mem_write(rect + k, pack('<I', v))

    # g_pChitin -> one shared chitin block; only the bpp word at
    # cVideo.m_nBpp is dereferenced (assert arm).
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['bpp'], pack('<H', inp['bpp']))

    # CVidMode fields + pSurfaces array + one fake surface block
    # (deterministic bump, same value both sides).  s0=0 seeds the
    # NULL-surface arm; the bounds set never reads the array.
    surf = blk_alloc(0x40)
    psarr = blk_alloc(16)
    m.uc.mem_write(this + off['nsurf'], pack('<I', inp['nsurf']))
    m.uc.mem_write(this + off['psurf'], pack('<I', psarr))
    m.uc.mem_write(psarr + 4 * inp['nsurface'],
                   pack('<I', surf if inp['s0'] else 0))

    # Fake CVidMode vtable: 0x100 -> RestoreSurfaces hook (the slot both
    # binaries dispatch through -- verified in-image); 0xFC/0x104 are
    # named tripwires.
    fvt = blk_alloc(0x140)
    m.uc.mem_write(this, pack('<I', fvt))
    m.uc.mem_write(fvt + 0x100, pack('<I', STUB_PAGE + _HK_RESTORE))
    m.uc.mem_write(fvt + 0x0FC, pack('<I', STUB_PAGE + _HK_TR))
    m.uc.mem_write(fvt + 0x104, pack('<I', STUB_PAGE + _HK_TR2))

    # Fake COM surface vtable: exe Lock slot 0x64 AND ours shim slot 0x8
    # share one hook; neighbors are named tripwires.
    sfvt = blk_alloc(0x80)
    m.uc.mem_write(surf, pack('<I', sfvt))
    m.uc.mem_write(sfvt + 0x64, pack('<I', STUB_PAGE + _HK_LOCK))
    m.uc.mem_write(sfvt + 0x08, pack('<I', STUB_PAGE + _HK_LOCK))
    m.uc.mem_write(sfvt + 0x00, pack('<I', STUB_PAGE + _HK_SW0))
    m.uc.mem_write(sfvt + 0x04, pack('<I', STUB_PAGE + _HK_SW4))
    m.uc.mem_write(sfvt + 0x0C, pack('<I', STUB_PAGE + _HK_SWC))

    # Lock: exe COM stdcall (this on the stack, 5 raw slots, pop 0x14);
    # ours thiscall (this in ECX, 4 stack args, pop 0x10).  Raw args
    # align to [pSurface, &local-rect, pSurfaceDesc, DDLOCK_WAIT, NULL]
    # on both sides (&local-rect normalizes to STACK* per side).  'rets'
    # drives the retry loops; 'default' (DD_OK) applies afterwards.
    lock = {
        'name': 'IDirectDrawSurface::Lock', 'kind': 'func',
        'addr': STUB_PAGE + _HK_LOCK,
        'rets': list(inp['rets']),
        'default': {'ret': 0},
        'arg_masks': [None, None, None, None, None],
    }
    if side == 'ours':
        lock.update(conv='thiscall', nargs=4, pop=0x10)
    else:
        lock.update(conv='stdcall', nargs=5, pop=0x14)
    m.add_stub(lock)

    # RestoreSurfaces: this = CVidMode, no args, void.
    m.add_stub({
        'name': 'CVidMode::RestoreSurfaces', 'kind': 'func',
        'addr': STUB_PAGE + _HK_RESTORE, 'conv': 'thiscall', 'nargs': 0,
        'pop': 0, 'arg_masks': [None], 'default': {'ret': 0},
    })
    # CheckResults: this = CVidMode, hr = Lock's return (exact).
    m.add_stub({
        'name': 'CVidMode::CheckResults', 'kind': 'func',
        'addr': addrs['cr_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [None, None], 'default': {'ret': 0},
    })
    # UtilAssert: noreturn on BOTH sides (ours' real one is
    # __declspec(noreturn); the exe's continuation is dead code).  The
    # line/file/cond literals differ per side -- masked; the NULL text
    # arg stays exact.
    m.add_stub({
        'name': 'CUtil::UtilAssert', 'kind': 'func',
        'addr': addrs['ua_' + side], 'conv': 'cdecl', 'nargs': 4,
        'pop': 0, 'arg_masks': [0, 0, 0, None], 'noreturn': True,
    })
    # Tripwires: a wrong-slot dispatch reads a named stub and DIFFs.
    for hk, nm in ((_HK_SW0, 'IDirectDrawSurface::slot0'),
                   (_HK_SW4, 'IDirectDrawSurface::slot1'),
                   (_HK_SWC, 'IDirectDrawSurface::slot3'),
                   (_HK_TR, 'CVidMode::vtable0xFC'),
                   (_HK_TR2, 'CVidMode::vtable0x104')):
        m.add_stub({
            'name': nm, 'kind': 'func', 'addr': STUB_PAGE + hk,
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'default': {'ret': 0},
        })
    return m


_SETS_BASE = {
    'nsurface': 0,
    'nsurf': 2,             # m_nSurfaces
    's0': 1,                # pSurfaces[nSurface] non-NULL
    'bpp': 24,              # assert skipped via the first conjunct
    'lpsurf': 0x420000,     # even -- assert skipped via the second
    'ddsd_ptr': 0,          # unused knob (kept for variant sets)
    'rets': (0,),           # Lock return sequence (terminal DD_OK)
}

SETS = {
    # Happy path: dwSize write + one Lock + CheckResults, TRUE.
    'lock-ok':             dict(_SETS_BASE),
    # pSurfaces[0] NULL -> ret FALSE, no calls.
    'surface-null':        dict(_SETS_BASE, s0=0),
    # nIndex(2) >= m_nSurfaces(2) -> ret FALSE, no calls.
    'bounds':              dict(_SETS_BASE, nsurface=2),
    # DDERR_SURFACEBUSY then success: 2 Lock + 2 CheckResults (BUSY
    # loops WITHOUT RestoreSurfaces, dwSize rewritten each pass).
    'busy-retry':          dict(_SETS_BASE, rets=(_BUSY, 0)),
    # DDERR_SURFACELOST then success: 2 Lock + 1 Restore + 1
    # CheckResults (LOST skips CheckResults on the losing pass).
    'lost-retry':          dict(_SETS_BASE, rets=(_LOST, 0)),
    # Lost then busy then ok: 3 Lock + 1 Restore + 3 CheckResults --
    # both retry constants exercised in one run.
    'lost-busy-mix':       dict(_SETS_BASE, rets=(_LOST, _BUSY, 0)),
    # Non-retry failure code: loop exits, CheckResults once, FALSE.
    'fail-hard':           dict(_SETS_BASE, rets=(0x80070005,)),
    # Index/argument variant on pSurfaces[1].
    'index1-variant':      dict(_SETS_BASE, nsurface=1),
    # bpp 16 + odd lpSurface: both sides terminate AT the UtilAssert
    # call (noreturn stubs, equal masked args -> EQUAL per fix 3; see
    # the disclosed int3/live-tail divergence in the docstring).
    'assert-fire':         dict(_SETS_BASE, bpp=16, lpsurf=0x420001),
}
