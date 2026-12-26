"""0x798F90 CVidMode::DrawThickLine (nSurface wrapper) vs ours.

exe decode (0x798F90, thiscall ret 0x20; 8 stack args):
- v1 = (SHORT)((a8 + 1) >> 1); rClip = rSurface shrunk by v1 per edge.
- ClipLine(&x1,&y1,&x2,&y2,&rClip) runs REAL on both sides (static,
  out-of-line in both -- no stub), so the clip arithmetic and the INT&
  writeback into the caller's coordinate cells are differentially
  measured through the ddsd-overload stub's first four recorded args
  and the final arg-cell state.  FALSE -> ret 0 with NO LockSurface
  call.
- nSurface == -1 hits CUtil::UtilAssert(0xc77) -- no set drives that
  arm.
- ddsd.dwSize = 0x6c; LockSurface(nSurface,&ddsd,&rSurface) stubbed
  (thiscall nargs 3 pop 12); its 'writes' plant ddsd.lpSurface (offset
  +0x24 within the &ddsd stack slot, dwords index 9) with a
  deterministic SURF block so the unlock argument compares exact --
  the unlock arg is the VALUE ddsd.lpSurface on both sides, and stack
  frames differ, so the stub must fill it.  FALSE -> ret 0, no dtl, no
  unlock.
- ddsd-overload DrawThickLine is VIRTUAL, and the SLOT DIFFERS: exe
  vcalls [eax+0x4C] (0x79908B), ours vcalls [eax+0x48] (0x83F8E0) --
  ours' CVidMode virtual table sits one slot earlier here (a frozen
  ABI note, not a semantic one: same overload symbol both sides).  The
  fake vtable on `this` plants BOTH +0x4C and +0x48 at one shared
  STUB_PAGE hook.  9 stack args pushed on both sides (exe
  0x79905D-0x799089, ours 0x83F8C8-0x83F8E0; last push = 1 = TRUE),
  callee pop 36.  A second stub with the SAME NAME sits at each side's
  real overload address as a fallback in case a side ever direct-calls
  the overload (call records compare by name, so either dispatch shape
  matches).
- unlock: exe INLINES the guard (0x799090-0x7990A5: nSurface <
  [this+0x9C], pSurfaces = [this+0xA0], pSurface != 0) then pushes TWO
  stack args (surface ebx 0x7990AE, lpSurface=[ddsd+0x24] 0x7990AD)
  and vcalls [ecx+0x80] (0x7990AF, callee pop 8; ECX holds the vtable
  ptr there, so this is junk).  ours calls real
  ?UnLockSurface@CVidMode@@QAEHIPAX@Z (0x83F8EB -> 0x8418E0; same
  bounds+NULL guard inside) which pushes ONE stack arg
  (lpSurface=[ddsd+0x24] 0x8418FD) and vcalls [eax+0xC] (0x841900,
  thiscall this=surface, callee pop 4).  The records align per side
  (exe cdecl 2 stack args, ours thiscall this+1 stack arg) to
  (surface, lpSurface) with no masking: the unlock ABI shape
  (COM stdcall-ish vs shim thiscall) is a self-consistent ddraw_shim
  compat difference, not a semantic one, and what gets compared is the
  real surface pointer plus the real lpSurface VALUE (planted by the
  shared LockSurface stub-write at ddsd+0x24 on both sides).  Unlock's
  return is discarded by both wrappers (exe: uVar5 stays the dtl ret
  0x7990B5; ours: rc 0x83F8F1).
Sets cover the inside line, a clipped diagonal (clipped endpoints
visible in the dtl args), ClipLine rejection, the v1 shrink probe (a8
boundary at x = clip.left), degenerate clip from a8=255, lock failure,
dtl FALSE (unlock still runs, ret 0), pSurfaces[0] NULL, and
nSurface >= m_nSurfaces.
"""

import struct
from struct import pack

CASE = {
    'name': 'CVidMode::DrawThickLine',
    'short': 'c798f90',
    'exe': 0x798F90,
    'ours': '?DrawThickLine@CVidMode@@UAEHHHHHIAAVCRect@@HI@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xB0,     # covers vtable +0, m_nSurfaces 0x9C,
                           # pSurfaces 0xA0
    'members': ('m_nSurfaces', 'pSurfaces'),
    'field_mapped': False, # exe offsets frozen; ours via layout
    'extra': {
        'lock_orig': 0x799FA0,
        'lock_ours': ('map', '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@ABVCRect@@@Z'),
        # exe CVidMode vtable @0x85DE58: wrapper slot +0x48 = 0x798F90
        # (ret 0x20, 8 stack args), ddsd-overload slot +0x4C = 0x7990D0
        # (ret 0x24, 9 stack args) -- the slot the wrapper vcalls.
        'dtl2_orig': 0x7990D0,
        'dtl2_ours': ('map', '?DrawThickLine@CVidMode@@UAEHHHHHABUDDSURFACEDESC@@AAVCRect@@HIE@Z'),
    },
    'returns': 'u32',
    'vptr_norm': True,     # fake vtable on `this` (ddsd overload virtual)
}

