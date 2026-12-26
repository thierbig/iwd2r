"""0x56EA90 CGameObject84F14C::Render(CGameArea*, CVidMode*, int)

Draw-path visibility cull + animation render for an area-explosion
piece (Baldur\\IcewindCGameTemporal.cpp asserts): exits when !m_bVisible,
when m_pos leaves the 0<=x<=0x1400 / 0<=y<=0xF00 area bounds (the
boundary this sibling of 0x710330 adds: jl/jg at 0x56EAD6-0x56EB00),
or when the tile under m_pos is not visible; folds bFadeOut from
m_nLife < m_nFade; builds rView from the embedded CInfinity's viewport
+ current scroll; asks the animation for its fx rect and GC bounds
rect; clips rGCBounds against rView; tints from the height-map point
and hands everything to the animation render with flags 0x20000.

Fixture contract (draw-function doctrine: compare the call stream and
the values flowing between the calls; the animation internals are
Bart-lane and stubbed):
- FxRect/GCBounds/Render are stubbed with callable semantics that WRITE
  the rects the set plants and RECORD derefs of every pointer arg, so
  the whole computed data chain is compared without recording one frame
  pointer: rFx + ptReference (written by the FxRect stub) -> GCBounds
  record (ptPos incl. the GetHeightOffset fold, ptReference, posZ, and
  w/h = rFx.right-left / rFx.bottom-top as the CALLER computed them) ->
  Render record (rFx, ptPos, ptReference, rGCBounds + scalars incl. the
  GetTintColor return, bFadeOut, posZ, flags 0x30000).
- The exe dispatches all three animation methods VIRTUALLY through the
  object at [m_animation+4] (vtable slots +4 fx / +0 gcbounds / +0x90
  render at 0x56EBCC/0x56EC25/0x56ECD3); ours calls CalculateFxRect and
  Render DIRECT (out-of-line QAEX via the ILT thunks 0x41D7F5@0x5A303C /
  0x41B969@0x5A3106) and GCBounds virtually through m_animation's OWN
  vptr at [m_animation+0] slot 0 (call [edx] at 0x5A308D).  The fixture
  plants an identical fake vtable + fake animation-type object both
  sides (BLK trick: same addresses); each side's vtable entries point
  at that side's registered stubs via the machine's STUB_PAGE magics
  (captured through throwaway cells the 'iat' stub kind writes).
  Receivers are masked (exe: fake object; ours: &m_animation).
- The exe INLINES PointToTile (0x56EB06-0x56EB2E: idiv by the byte
  globals 0x84EDD6/0x84EDD7 -- real image bytes, both 32, matching
  ours' SQUARE_SIZEX/SIZEY static consts in CVisibility.cpp:35 -- then
  imul by the word at CVisibilityMap+6); ours CALLS PointToTile (ILT
  0x418B2E).  Ours-only inline_ok stub computes ours' formula
  (CVisibility.cpp:1482, m_nWidth from the planted vis block via
  layout), so the tile rides into IsTileVisible's compared arg.
- The exe calls user32!IntersectRect through IAT slot 0x8474D0
  (@0x56EC36); ours INLINES CRect::IntersectRect as a cmovg/cmovl
  min/max chain (0x5A308F-0x5A30B8).  The exe-side stub is inline_ok
  (record absorbed) and its return drives the exe clip; the clip-out
  set plants rGCBounds disjoint from the computed rView so ours exits
  through its own jle 0x5A310B -- the decision, not the callee shape,
  is compared.
- The exe guards its two animation-object asserts (lines 2071/2106 via
  0x780C00, strings 0x8A650C/0x8A64F0) behind test+je, so the helper
  never fires on the planted paths -- the exe-only inline_ok stub
  stays registered as a tripwire.  The pVidMode-NULL assert path is
  NOT exercised: both sides terminate in an assert helper whose
  recorded args are per-image CRT strings (exe line 0x162=354 at
  0x56EA9D with strings 0x8AF224/0x8A8938, ours
  ?UtilAssert@CUtil@@SAXHPBD00@Z line 0x10D=269 via the 0x406CB2 ILT
  thunk) -- cited here instead of compared.
- The LIST_BACK byte arg to GetHeightOffset loads real image cells:
  exe [0x84C50D]=1, ours [0xC796F5]=1 -- equal, so the arg compares in
  the recorded call args with no image lane.
- Offsets: exe listing literals from the 0x56EA90 decode on orig;
  layout.our_offsets(pdb) on ours.  m_pos/m_posZ/m_pArea/m_listType/
  m_animation/m_bVisible/m_nLife/m_nFade coincide (6/0xE/0x12/0x1A/
  0x7E/0x88/0x9C/0x9E), as do CGameArea.m_cInfinity 0x4CC,
  m_visibility 0x860, CInfinity rViewPort/nCurrentX/nCurrentY
  0x48/0x90/0x94, CVisibilityMap.m_nWidth 6.
"""
import sys
from pathlib import Path
from struct import pack, unpack_from

