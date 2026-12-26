"""0x7AEAD0 CVidCell::Render -- differential emu case.

thiscall, 8 stack args (INT nSurface, int x, int y, const CRect& rClip,
CVidPoly* pClipPoly, int nPolys, DWORD dwFlags, int nTransVal), int,
ret 0x20 (src/CVidCell.h line 57).  Evidence docs/evidence/7AEAD0.md /
ours src/CVidCell.cpp:862.

Shape: the render-API dispatch guard (src/CVidCell.cpp:864) is exempted
in the evidence front matter; chitin's cVideo.m_bIs3dAccelerated is
zero so neither side takes Render3d.  m_nFxSurface (this+4, CVidImage
base, no vtable) is planted 0 so the GetFXSurface virtual arm is
skipped, and m_pFrame (this+0xD0) is planted to a real FRAMEENTRY blob
so GetFrame is skipped and the centre arithmetic is driven for real:
left = x - nCenterX, top = y - nCenterY.  dwFlags 0 selects the plain
arm: the translucent/shadow statics (DAT_008bac8c) and the assert set
are all behind flag bits 2/4.  The surface is a real object with a
fake vtable so the GetColorKey virtual (DDCKEY_SRCBLT) fires on both
sides; the color key is then the COLORFILL fill colour through
CVidBlitter::Blt, the cell blits through Blt8To32 (bpp 0x20), and the
composite goes out through BltFromFX(pSurfaces[nSurface], left, top,
rClip, dwFlags) -- the recorded BltFromFX lane carries the left/top
arithmetic proof.

Carve-outs (documented, undriven):
- translucent (0x2), shadow (0x4 with TRANSLUCENT_SHADOWS_ON) and the
  nTransVal arm reach the sub_7D0950/sub_7AFED0 family where ours
  passes an extra SurfaceExtent bound argument (ruling P4-10,
  docs/evidence/7D0950.md) -- a known intentional divergence, not a
  regression; the DAT_008bac8c static also has no ours map symbol.
- Render3d arm (m_bIs3dAccelerated) and the corrupted-BAM GetFrame arm
  (m_pFrame == 0) are skipped by the plants above.
- FillPoly (pClipPoly != NULL x nPolys) is undriven: pClipPoly is
  NULL.  Ghidra reads the exe gate as param_2 != 0 && 0 < param_3,
  which is the same conjunction as ours for the driven NULL input.
- bpp 0x10/0x18 arms: ours Blt8To16/Blt8To24 take CPoint&/CRect& by
  reference (restructured call site, c7ae5d0 carve-out); only the
  default-bpp (bpp 0x8 -> FALSE, still locks/unlocks/releases) arm is
  driven for the non-32 path.
- the exe writes the color key into DDBLTFX at +0x50 while ours writes
  fx.dwFillColor; both DDBLTFX blobs are stack locals the stubbed Blt
  never dereferences, so the difference is unobservable here (row-14
  evidence: scratch-stack writes are not strictly compared).

Kept restructure: the exe builds rSrc/rDest with two USER32 SetRect
IAT calls, ours uses inline CRect constructors (src/CVidCell.cpp:886).
The exe-only iat stub is inline_ok so the rects drop out of the
compared lane; the arithmetic itself is re-proven by the BltFromFX
args (left, top) and by the frame-table blob in final_state.

Stub plan: GetColorKey via the all-slots fake vtable (inline_ok --
the two sides disagree on the virtual's ABI: exe dispatches
[vptr+0x40] flat with this as explicit stack arg 0 / callee pops 12,
ours a plain thiscall -- so the lanes can't compare; rets_writes
fills DDCOLORKEY per side so the fill colour is deterministic);
LockSurface recorded with a 24-dword DDSURFACEDESC
fill so the lpSurface/lPitch values both blitters read are identical
(c7b0c80 pattern); Blt8To32 recorded and its ret is the flip lever
(blt-zero: ret 0 -> bSuccess FALSE -> no BltFromFX, early FALSE);
BltFromFX/Blt8To32 args fully compared; UtilAssert cdecl noreturn with
all args masked (per-image __LINE__/strings, c7af060 pattern).  bpp is
planted per side at g_pChitin+0x7ea, ours resolved as nested
(cVideo, m_nBpp) and asserted equal to the exe literal; m_nFxSurface
and m_pFrame ours offsets are asserted equal to the exe slots.

Sets cover: 32bpp base, a second geometry with a tight clip rect
(BltFromFX left/top proof and rClip passthrough), blit failure (flip),
LockSurface failure (Release + early FALSE, no UnLock/blit/composite),
unknown bpp, and the nSurface >= GetNumSurfaces() UtilAssert
(noreturn, terminated compare).  Expected EQUAL(state): outside the
stack, the m_pFrame clear (this+0xD0 written 0) is the witness.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8
EXE_OFF_ACT = 0x3C4
EXE_OFF_PSURF = 0xA0
EXE_OFF_BPP = 0x7EA
EXE_OFF_NFX = 0x4
EXE_OFF_FRAME = 0xD0
EXE_GETNUMSURF = 0x799F80
EXE_LOCK = 0x799FA0
EXE_UNLOCK = 0x79A820
EXE_BLT = 0x7B6840
EXE_BLTFROMFX = 0x7B06E0
EXE_BLT8TO32 = 0x7CFBC0
EXE_RELEASE = 0x77F820
EXE_ASSERT = 0x780C00
EXE_IAT_SETRECT = 0x8474CC

CASE = {
    'name': 'CVidCell::Render',
    'short': 'c7aead0',
    'exe': 0x7AEAD0,
    'ours': ('map', '?Render@CVidCell@@UAEHHHHABVCRect@@PAVCVidPoly@@HIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getnumsurf_orig': EXE_GETNUMSURF,
        'getnumsurf_ours': ('map', '?GetNumSurfaces@CVidMode@@QAEHXZ'),
        'lock_orig': EXE_LOCK,
        'lock_ours': ('map',
                      '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@'
                      'ABVCRect@@@Z'),
        'unlock_orig': EXE_UNLOCK,
        'unlock_ours': ('map', '?UnLockSurface@CVidMode@@QAEHIPAX@Z'),
        'getvm_ours': ('map',
                       '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'blt_orig': EXE_BLT,
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface'
                            '@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'bltfromfx_orig': EXE_BLTFROMFX,
        'bltfromfx_ours': ('map', '?BltFromFX@CVidCell@@QAEHPAVIDirect'
                                  'DrawSurface@@HHABVCRect@@I@Z'),
        'blt8to32_orig': EXE_BLT8TO32,
        'blt8to32_ours': ('map', '?Blt8To32@CVidCell@@QAEHPAIHIHABUSurfaceRange@1@@Z'),
        'release_orig': EXE_RELEASE,
        'release_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'assert_orig': EXE_ASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'setrect_orig': EXE_IAT_SETRECT,
    },
}

# exe literals; ours resolved live and asserted equal
EXE_OFF_M_PFRAME = 0xD0
EXE_OFF_M_NFX = 0x4

_BASE = dict(nsurf=0, x=0, y=0, ntrans=1, flags=0, bpp=0x20, blt_ret=1,
             lock_ret=1, cy=3, cx=5, getnum=0x10, clip=(0, 0, 640, 480))

SETS = {
    'base':          dict(_BASE),
    # tight clip + nonzero origin: any clip-driven change to left/top
    # would show up as a BltFromFX arg DIFF
    'xy-probe':      dict(_BASE, x=9, y=31, cx=11, cy=7,
                          clip=(2, 3, 20, 15)),
    # flip the Blt8To32 stub ret: bSuccess FALSE -> no BltFromFX, the
    # ret lane must flip 1 -> 0 on both sides (--verbose)
    'blt-zero':      dict(_BASE, blt_ret=0),
    'lockfail':      dict(_BASE, lock_ret=0),
    'bpp-other':     dict(_BASE, bpp=0x8),
    'assert-badsurf': dict(_BASE, nsurf=0x20),
}

_OFFS = {}


def _offs(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o = layout.our_offsets(pdb, 'CVidCell')
        off = {
            'pframe': o['m_pFrame'][0],
            'nfx': o['m_nFxSurface'][0],
            'act': layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0],
            'psrf': layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0],
            'bpp': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'm_nBpp')),
        }
        # exe call sites read these exact slots (in_ECX+1 m_nFxSurface,
        # in_ECX[0x34] m_pFrame; [g_pChitin]+0x3c4 -> +4 vidmode ->
        # +0xa0 pSurfaces; bpp at [g_pChitin]+0x7ea)
        assert off['pframe'] == EXE_OFF_M_PFRAME, off
        assert off['nfx'] == EXE_OFF_M_NFX, off
        assert off['act'] == EXE_OFF_ACT, off
        assert off['psrf'] == EXE_OFF_PSURF, off
        assert off['bpp'] == EXE_OFF_BPP, off
    else:
        off = {'pframe': EXE_OFF_M_PFRAME, 'nfx': EXE_OFF_M_NFX,
               'act': EXE_OFF_ACT, 'psrf': EXE_OFF_PSURF,
               'bpp': EXE_OFF_BPP}
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    pack = struct.pack
    off = _offs(side, pe)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)
    engine = blk_alloc(8)
    vm = blk_alloc(0x100)
    vtblk = blk_alloc(0x100)
    sarr = blk_alloc(0x10)
    surf = blk_alloc(0x10)
    frame = blk_alloc(0x20)
    aclip = blk_alloc(0x10)
    a_n = blk_alloc(4)
    a_x = blk_alloc(4)
    a_y = blk_alloc(4)
    apoly = blk_alloc(4)
    apn = blk_alloc(4)
    afl = blk_alloc(4)
    atr = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSurface', a_n, 4, 'val'),
                 ('x', a_x, 4, 'val'),
                 ('y', a_y, 4, 'val'),
                 ('rClip', aclip, 0x10, 'ref'),
                 ('pClipPoly', apoly, 4, 'val'),
                 ('nPolys', apn, 4, 'val'),
                 ('dwFlags', afl, 4, 'val'),
                 ('nTransVal', atr, 4, 'val')])
    m.set_arg('nSurface', 0, pack('<i', inp['nsurf']))
    m.set_arg('x', 0, pack('<i', inp['x']))
    m.set_arg('y', 0, pack('<i', inp['y']))
    m.set_arg('rClip', 0, pack('<4i', *inp['clip']))
    m.set_arg('pClipPoly', 0, pack('<I', 0))
    m.set_arg('nPolys', 0, pack('<i', 0))
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))
    m.set_arg('nTransVal', 0, pack('<i', inp['ntrans']))
    m.uc.mem_write(this + off['nfx'], pack('<i', 0))
    # FRAMEENTRY (src/ChDataTypes.h): nWidth +0, nHeight +2,
    # nCenterX +4, nCenterY +6, nOffset +8
    m.uc.mem_write(this + off['pframe'], pack('<I', frame))
    m.uc.mem_write(frame, pack('<2H2hI', 24, 16,
                               inp['cx'], inp['cy'], 0))
    # g_pChitin -> chitin; [chitin+0x3c4] -> engine; engine+4 -> vm;
    # vm+0xa0 -> pSurfaces[m_nFxSurface=0] -> surf object with a fake
    # vtable (GetColorKey fires through it on both sides)
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['act'], pack('<I', engine))
    m.uc.mem_write(engine + 4, pack('<I', vm))
    # cVideo.m_nBpp drives the plain-arm blitter switch on BOTH sides
    # (ours src/CVidCell.cpp:980) -- nested_offset(CChitin->cVideo->
    # m_nBpp) is CHITIN-relative (docstring: g_pChitin+0x7ea; _offs
    # asserts it == 0x7EA), so plant into the chitin block
    m.uc.mem_write(chitin + off['bpp'], pack('<i', inp['bpp']))
    m.uc.mem_write(vm, pack('<I', vtblk))
    m.uc.mem_write(vm + off['psrf'], pack('<I', sarr))
    m.uc.mem_write(sarr + 4 * 0, pack('<I', surf))
    m.uc.mem_write(surf, pack('<I', vtblk))
    # render-API dispatch guard: chitin+0x91c stays 0 (and ours'
    # render::Active() global is BSS-zero) so neither side enters
    # Render3d (carve-out, see docstring).  GetColorKey is reached
    # virtually: the exe indexes the surface vtbl slot +0x40, ours its
    # own -- fill every slot with one synthetic target so whichever
    # slot either side reads lands on the same stub (c4679e0 pattern).
    for i in range(0x100 // 4):
        m.uc.mem_write(vtblk + 4 * i, pack('<I', STUB_PAGE + 0x800))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    stub('CUtil::UtilAssert', addrs['assert_' + side], 'cdecl', 4, 0,
         arg_masks=[0, 0, 0, 0], noreturn=True)
    # GetColorKey through the fake vtable -- the two sides disagree on
    # ABI at the call site (kept restructure): the exe dispatches
    # [vptr+0x40] FLAT -- `push &ddck; push DDCKEY; push pSurf; call
    # [ecx+0x40]` with ecx=vptr, this as explicit stack arg 0, callee
    # pops 12 (no caller-side add esp, exe 0x7AEC01-0x7AEC0E) -- while
    # ours is a plain thiscall (ecx=pSurf, DDCKEY_SRCBLT, &ddck).
    # inline_ok drops the lanes (arity 3 vs 2 would never compare);
    # rets_writes fills DDCOLORKEY per side so the COLORFILL colour is
    # fixed (content unobservable -- ddck/fx are frame locals consumed
    # only by stubbed Blt; see docstring).  Per-side shapes are legal.
    if side == 'orig':
        stub('IDirectDrawSurface::GetColorKey', STUB_PAGE + 0x800,
             'cdecl', 3, 12, rets_writes=[[(2, [0x00C7C7C7, 0])]],  # lint: ok (ddck color value, not an address)
             default={'ret': 0}, inline_ok=True)
    else:
        stub('IDirectDrawSurface::GetColorKey', STUB_PAGE + 0x800,
             'thiscall', 2, 8, rets_writes=[[(1, [0x00C7C7C7, 0])]],  # lint: ok (ddck color value, not an address)
             default={'ret': 0}, inline_ok=True)
    if side == 'ours':
        # exe indexes the vidmode through [g_pChitin]+0x3c4 -> +4
        # inline; ours calls CChitin::GetCurrentVideoMode (c7b0490
        # pattern)
        stub('CChitin::GetCurrentVideoMode', addrs['getvm_ours'],
             'thiscall', 0, 0, default={'ret': vm}, inline_ok=True)
    stub('CVidMode::GetNumSurfaces', addrs['getnumsurf_' + side],
         'thiscall', 0, 0, default={'ret': inp['getnum']})
    # slot 1 = the pushed DDSURFACEDESC* -- fill 24 dwords so whatever
    # offset the body loads lpSurface/lPitch from lands on identical
    # values
    stub('CVidMode::LockSurface', addrs['lock_' + side], 'thiscall', 3, 12,
         arg_masks=[None, 0, 0],
         rets_writes=[[(1, [0x11111111, 0x22222222, 0x33333333,
                            0x44444444, 0x55555555, 0x66666666,
                            0x77777777, 0x88888888, 0x99999999,
                            0xAAAAAAAA, 0xBBBBBBBB, 0xCCCCCCCC,
                            0xDDDDDDDD, 0xEEEEEEEE, 0xFAFAFAFA,
                            0xFBFBFBFB, 0xFCFCFCFC, 0xFDFDFDFD,
                            0xFEFEFEFE, 0xFF0FFF0F, 0xFF1FFF1F,
                            0xFF2FFF2F, 0xFF3FFF3F, 0xFF4FFF4F])]],
         default={'ret': inp['lock_ret']})
    stub('CVidMode::UnLockSurface', addrs['unlock_' + side], 'thiscall',
         2, 8, default={'ret': 0})
    # COLORFILL: (surface, &rSrc, NULL, NULL, DDBLT_COLORFILL|WAIT, &fx)
    # -- stack-local rect/fx pointers masked, surface/flags compared
    stub('CVidBlitter::Blt', addrs['blt_' + side], 'thiscall', 6, 24,
         arg_masks=[None, 0, None, None, None, 0], default={'ret': 0})
    # (lpSurface, lPitch, dwFlags, 255): args fully compared -- the
    # dest/pitch lanes prove the lock-fill and centre arithmetic
    # (ours pops a fifth argument, the surface's bounds)
    stub('CVidCell::Blt8To32', addrs['blt8to32_' + side], 'thiscall',
         4, 16 if side == 'orig' else 20, default={'ret': inp['blt_ret']})
    # (pSurfaces[nSurface], left, top, rClip, dwFlags): fully compared,
    # this lane is the left/top arithmetic proof
    stub('CVidCell::BltFromFX', addrs['bltfromfx_' + side], 'thiscall',
         5, 20, default={'ret': 0})
    stub('CResCell::Release', addrs['release_' + side], 'thiscall',
         0, 0, default={'ret': 1})
    if side == 'orig':
        # exe builds rSrc/rDest via USER32 SetRect; ours uses inline
        # CRect ctors -- inline_ok drops the rects from the compared
        # lane (kept restructure, see docstring)
        stub('SetRect', addrs['setrect_orig'], 'cdecl', 5, 20,
             kind='iat', action='write_args', inline_ok=True)
    return m
