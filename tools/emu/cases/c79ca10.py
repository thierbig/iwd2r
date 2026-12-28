"""0x79CA10 CVidInf::FXBltBackTo(ptTopLeft&, rFXRect&, rClip&, dwFlags) [thiscall].

Copies the BACK surface back onto the FX surface with optional mirror
flips (the undo half of FXPrep's COPYFROMBACK).  exe 0x79CA10 vs ours
src/CVidInf.cpp (marker 0x79CA10).

exe shapes covered (addresses cited in the code comments):
  0x79ca58           3d early return: [g_pChitin+0x91C] set -> ret (no calls).
  0x79ca6f-0x79ca7b  virtual GetFXSurfacePtr [eax+0xC8](dwFlags) -> surface.
  0x79ca7d           NULL surface -> UtilAssert(7588=0x1da4, exp, file, 0);
                     cdecl, noreturn on both sides (assert-fire set).
  0x79cab3           test al,0x20 -> FLIPY arm: top clamp without pt.y
                     shift, bottom overflow -> pt.y = bottom-clip.bottom +
                     clamp, MIRRORUPDOWN (4) + bUseFX set unconditionally.
  0x79cb10           test al,0x10 -> FLIPX arm: left clamp without pt.x
                     shift, right overflow -> pt.x = right-clip.right +
                     clamp, MIRRORLEFTRIGHT (2) + bUseFX unconditionally.
  (else arms)        plain arms mirror the asymmetry: top/left clamp
                     WITH pt.x/pt.y = clip - src shift, bottom/right
                     clamp without any pt shift, no fx bits.
  0x79cb66-0x79cb72  empty check: bottom > top && right > left, else ret
                     after only the GetFXSurfacePtr call.
  0x79cb78           bUseFX test -> Blt arm 0x79cb84+ (fx.dwSize=0x64,
                     Blt 0x7b6840 flags 0x1000800 |DDBLT_DDFX) vs BltFast
                     arm 0x79cc24+ (BltFast 0x7b68b0 flags 0x10).
  0x79cb96-0x79cbc6  CheckResults (0x799f40, receiver=this) then retry
                     while hr == 0x887601C2 (SURFACELOST) or 0x8876021C
                     (WASSTILLDRAWING) -- re-runs GetFXSurfacePtr too.
  0x79cc76           ret 0x10 (void).

Verification lanes: the callee choice (Blt vs BltFast), the BltFast
pt.x/pt.y VALUE args (the plain-arm shift math), the flags args
(0x1000800 vs 0x10), the pBack source sentinel (pSurfaces[BACK]==0) and
the GetFXSurfacePtr return (which pSurfaces slot, real both sides).
The mirror-arm clamp/shift values are stack-local stores on both sides
(dest/rSrc/pt/fx locals) and land in the write-sequence compare; the
asymmetric clamp-vs-shift pairs are covered by the flipy-top-clamp vs
plain-top-shift and flipy-bottom-shift vs plain-bottom-clamp pairs.

Pinned by listing instead of lane checks:
  - Blt's &fx is a stack local on both sides (masked, slot 6); its
    dwSize=0x64 (exe 0x79cb86) and dwDDFX stores are compared through
    the write sequence instead.
  - UtilAssert's string args differ per image (masked); the 7588 line
    constant is pinned by listing (exe 0x79ca7d arg 0x1da4).
  - GetFXSurfacePtr runs REAL both sides through the planted vtable
    (c79c770 precedent); its g_pChitin->m_bUseMirrorFX branch stays on
    the zeroed path, and the null-surface set zeroes all four
    pSurfaces slots so the NULL assert fires whichever slot decodes.
"""

import struct
from pathlib import Path