CASE = {
    'name': 'CGameObject84F14C::Render',
    'short': 'CGameObject84F14C::Render',
    'exe': 0x56EA90,
    'ours': ('map',
             '?Render@CGameObject84F14C@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x140,
    'members': (),
    'field_mapped': False,
    'extra': {
        'isv_orig': 0x553C00,   # CVisibilityMap::IsTileVisible
        'isv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'ptt_ours': ('map', '?PointToTile@CVisibilityMap@@QAEFABVCPoint@@@Z'),
        'ast_orig': 0x780C00,   # CUtil inline-assert helper (exe only)
        'gco_orig': 0x470D80,   # CGameArea::GetHeightOffset
        'gco_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
        'gtc_orig': 0x470F10,   # CGameArea::GetTintColor
        'gtc_ours': ('map', '?GetTintColor@CGameArea@@QAEIABVCPoint@@E@Z'),
        'fx_ours': ('map',
                    '?CalculateFxRect@CGameAnimation@@QAEXAAVCRect@@'
                    'AAVCPoint@@H@Z'),
        'rnd_ours': ('map',
                     '?Render@CGameAnimation@@QAEXPAVCInfinity@@PAVCVidMode@@'
                     'HABVCRect@@ABVCPoint@@3II2HHHE@Z'),
        'itr_orig': 0x8474D0,   # user32!IntersectRect IAT slot (exe only)
    },
    'returns': 'void',
    'image': [],
}


def _short(v):
    return unpack_from('<h', pack('<H', v & 0xFFFF))[0]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, blk_alloc, Machine, ESP0

    import layout
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x140)
    area = blk_alloc(0x900)
    vtbl = blk_alloc(0xA0)
    fakeobj = blk_alloc(4)
    thfx, thgcb, thrnd = blk_alloc(4), blk_alloc(4), blk_alloc(4)
    ca, cv, cn = blk_alloc(4), blk_alloc(4), blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pArea', ca, 4, 'val'), ('pVidMode', cv, 4, 'val'),
                 ('nSurface', cn, 4, 'val')])

    # stack args
    m.uc.mem_write(ca, pack('<I', area))
    m.uc.mem_write(cv, pack('<I', ESP0 - 0x40))   # CVidMode* rides through
    m.uc.mem_write(cn, pack('<i', inp['nsurf']))

    # member offsets: exe listing literals (0x710330 decode) on orig;
    # layout on ours (they coincide, but never pin ours as numbers).
    if side == 'orig':
        o_pos, o_posz, o_parea, o_list = 6, 0xE, 0x12, 0x1A
        o_anim, o_vis, o_life, o_fade = 0x7E, 0x88, 0x9C, 0x9E
        inf_o, vis_o = 0x4CC, 0x860
        rvpo, ncxo, ncyo, vw = 0x48, 0x90, 0x94, 6
    else:
        og = layout.our_offsets(pdb, 'CGameObject84F14C')
        oi = layout.our_offsets(pdb, 'CInfinity')
        ov = layout.our_offsets(pdb, 'CVisibilityMap')
        ogm = layout.our_offsets(pdb, 'CGameArea')
        o_pos, o_posz = og['m_pos'][0], og['m_posZ'][0]
        o_parea, o_list = og['m_pArea'][0], og['m_listType'][0]
        o_anim, o_vis = og['m_animation'][0], og['m_bVisible'][0]
        o_life, o_fade = og['m_nLife'][0], og['m_nFade'][0]
        inf_o, vis_o = ogm['m_cInfinity'][0], ogm['m_visibility'][0]
        rvpo, ncxo, ncyo = oi['rViewPort'][0], oi['nCurrentX'][0], \
            oi['nCurrentY'][0]
        vw = ov['m_nWidth'][0]

    # this: CGameObject84F14C fields
    m.uc.mem_write(this + o_pos, pack('<ii', inp['px'], inp['py']))
    m.uc.mem_write(this + o_posz, pack('<i', inp['posz']))
    m.uc.mem_write(this + o_parea, pack('<I', area))
    m.uc.mem_write(this + o_list, pack('<B', inp['listtype']))
    m.uc.mem_write(this + o_vis, pack('<I', inp['bvisible']))
    m.uc.mem_write(this + o_life, pack('<h', inp['life']))
    m.uc.mem_write(this + o_fade, pack('<B', inp['fade']))
    # m_animation: fake vptr at +0 (ours' GCBounds dispatches through it;
    # the exe ignores it) and the fake animation-type object at +4 (exe's
    # virtual receiver + its two inline asserts check it non-null).
    m.uc.mem_write(this + o_anim, pack('<I', vtbl))
    m.uc.mem_write(this + o_anim + 4, pack('<I', fakeobj))

    # area: embedded CInfinity at +0x4CC and CVisibilityMap at +0x860
    inf = area + inf_o
    vis = area + vis_o
    m.uc.mem_write(inf + rvpo, pack('<iiii', *inp['rvp']))
    m.uc.mem_write(inf + ncxo, pack('<i', inp['ncurx']))
    m.uc.mem_write(inf + ncyo, pack('<i', inp['ncy']))
    m.uc.mem_write(vis + vw, pack('<h', inp['width']))
    m.uc.mem_write(fakeobj, pack('<I', vtbl))

    # computed rView the clip compares against (both listings)
    rview = (inp['ncurx'], inp['ncy'],
             inp['rvp'][2] - inp['rvp'][0] + inp['ncurx'],
             inp['rvp'][3] - inp['rvp'][1] + inp['ncy'])

    def _ptt(mm, raw):
        # ours-only (exe inlines): CVisibility.cpp:1482
        px, py = unpack_from('<ii', mm.uc.mem_read(raw[1], 8))
        w = unpack_from('<h', mm.uc.mem_read(raw[0] + vw, 2))[0]
        return _short(int(px / 32) + w * int(py / 32)), None

    def _fx(mm, raw):
        mm.uc.mem_write(raw[1], pack('<iiii', *inp['rfx']))
        mm.uc.mem_write(raw[2], pack('<ii', *inp['ptref']))
        return 0, (inp['posz'],)

    def _gcb(mm, raw):
        mm.uc.mem_write(raw[1], pack('<iiii', *inp['gcb']))
        px, py = unpack_from('<ii', mm.uc.mem_read(raw[2], 8))
        rx, ry = unpack_from('<ii', mm.uc.mem_read(raw[3], 8))
        w = inp['rfx'][2] - inp['rfx'][0]
        h = inp['rfx'][3] - inp['rfx'][1]
        return 0, ('gcb', px, py, rx, ry, raw[4], raw[5], raw[6])

    def _rnd(mm, raw):
        rfx = unpack_from('<iiii', mm.uc.mem_read(raw[4], 16))
        px, py = unpack_from('<ii', mm.uc.mem_read(raw[5], 8))
        rx, ry = unpack_from('<ii', mm.uc.mem_read(raw[6], 8))
        gcb = unpack_from('<iiii', mm.uc.mem_read(raw[9], 16))
        rec = ('render', raw[1], raw[2], raw[3], raw[7], raw[8], raw[10],
               raw[11], raw[12], raw[13], rfx, (px, py), (rx, ry), gcb)
        return 0, rec

    def _gtc(mm, raw):
        px, py = unpack_from('<ii', mm.uc.mem_read(raw[1], 8))
        return inp['tint'], ('tint', px, py, raw[2] & 0xFF)

    def _itr(mm, raw):
        return inp['intersect'], None

    # exe-only: its two inline asserts pass (object pointer planted
    # non-null); absorbed so the call stream stays aligned.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ast_orig'], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 1}})

    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['isv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['tile_ok']}})

    if side == 'ours':
        m.add_stub({'name': 'CVisibilityMap::PointToTile', 'kind': 'code',
                    'addr': addrs['ptt_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'action': _ptt})

    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gco_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': inp['height']}})

    m.add_stub({'name': 'CGameArea::GetTintColor', 'kind': 'code',
                'addr': addrs['gtc_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': _gtc,
                'arg_masks': [0, 0, 0]})

    # the three animation methods.  exe: virtual through the fake vtable
    # (kind 'iat' against throwaway cells captures the STUB_PAGE magic
    # that each vtable entry is planted with, below); ours: fx/render
    # direct out-of-line, gcbounds through the same magic mechanism.
    m.add_stub({'name': 'CGameAnimationType::CalculateFxRect',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': thfx if side == 'orig' else addrs['fx_ours'],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0, 0, 0], 'action': _fx})
    m.add_stub({'name': 'CGameAnimationType::CalculateGCBoundsRect',
                'kind': 'iat', 'addr': thgcb,
                'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'arg_masks': [0] * 7, 'action': _gcb})
    m.add_stub({'name': 'CGameAnimationType::Render',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': thrnd if side == 'orig' else addrs['rnd_ours'],
                'conv': 'thiscall', 'nargs': 13, 'pop': 52,
                'arg_masks': [0] * 14, 'action': _rnd})

    # plant the per-side magics into the fake vtable (slot +0 gcbounds,
    # +4 fx, +0x90 render -- the exe's virtual slots at 0x7103ED/0x71041F/
    # 0x710503; ours' vptr dispatch reads slot +0 at 0x54546F)
    for cell, slot in ((thgcb, 0), (thfx, 4), (thrnd, 0x90)):
        magic = unpack_from('<I', m.uc.mem_read(cell, 4))[0]
        m.uc.mem_write(vtbl + slot, pack('<I', magic))

    # exe-only: user32!IntersectRect through the IAT (ours inlines the
    # cmov chain); absorbed record, the ret drives the exe clip.
    if side == 'orig':
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat',
                    'addr': addrs['itr_orig'], 'conv': 'stdcall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'action': _itr})

    print('rview', rview, file=sys.stderr)
    return m


SETS = {
    # base
    'base': dict(bvisible=1, tile_ok=1, life=100, fade=0,
     intersect=1, height=5, tint=0x102030, px=320, py=240,
     posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # invisible
    'invisible': dict(bvisible=0, tile_ok=1, life=100, fade=0,
     intersect=1, height=5, tint=0x102030, px=320, py=240,
     posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # tile-invisible
    'tile-invisible': dict(bvisible=1, tile_ok=0, life=100,
     fade=0, intersect=1, height=5, tint=0x102030, px=320,
     py=240, posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # fade-out
    'fade-out': dict(bvisible=1, tile_ok=1, life=9, fade=10,
     intersect=1, height=5, tint=0x102030, px=320, py=240,
     posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # clip-out
    'clip-out': dict(bvisible=1, tile_ok=1, life=100, fade=0,
     intersect=0, height=5, tint=0x102030, px=320, py=240,
     posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4),
     gcb=(2000, 2000, 2100, 2100),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # boundaries: extreme members still inside the 0x1400/0xF00 pos
    # bounds; life==fade rides the jge side of the bFadeOut compare
    'boundaries': dict(bvisible=1, tile_ok=1, life=7, fade=7,
     intersect=1, height=-3, tint=0x7F7F7F, px=5119,
     py=3839, posz=-5, listtype=255, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(0, 0, 1, 1),
     rvp=(0, 0, 1, 1), ncurx=0, ncy=0),
    # wide-map
    'wide-map': dict(bvisible=1, tile_ok=1, life=100, fade=0,
     intersect=1, height=12, tint=0xABCDEF, px=5000, py=3800,
     posz=99, listtype=2, nsurf=3, width=100,
     rfx=(0, 0, 64, 64), ptref=(11, 22), gcb=(200, 150, 500, 400),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # bounds-edge: x==0x1400 and y==0xF00 exactly -- still in bounds,
    # the full path must run
    'bounds-edge': dict(bvisible=1, tile_ok=1, life=100, fade=0,
     intersect=1, height=5, tint=0x102030, px=5120, py=3840,
     posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # bounds-out-x: px one past 0x1400 -- early exit, no calls
    'bounds-out-x': dict(bvisible=1, tile_ok=1, life=100, fade=0,
     intersect=1, height=5, tint=0x102030, px=5121, py=3840,
     posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # bounds-out-y-low: py<0 with px in range -- early exit, no calls
    'bounds-out-y-low': dict(bvisible=1, tile_ok=1, life=100, fade=0,
     intersect=1, height=5, tint=0x102030, px=320, py=-1,
     posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # bounds-out-y-high: py one past 0xF00 -- early exit, no calls
    'bounds-out-y-high': dict(bvisible=1, tile_ok=1, life=100, fade=0,
     intersect=1, height=5, tint=0x102030, px=320, py=3841,
     posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # neg-viewport: px<0 exits at the pos-bounds jl (this sibling of
    # 0x710330 bounds-checks before anything else runs)
    'neg-viewport': dict(bvisible=1, tile_ok=1, life=1,
     fade=2, intersect=1, height=0, tint=0xFF00FF, px=-700,
     py=-12, posz=0, listtype=1, nsurf=1, width=32,
     rfx=(-50, -60, 70, 80), ptref=(-8, -9), gcb=(0, 0, 100, 100),
     rvp=(-100, -50, 300, 250), ncurx=-40, ncy=-30),
}
