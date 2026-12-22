"""CVidInf::FXRender (CVidCell*, INT, INT, const CRect&, UINT, INT) (0x79D180)
-- cell blit with an explicit clip rect.

Shapes
------
exe   (vanilla iwd2.exe 0x79D180): __thiscall, ret 0x18 (6 stack args:
      pVidCell, nRefPointX, nRefPointY, const CRect& rClip, dwFlags,
      nTransValue); sub esp,8 locals; push esi for the whole body.
      3d arm (g_pChitin 0x8CF6D8 -> [chitin+0x91C], xor ecx,ecx/cmp
      @0x79d192-0x79d196): 7 pushes @0x79d198-0x79d1be
      (x, y, &m_rLockedRect [this+0x160] via add eax,0x160 @0x79d1a1,
      rClip, dwFlags, nTransValue|0x40, 0), receiver pVidCell
      @0x79d205, call CVidCell::FXRender3d 0x7C5330 (7 stack args)
      @0x79d1bf; callee pops 28, caller pop esi/add esp,8/ret 0x18.
      Software arm ([this+0x118] lpSurface, cmp ecx=0 @0x79d1d1): NULL
      -> xor eax,eax / ret 0x18 @0x79d1d5; else 8 pushes
      @0x79d1de-0x79d212 (lpSurface, [this+0x104] lPitch, x, y, rClip,
      dwFlags, nTransValue, &zeroed 8-byte local CPoint) and dispatch
      VIRTUAL 8-arg Render through *pVidCell vtable SLOT 0x4
      (call dword ptr [esi+4] @0x79d213).
ours  (src/CVidInf.cpp:1231 FXRender): same 6 args.  Ours-only
      render-backend probe ([0xecf014], 0 in emu -> classic path at
      0x834b46).  3d arm: identical 7-push order (0x834b54-0x834b6d,
      lea eax,[ecx+0x160] @0x834b60, receiver edi=[ebp+8]), call via
      ILT 0x40265d -> body ?FXRender3d@CVidCell@@QAEHHHABVCRect@@0EIH@Z.
      Software arm (lpSurface [ecx+0x118] @0x834b7d, NULL -> 0x834bc0):
      identical 8-push order (0x834b87-0x834bb5, &zeroed ebp-0xc local
      CPoint) but dispatch through the cell vtable SLOT 0xC
      (mov eax,[eax+0xc] @0x834b9a, call eax @0x834bb6).

Recorded divergence (fixture absorbs it, no code change in this task):
the two Render overloads' CVidCell vtable slots are SWAPPED between exe
and ours -- 6-arg Render: exe 0xC / ours 0x4 (row 0x79D100); 8-arg
Render: exe 0x4 / ours 0xC (here).  ours is internally consistent; the
class virtual order differs from exe.  Reordering is a struct-layout
change -> out of scope; the case plants per-side fake cell vtables with
the slot each side actually dispatches (row-2 precedent).

Fixture notes
-------------
* FXRender3d(7-arg) stubbed by exe address 0x7C5330 / ours' map body
  (catches the ILT thunk) -- thiscall, 7 stack args, strict compare incl.
  &m_rLockedRect and &rClip (both this-relative/planted-block pointers
  normalize) and the |0x40 flag.  Per-set ret drives the 3d-arm return
  (is3d-flip set).
* Render(8-arg) stubbed through the planted fake cell vtable (kind func):
  thiscall, 8 stack args.  The trailing &CPoint is a caller stack local
  whose address legitimately differs between the compilations (exe
  entry-8 local vs ours ebp-0xc), so its slot is masked to 0; the CPoint
  content itself is zeroed by both bodies.  Per-set ret drives the
  soft-arm return (soft-flip set).
* lpSurface planted as a fixed token (never dereferenced), lPitch 0x300,
  rClip content (2,3,60,50), m_rLockedRect content (10,10,50,40) --
  identical both sides at the live offsets.
"""

from pathlib import Path

import layout
from machine import STUB_PAGE

TRIPWIRE = 0x51510010
LPSURF_TOK = 0x7000B200  # planted lpSurface value, equal both sides, never dereferenced

_HK_RENDER8 = 0x120  # CVidCell::Render (8-arg) via the fake cell vtable

# exe-side this-relative / chitin-relative offsets (cited in the docstring).
_EXE_OFFS = {'lpsurf': 0x118, 'lpitch': 0x104, 'rlocked': 0x160, 'is3d': 0x91C}

# The 8-arg CVidCell::Render vtable slot, per side (recorded divergence:
# exe 0x79d213 call dword ptr [esi+4] vs ours 0x834b9a mov eax,[eax+0xc]).
RENDER8_VSLOT = {'orig': 0x4, 'ours': 0xC}

