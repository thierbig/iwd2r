"""0x7AEAD0 CVidCell::Render -- differential emu case.

thiscall, 8 stack args (INT nSurface, int x, int y, const CRect& rClip,
CVidPoly* pClipPoly, int nPolys, DWORD dwFlags, int nTransVal), int,
ret 0x20 (src/CVidCell.h line 57).  Evidence docs/evidence/7AEAD0.md /
ours src/CVidCell.cpp:873.


Shape: ours adds one line at the top of the body, the render-API
dispatch guard (src/CVidCell.cpp:876, exempted in the evidence front
matter); render::Active() stays 0 on ours' side, so the guard falls
through.  The base set plants m_nFxSurface (this+4, CVidImage base,
no vtable) to 0 so the GetFXSurface virtual arm is skipped, and
m_pFrame (this+0xD0) to a real FRAMEENTRY blob so GetFrame is skipped
and the centre arithmetic is driven for real: left = x - nCenterX,
top = y - nCenterY.  dwFlags 0 selects the plain arm.  The surface is
a real object with a fake vtable so the GetColorKey virtual
(DDCKEY_SRCBLT) fires on both sides; the color key is then the
COLORFILL fill colour through CVidBlitter::Blt, the cell blits
through Blt8To32 (bpp 0x20), and the composite goes out through
BltFromFX(pSurfaces[nSurface], left, top, rClip, dwFlags) -- the
recorded BltFromFX lane carries the left/top arithmetic proof.

Second read (Task 259): the whole listing (0x7AEAD0..0x7AF079) was
read against src/CVidCell.cpp:873, statement by statement, and is
the same everywhere.  Ticked off: the 3d arm (0x7AEAEB..0x7AEB39)
passing x, y, &rClip, pClipPoly, nPolys, dwFlags | 1, nTransVal, 0;
the nSurface assert (id 0x811); GetFXSurface (mode slot 0xC4, pushes
dwFlags and &m_nFxSurface; FALSE -> early FALSE); GetColorKey (slot
0x40); GetFrame (cell slot 0x18, bDemanded FALSE; the exe re-reads
m_pFrame after the call, 0x7AEC32); the two SetRects; the
translucent gate (bit 1, else bit 2 with TRANSLUCENT_SHADOWS_ON at
0x8BAC8C); the three paths (opaque: DDBLTFX fill + CVidBlitter::Blt,
assert 0x884; translucent: BltBackGroundToFx, assert 0x840; then
LockSurface, the bpp switch 0x10/0x18/0x20, shadow versus
nTransVal); the FillPoly loop (pClipPoly != 0 and nPolys > 0, this
+= 0x18 per poly); UnLockSurface; BltFromFX when bSuccess; Release;
the m_pFrame clear.  No src change.

28 new sets, written by hand: the 3d arm (return 1, return 0, all
eight arguments compared); GetFXSurface (success with the index
written 2, failure -> early FALSE, index 0); GetFrame (writes
m_pFrame, and failing twice); bpp 0x10 and 0x18 on the opaque, the
translucent and the shadow path; TRANSLUCENT_SHADOWS_ON off with flag
4 (opaque path); bits 1 and 2 together (shadow wins); an unhandled
bpp on the translucent path (FALSE, still unlocks and releases); a
LockSurface failure on each path; FillPoly with 1 poly, 3 polys with
the blit returning 0 (no BltFromFX), 0 and a negative count; 2 polys
on the 16bpp translucent path.  Jump targets reached 20 -> 35 of 47.

Carve-outs (documented, undriven):
- 32bpp translucent (0x7D0950) and 32bpp shadow (0x7D0470): ours
  passes the extra SurfaceExtent bound argument (ruling P4-10,
  docs/evidence/7D0950.md) -- a known intentional divergence.  The 16
  and 24 bpp blitters of the same family are stubs with the same
  arity on both sides here.
- ten arms for a NULL video mode (0x7AEB4B, 0x7AEB74, 0x7AEBC2,
  0x7AEBF3, 0x7AECE8, 0x7AED53, 0x7AEE01, 0x7AEE64, 0x7AEFDB,
  0x7AF004): the exe tests the mode pointer and returns 0, and the
  fall-through then reads [0+0xa0] -- a fault, never reached.  Ours
  keeps its NULL guards; not copied.
- the exe writes the color key into DDBLTFX at +0x50 while ours
  writes fx.dwFillColor; both DDBLTFX blobs are stack locals the
  stubbed Blt never dereferences, so the difference is unobservable
  here (row-14 evidence: scratch-stack writes are not strictly
  compared).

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
Second read: GetFXSurface (mode slot 0xC4) and GetFrame (cell slot
0x18, a Python action that writes m_pFrame through the side's own
offset and records the write) have stubs of their own behind the
all-slots fill; the 16/24 bpp blitters, Render3d, BltBackGroundToFx
and FillPoly are stubs on both sides; TRANSLUCENT_SHADOWS_ON is
resolved on ours' side as the class static (it is not in the map).

Sets cover: the six base sets (32bpp base, a second geometry with a
tight clip rect, blit failure, LockSurface failure, unknown bpp, the
nSurface >= GetNumSurfaces() UtilAssert, noreturn) and the 28 sets of
the second read above.  Expected EQUAL(state): outside the stack, the
m_nFxSurface, m_pFrame and surface-array cells are the witnesses.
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
EXE_OFF_3D = 0x91C
EXE_TSO = 0x8BAC8C
EXE_RENDER3D = 0x7C4A90
EXE_BGTOFX = 0x7B0490
EXE_FILLPOLY = 0x7C13A0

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
        # ---- second read (Task 259) ----
        'render3d_orig': EXE_RENDER3D,
        'render3d_ours': ('map', '?Render3d@CVidCell@@QAEHHHABVCRect@@PAVCVidPoly@@HIHH@Z'),
        'bgtofx_orig': EXE_BGTOFX,
        'bgtofx_ours': ('map', '?BltBackGroundToFx@CVidCell@@QAEXPAVIDirectDraw'
                        'Surface@@AAVCRect@@ABV3@I@Z'),
        'fillpoly_orig': EXE_FILLPOLY,
        'fillpoly_ours': ('map', '?FillPoly@CVidPoly@@QAEHPAGHABVCRect@@IIABVCPoint@@@Z'),
        'b16_orig': 0x7AF1C0,
        'b16_ours': ('map', '?sub_7AF1C0@CVidCell@@QAEHPAGHI@Z'),
        's16_orig': 0x7AF8A0,
        's16_ours': ('map', '?sub_7AF8A0@CVidCell@@QAEHPAGHI@Z'),
        't16_orig': 0x7AFED0,
        't16_ours': ('map', '?sub_7AFED0@CVidCell@@QAEHPAGHIH@Z'),
        'b24_orig': 0x7CECD0,
        'b24_ours': ('map', '?sub_7CECD0@CVidCell@@QAEHPAEHI@Z'),
        's24_orig': 0x7CF3F0,
        's24_ours': ('map', '?sub_7CF3F0@CVidCell@@QAEHPAEHI@Z'),
        't24_orig': 0x7CF8D0,
        't24_ours': ('map', '?sub_7CF8D0@CVidCell@@QAEHPAEHIH@Z'),
        'tso_orig': EXE_TSO,
        'tso_ours': ('map', '?TRANSLUCENT_SHADOWS_ON@CVidCell@@2HA'),
    },
}

# exe literals; ours resolved live and asserted equal
EXE_OFF_M_PFRAME = 0xD0
EXE_OFF_M_NFX = 0x4

_BASE = dict(nsurf=0, x=0, y=0, ntrans=1, flags=0, bpp=0x20, blt_ret=1,
             lock_ret=1, cy=3, cx=5, getnum=0x10, clip=(0, 0, 640, 480),
             # second read: m_nFxSurface (-1 = ask GetFXSurface), its ret
             # and the INT it writes, m_pFrame == 0 (ask GetFrame) and
             # its ret, TRANSLUCENT_SHADOWS_ON, m_bIs3dAccelerated,
             # pClipPoly given (0 = NULL), nPolys, the Render3d ret
             nfx=0, getfx=1, fxw=2, pframe=1, getframe=1, tso=1,
             three_d=0, ppoly=0, npoly=0, r3d=1)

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
    # ---- second read (Task 259): by hand, never --emit ----
    # 3d arm: Render3d(x, y, &rClip, pClipPoly, nPolys, dwFlags | 1,
    # nTransVal, 0) is the whole call, its ret is Render's ret
    'r3d':           dict(_BASE, three_d=1, flags=0x20, ntrans=5, x=9, y=31,
                          ppoly=1, npoly=2, clip=(2, 3, 20, 15)),
    'r3d-zero':      dict(_BASE, three_d=1, flags=0x24, ntrans=0, r3d=0,
                          nsurf=3),
    # m_nFxSurface == -1: GetFXSurface(&m_nFxSurface, dwFlags) writes
    # the fx surface index (2): Blt dest, Lock/UnLock arg follow it
    'fx-get':        dict(_BASE, nfx=-1, flags=0x80, fxw=2),
    'fx-get-fail':   dict(_BASE, nfx=-1, flags=0x22, getfx=0, fxw=3),
    'fx-get-0':      dict(_BASE, nfx=-1, fxw=0),
    # m_pFrame == 0: GetFrame(FALSE) hands a frame of its own (centre
    # 7/9, 40x12): left/top follow the NEW frame
    'frame-get':     dict(_BASE, pframe=0, x=100, y=50, cx=70, cy=60),
    'frame-get-fail': dict(_BASE, pframe=0, getframe=0),
    'frame-get-zero': dict(_BASE, pframe=0, getframe=0, blt_ret=0, lock_ret=0),
    # bpp arms of the opaque path (no bound argument there)
    'bpp16':         dict(_BASE, bpp=0x10, flags=0x8, x=9, y=31),
    'bpp16-zero':    dict(_BASE, bpp=0x10, blt_ret=0),
    'bpp24':         dict(_BASE, bpp=0x18, flags=0x80),
    'bpp24-lockfail': dict(_BASE, bpp=0x18, lock_ret=0),
    # flag 4 with TRANSLUCENT_SHADOWS_ON == 0: the opaque path with
    # dwFlags 4 (the static decides, not the bit)
    'shadow-off':    dict(_BASE, flags=0x4, tso=0),
    'shadow-off16':  dict(_BASE, flags=0x44, tso=0, bpp=0x10, ntrans=0),
    # translucent path, 16/24 bpp (32 carries the bound argument:
    # ruling P4-10, not comparable here)
    'trans16':       dict(_BASE, flags=0x2, bpp=0x10, ntrans=7, x=9, y=31),
    'trans24':       dict(_BASE, flags=0xA2, bpp=0x18, ntrans=0),
    'trans16-zero':  dict(_BASE, flags=0x2, bpp=0x10, ntrans=255, blt_ret=0),
    'trans24-lockfail': dict(_BASE, flags=0x2, bpp=0x18, ntrans=3, lock_ret=0),
    'trans-bad-bpp': dict(_BASE, flags=0x2, bpp=0x8, ntrans=1),
    # shadow path (flag 4, static on), 16/24 bpp
    'shadow16':      dict(_BASE, flags=0x4, bpp=0x10, x=9, y=31),
    'shadow24':      dict(_BASE, flags=0xC4, bpp=0x18),
    'shadow24-lockfail': dict(_BASE, flags=0x4, bpp=0x18, lock_ret=0),
    'shadow-both':   dict(_BASE, flags=0x6, bpp=0x10, ntrans=9),
    # clip polygons: FillPoly per CVidPoly (0x18 bytes), this advances
    'poly1':         dict(_BASE, ppoly=1, npoly=1, x=9, y=31, cx=11, cy=7),
    'poly3-blitzero': dict(_BASE, ppoly=1, npoly=3, blt_ret=0, flags=0x4,
                           tso=0),
    'poly0':         dict(_BASE, ppoly=1, npoly=0),
    'poly-neg':      dict(_BASE, ppoly=1, npoly=-2),
    'poly2-trans16': dict(_BASE, ppoly=1, npoly=2, flags=0x2, bpp=0x10,
                          ntrans=4),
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
            'three_d': layout.nested_offset(pdb, 'CChitin',
                                             ('cVideo', 'm_bIs3dAccelerated')),
        }
        # exe call sites read these exact slots (in_ECX+1 m_nFxSurface,
        # in_ECX[0x34] m_pFrame; [g_pChitin]+0x3c4 -> +4 vidmode ->
        # +0xa0 pSurfaces; bpp at [g_pChitin]+0x7ea)
        assert off['pframe'] == EXE_OFF_M_PFRAME, off
        assert off['nfx'] == EXE_OFF_M_NFX, off
        assert off['act'] == EXE_OFF_ACT, off
        assert off['psrf'] == EXE_OFF_PSURF, off
        assert off['bpp'] == EXE_OFF_BPP, off
        assert off['three_d'] == EXE_OFF_3D, off
    else:
        off = {'pframe': EXE_OFF_M_PFRAME, 'nfx': EXE_OFF_M_NFX,
               'act': EXE_OFF_ACT, 'psrf': EXE_OFF_PSURF,
               'bpp': EXE_OFF_BPP, 'three_d': EXE_OFF_3D}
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
    frame2 = blk_alloc(0x20)
    vtblt = blk_alloc(0x100)
    polys = blk_alloc(0x18 * 4)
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
    m.set_arg('pClipPoly', 0, pack('<I', polys if inp['ppoly'] else 0))
    m.set_arg('nPolys', 0, pack('<i', inp['npoly']))
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))
    m.set_arg('nTransVal', 0, pack('<i', inp['ntrans']))
    m.uc.mem_write(this + off['nfx'], pack('<i', inp['nfx']))
    # FRAMEENTRY (src/ChDataTypes.h): nWidth +0, nHeight +2,
    # nCenterX +4, nCenterY +6, nOffset +8
    m.uc.mem_write(this + off['pframe'], pack('<I', frame if inp['pframe'] else 0))
    m.uc.mem_write(frame, pack('<2H2hI', 24, 16,
                               inp['cx'], inp['cy'], 0))
    # the frame GetFrame hands back: 40x12, centre 7/9
    m.uc.mem_write(frame2, pack('<2H2hI', 40, 12, 7, 9, 0))
    # second read: m_bIs3dAccelerated (exe [g_pChitin+0x91c]) and the
    # TRANSLUCENT_SHADOWS_ON static, planted per set on both sides
    m.uc.mem_write(chitin + off['three_d'], pack('<i', inp['three_d']))
    m.uc.mem_write(addrs['tso_' + side], pack('<i', inp['tso']))
    # GetFXSurface may name any of the four fx surfaces
    for i in range(4):
        m.uc.mem_write(sarr + 4 * i, pack('<I', surf))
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
    if not inp['pframe']:
        # the cell's vtable: every slot -> the GetFrame stub (0x18 used)
        m.uc.mem_write(this, pack('<I', vtblt))
        for i in range(0x100 // 4):
            m.uc.mem_write(vtblt + 4 * i, pack('<I', STUB_PAGE + 0xA00))
    # render::Active() stays 0 on ours' side (BSS-zero), so the HD-pack
    # line never handles the cell.  GetColorKey is reached
    # virtually: the exe indexes the surface vtbl slot +0x40, ours its
    # own -- fill every slot with one synthetic target so whichever
    # slot either side reads lands on the same stub (c4679e0 pattern).
    for i in range(0x100 // 4):
        m.uc.mem_write(vtblk + 4 * i, pack('<I', STUB_PAGE + 0x800))
    # second read: the mode's own slot 0xC4 (GetFXSurface) and the
    # cell's slot 0x18 (GetFrame) get stubs of their own
    m.uc.mem_write(vtblk + 0xC4, pack('<I', STUB_PAGE + 0x900))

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
    # ---- second read (Task 259) ----
    # (x, y, &rClip, pClipPoly, nPolys, dwFlags | 1, nTransVal, 0)
    stub('CVidCell::Render3d', addrs['render3d_' + side], 'thiscall', 8, 32,
         default={'ret': inp['r3d']})
    # (&m_nFxSurface, dwFlags): the INT reference (slot 0) is written,
    # not compared; dwFlags is
    stub('CVidMode::GetFXSurface', STUB_PAGE + 0x900, 'thiscall', 2, 8,
         arg_masks=[0, None], rets_writes=[[(0, [inp['fxw']])]],
         default={'ret': inp['getfx']})
    # GetFrame writes m_pFrame itself (the exe re-reads [this+0xD0]
    # after the call, 0x7AEC32) and returns BOOL
    def getframe_act(mach, raw):
        if inp['getframe']:
            mach.uc.mem_write(raw[0] + off['pframe'], pack('<I', frame2))
            mach._rec_write(raw[0] + off['pframe'], 4, frame2)
        return (1 if inp['getframe'] else 0, None)

    stub('CVidCell::GetFrame', STUB_PAGE + 0xA00, 'thiscall', 1, 4,
         action=getframe_act)
    # (pSurfaces[nSurface], &rDest, &rClip, dwFlags): rDest is a local
    stub('CVidCell::BltBackGroundToFx', addrs['bgtofx_' + side], 'thiscall',
         4, 16, arg_masks=[None, None, 0, 0], default={'ret': 0})
    # (&pClipPoly[i].lpSurface, lPitch, &rSrc, color key, 0, &CPoint):
    # rSrc and the point are locals
    stub('CVidPoly::FillPoly', addrs['fillpoly_' + side], 'thiscall', 6, 24,
         arg_masks=[None, None, None, None, None, None], default={'ret': 1})
    for key, n in (('b16', 3), ('s16', 3), ('t16', 4), ('b24', 3),
                   ('s24', 3), ('t24', 4)):
        stub('CVidCell::' + key, addrs[key + '_' + side], 'thiscall', n,
             4 * n, default={'ret': inp['blt_ret']})
    if side == 'orig':
        # exe builds rSrc/rDest via USER32 SetRect; ours uses inline
        # CRect ctors -- inline_ok drops the rects from the compared
        # lane (kept restructure, see docstring)
        stub('SetRect', addrs['setrect_orig'], 'cdecl', 5, 20,
             kind='iat', action='write_args', inline_ok=True)
    return m
