"""CVidInf::FXRender (CVidCell*, INT, INT, DWORD, INT) (0x79D100) -- cell to the
locked FX surface / 3d path.

Shapes
------
exe   (vanilla iwd2.exe 0x79D100): __thiscall, ret 0x14 (5 stack args:
      pVidCell, nRefPointX, nRefPointY, dwFlags, nTransValue).
      3d arm (g_pChitin 0x8CF6D8 -> [chitin+0x91C] m_bIs3dAccelerated,
      test @0x79d108-0x79d110): tail-call CVidCell::FXRender3d 0x7C5210,
      __thiscall(ecx=pVidCell @0x79d12a, 6 pushes @0x79d11a-0x79d134:
      x, y, &m_rLockedRect [this+0x160], dwFlags|0x40, nTransValue, 0).
      Software arm ([this+0x118] lpSurface, test @0x79d143): NULL ->
      xor eax,eax / ret 0x14 @0x79d147; else push lpSurface, [this+0x104]
      lPitch, x, y, dwFlags, nTransValue @0x79d156-0x79d16f and dispatch
      VIRTUAL Render through *pVidCell vtable slot 0xC (call [esi+0xc]
      @0x79d170) -- the 6-arg overload
      Render(WORD*, LONG, INT, INT, DWORD, INT).
ours  (src/CVidInf.cpp:1216 FXRender): same 5 args.  An ours-only
      render-backend probe (global [0xecf014], 0 in the emu -> classic
      path) precedes the gate.  3d arm: identical FXRender3d call shape
      (pushes 0x834c8d-0x834c9a, call through ILT 0x405727 -> body
      ?FXRender3d@CVidCell@@QAEHHHABVCRect@@IHH@Z); m_rLockedRect lea
      [ecx+0x160] @0x834c1d (live pdb == exe).  Software arm: lpSurface /
      lPitch at the SAME this offsets 0x118 / 0x104 (live pdb nested
      offsets == exe), NULL -> FALSE; same 6 pushes (0x834cb4-0x834ccd)
      but dispatch through the cell vtable SLOT 0x4 (mov eax,[eax+4]
      @0x834cbf, call eax @0x834cce).

Recorded divergence (fixture absorbs it, no code change in this task):
exe puts the 6-arg CVidCell::Render in vtable slot 0xC, ours in slot 0x4
(ours' own call site resolves it there, so ours is internally consistent;
the header's /* 000C */ comment is stale).  Changing the CVidCell virtual
order is a struct-layout change -> out of scope per the task rules; the
case plants per-side fake cell vtables with the slot each side actually
dispatches (row-2 per-side fake-vtable precedent) and both point at the
same named stub, so the call streams compare.

Fixture notes
-------------
* FXRender3d is stubbed by exe address 0x7C5210 / ours' map body (catches
  the ILT thunk) -- thiscall, 6 stack args, strict compare incl. the
  &m_rLockedRect arg (this-relative pointer normalizes) and the |0x40
  flag.  Its per-set ret drives the tail-call return (is3d-flip set).
* Render is stubbed through the planted fake cell vtable (kind func):
  thiscall, 6 stack args, strict compare (receiver, lpSurface token,
  lPitch, x, y, flags, tv).  Its per-set ret drives the soft-arm return
  (soft-flip set).
* lpSurface is planted as a fixed token (never dereferenced -- Render is
  stubbed), lPitch as 0x300; m_rLockedRect content planted identically
  both sides at the live offsets.
"""

from pathlib import Path

import layout
from machine import STUB_PAGE

TRIPWIRE = 0x51510010
LPSURF_TOK = 0x7000B200  # planted lpSurface value, equal both sides, never dereferenced

_HK_RENDER = 0x110  # CVidCell::Render via the fake cell vtable

# exe-side this-relative / chitin-relative offsets (cited in the docstring).
_EXE_OFFS = {'lpsurf': 0x118, 'lpitch': 0x104, 'rlocked': 0x160, 'is3d': 0x91C}

# The 6-arg CVidCell::Render vtable slot, per side (recorded divergence:
# exe 0x79d170 call [esi+0xc] vs ours 0x834cbf mov eax,[eax+4]).
CELL_VSLOT = {'orig': 0xC, 'ours': 0x4}