_OFFS = {}

_EXE_OFFS = {
    'nsurf': 0x9C,         # 0x798F9A mov eax,[ecx+0x27*4] unlock guard
    'psurf': 0xA0,         # pSurfaces
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vm = layout.our_offsets(pdb, 'CVidMode')
        off = {'nsurf': vm['m_nSurfaces'][0], 'psurf': vm['pSurfaces'][0]}
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    cells = [blk_alloc(4) for _ in range(4)]
    crect = blk_alloc(16)
    ca8 = blk_alloc(4)
    crgb = blk_alloc(4)
    cns = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nXFrom', cells[0], 4, 'val'),
                 ('nYFrom', cells[1], 4, 'val'),
                 ('nXTo', cells[2], 4, 'val'),
                 ('nYTo', cells[3], 4, 'val'),
                 ('nSurface', cns, 4, 'val'),
                 ('rSurface', crect, 16, 'ref'),
                 ('a8', ca8, 4, 'val'),
                 ('rgbColor', crgb, 4, 'val')])
    for c, v in zip(cells, (inp['x1'], inp['y1'], inp['x2'], inp['y2'])):
        m.uc.mem_write(c, pack('<i', v))
    m.uc.mem_write(cns, pack('<I', inp['nsurface']))
    m.uc.mem_write(crect, pack('<iiii', inp['rl'], inp['rt'],
                               inp['rr'], inp['rb']))
    m.uc.mem_write(ca8, pack('<i', inp['a8']))
    m.uc.mem_write(crgb, pack('<I', inp['rgb']))

    # pSurfaces array + one fake surface block (deterministic bump, same
    # value both sides).  s0=0 seeds the NULL-surface arm.
    surf = blk_alloc(0x40)
    surfmem = blk_alloc(0x100)
    psarr = blk_alloc(8)
    m.uc.mem_write(this + off['nsurf'], pack('<I', inp['nsurf']))
    m.uc.mem_write(this + off['psurf'], pack('<I', psarr))
    m.uc.mem_write(psarr, pack('<I', surf if inp['s0'] else 0))

    # Fake CVidMode vtable: ddsd-overload DrawThickLine at BOTH slot
    # +0x4C (exe, 0x79908B) and +0x48 (ours, 0x83F8E0) -- the slot
    # differs between sides (same overload symbol; frozen-ABI note).
    # Fake surface vtable: Unlock at COM +0x80 (exe 0x7990AF) AND shim
    # +0xC (ours 0x841900), aimed at the side's own unlock hook.
    fvt = blk_alloc(0x100)
    m.uc.mem_write(this, pack('<I', fvt))
    m.uc.mem_write(fvt + 0x4C, pack('<I', STUB_PAGE + 0x200))
    m.uc.mem_write(fvt + 0x48, pack('<I', STUB_PAGE + 0x200))
    fvt2 = blk_alloc(0x100)
    m.uc.mem_write(surf, pack('<I', fvt2))
    fvt2_unlock = STUB_PAGE + (0x300 if side == 'orig' else 0x310)
    m.uc.mem_write(fvt2 + 0x80, pack('<I', fvt2_unlock))
    m.uc.mem_write(fvt2 + 0x0C, pack('<I', fvt2_unlock))

    m.add_stub({
        'name': 'CVidMode::LockSurface', 'kind': 'func',
        'addr': addrs['lock_' + side], 'conv': 'thiscall', 'nargs': 3,
        'pop': 12,
        # this exact; nIndex exact; &ddsd and &rSurface are per-side
        # stack/arg pointers (normalized).  The write plants lpSurface
        # at ddsd+0x24 (dwords index 9 of the &ddsd slot); indices 0..8
        # zero the rest of the exe-owned descriptor, dead after the
        # stubbed dtl overload and the unlock value read.
        'default': {'ret': inp['lockret'],
                    'writes': [(1, [(0, 4)] * 9 + [(surfmem, 4)])]},
    })
    m.add_stub({
        'name': 'CVidMode::DrawThickLine(ddsd)', 'kind': 'func',
        'addr': STUB_PAGE + 0x200, 'conv': 'thiscall', 'nargs': 9,
        'pop': 36,
        # Reached through the fake vtable slot +0x4C (exe) / +0x48
        # (ours), same hook literal.  this exact; x1..y2 are the
        # POST-CLIP values (the differential payoff); &ddsd per-side
        # stack (normalized); &rSurface the caller's arg cell (exact);
        # a8/rgb exact; last arg TRUE exact.
        'rets': (inp['dtlret'],),
        'default': {'ret': 0},
    })
    # Fallback: same name at ours' map address in case ours direct-calls
    # the overload instead of dispatching through the vtable.
    m.add_stub({
        'name': 'CVidMode::DrawThickLine(ddsd)', 'kind': 'func',
        'addr': addrs['dtl2_' + side], 'conv': 'thiscall', 'nargs': 9,
        'pop': 36,
        'rets': (inp['dtlret'],),
        'default': {'ret': 0},
    })
    # Unlock ABI differs per side (see header): exe pushes TWO stack
    # args (surface, lpSurface) with junk ECX and callee pop 8
    # (0x7990AD-0x7990AF); ours goes through real UnLockSurface
    # (0x8418E0) which passes this=surface in ECX and ONE stack arg
    # (lpSurface) with callee pop 4 (0x8418FD-0x841900).  Recording
    # exe's as cdecl (stack args only) and ours' as thiscall aligns
    # both vectors to (surface, lpSurface) with no masking -- the
    # compared content is the real surface pointer and the real
    # lpSurface value; each side's real callee pop is kept in 'pop'.
    if side == 'orig':
        m.add_stub({
            'name': 'IDirectDrawSurface::Unlock', 'kind': 'func',
            'addr': STUB_PAGE + 0x300, 'conv': 'cdecl', 'nargs': 2,
            'pop': 8,
            'default': {'ret': 0},
        })
    else:
        m.add_stub({
            'name': 'IDirectDrawSurface::Unlock', 'kind': 'func',
            'addr': STUB_PAGE + 0x310, 'conv': 'thiscall', 'nargs': 1,
            'pop': 4,
            'default': {'ret': 0},
        })
    return m


