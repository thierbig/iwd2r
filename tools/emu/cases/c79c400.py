"""CVidInf::WindowedFlip (exe 0x79C400) vs ours.

exe decode (0x79C400, thiscall ret 4; args: BOOL bRenderCursor @S+4):

- early out 0x79C400: byte [0x8FB950] != 0 -> mov eax,1, ret 4 with NO
  calls.  0x8FB950 IS ours' static CChitin::byte_8FB950 (same literal,
  ours map ?byte_8FB950@CChitin@@2EA), seeded per side.
- 3d dispatch 0x79C41F: dword [g_pChitin+0x91C] != 0 -> thiscall
  WindowedFlip3d 0x7BE4E0 (bRenderCursor), eax passes through to the
  ret 4.  +0x91C IS ours' cVideo.m_bIs3dAccelerated (cVideo@CChitin+0x7EA
  + +0x132, probe-equal in c79f520).  Ours returns WindowedFlip3d's
  result directly too -- the distinctive stub ret (0x5A) pins the
  pass-through on both sides.
- pointer arm 0x79C441 (bRenderCursor != 0): zero [this+0xE4..0xF0]
  (m_rPointerStorage, layout-pinned through RestoreBackground's &rect
  arg below), byte [g_pChitin+0x1902] = 0 (m_bPointerUpdated, ours
  CChitin.h:248 static_assert 0x1902), ebp = virtual RenderPointer
  call [edx+0xF8] with arg 0 (CVIDINF_SURFACE_BACK == 0, CVidInf.h:8).
  RenderPointer is virtual in ours too (/* 00F8 */ override
  annotation) -- one fake vtable on `this` aims slot +0xF8 at a shared
  STUB_PAGE hook on both sides.
- do-loop 0x79C488: srcRect {0, 0, low word [0x8BA31C], word
  [0x8BA31E]} (exe CVideo SCREENWIDTH/HEIGHT globals -- per-side stack,
  excluded from the write-seq; ours folds/reads its own constants;
  both rect ADDRESSES are Blt-arg-masked so the values stay out of the
  contract); destRect = [g_pChitin+0xE8..0xF4] (field_E8, CChitin.h:175).
  Blt 0x7B6840, this = lea ecx,[g_pChitin+0x7F2] (cVideo.cVidBlitter,
  0x7EA+8 -- same pair c79f520 pinned): pushes right-to-left
  fx NULL, dwFlags 0x1000000 (DDBLT_WAIT), &srcRect, pSurfaces[0]
  (BACK), &destRect, pSurfaces[1] (FRONT) -- matching ours'
  Blt(pSurfaces[FRONT], &destRect, pSurfaces[BACK], &srcRect,
  DDBLT_WAIT, NULL).  thiscall, callee pops 0x18 (row-4 loop balance).
- CheckResults 0x799F40 (ecx = this); retry predicate identical to
  RenderFlash: break unless hr is 0x887601C2 (DDERR_SURFACELOST) or
  0x8876021C (DDERR_WASSTILLDRAWING), else while dword
  [g_pChitin+0x1932] == 0.
- tail 0x79C521: bRenderCursor != 0 && ebp != 0 -> Width/Height of
  [this+0xE4..0xF0] both > 0 -> thiscall RestoreBackground 0x7AE140 on
  [this+0x8A] (m_pPointerVidCell, ours CVidInf member) with (4
  CVIDINF_SURFACE_4, 0 CVIDINF_SURFACE_BACK, &m_rPointerStorage).
  &m_rPointerStorage is this-relative on BOTH sides (not stack), so it
  stays EXACT in the call record and pins the m_rPointerStorage offset
  identity at 0xE4.  mov eax,1, ret 4.

Stub plan: WindowedFlip3d, CVidBlitter::Blt, CVidMode::CheckResults,
CVidCell::RestoreBackground stubbed at the listing/map addresses;
RenderPointer via the fake vtable at a shared STUB_PAGE slot.  The
RenderPointer stub models the real callee's contract (0x79F6A0, row 49
sets): it redraws the pointer and UPDATES m_rPointerStorage -- the
store_this actions rewrite [this+0xE4..0xF0] from the rl/rt/rr/rb set
keys, mirroring that.  Necessary for reach: WindowedFlip zeroes
m_rPointerStorage at 0x79C44B-45D BEFORE the call, so a ret-only stub
leaves Width()==0 and the tail gates at 0x79C52B/0x79C543 + the
RestoreBackground call 0x7AE140 are unreachable in EVERY set (the
committed case's state: verbose shows 0 RestoreBackground records in
all 10 sets).  With the refill, brender=1 ret!=0 sets reach both tail
gates and the call (8 records), and width0/height0 flip the two jle
arms individually.  What stays untested: WindowedFlip3d's body, the
real RenderPointer internals, Blt/RestoreBackground internals, and the
DoFlip loop's DDRAW surface behavior (all stubbed).
g_pChitin seeded per side to one shared chitin block whose
threed/ptrupd/field_e8/flag1932/blitter offsets come from _EXE_OFFS on
the exe side and layout.nested_offset(CChitin -> cVideo.* / field_*) on
ours (probe-equal at 0x91C/0x7F2/0xE8/0x1902/0x1932 in c79f520 and
CChitin.h static_asserts).  CVidInf members (pSurfaces 0xA0,
m_pPointerVidCell 0x8A, m_rPointerStorage 0xE4) come from
layout.our_offsets (walks the base class) on ours, _EXE_OFFS on the
exe side.  m_bPointerUpdated seeds 0xFFFFFFFF so the FALSE write is
observable in the final state; m_rPointerStorage seeds 50x40 but the
tail gate runs on the STUB's refill values (rl/rt/rr/rb), since
WindowedFlip zeroes the rect before RenderPointer.
"""