CASE = {
    'name': '0x79CA10 CVidInf::FXBltBackTo',
    'short': 'CVidInf_FXBltBackTo',
    'exe': 0x79CA10,
    'ours': 'CVidInf::FXBltBackTo',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x200,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gfxp': 0x79C680,
        'gfxp_ours': ('map', '?GetFXSurfacePtr@CVidInf@@UAEPAVIDirectDrawSurface@@I@Z'),
        'blt': 0x7B6840,
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'bltfast': 0x7B68B0,
        'bltfast_ours': ('map', '?BltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface@@II0PAURECT@@I@Z'),
        'check': 0x799F40,
        'check_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'assert': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}

# per-set inputs: m3d = cVideo.m_bIs3dAccelerated, (ptx,pty) = ptTopLeft,
# rfx = rFXRect (default (0,0,64,48)), flags = dwFlags.  rClip is fixed
# (10,20,200,120).  blt/bltfast = ret scripts; nullsurf zeroes pSurfaces.
# Expected outcome per set (clip 10/20/200/120, rSrc = pt + (64,48)):
#   3d-early           no calls at all
#   plain-inside       BltFast(x=50, y=60)
#   flipy-inside       Blt, fx=4, no clamps
#   flipy-bottom-shift Blt, fx=4, pt.y=28, rSrc.bottom=120
#   flipy-top-clamp    Blt, fx=4, rSrc.top=20, pt stays (0,0)
#   flipy-mixed-xshift Blt, fx=4, pt=(7,18)
#   flipx-right-mirror Blt, fx=2, pt.x=44, rSrc.right=200
#   flipx-left-shift   Blt, fx=2, left clamp->10, pt stays (0,0)
#                      (FLIPX arm clamps left WITHOUT a pt.x shift; only
#                      the plain arm shifts, cf. flipx-right-mirror)
#   flipxy-both        Blt, fx=6, pt=(44,28)
#   plain-both-shifts  BltFast(x=20, y=25)
#   plain-bottom-clamp BltFast(0,0), rSrc.bottom=120 store only
#   plain-right-clamp  BltFast(0,0), rSrc.right=200 store only
#   plain-left-shift   BltFast(x=7, y=0)
#   plain-top-shift    BltFast(x=0, y=15)
#   empty-y/-x         GetFXSurfacePtr call only (rect empty after clamp)
#   degenerate-rfx     GetFXSurfacePtr call only (zero-size rFXRect)
#   wasstill-retry     BltFast x2 + CheckResults x2
#   lost-retry         Blt x2 + CheckResults x2
#   generic-fail       one BltFast, no retry (hr not in retry set)
#   null-surface       terminated at UtilAssert (noreturn) both sides
SETS = {
    '3d-early':           dict(m3d=1, ptx=50, pty=60, flags=0x20),
    'plain-inside':       dict(m3d=0, ptx=50, pty=60, flags=0),
    'flipy-inside':       dict(m3d=0, ptx=50, pty=60, flags=0x20),
    'flipy-bottom-shift': dict(m3d=0, ptx=50, pty=100, flags=0x20),
    'flipy-top-clamp':    dict(m3d=0, ptx=50, pty=5, flags=0x20),
    'flipy-mixed-xshift': dict(m3d=0, ptx=3, pty=90, flags=0x20),
    'flipx-right-mirror': dict(m3d=0, ptx=180, pty=60, flags=0x10),
    'flipx-left-shift':   dict(m3d=0, ptx=3, pty=60, flags=0x10),
    'flipxy-both':        dict(m3d=0, ptx=180, pty=100, flags=0x30),
    'plain-both-shifts':  dict(m3d=0, ptx=-10, pty=-5, flags=0),
    'plain-bottom-clamp': dict(m3d=0, ptx=50, pty=100, flags=0),
    'plain-right-clamp':  dict(m3d=0, ptx=180, pty=60, flags=0),
    'plain-left-shift':   dict(m3d=0, ptx=3, pty=60, flags=0),
    'plain-top-shift':    dict(m3d=0, ptx=50, pty=5, flags=0),
    'empty-y':            dict(m3d=0, ptx=50, pty=130, flags=0),
    'empty-x':            dict(m3d=0, ptx=210, pty=60, flags=0),
    'degenerate-rfx':     dict(m3d=0, ptx=50, pty=60, flags=0, rfx=(5, 5, 5, 5)),
    'wasstill-retry':     dict(m3d=0, ptx=50, pty=60, flags=0,
                               bltfast=[0x8876021C, 0]),
    'lost-retry':         dict(m3d=0, ptx=50, pty=60, flags=0x20,
                               blt=[0x887601C2, 0]),
    'generic-fail':       dict(m3d=0, ptx=50, pty=60, flags=0,
                               bltfast=[0x88760001]),
    'null-surface':       dict(m3d=0, ptx=50, pty=60, flags=0, nullsurf=1),
}


def build(side, inp, pe, addrs, ctx):
    from layout import nested_offset, our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    chi = blk_alloc(0x800)
    this_size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(this_size)
    psarr = blk_alloc(0x20)
    vtbl = blk_alloc(0x100)
    rect = blk_alloc(16)
    clip = blk_alloc(16)
    pt = blk_alloc(8)
    cells = blk_alloc(4)

    # ours-side live offsets, asserted against the exe literals the code
    # actually uses (a mismatch here is a layout finding, not fixture noise).
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        om = our_offsets(pdb, 'CVidInf')
        assert om['pSurfaces'][0] == 0xA0
        off_m3d = nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated'))
        assert off_m3d == 0x91C
        off_blit = nested_offset(pdb, 'CChitin', ('cVideo', 'cVidBlitter'))
        assert off_blit == 0x7F2
    else:
        # exe literals: m_bIs3dAccelerated [g_pChitin+0x91C] (0x79ca58),
        # cVidBlitter receiver g_pChitin+0x7F2 (0x79cbc0/0x79cc3e).
        off_m3d, off_blit = 0x91C, 0x7F2

    # fake vftable: only the slot FXBltBackTo dispatches through is
    # planted -- any slot divergence shows as an ours-side jump into a
    # zero slot.  GetFXSurfacePtr itself runs REAL (c79c770 precedent).
    def seed(uc):
        uc.mem_write(this, b'\x77' * this_size)
        uc.mem_write(this, struct.pack('<I', vtbl))
        uc.mem_write(vtbl + 0xC8, struct.pack('<I', a('gfxp')))
        uc.mem_write(this + 0xA0, struct.pack('<I', psarr))
        # pSurfaces: BACK=0 is the Blt/BltFast SOURCE; the GetFXSurfacePtr
        # return (arg 1 of both callees) reveals which slot it decodes --
        # four distinct sentinels so a slot mismatch shows as an arg DIFF.
        uc.mem_write(psarr + 0, struct.pack('<I', 0x51500001))
        uc.mem_write(psarr + 4, struct.pack('<I', 0x51500002))
        uc.mem_write(psarr + 8, struct.pack('<I', 0x51500003))
        uc.mem_write(psarr + 12, struct.pack('<I', 0x51500004))
        if inp.get('nullsurf'):
            uc.mem_write(psarr, b'\x00' * 16)
        rfx = inp.get('rfx', (0, 0, 64, 48))
        uc.mem_write(rect, struct.pack('<4i', *rfx))
        uc.mem_write(clip, struct.pack('<4i', 10, 20, 200, 120))
        uc.mem_write(pt, struct.pack('<2i', inp['ptx'], inp['pty']))
        uc.mem_write(a('chitin'), struct.pack('<I', chi))
        uc.mem_write(chi + off_m3d, struct.pack('<I', inp['m3d']))

    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size, [
        ('ptTopLeft', pt, 8, 'ref'),
        ('rFXRect', rect, 16, 'ref'),
        ('rClip', clip, 16, 'ref'),
        ('dwFlags', cells, 4, 'val'),
    ])
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    seed(m.uc)

    # exe 0x79ca7d UtilAssert(7588, exp, file, 0) cdecl: string args differ
    # per image (masked); noreturn on both sides (null-surface set).
    m.add_stub({'name': 'CUtil::UtilAssert', 'addr': a('assert'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    # ours links /GS: FXBltBackTo has stack locals -> cookie check in the
    # epilogue; exe VC6 has none.  ours-only, dropped from the call list.
    m.add_stub({'name': '@__security_check_cookie@4',
                'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'keep_eax': True, 'default': {'ret': 0}})
    # cVideo.cVidBlitter.Blt (exe 0x7b6840, thiscall, 6 stack args, pop 24):
    # receiver chi+0x7F2 unmasked (free nesting-layout check), pBack and
    # flags 0x1000800 compared, &fx masked (stack local, write-seq covers
    # dwDDFX/dwSize); &dest/&rSrc unmasked -- c79c770 precedent: the frame
    # layouts matched.
    blt = {'name': 'CVidBlitter::Blt', 'addr': a('blt'),
           'conv': 'thiscall', 'nargs': 6, 'pop': 24,
           'default': {'ret': 0},
           'arg_masks': [None, None, None, None, None, None, 0]}
    if 'blt' in inp:
        blt['rets'] = list(inp['blt'])
    m.add_stub(blt)
    # cVideo.cVidBlitter.BltFast (exe 0x7b68b0, thiscall, 6 stack args,
    # pop 24): pt.x/pt.y are VALUE args -- the plain-arm shift math rides
    # here directly.  &rSrc unmasked (frame layout check).
    bft = {'name': 'CVidBlitter::BltFast', 'addr': a('bltfast'),
           'conv': 'thiscall', 'nargs': 6, 'pop': 24,
           'default': {'ret': 0},
           'arg_masks': [None, None, None, None, None, None, None]}
    if 'bltfast' in inp:
        bft['rets'] = list(inp['bltfast'])
    m.add_stub(bft)
    # CVidMode::CheckResults (exe 0x799f40 direct, receiver=this, pop 4):
    # hr compared; the retry loop re-runs GetFXSurfacePtr per iteration.
    m.add_stub({'name': 'CVidMode::CheckResults', 'addr': a('check'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 1}, 'arg_masks': [None, None]})

    return m
