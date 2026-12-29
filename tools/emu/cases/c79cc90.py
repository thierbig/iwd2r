"""CVidInf::FXBltToBack (0x79CC90) -- blit the FX surface to the back buffer.

Shapes
------
exe   (vanilla iwd2.exe 0x79CC90): __thiscall, 7 stack args
      (CRect& rFXRect, x, y, nRefPointX, nRefPointY, const CRect& rClip, dwFlags).
      Gate: if (!*(g_pChitin+0x91C) /* m_bIs3dAccelerated */) && vtable[0xC8](dwFlags)==0
      -> return FALSE. 3d arm: CVidCell::RenderTexture (cdecl, 7 slots) then TRUE.
      Software arm: mirror bits (0x10/0x20) -> CVidBlitter::Blt, else
      CVidBlitter::BltFast; each followed by CVidMode::CheckResults.
      EXE CALLEE SHAPES (from prologue scans):
        - CVidBlitter::Blt     0x7B6840: stdcall, stack-this, 6 slots
          (this, destRect*, srcSurf, srcRect*, flags, fx*), pop 24. Receiver is
          the blitter object, read implicitly as *(this+0xA0) (single load).
        - CVidBlitter::BltFast 0x7B68B0: stdcall, stack-this, 6 slots
          (this, x, y, srcSurf, srcRect*, flags), pop 24 (flags@[esp+0x18]).
        - CVidMode::CheckResults 0x799F40: ret 0xC (3 slots).
        - CVidCell::RenderTexture 0x7C4240: cdecl (bare ret), 7 slots.
ours  (src/CVidInf.cpp FXBltToBack): __thiscall, same 7 stack args, same gate /
      texture arm / mirror-vs-BltFast split, same vtable slot 0xC8 for
      GetFXSurfacePtr, but pSurfaces is pointer-to-array (double load
      mov edx,[edx+psurf]; push [edx]) and our CVidBlitter::Blt/BltFast are
      __thiscall with the destination surface as an explicit first STACK arg
      (dest, destRect/src, surf, rect, flags, fx -- 6 pushes + ecx receiver).

Fixture notes
-------------
* CVidBlitter::Blt/BltFast call shapes MATCH across sides once read from the
  disasm: both are __thiscall with the blitter object as receiver
  (ecx = chitin + cVidBlitter; exe 0x7F2, ours' live pdb nested offset is the
  same value) and 6 stack args with the DESTINATION SURFACE as stack arg 0,
  read as pSurfaces[BACK] via a double load on both sides (exe 0x79cf81
  mov eax,[esi+0xA0] / 0x79cf8b mov ecx,[eax]; ours mov edx,[edx+psurf] /
  push [edx]).  Stub shape: thiscall, nargs 6, pop 24, no masks; raw args
  compared strictly (receiver, dest token, rect temps as STACK* tokens,
  flags).
* GetFXSurfacePtr is dispatched through the fake this-vtable slot 0xC8 on both
  sides (slot confirmed equal in exe disasm and ours' three `call eax` sites).
  Both sides' real callee is __thiscall (ecx=this, 1 pushed arg) -> one
  thiscall/1-arg stub shape, raw [this, dwFlags] compared strictly.
  Its per-set return doubles as the src-surface token seen in Blt/BltFast
  stack args and drives the early-return gate (set nofx-flip returns 0).
* CheckResults / RenderTexture / __security_check_cookie are inline_ok:
  exe CheckResults pops 12 vs ours 4 (different param lists recorded), and
  RenderTexture's CSize-by-value temp differs in live content.
* Left-clip: the blt-clip set moves rClip.left and both sides' Blt arm runs;
  the clip value itself lives inside a stack temp (normalized to STACK*), so
  this set pins path parity, not the pixel value (see tests/test_vid.cpp
  fx_blt_to_back_clips_left for the value-level check).
* Retry loops: Blt/BltFast stubs return hr1 (default 0) on call #1 and 0 on
  call #2, so the SURFACELOST/WASSTILLDRAWING round 2 is driven on both arms
  (bltfast-retry: exe 0x79D016 je 0x79CFC6; blt-retry: exe 0x79CFAE je
  0x79CF2C; GetFXSurfacePtr re-called each round -- proven by 5/5 stub calls
  vs 3/3 on single-round sets).  Rounds beyond 2 stay untested.
* Clip arms (nRef pins 0 -> v1/v2 = Width/Height when mirrored): all six
  sub-arms driven -- non-mirror top/bottom/left/right (0x79CE11/0x79CE25/
  0x79CEB1/0x79CECE), mirror-Y top / mirror-X left (0x79CDD0/0x79CE5D) via
  clip-m-bottom/clip-m-right, and the far-edge FX arms 0x79CDDE (|=4,
  MIRRORUPDOWN) / 0x79CE74 (|=2, MIRRORLEFTRIGHT) via clip-my-far /
  clip-mx-far where the rect STAYS non-empty and the Blt call runs.
  Empty-rect exits through the signed gate 0x79CF04 are exercised by four
  of these sets (calls 1/1 = gate GetFXSurfacePtr only).
* Still untested: 3d-arm internals (behind the RenderTexture stub) and the
  ours-only render::ui_art::FxDrawn hook (DEVIATION, absorbed under emu).
"""