CASE = {
    'name': 'fxrender_cell_clip',
    'short': 'FXRender',
    'exe': 0x79D180,
    'ours': ('map', '?FXRender@CVidInf@@QAEHPAVCVidCell@@HHABVCRect@@EI@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'fx3d7_ours': ('map', '?FXRender3d@CVidCell@@QAEHHHABVCRect@@0EIH@Z'),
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
        'flags': 0x20,
        'x': 12,
        'y': 34,
        'tv': 9,
    },
    {
        'key': 'is3d-flip',
        'is3d': 1,
        'lpsurf': 1,
        'fx3d_ret': 0,  # FLIP: tail-call ret 0 -> FXRender returns FALSE
        'render_ret': 1,
        'flags': 0x20,
        'x': 12,
        'y': 34,
        'tv': 9,
    },
    {
        'key': 'soft',
        'is3d': 0,
        'lpsurf': 1,
        'fx3d_ret': 1,
        'render_ret': 1,
        'flags': 0x20,
        'x': 12,
        'y': 34,
        'tv': 9,
    },
    {
        'key': 'soft-flip',
        'is3d': 0,
        'lpsurf': 1,
        'fx3d_ret': 1,
        'render_ret': 0,  # FLIP: virtual Render ret 0 -> FXRender returns FALSE
        'flags': 0x20,
        'x': 12,
        'y': 34,
        'tv': 9,
    },
    {
        'key': 'soft-null',
        'is3d': 0,
        'lpsurf': 0,  # lpSurface NULL -> no calls at all, FALSE
        'fx3d_ret': 1,
        'render_ret': 1,
        'flags': 0x20,
        'x': 12,
        'y': 34,
        'tv': 9,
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
    rclip = blk_alloc(0x10)  # caller's const CRect&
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
            ('rclip', rclip, 4, 'ref'),
            ('flags', fb, 4, 'val'),
            ('tv', tvb, 4, 'val'),
        ],
    )

    # fake this-vtable: FXRender dispatches nothing through it; filled with
    # tripwires so an accidental virtual dispatch is caught, not wild.
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt_this + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(this, pack('<I', fvt_this))

    # fake cell vtable: 8-arg Render at the slot each side dispatches.
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt_cell + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(fvt_cell + RENDER8_VSLOT[side], pack('<I', STUB_PAGE + _HK_RENDER8))
    m.uc.mem_write(cell, pack('<I', fvt_cell))

    # CVidInf members read by the software arm + the 3d rect arg.
    m.uc.mem_write(this + offs['lpsurf'], pack('<I', LPSURF_TOK if inp['lpsurf'] else 0))
    m.uc.mem_write(this + offs['lpitch'], pack('<I', 0x300))
    for i, v in enumerate((10, 10, 50, 40)):  # m_rLockedRect
        m.uc.mem_write(this + offs['rlocked'] + 4 * i, pack('<I', v))
    for i, v in enumerate((2, 3, 60, 50)):  # caller rClip
        m.uc.mem_write(rclip + 4 * i, pack('<I', v))
    m.uc.mem_write(CH + offs['is3d'], pack('<I', inp['is3d']))
    gp = addrs['gpchitin_orig'] if side == 'orig' else addrs['gpchitin_ours']
    m.uc.mem_write(gp, pack('<I', CH))

    for c, v in ((xb, inp['x']), (yb, inp['y']), (fb, inp['flags']), (tvb, inp['tv'])):
        m.uc.mem_write(c, pack('<I', v))

    is_orig = side == 'orig'

    # CVidCell::FXRender3d (7-arg, rFX + rClip) -- thiscall(cell; x, y,
    # &m_rLockedRect, rClip, dwFlags, tv|0x40, 0) BOTH sides.  exe: direct
    # call 0x7C5330; ours: ILT 0x40265d -> map body (stubbing the body
    # catches it).
    m.add_stub({
        'name': 'CVidCell::FXRender3d (x,y,rFX,rClip,flags,tv,alpha)',
        'kind': 'code',
        'addr': 0x7C5330 if is_orig else addrs['fx3d7_ours'],
        'conv': 'thiscall',
        'nargs': 7,
        'pop': 28,
        'arg_masks': [None] * 8,
        'default': {'ret': inp['fx3d_ret']},
    })

    # CVidCell::Render (WORD*, LONG, INT, INT, const CRect&, BOOLEAN, DWORD,
    # const CPoint&) -- reached through the planted fake cell vtable, slot
    # per side (see RENDER8_VSLOT).  The trailing &CPoint is a caller stack
    # local (exe entry-8 vs ours ebp-0xc) -- mask that slot; both bodies
    # zero the point itself.
    m.add_stub({
        'name': 'CVidCell::Render (WORD*,LONG,INT,INT,CRect,DWORD,DWORD,CPoint)',
        'kind': 'func',
        'addr': STUB_PAGE + _HK_RENDER8,
        'conv': 'thiscall',
        'nargs': 8,
        'pop': 32,
        'arg_masks': [None, None, None, None, None, None, None, None, 0],
        'default': {'ret': inp['render_ret']},
    })

    # ours /GS cookie check (if any epilogue of this TU calls it): keep_eax
    # so the stub cannot clobber the return value (row-3 lesson).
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
