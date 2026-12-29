"""0x7B0C80 CVidMosaic::Render -- differential emu case.

thiscall, 7 stack args (int nSurface, int x, int y, CRect& rMosaic,
CRect& rClip, uint dwFlags, int bLoaded), ret 0x1c, returns the last
tile blit's result (1 when everything blitted).  Evidence
docs/evidence/7B0C80.md.

Body: empty rClip returns 1 with no calls; *(g_pChitin+0x91c) != 0
would switch to Render3d (planted 0 -- carved out, see below);
m_nFxSurface == -1 would go through the vidmode vtable +0xc4 arm
(planted 1 -- carved out); m_pRes null returns 0; bLoaded == 0 makes
the body Demand() the resource up front and Release() it on every
exit.  GetNumSurfaces is checked against nSurface (UtilAssert 0x1537,
noreturn) and pSurfaces[nSurface] must be non-null.  The bpp at
g_pChitin+0x7ea picks the tile blitter through a function pointer
(0x10 -> BltMos8To16, 0x18 -> BltMos8To24, 0x20 -> BltMos8To32, else
UtilAssert 0x1549 then return 0).  Per tile: the exe renders the
pointer through vidmode vtable slot +0xfc (ECX = the vidmode from
pActiveEngine+4) BEFORE the clip test, then SetRect/CopyRect (USER32
imports), CVidMode::LockSurface (desc buffer is filled through the
pushed pointer), the blitter (5 stack args + ECX = this), UnLockSurface
and CVidMosaic::BltFromFX.  The tile walk reads pRes->m_pHeader
(res+0x50, live-resolved) and takes the row stride from the
MOSAICHEADER nXTiles word at +0xc (exe `mov bp,[edx+0xc]`; ours
`nXTiles * (y / tileSize) + x / tileSize`, src/CVidMosaic.cpp:276) --
the fixture plants a full MOSAICHEADER for a 64x64 / tile-16 resource.

Geometry: rMosaic (0,0,32,32) tiles of 16 inside a 64x64 mosaic, and
rClip (0,0,64,64) covers every tile, so the kept exe/ours call-count
divergence documented in the evidence Notes (exe renders the pointer
per tile even for clip-culled tiles; ours skips tiles failing the
clip test) never produces a mismatched calls lane.  The 'clip-edge'
set instead shrinks rClip to (0,0,16,16) so the right/bottom edges
land exactly on tile boundaries and decides the edge comparison
(exe culls destX == rClip.right / destY == rClip.bottom, jge
0x7b1125 / 0x7b0fca; ours used strict > and rendered those tiles --
fixed to >=, the set stays as the regression guard).

Stub plan: every callee stubbed.  The desc-pointer/rect-pointer
argument lanes are masked (per-side stack addresses); the desc CONTENT
is materialized through the pushed desc pointer (rets_writes slot 1)
so the blitter's pDest/pitch lanes compare equal.  Exe-side-only IAT
stubs for SetRect/CopyRect with inline_ok (ours inlines both); their
writes land on the stack, which is dropped from the compare, and the
body rewrites right/bottom before any consumer reads left/top from the
zero-initialized stack.

Carve-outs (documented in evidence): the Render3d arm (chitin+0x91c)
belongs to the P4-10 render-API family where ours passes an extra
SurfaceExtent argument only for sub_7D0950/sub_7D1190; the
m_nFxSurface == -1 arm runs vidmode vtable slot +0xc4, a chain ours
restructured.  Both are avoided by planting, not stepped around.

Member offsets this+0 (m_nFxSurface) / +0xa4 (pRes) / +0xb0
(m_bDoubleSize) and the chitin+0x3c4 pActiveEngine / vidmode+0xa0
pSurfaces / chitin cVideo.m_nBpp chain are asserted against ours'
layout.

Sets cover: 32bpp base (4 tiles), 16bpp and 24bpp blitter selection,
UnLock failure (loaded=1 -> Release + return 0, no Demand), blit
failure (loaded=0 -> Demand at entry + return 0), empty clip (no calls
at all), bad surface index assert, bad bpp assert.  Expected
EQUAL(state) throughout.

Kept return-shape note: the exe returns the last tile blitter's raw
return; ours normalizes to TRUE/FALSE (src/CVidMosaic.cpp:160).  The
blitters are BOOL-valued on both sides, so the shapes agree for every
reachable blit ret -- sets drive only 1 (success) and 0 (failure,
which also flips the blit stub's ret to prove it drives the early
FALSE exit).
"""