from pathlib import Path

import layout

TRIPWIRE = 0x51510010
BLIT_TOK = 0x7000B100  # planted blitter-dest token, equal on both sides

_HK_GSP = 0x100  # CVidInf::GetFXSurfacePtr via fake this-vtable slot 0xC8

_EXE_OFFS = {'psurf': 0xA0, 'is3d': 0x91C}  # this-relative / chitin-relative

CASE = {
    'name': 'fxblt_to_back',
    'short': 'FXBltToBack',
    'exe': 0x79CC90,
    'ours': ('map', '?FXBltToBack@CVidInf@@QAEHAAVCRect@@HHHHABV2@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'bltfast_ours': ('map', '?BltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface@@II0PAURECT@@I@Z'),
        'chk_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'rt_ours': ('map', '?RenderTexture@CVidCell@@SAXHHABVCRect@@VCSize@@0I@Z'),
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
        oo = layout.our_offsets(pdb, 'CVidInf')
        offs = {
            'psurf': oo['pSurfaces'][0],
            'is3d': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated')),
        }
    _OFFS[side] = offs
    return offs


SET_LIST = [
    {
        'key': 'bltfast',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x0,
        'x': 40,
        'y': 20,
        'clip_l': 0,
    },
    {
        'key': 'blt-mirror',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x30,  # both mirror bits -> Blt arm with DDBLTFX
        'x': 40,
        'y': 20,
        'clip_l': 0,
    },
    {
        'key': 'texture',
        'is3d': 1,  # 3d arm -> RenderTexture, no GSP/Blt calls
        'gsp_ret': 0x70000F00,
        'flags': 0x0,
        'x': 40,
        'y': 20,
        'clip_l': 0,
    },
    {
        'key': 'nofx-flip',
        'is3d': 0,
        'gsp_ret': 0,  # FLIP: gate GetFXSurfacePtr==NULL -> early return FALSE
        'flags': 0x0,
        'x': 40,
        'y': 20,
        'clip_l': 0,
    },
    {
        'key': 'blt-clip',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x30,
        'x': 40,
        'y': 20,
        'clip_l': 100,  # rClip.left moved: Blt arm left-clip path (0x79CDD0 / :1166)
    },
    {
        # SECOND ROUND of the BltFast retry loop: hr 0x887601C2
        # (DDERR_SURFACELOST) -> exe 0x79D016 je 0x79CFC6 re-pushes args,
        # re-calls GetFXSurfacePtr and CheckResults, BltFast call #2
        # (ours: while(1) round 2).  Then 0 -> break -> TRUE.
        'key': 'bltfast-retry',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x0,
        'x': 40,
        'y': 20,
        'clip_l': 0,
        'hr1': 0x887601C2,
    },
    {
        # SECOND ROUND of the Blt retry loop: hr 0x8876021C
        # (DDERR_WASSTILLDRAWING) -> exe 0x79CFAE je 0x79CF2C reloads
        # rSrc slots, rebuilds the dest rect temp, GSP call #2, Blt #2.
        'key': 'blt-retry',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x30,
        'x': 40,
        'y': 20,
        'clip_l': 0,
        'hr1': 0x8876021C,
    },
    {
        # pt.y = -20 < rClip.top, mirror bits CLEAR -> NON-mirror top clip
        # (exe 0x79CE15: rSrc.top += rClip.top - pt.y, pt.y = rClip.top).
        'key': 'clip-nm-top',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x0,
        'x': 40,
        'y': -20,
        'clip_l': 0,
    },
    {
        # pt.y = 200: height+pt.y-1 = 229 >= rClip.bottom -> NON-mirror
        # bottom clip (exe 0x79CE47: rSrc.bottom = rSrc.top +
        # rClip.bottom - pt.y = -40) -> empty rect -> exit 0x79D018.
        'key': 'clip-nm-bottom',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x0,
        'x': 40,
        'y': 200,
        'clip_l': 0,
    },
    {
        # pt.x = -60 < rClip.left, mirror bits CLEAR -> NON-mirror left
        # clip (exe 0x79CEBE: rSrc.left += rClip.left - pt.x, pt.x = left).
        'key': 'clip-nm-left',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x0,
        'x': -60,
        'y': 20,
        'clip_l': 0,
    },
    {
        # pt.x = 300: width+pt.x-1 = 339 >= rClip.right -> NON-mirror
        # right clip (exe 0x79CEF0: rSrc.right = rSrc.left +
        # rClip.right - pt.x = -90) -> empty rect -> exit.
        'key': 'clip-nm-right',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x0,
        'x': 300,
        'y': 20,
        'clip_l': 0,
    },
    {
        # mirror-Y only: pt.y = 200 - 30 = 170; height+pt.y-1 = 199 >=
        # rClip.bottom -> MIRROR bottom clip (exe 0x79CDF8: rSrc.top =
        # pt.y + rSrc.bottom - rClip.bottom = 60) -> empty rect -> exit.
        'key': 'clip-m-bottom',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x20,
        'x': 40,
        'y': 200,
        'clip_l': 0,
    },
    {
        # mirror-X only: pt.x = 300 - 40 = 260; width+pt.x-1 = 299 >=
        # rClip.right -> MIRROR right clip (exe 0x79CE8F: rSrc.left =
        # pt.x + rSrc.right - rClip.right = 110) -> empty rect -> exit.
        'key': 'clip-m-right',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x10,
        'x': 300,
        'y': 20,
        'clip_l': 0,
    },
    {
        # FAR mirror-X clip with the rect STAYING non-empty: v1 = Width -
        # nRefX = 40 -> pt.x = 220 - 40 = 180; width+pt.x-1 = 219 >=
        # rClip.right -> exe 0x79CE74 arm: rSrc.left = pt.x + rSrc.right
        # - rClip.right = 30, fx.dwDDFX |= 2 (MIRRORLEFTRIGHT), bUseFX=1
        # -> Blt with mirrored DDBLTFX (rect (30,10,50,40), no exit).
        'key': 'clip-mx-far',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x10,
        'x': 220,
        'y': 20,
        'clip_l': 0,
    },
    {
        # FAR mirror-Y clip with the rect STAYING non-empty: v2 = Height
        # - nRefY = 30 -> pt.y = 170 - 30 = 140; height+pt.y-1 = 169 >=
        # rClip.bottom -> exe 0x79CDDE arm: rSrc.top = pt.y + rSrc.bottom
        # - rClip.bottom = 30, fx.dwDDFX |= 4 (MIRRORUPDOWN), bUseFX=1
        # -> Blt with mirrored DDBLTFX (rect (10,30,50,40), no exit).
        'key': 'clip-my-far',
        'is3d': 0,
        'gsp_ret': 0x70000F00,
        'flags': 0x20,
        'x': 40,
        'y': 170,
        'clip_l': 0,
    },
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'} for s in SET_LIST}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    from struct import pack

    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)

    CH = blk_alloc(0x1000)  # fake CChitin
    this = blk_alloc(0x800)  # fake CVidInf (covers exe +0xA0, +0x160 locked rect)
    psarr = blk_alloc(0x10)  # ours: *pSurfaces is pointer-to-array
    rfxb = blk_alloc(16)
    clipb = blk_alloc(16)
    xcell = blk_alloc(4)
    ycell = blk_alloc(4)
    nrxcell = blk_alloc(4)
    nrycell = blk_alloc(4)
    fcell = blk_alloc(4)

    m = Machine(
        side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
        [
            ('rfx', rfxb, 16, 'ref'),
            ('x', xcell, 4, 'val'),
            ('y', ycell, 4, 'val'),
            ('nrefx', nrxcell, 4, 'val'),
            ('nrefy', nrycell, 4, 'val'),
            ('rclip', clipb, 16, 'ref'),
            ('flags', fcell, 4, 'val'),
        ],
    )

    # fake this-vtable: GetFXSurfacePtr live in slot 0xC8 (both sides).
    fvt = blk_alloc(0x100)
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(fvt + 0xC8, pack('<I', STUB_PAGE + _HK_GSP))
    m.uc.mem_write(this, pack('<I', fvt))

    # BOTH sides: [this+pSurfaces] = psarr (array ptr), dest = pSurfaces[BACK=0]
    # = BLIT_TOK (exe 0x79cf81 mov eax,[esi+0xA0] / 0x79cf8b mov ecx,[eax];
    # ours mov edx,[edx+psurf] / push [edx] -- same shape, same offset).
    m.uc.mem_write(this + offs['psurf'], pack('<I', psarr))
    m.uc.mem_write(psarr, pack('<I', BLIT_TOK))
    m.uc.mem_write(clipb, pack('<I', inp['clip_l']))
    m.uc.mem_write(clipb + 4, pack('<I', 0))
    m.uc.mem_write(clipb + 8, pack('<I', 200))
    m.uc.mem_write(clipb + 12, pack('<I', 150))
    for i, v in enumerate((10, 10, 50, 40)):  # rfx
        m.uc.mem_write(rfxb + 4 * i, pack('<I', v))
    m.uc.mem_write(CH + offs['is3d'], pack('<I', inp['is3d']))
    gp = addrs['gpchitin_orig'] if side == 'orig' else addrs['gpchitin_ours']
    m.uc.mem_write(gp, pack('<I', CH))
    m.uc.mem_write(xcell, pack('<I', inp['x'] & 0xFFFFFFFF))
    m.uc.mem_write(ycell, pack('<I', inp['y'] & 0xFFFFFFFF))
    m.uc.mem_write(nrxcell, pack('<I', 0))
    m.uc.mem_write(nrycell, pack('<I', 0))
    m.uc.mem_write(fcell, pack('<I', inp['flags']))

    is_orig = side == 'orig'

    # CVidInf::GetFXSurfacePtr -- thiscall(this, dwFlags) on BOTH sides.
    m.add_stub({
        'name': 'CVidInf::GetFXSurfacePtr (vtbl +0xC8)',
        'kind': 'func',
        'addr': STUB_PAGE + _HK_GSP,
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None, None],
        'default': {'ret': inp['gsp_ret']},
    })

    # CVidBlitter::Blt -- thiscall(blitter, destSurf, destRect*, srcSurf,
    # srcRect*, flags, fx*) BOTH sides.  exe: ecx=chitin+cVidBlitter (0x7F2),
    # dest = *(this+0xA0)[0] (0x79cf81/0x79cf8b).  ours: same double load and
    # the same cVidBlitter nested offset (live pdb read == exe 0x7F2).
    m.add_stub({
        'name': 'CVidBlitter::Blt',
        'kind': 'code',
        'addr': 0x7B6840 if is_orig else addrs['blt_ours'],
        'conv': 'thiscall',
        'nargs': 6,
        'pop': 24,
        'arg_masks': [None] * 7,
        # call #1: 0 normally; hr1 (SURFACELOST/WASSTILLDRAWING) on retry
        # sets -> exe 0x79CFAE je 0x79CF2C loop round 2; call #2: 0 -> break.
        'rets': [inp.get('hr1', 0), 0],
    })

    # CVidBlitter::BltFast -- thiscall(blitter, destSurf, x, y, srcSurf,
    # srcRect*, flags) BOTH sides (exe 0x79cff4..0x79cff9).
    m.add_stub({
        'name': 'CVidBlitter::BltFast',
        'kind': 'code',
        'addr': 0x7B68B0 if is_orig else addrs['bltfast_ours'],
        'conv': 'thiscall',
        'nargs': 6,
        'pop': 24,
        'arg_masks': [None] * 7,
        # same per-set hr1 -> exe 0x79D016 je 0x79CFC6 loop round 2.
        'rets': [inp.get('hr1', 0), 0],
    })

    # CVidMode::CheckResults -- thiscall(this, hr) BOTH sides (exe 0x799F40
    # mov eax,[esp+4] / mov eax,[ecx]; ours ?CheckResults@CVidMode@@QAEHH@Z).
    m.add_stub({
        'name': 'CVidMode::CheckResults',
        'kind': 'code',
        'addr': 0x799F40 if is_orig else addrs['chk_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None] * 2,
        'rets': [0],
        'inline_ok': True,
    })

    # CVidCell::RenderTexture -- cdecl 7 slots both sides (CSize by value).
    m.add_stub({
        'name': 'CVidCell::RenderTexture',
        'kind': 'code',
        'addr': 0x7C4240 if is_orig else addrs['rt_ours'],
        'conv': 'cdecl',
        'nargs': 7,
        'pop': 0,
        'arg_masks': [None] * 8,
        'rets': [0],
        'inline_ok': True,
    })

    # ours /GS cookie check (IL thunk 0x40c5cc -> body).  keep_eax: the
    # epilogue calls it AFTER `mov eax,1` (0x833dd0 -> 0x833ddc), so the
    # stub must not clobber the return value.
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