CASE = {
    'name': 'fxrender_cell',
    'short': 'FXRender',
    'exe': 0x79D100,
    'ours': ('map', '?FXRender@CVidInf@@QAEHPAVCVidCell@@HHIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'fx3d_ours': ('map', '?FXRender3d@CVidCell@@QAEHHHABVCRect@@IHH@Z'),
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
            'rlocked': layout.our_offsets(pdb, 'CVidInf')['m_rLockedRect'][0],
            'is3d': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated')),
        }
    _OFFS[side] = offs
    return offs


SET_LIST = [
    {
        'key': 'is3d',
        'is3d': 1,
        'lpsurf': 1,
        'fx3d_ret': 1,
        'render_ret': 1,
        'flags': 0x10,
        'x': 40,
        'y': 20,
        'tv': 7,
    },
    {
        'key': 'is3d-flip',
        'is3d': 1,
        'lpsurf': 1,
        'fx3d_ret': 0,  # FLIP: tail-call ret 0 -> FXRender returns FALSE
        'render_ret': 1,
        'flags': 0x10,
        'x': 40,
        'y': 20,
        'tv': 7,
    },
    {
        'key': 'soft',
        'is3d': 0,
        'lpsurf': 1,
        'fx3d_ret': 1,
        'render_ret': 1,
        'flags': 0x10,
        'x': 40,
        'y': 20,
        'tv': 7,
    },
    {
        'key': 'soft-flip',
        'is3d': 0,
        'lpsurf': 1,
        'fx3d_ret': 1,
        'render_ret': 0,  # FLIP: virtual Render ret 0 -> FXRender returns FALSE
        'flags': 0x10,
        'x': 40,
        'y': 20,
        'tv': 7,
    },
    {
        'key': 'soft-null',
        'is3d': 0,
        'lpsurf': 0,  # lpSurface NULL -> no calls at all, FALSE
        'fx3d_ret': 1,
        'render_ret': 1,
        'flags': 0x10,
        'x': 40,
        'y': 20,
        'tv': 7,
    },
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'} for s in SET_LIST}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    from struct import pack

    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)

    CH = blk_alloc(0x1000)  # fake CChitin
    this = blk_alloc(0x800)  # fake CVidInf (exe reads +0x104/+0x118/+0x160)
    cell = blk_alloc(0x40)  # fake CVidCell (only its vftable is read)
    fvt_this = blk_alloc(0x100)
    fvt_cell = blk_alloc(0x100)
    xb = blk_alloc(4)
    yb = blk_alloc(4)
    fb = blk_alloc(4)
    tvb = blk_alloc(4)

    m = Machine(
        side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
        [
            ('cell', cell, 4, 'ref'),  # push the fake CVidCell object address
            ('x', xb, 4, 'val'),
            ('y', yb, 4, 'val'),
            ('flags', fb, 4, 'val'),
            ('tv', tvb, 4, 'val'),
        ],
    )

    # fake this-vtable: FXRender dispatches nothing through it; filled with
    # tripwires so an accidental virtual dispatch is caught, not wild.
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt_this + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(this, pack('<I', fvt_this))

    # fake cell vtable: 6-arg Render at the slot each side dispatches.
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt_cell + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(fvt_cell + CELL_VSLOT[side], pack('<I', STUB_PAGE + _HK_RENDER))
    m.uc.mem_write(cell, pack('<I', fvt_cell))

    # CVidInf members read by the software arm + the 3d rect arg.
    m.uc.mem_write(this + offs['lpsurf'], pack('<I', LPSURF_TOK if inp['lpsurf'] else 0))
    m.uc.mem_write(this + offs['lpitch'], pack('<I', 0x300))
    for i, v in enumerate((10, 10, 50, 40)):  # m_rLockedRect
        m.uc.mem_write(this + offs['rlocked'] + 4 * i, pack('<I', v))
    m.uc.mem_write(CH + offs['is3d'], pack('<I', inp['is3d']))
    gp = addrs['gpchitin_orig'] if side == 'orig' else addrs['gpchitin_ours']
    m.uc.mem_write(gp, pack('<I', CH))

    for c, v in ((xb, inp['x']), (yb, inp['y']), (fb, inp['flags']), (tvb, inp['tv'])):
        m.uc.mem_write(c, pack('<I', v))

    is_orig = side == 'orig'

    # CVidCell::FXRender3d (6-arg) -- thiscall(cell; x, y, &rFXRect,
    # dwFlags|0x40, tv, 0) BOTH sides.  exe: direct call 0x7C5210;
    # ours: ILT 0x405727 -> map body (stubbing the body catches it).
    m.add_stub({
        'name': 'CVidCell::FXRender3d',
        'kind': 'code',
        'addr': 0x7C5210 if is_orig else addrs['fx3d_ours'],
        'conv': 'thiscall',
        'nargs': 6,
        'pop': 24,
        'arg_masks': [None] * 7,
        'default': {'ret': inp['fx3d_ret']},
    })

    # CVidCell::Render (WORD*, LONG, INT, INT, DWORD, INT) -- reached through
    # the planted fake cell vtable, slot per side (see CELL_VSLOT).
    m.add_stub({
        'name': 'CVidCell::Render (WORD*,LONG,INT,INT,DWORD,INT)',
        'kind': 'func',
        'addr': STUB_PAGE + _HK_RENDER,
        'conv': 'thiscall',
        'nargs': 6,
        'pop': 24,
        'arg_masks': [None] * 7,
        'default': {'ret': inp['render_ret']},
    })

    # ours /GS cookie check (if this translation unit's epilogue calls it):
    # keep_eax so the stub cannot clobber the return value (row-3 lesson).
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