import struct
from pathlib import Path

EXE_GCHITIN = 0x8CF6D8
EXE_OFF_BPP = 0x7EA
EXE_OFF_ACT = 0x3C4
EXE_OFF_PSURF = 0xA0
EXE_OFF_NFX = 0x0
EXE_OFF_PRES = 0xA4
EXE_OFF_DBL = 0xB0
EXE_OFF_PHEAD = 0x50
EXE_HDR_XTILES = 0xC
EXE_GETNUMSURF = 0x799F80
EXE_LOCK = 0x799FA0
EXE_UNLOCK = 0x79A820
EXE_GETW = 0x780310
EXE_GETH = 0x780340
EXE_TILE = 0x780370
EXE_DEMAND = 0x780560
EXE_RELEASE = 0x7805A0
EXE_ASSERT = 0x780C00
EXE_BLT16 = 0x7B1520
EXE_BLT24 = 0x7CC880
EXE_BLT32 = 0x7CC9D0
EXE_BLTFX = 0x7B1330
EXE_IAT_SETRECT = 0x8474CC
EXE_IAT_COPYRECT = 0x8474D8

CASE = {
    'name': 'CVidMosaic::Render',
    'short': 'c7b0c80',
    'exe': 0x7B0C80,
    'ours': ('map', '?Render@CVidMosaic@@QAEHHHHABVCRect@@0IH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMosaic',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': EXE_GCHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getnumsurf_orig': EXE_GETNUMSURF,
        'getnumsurf_ours': ('map', '?GetNumSurfaces@CVidMode@@QAEHXZ'),
        'lock_orig': EXE_LOCK,
        'lock_ours': ('map',
                      '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@'
                      'ABVCRect@@@Z'),
        'unlock_orig': EXE_UNLOCK,
        'unlock_ours': ('map', '?UnLockSurface@CVidMode@@QAEHIPAX@Z'),
        'getw_orig': EXE_GETW,
        'getw_ours': ('map', '?GetMosaicWidth@CResMosaic@@QAEGH@Z'),
        'geth_orig': EXE_GETH,
        'geth_ours': ('map', '?GetMosaicHeight@CResMosaic@@QAEGH@Z'),
        'tile_orig': EXE_TILE,
        'tile_ours': ('map', '?GetTileSize@CResMosaic@@QAEGH@Z'),
        'demand_orig': EXE_DEMAND,
        'demand_ours': ('map', '?Demand@CResMosaic@@QAEPAXXZ'),
        'getvm_ours': ('map',
                       '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'release_orig': EXE_RELEASE,
        'release_ours': ('map', '?Release@CResMosaic@@QAEHXZ'),
        'assert_orig': EXE_ASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'blt16_orig': EXE_BLT16,
        'blt16_ours': ('map',
                       '?BltMos8To16@CVidMosaic@@QAEHPAIHIABVCRect@@I@Z'),
        'blt24_orig': EXE_BLT24,
        'blt24_ours': ('map',
                       '?BltMos8To24@CVidMosaic@@QAEHPAIHIABVCRect@@I@Z'),
        'blt32_orig': EXE_BLT32,
        'blt32_ours': ('map',
                       '?BltMos8To32@CVidMosaic@@QAEHPAIHIABVCRect@@I@Z'),
        'bltfx_orig': EXE_BLTFX,
        'bltfx_ours': ('map',
                       '?BltFromFX@CVidMosaic@@QAEHPAVIDirectDrawSurface@@'
                       'HHABVCSize@@ABVCRect@@I@Z'),
    },
}

_BASE = dict(nsurf=1, x=0, y=0, flags=0, loaded=1, bpp=0x20, blt_ret=1,
             unlock_ret=1, mosw=64, mosh=64, tile=16, getnum=4,
             clip=(64, 64))

SETS = {
    'base':     dict(_BASE),
    'bpp16':    dict(_BASE, bpp=0x10),
    'bpp24':    dict(_BASE, bpp=0x18),
    'unlock0':  dict(_BASE, unlock_ret=0),
    'blt0':     dict(_BASE, blt_ret=0, loaded=0),
    'emptyclip': dict(_BASE, clip=(0, 0)),
    # rClip right/bottom exactly on the last tile edge: the exe culls
    # those tiles (destX >= rClip.right jge 0x7b1125; destY >=
    # rClip.bottom jge 0x7b0fca) -- decides the clip-edge comparison.
    'clip-edge': dict(_BASE, clip=(16, 16)),
    'assert-badsurf': dict(_BASE, getnum=1, nsurf=3),
    'bpp-bad':  dict(_BASE, bpp=0x8),
}

_OFFS = {}


def _offs(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o = layout.our_offsets(pdb, 'CVidMosaic')
        off = {
            'nfx': o['m_nFxSurface'][0],
            'pres': o['pRes'][0],
            'dbl': o['m_bDoubleSize'][0],
            'act': layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0],
            'psrf': layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0],
            'phead': layout.our_offsets(pdb, 'CResMosaic')['m_pHeader'][0],
            'bpp': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp')),
        }
        # exe call sites read these exact slots (esi+0 / esi+0xa4 /
        # esi+0xb0; [g_pChitin]+0x3c4 -> +4 vidmode -> +0xa0 pSurfaces;
        # bpp at [g_pChitin]+0x7ea; res+0x50 m_pHeader -> word at +0xc)
        assert off['nfx'] == EXE_OFF_NFX, off
        assert off['pres'] == EXE_OFF_PRES, off
        assert off['dbl'] == EXE_OFF_DBL, off
        assert off['act'] == EXE_OFF_ACT, off
        assert off['psrf'] == EXE_OFF_PSURF, off
        assert off['phead'] == EXE_OFF_PHEAD, off
        assert off['bpp'] == EXE_OFF_BPP, off
    else:
        off = {'nfx': EXE_OFF_NFX, 'pres': EXE_OFF_PRES, 'dbl': EXE_OFF_DBL,
               'act': EXE_OFF_ACT, 'psrf': EXE_OFF_PSURF, 'bpp': EXE_OFF_BPP,
               'phead': EXE_OFF_PHEAD}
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
    surf = 0x22334455
    resblk = blk_alloc(0x80)
    hdr = blk_alloc(0x20)
    amos = blk_alloc(0x10)
    aclip = blk_alloc(0x10)
    a_n = blk_alloc(4)
    a_x = blk_alloc(4)
    a_y = blk_alloc(4)
    afl = blk_alloc(4)
    ald = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSurface', a_n, 4, 'val'),
                 ('x', a_x, 4, 'val'),
                 ('y', a_y, 4, 'val'),
                 ('rMosaic', amos, 0x10, 'ref'),
                 ('rClip', aclip, 0x10, 'ref'),
                 ('dwFlags', afl, 4, 'val'),
                 ('bLoaded', ald, 4, 'val')])
    m.set_arg('nSurface', 0, pack('<i', inp['nsurf']))
    m.set_arg('x', 0, pack('<i', inp['x']))
    m.set_arg('y', 0, pack('<i', inp['y']))
    m.set_arg('rMosaic', 0, pack('<4i', 0, 0, 32, 32))
    m.set_arg('rClip', 0, pack('<4i', 0, 0, *inp['clip']))
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))
    m.set_arg('bLoaded', 0, pack('<i', inp['loaded']))
    m.uc.mem_write(this + off['nfx'], pack('<i', inp['nsurf']))
    m.uc.mem_write(this + off['pres'], pack('<I', resblk))
    # MOSAICHEADER (src/ChDataTypes.h): nWidth/nHeight at +8/+a,
    # nXTiles/nYTiles at +c/+e, nTileSize at +0x10; the tile walk reads
    # word [+0xc] (exe `mov bp,[edx+0xc]`) as the per-row stride
    m.uc.mem_write(resblk + off['phead'], pack('<I', hdr))
    m.uc.mem_write(hdr, pack('<II5H2B2xI',
                             0, 0,
                             inp['mosw'], inp['mosh'],
                             inp['mosw'] // inp['tile'],
                             inp['mosh'] // inp['tile'],
                             inp['tile'], 0, 0, 0))
    m.uc.mem_write(this + off['dbl'], pack('<I', 7))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['bpp'], pack('<h', inp['bpp']))
    m.uc.mem_write(chitin + off['act'], pack('<I', engine))
    m.uc.mem_write(engine + 4, pack('<I', vm))
    m.uc.mem_write(vm, pack('<I', vtblk))
    m.uc.mem_write(vm + off['psrf'], pack('<I', sarr))
    m.uc.mem_write(sarr + 4 * inp['nsurf'], pack('<I', surf))
    # render-API dispatch guard: chitin+0x91c stays 0 so neither side
    # enters Render3d (carve-out, see docstring).  RenderPointer is
    # reached virtually: the exe indexes vidmode vtbl slot +0xfc, ours
    # its own CVidMode::RenderPointer slot -- fill every slot with one
    # synthetic target so whichever slot either side reads lands on the
    # same stub (c4679e0 pattern).
    for i in range(0x100 // 4):
        m.uc.mem_write(vtblk + 4 * i, pack('<I', STUB_PAGE + 0x800))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    stub('CUtil::UtilAssert', addrs['assert_' + side], 'cdecl', 4, 0,
         arg_masks=[0, 0, 0, 0], noreturn=True)
    stub('RenderPointer (fake vtable)', STUB_PAGE + 0x800, 'thiscall',
         0, 0, inline_ok=True, default={'ret': 1})
    if side == 'ours':
        # exe indexes the vidmode through [g_pChitin]+0x3c4 -> +4 inline;
        # ours calls CChitin::GetCurrentVideoMode (c7b0490 pattern)
        stub('CChitin::GetCurrentVideoMode', addrs['getvm_ours'],
             'thiscall', 0, 0, default={'ret': vm}, inline_ok=True)
    stub('CVidMode::GetNumSurfaces', addrs['getnumsurf_' + side],
         'thiscall', 0, 0, default={'ret': inp['getnum']})
    # Kept restructure (evidence Notes 7B0C80: "a restructured port,
    # kept"): the exe recomputes tile size and mosaic dims inside its
    # tile loop, ours hoists them above it -- same getters, same values,
    # different call counts.  inline_ok drops the getters from the
    # compared call lane; their returns still drive each side's geometry.
    stub('CResMosaic::GetTilePixelDimension', addrs['tile_' + side],
         'thiscall', 1, 4, inline_ok=True, default={'ret': inp['tile']})
    stub('CResMosaic::GetMosaicWidth', addrs['getw_' + side],
         'thiscall', 1, 4, inline_ok=True, default={'ret': inp['mosw']})
    stub('CResMosaic::GetMosaicHeight', addrs['geth_' + side],
         'thiscall', 1, 4, inline_ok=True, default={'ret': inp['mosh']})
    # slot 1 = the pushed DDSURFACEDESC* -- fill 24 dwords so whatever
    # offset the body loads pDest/pitch from lands on identical values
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
         default={'ret': 1})
    stub('CVidMode::UnLockSurface', addrs['unlock_' + side], 'thiscall',
         2, 8, default={'ret': inp['unlock_ret']})
    stub('CResMosaic::Demand', addrs['demand_' + side], 'thiscall', 0, 0,
         default={'ret': resblk})
    stub('CResMosaic::Release', addrs['release_' + side], 'thiscall', 0, 0,
         default={'ret': 1})
    # all three tile blitters stubbed; bpp picks which one runs
    for tag in ('blt16', 'blt24', 'blt32'):
        stub('CVidMosaic::' + tag, addrs[tag + '_' + side], 'thiscall',
             5, 20, arg_masks=[None, None, None, None, 0, None],
             default={'ret': inp['blt_ret']})
    stub('CVidMosaic::BltFromFX', addrs['bltfx_' + side], 'thiscall', 6, 24,
         arg_masks=[None, None, None, 0, None, None, None],
         default={'ret': 1})
    if side == 'orig':
        # USER32 imports; ours inlines both (inline_ok).  Action-less:
        # their writes are stack-local (dropped from the compare) and
        # the body rewrites right/bottom before anything reads the
        # zero-initialized left/top.
        m.add_stub({'name': 'USER32.SetRect', 'kind': 'iat',
                    'addr': EXE_IAT_SETRECT, 'conv': 'stdcall',
                    'nargs': 5, 'pop': 20, 'default': {'ret': 1},
                    'inline_ok': True})
        m.add_stub({'name': 'USER32.CopyRect', 'kind': 'iat',
                    'addr': EXE_IAT_COPYRECT, 'conv': 'stdcall',
                    'nargs': 2, 'pop': 8, 'default': {'ret': 1},
                    'inline_ok': True})
    return m