_SETS_BASE = {
    'x1': 30, 'y1': 30, 'x2': 60, 'y2': 60,
    'rl': 10, 'rt': 10, 'rr': 100, 'rb': 100,
    'a8': 2,                # v1 = 1 -> clip (11,11)-(99,99)
    'rgb': 0x11223344,      # not an address literal in either image
    'nsurface': 0,
    'nsurf': 1,             # m_nSurfaces
    's0': 1,                # pSurfaces[0] non-NULL
    'lockret': 1,
    'dtlret': 1,
}

SETS = {
    'set1-inside':      dict(_SETS_BASE),
    # (0,0)-(200,200) crosses the clip -> endpoints clipped to
    # (11,11)-(99,99), visible in the dtl stub args and the writeback.
    'set2-clip-diag':   dict(_SETS_BASE, x1=0, y1=0, x2=200, y2=200),
    # Entirely outside the clip -> ret 0, NO LockSurface call.
    'set3-clip-out':    dict(_SETS_BASE, x1=0, y1=0, x2=5, y2=5,
                             dtlret=0),
    # Line at x=10 with a8=1: clip.left=11 rejects it.  A wrong v1
    # (e.g. a8>>1 == 0 -> clip.left=10) would let it through.
    'set4-shrink-probe': dict(_SETS_BASE, x1=10, y1=50, x2=20, y2=50,
                              a8=1, dtlret=0),
    # a8=255 -> v1=128 -> degenerate clip, everything rejected.
    'set5-a8-degenerate': dict(_SETS_BASE, a8=255, dtlret=0),
    # Lock failure -> ret 0, no dtl, no unlock.
    'set6-lock-fail':   dict(_SETS_BASE, lockret=0, dtlret=0),
    # dtl FALSE -> unlock still runs, wrapper returns 0.
    'set7-dtl-false':   dict(_SETS_BASE, dtlret=0),
    # pSurfaces[0] NULL -> unlock guard skips the vcall on both sides.
    'set8-surface-null': dict(_SETS_BASE, s0=0),
    # nSurface(1) >= m_nSurfaces(1) -> unlock guard skips, ret is dtl's.
    'set9-nsurface-oob': dict(_SETS_BASE, nsurface=1),
}