from struct import pack

CASE = {
    'name': 'CVidInf::WindowedFlip',
    'short': 'c79c400',
    'exe': 0x79C400,
    'ours': 'CVidInf::WindowedFlip',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,    # covers m_pPointerVidCell 0x8A, pSurfaces 0xA0,
                           # m_rPointerStorage 0xE4..0xF4
    'members': (),
    'field_mapped': False,
    'extra': {
        'w3d_orig': 0x7BE4E0,
        'w3d_ours': ('map', '?WindowedFlip3d@CVidInf@@QAEHH@Z'),
        'blt_orig': 0x7B6840,
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@'
                     '@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'cr_orig': 0x799F40,
        'cr_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'rb_orig': 0x7AE140,
        'rb_ours': ('map', '?RestoreBackground@CVidCell@@'
                    'QAEXHHABVCRect@@@Z'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'b895_orig': 0x8FB950,
        'b895_ours': ('map', '?byte_8FB950@CChitin@@2EA'),
    },
    'returns': 'u32',      # mov eax,1 / return BOOL both sides
    'vptr_norm': True,     # fake vtable on `this` (RenderPointer is virtual)
}

_OFFS = {}

_EXE_OFFS = {
    'gpchitin': 0x8CF6D8,
    'b895': 0x8FB950,      # 0x79C400 mov al,[0x8FB950]
    'threed': 0x91C,       # 0x79C41F cmp dword [edi+0x91C],0
    'ptrupd': 0x1902,      # 0x79C453 mov [edi+0x1902],0 (m_bPointerUpdated)
    'field_e8': 0xE8,      # 0x79C4A7 destRect source (field_E8 RECT)
    'flag1932': 0x1932,    # 0x79C51B while dword [edi+0x1932] == 0
    'blitter': 0x7F2,      # 0x79C4D2 lea ecx,[edi+0x7F2]
    'psurf': 0xA0,         # 0x79C4D9 mov eax,[esi+0xA0]
    'pvidcell': 0x8A,      # 0x79C54B mov ecx,[esi+0x8A]
    'rptr': 0xE4,          # 0x79C44C zero [esi+0xE4..0xF0]; &rect arg
}

_LOST = 0x887601C2       # DDERR_SURFACELOST
_WASSTILL = 0x8876021C   # DDERR_WASSTILLDRAWING

_SETS_BASE = {
    'brender': 1,         # bRenderCursor TRUE
    'b895': 0,            # static CChitin::byte_8FB950 gate
    'threed': 0,
    'ptrupd': 0xFFFFFFFF, # seed so the FALSE write is observable
    'flag1932': 0,
    's0': 1,              # pSurfaces[0] = BACK fake surface
    's1': 1,              # pSurfaces[1] = FRONT fake surface
    'rpret': 1,           # RenderPointer result
    'w3dret': 0x5A,       # WindowedFlip3d distinctive pass-through pin
    'rl': 40, 'rt': 50, 'rr': 90, 'rb': 120,  # m_rPointerStorage 50x40
    'rets': (0,),         # Blt return sequence
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vi = layout.our_offsets(pdb, 'CVidInf')
        off = {
            'threed': layout.nested_offset(
                pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated')),
            'ptrupd': layout.nested_offset(
                pdb, 'CChitin', ('m_bPointerUpdated',)),
            'field_e8': layout.nested_offset(pdb, 'CChitin', ('field_E8',)),
            'flag1932': layout.nested_offset(pdb, 'CChitin', ('field_1932',)),
            'blitter': layout.nested_offset(
                pdb, 'CChitin', ('cVideo', 'cVidBlitter')),
            'psurf': vi['pSurfaces'][0],
            'pvidcell': vi['m_pPointerVidCell'][0],
            'rptr': vi['m_rPointerStorage'][0],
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
    brender_b = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('brender', brender_b, 4, 'val')])
    m.uc.mem_write(brender_b, pack('<I', inp['brender']))

    # One chitin block serves every g_pChitin deref on both sides; exe
    # and ours agree on threed/ptrupd/field_e8/flag1932/blitter offsets
    # (see module docstring).
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['threed'],
                   pack('<I', 1 if inp['threed'] else 0))
    m.uc.mem_write(chitin + off['ptrupd'], pack('<I', inp['ptrupd']))
    m.uc.mem_write(chitin + off['field_e8'], pack('<iiii', 5, 10, 205, 310))
    m.uc.mem_write(chitin + off['flag1932'], pack('<I', inp['flag1932']))
    m.uc.mem_write(addrs['b895_' + side], pack('<B', 1 if inp['b895'] else 0))

    # pSurfaces array + one fake surface block, identical value on both
    # sides (deterministic BLK bump) so Blt's surface args compare exact.
    surf = blk_alloc(0x40)
    psarr = blk_alloc(8)
    m.uc.mem_write(this + off['psurf'], pack('<I', psarr))
    m.uc.mem_write(psarr + 0, pack('<I', surf if inp['s0'] else 0))
    m.uc.mem_write(psarr + 4, pack('<I', surf if inp['s1'] else 0))

    # Fake m_pPointerVidCell (RestoreBackground's `this`, non-virtual --
    # direct stub call) and the fake CVidInf vtable: RenderPointer is
    # virtual at slot +0xF8 both sides, aimed at a shared STUB_PAGE hook.
    vidcell = blk_alloc(0x20)
    m.uc.mem_write(this + off['pvidcell'], pack('<I', vidcell))
    fvt = blk_alloc(0x100)
    m.uc.mem_write(this, pack('<I', fvt))
    m.uc.mem_write(fvt + 0xF8, pack('<I', STUB_PAGE + 0x100))

    # m_rPointerStorage seed (zeroed by the function when bRenderCursor).
    m.uc.mem_write(this + off['rptr'],
                   pack('<iiii', inp['rl'], inp['rt'],
                        inp['rr'], inp['rb']))

    m.add_stub({
        'name': 'CVidInf::WindowedFlip3d', 'kind': 'func',
        'addr': addrs['w3d_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4,
        # this = CVidInf (exact), bRenderCursor (exact).
        'arg_masks': [None, None],
        'rets': (inp['w3dret'],),
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidInf::RenderPointer', 'kind': 'func',
        'addr': STUB_PAGE + 0x100, 'conv': 'thiscall', 'nargs': 1,
        'pop': 4,
        # Reached through the fake vtable slot +0xF8 on both sides (same
        # address literal -- no per-side resolution).  this = CVidInf
        # (exact), nSurface 0 = CVIDINF_SURFACE_BACK (exact -- pins the
        # enum value).  Refill m_rPointerStorage (the real
        # RenderPointer redraws the pointer and updates its storage rect)
        # so the tail's Width/Height gates go live.
        'action': 'store_this',
        'stores': [(off['rptr'], 4, inp['rl']),
                   (off['rptr'] + 4, 4, inp['rt']),
                   (off['rptr'] + 8, 4, inp['rr']),
                   (off['rptr'] + 12, 4, inp['rb'])],
        'arg_masks': [None, None],
        'rets': (inp['rpret'],),
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidBlitter::Blt', 'kind': 'func',
        'addr': addrs['blt_' + side], 'conv': 'thiscall', 'nargs': 6,
        'pop': 0x18,
        # raw: this = chitin blitter (exact both sides, 0x7F2 identity),
        # dst = pSurfaces[FRONT] (exact), &destRect = per-side stack
        # (masked), src = pSurfaces[BACK] (exact), &srcRect = per-side
        # stack (masked), dwFlags 0x1000000 DDBLT_WAIT (exact shape pin),
        # fx = NULL (exact).
        'arg_masks': [None, None, 0, None, 0, None, None],
        'rets': list(inp['rets']),
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidMode::CheckResults', 'kind': 'func',
        'addr': addrs['cr_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4,
        # this = CVidInf (exact), hr = Blt's return (exact -- pins the
        # rets propagation through eax).
        'arg_masks': [None, None],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidCell::RestoreBackground', 'kind': 'func',
        'addr': addrs['rb_' + side], 'conv': 'thiscall', 'nargs': 3,
        'pop': 0xC,
        # this = [this+0x8A] fake vidcell (exact), nFrom 4
        # CVIDINF_SURFACE_4 (exact), nTo 0 CVIDINF_SURFACE_BACK (exact),
        # &rClip = this+0xE4 m_rPointerStorage (EXACT -- this-relative
        # on both sides, pins the m_rPointerStorage offset identity).
        'arg_masks': [None, None, None, 0],
        'default': {'ret': 0},
    })
    return m


SETS = {
    # Cursor path, one Blt(0x1000000) + CheckResults, tail calls
    # RestoreBackground(4, 0, &m_rPointerStorage).
    'blt-ok-cursor': dict(_SETS_BASE),
    # bRenderCursor FALSE: no RenderPointer, no rect zeroing, no
    # m_bPointerUpdated write, no RestoreBackground -- one Blt only.
    'blt-ok-nocursor': {**_SETS_BASE, 'brender': 0},
    # RenderPointer returns 0: Blt still runs, tail skips RestoreBackground.
    'cursor-ret0': {**_SETS_BASE, 'rpret': 0},
    # m_rPointerStorage.Width() == 0 after the zeroing+restore seed: the
    # tail's Width guard skips RestoreBackground.
    'width0': {**_SETS_BASE, 'rr': 40},
    # Height() == 0: the Height guard skips RestoreBackground.
    'height0': {**_SETS_BASE, 'rb': 50},
    # DDERR_SURFACELOST then success: 2 Blt + 2 CheckResults.
    'lost-retry': {**_SETS_BASE, 'rets': (_LOST, 0)},
    # DDERR_WASSTILLDRAWING with field_1932 set: loop exits after ONE Blt.
    'wasstill-flag': {**_SETS_BASE, 'rets': (_WASSTILL,), 'flag1932': 1},
    # Lost twice then ok: 3 Blt + 3 CheckResults.
    'lost-3x': {**_SETS_BASE, 'rets': (_LOST, _LOST, 0)},
    # byte_8FB950 set: immediate TRUE, zero calls.
    'early-8FB950': {**_SETS_BASE, 'b895': 1},
    # 3d accelerated: WindowedFlip3d(0x5A pass-through) ONLY -- no
    # RenderPointer, no Blt, no tail.
    'render3d': {**_SETS_BASE, 'threed': 1},
}
