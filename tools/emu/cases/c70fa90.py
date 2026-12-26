"""0x70FA90 CGameChunk::Render(CGameArea*, CVidMode*, int)

Draw path for a terrain chunk (CGameChunk vtable 0x85BF10 slot 0x4C):
folds bFadeOut from m_nLife < m_nFade (unsigned BYTE compare), exits
when the tile under m_pos is not visible, builds rView from the
CInfinity embedded in the area (viewport + current scroll), asks the
animation for its fx rect and GC bounds rect, clips rGCBounds against
rView, tints from the height-map point, picks the dither flag from
(picked / always-dither option / forced-dither) and hands everything to
the animation render with flags 0x30000.

Fixture contract (draw-function doctrine: compare the call stream and
the values flowing between the calls; the animation internals are
Bart-lane and stubbed):
- FxRect/GCBounds/Render are stubbed with callable semantics that WRITE
  the rects the set plants and RECORD derefs of every pointer arg, so
  the whole computed data chain is compared without recording one frame
  pointer: rFx + ptReference (written by the FxRect stub) -> GCBounds
  record (ptPos incl. the GetHeightOffset fold, ptReference, posZ, and
  w/h = rFx.right-left / rFx.bottom-top as the caller computed them) ->
  Render record (rFx, ptPos, ptReference, rGCBounds + scalars incl. the
  GetTintColor return, bDithered, bFadeOut, posZ, flags 0x30000).
- The exe dispatches FxRect/Render VIRTUALLY through the object at
  [m_animation+4] (vtable slots +4 fx at 0x70FB87-0x70FB97 and +0x90
  render at 0x70FC6C-0x70FC8A) and GCBounds through m_animation's OWN
  vptr at [m_animation+0] slot 0 (0x70FBF0); ours calls CalculateFxRect
  and Render DIRECT out-of-line QAEX and GCBounds virtually through the
  same slot 0 (0x5451E0-0x5451FD).  The fixture plants an identical
  fake vtable + fake animation-type object both sides (BLK trick: same
  addresses); each side's vtable entries point at that side's
  registered stubs via the machine's STUB_PAGE magics (captured through
  throwaway cells the 'iat' stub kind writes).  Receivers are masked
  (exe: fake object; ours: &m_animation).
- The exe INLINES PointToTile (0x70FAE2-0x70FB1D: idiv by the byte
  globals 0x84EDD6/0x84EDD7 -- real image bytes, both 32, matching
  ours' SQUARE_SIZEX/SIZEY static consts in CVisibility.cpp:35 -- then
  imul by the word at CVisibilityMap+6); ours CALLS PointToTile.
  Ours-only inline_ok stub computes ours' formula (CVisibility.cpp:1482,
  m_nWidth from the planted vis block via layout), so the tile rides
  into IsTileVisible's compared arg.
- The exe calls user32!IntersectRect through IAT slot 0x8474D0
  (0x70FC01, je exit 0x70FCE1); ours INLINES CRect::IntersectRect as a
  cmovg/cmovl min/max chain (0x5451FF-0x54521D, jle exits 0x545223/
  0x54522B).  The exe-side stub is inline_ok (record absorbed) and its
  return drives the exe clip; the clip-out set plants rGCBounds disjoint
  from the computed rView so ours exits through its own jle -- the
  decision, not the callee shape, is compared.
- The dither gate: exe reads m_id at [esi+0x5C] vs [area+0x246]
  (0x70FC3F), then [0x8CF6DC] (g_pBaldurChitin) +0x1C54 inlined
  GetObjectGame (0x70FC47-0x70FC4D), then a DWORD at [pGame+0x443A]
  (0x70FC53 -- the exe folded GetOptions() away entirely) and a BYTE at
  [pGame+0x48E4] (0x70FC5D).  ours reads the same globals through real
  calls: g_pBaldurChitin [0xEF073C] then ?GetObjectGame@CBaldurChitin
  (ILT 0x40CDE2) and ?GetOptions@CInfGame (ILT 0x401325), and compares
  DWORD [options+0x50] (0x545274) / BYTE [pGame+0x48E4] (0x54527A).
  GetOptions returns &m_cOptions, embedded at CInfGame+0x43EA
  (CInfGame.h:617 static_assert), and m_bAlwaysDither sits at
  CGameOptions+0x50 (CGameOptions.h:40) -- 0x43EA+0x50 = 0x443A, so
  both sides test the same flat dword; the fixture plants it through
  each side's own layout (exe 0x443A literal / ours m_cOptions +
  m_bAlwaysDither) and stubs ours' two calls with inline_ok rets
  (chitin receiver cell is never dereferenced past the planted chain).
  The branch DECISION is compared via the dither byte in the Render
  record (picked / dither-always / dither-forced sets).
- The exe guards its asserts behind test+je (pVidMode 0x70FA9F-0x70FAB7
  line 0x363A ObjCreature.cpp:13882, animation object 0x70FB5F), so the
  helper 0x780C00 never fires on the planted paths -- the exe-only
  inline_ok stub stays registered as a tripwire.  ours' assert path
  (je 0x5452D0 -> ?UtilAssert@CUtil@@SAXHPBD00@Z via ILT 0x406CB2,
  CGameChunk.cpp:144) is equally dormant -- its recorded args are
  per-image CRT strings, cited here instead of compared.
- The LIST_BACK byte arg to GetHeightOffset loads real image cells:
  exe [0x84C50D]=1, ours [0xC796F5]=1 -- equal, so the arg compares in
  the recorded call args with no image lane.
- Offsets: exe listing literals from the 0x70FA90 decode on orig;
  layout.our_offsets(pdb) on ours.  m_pos/m_posZ/m_pArea/m_listType/
  m_animation/m_id/m_nLife/m_nFade coincide (6/0xE/0x12/0x1A/0x7E/
  0x5C/0x99/0x9A), as do CGameArea.m_cInfinity 0x4CC, m_visibility
  0x860, m_iPicked 0x246, CInfinity rViewPort/nCurrentX/nCurrentY
  0x48/0x90/0x94, CVisibilityMap.m_nWidth 6, CInfGame.m_bForceDither
  0x48E4.  this_size 0x140 is receiver scratch covering every planted
  field (largest extent m_nFade+1 at 0x9B); the case plants fields
  directly, no ctor runs.
"""
import sys
from pathlib import Path
from struct import pack, unpack_from

CASE = {
    'name': 'CGameChunk::Render',
    'short': 'CGameChunk::Render',
    'exe': 0x70FA90,
    'ours': ('map',
             '?Render@CGameChunk@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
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
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gob_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gop_ours': ('map', '?GetOptions@CInfGame@@QAEPAVCGameOptions@@XZ'),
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
    chitin, game = blk_alloc(4), blk_alloc(0x4C00)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pArea', ca, 4, 'val'), ('pVidMode', cv, 4, 'val'),
                 ('nSurface', cn, 4, 'val')])

    # stack args
    m.uc.mem_write(ca, pack('<I', area))
    m.uc.mem_write(cv, pack('<I', ESP0 - 0x40))   # CVidMode* rides through
    m.uc.mem_write(cn, pack('<i', inp['nsurf']))

    # member offsets: exe listing literals (0x70FA90 decode) on orig;
    # layout on ours (they coincide, but never pin ours as numbers).
    if side == 'orig':
        o_pos, o_posz, o_parea, o_list = 6, 0xE, 0x12, 0x1A
        o_anim, o_id, o_life, o_fade = 0x7E, 0x5C, 0x99, 0x9A
        inf_o, vis_o, picked_o = 0x4CC, 0x860, 0x246
        rvpo, ncxo, ncyo, vw = 0x48, 0x90, 0x94, 6
        opt_dword, forced_o = 0x443A, 0x48E4
    else:
        og = layout.our_offsets(pdb, 'CGameChunk')
        oi = layout.our_offsets(pdb, 'CInfinity')
        ov = layout.our_offsets(pdb, 'CVisibilityMap')
        ogm = layout.our_offsets(pdb, 'CGameArea')
        ogi = layout.our_offsets(pdb, 'CInfGame')
        ogo = layout.our_offsets(pdb, 'CGameOptions')
        o_pos, o_posz = og['m_pos'][0], og['m_posZ'][0]
        o_parea, o_list = og['m_pArea'][0], og['m_listType'][0]
        o_anim, o_life, o_fade = og['m_animation'][0], og['m_nLife'][0], \
            og['m_nFade'][0]
        o_id = og['m_id'][0] if 'm_id' in og else \
            layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        inf_o, vis_o = ogm['m_cInfinity'][0], ogm['m_visibility'][0]
        picked_o = ogm['m_iPicked'][0]
        rvpo, ncxo, ncyo = oi['rViewPort'][0], oi['nCurrentX'][0], \
            oi['nCurrentY'][0]
        vw = ov['m_nWidth'][0]
        opt_dword = ogi['m_cOptions'][0] + ogo['m_bAlwaysDither'][0]
        forced_o = ogi['m_bForceDither'][0]

    # this: CGameChunk fields
    m.uc.mem_write(this + o_pos, pack('<hh', inp['px'], inp['py']))
    m.uc.mem_write(this + o_posz, pack('<i', inp['posz']))
    m.uc.mem_write(this + o_parea, pack('<I', area))
    m.uc.mem_write(this + o_list, pack('<B', inp['listtype']))
    m.uc.mem_write(this + o_id, pack('<I', inp['mid']))
    m.uc.mem_write(this + o_life, pack('<B', inp['life']))
    m.uc.mem_write(this + o_fade, pack('<B', inp['fade']))
    # m_animation: fake vptr at +0 (both sides' GCBounds dispatch through
    # it) and the fake animation-type object at +4 (exe's virtual receiver
    # + its inline assert checks it non-null).
    m.uc.mem_write(this + o_anim, pack('<I', vtbl))
    m.uc.mem_write(this + o_anim + 4, pack('<I', fakeobj))

    # area: embedded CInfinity, CVisibilityMap, m_iPicked
    inf = area + inf_o
    vis = area + vis_o
    m.uc.mem_write(inf + rvpo, pack('<iiii', *inp['rvp']))
    m.uc.mem_write(inf + ncxo, pack('<i', inp['ncurx']))
    m.uc.mem_write(inf + ncyo, pack('<i', inp['ncy']))
    m.uc.mem_write(vis + vw, pack('<h', inp['width']))
    m.uc.mem_write(area + picked_o, pack('<I', inp['picked']))
    m.uc.mem_write(fakeobj, pack('<I', vtbl))

    # the dither gate's global chain: [g_pBaldurChitin] -> +0x1C54 ->
    # pGame.  exe reads [0x8CF6DC] and [chitin+0x1C54] inline; ours reads
    # its own g_pBaldurChitin cell and gets pGame back from the stubbed
    # GetObjectGame call.  chitin sits at the same address both sides
    # (BLK trick), so the exe-side plant doubles for ours.
    if side == 'orig':
        m.uc.mem_write(0x8CF6DC, pack('<I', chitin))
    else:
        m.uc.mem_write(addrs['chitin_ours'], pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1C54, pack('<I', game))
    # dither option dword (exe [pGame+0x443A]; ours [options+0x50] via
    # the stubbed GetOptions ret = &m_cOptions) and forced-dither byte.
    m.uc.mem_write(game + opt_dword, pack('<I', inp['alwaysdither']))
    m.uc.mem_write(game + forced_o, pack('<B', inp['forced']))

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

    # exe-only: its inline asserts pass (pVidMode + animation object
    # planted non-null); absorbed so the call stream stays aligned.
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
        # ours reads g_pBaldurChitin then CALLS GetObjectGame and
        # GetOptions; the exe inlines all three (see docstring).  The
        # stubs hand back the planted cells so both sides test the same
        # dither dwords.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gob_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetOptions', 'kind': 'code',
                    'addr': addrs['gop_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + ogi['m_cOptions'][0]}})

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
    # +4 fx, +0x90 render -- the exe's virtual slots at 0x70FBF0/
    # 0x70FB97/0x70FC8A; ours' vptr dispatch reads slot +0 at 0x5451FD)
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
    # base: nothing picked, no dither options
    'base': dict(tile_ok=1, life=100, fade=0, mid=77, picked=0,
     alwaysdither=0, forced=0, intersect=1, height=5, tint=0x102030,
     px=320, py=240, posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # tile-invisible: cull before any animation work
    'tile-invisible': dict(tile_ok=0, life=100, fade=0, mid=77, picked=0,
     alwaysdither=0, forced=0, intersect=1, height=5, tint=0x102030,
     px=320, py=240, posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # fade-out: m_nLife < m_nFade byte compare flips bFadeOut
    'fade-out': dict(tile_ok=1, life=9, fade=10, mid=77, picked=0,
     alwaysdither=0, forced=0, intersect=1, height=5, tint=0x102030,
     px=320, py=240, posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # picked: m_id == m_pArea->m_iPicked sets the dither flag
    'picked': dict(tile_ok=1, life=100, fade=0, mid=77, picked=77,
     alwaysdither=0, forced=0, intersect=1, height=5, tint=0x102030,
     px=320, py=240, posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # dither-always: the option dword at pGame+0x443A drives the flag
    'dither-always': dict(tile_ok=1, life=100, fade=0, mid=77, picked=0,
     alwaysdither=1, forced=0, intersect=1, height=5, tint=0x102030,
     px=320, py=240, posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # dither-forced: the byte at pGame+0x48E4 drives the flag
    'dither-forced': dict(tile_ok=1, life=100, fade=0, mid=77, picked=0,
     alwaysdither=0, forced=1, intersect=1, height=5, tint=0x102030,
     px=320, py=240, posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(150, 100, 300, 200),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # clip-out: GCBounds disjoint from the computed rView
    'clip-out': dict(tile_ok=1, life=100, fade=0, mid=77, picked=0,
     alwaysdither=0, forced=0, intersect=0, height=5, tint=0x102030,
     px=320, py=240, posz=10, listtype=0, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4),
     gcb=(2000, 2000, 2100, 2100),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
    # boundaries: life == fade (bFadeOut 0), extreme coords
    'boundaries': dict(tile_ok=1, life=7, fade=7, mid=77, picked=77,
     alwaysdither=1, forced=1, intersect=1, height=-3, tint=0x7F7F7F,
     px=32767, py=-32768, posz=-5, listtype=255, nsurf=0, width=64,
     rfx=(10, 20, 110, 120), ptref=(3, 4), gcb=(0, 0, 1, 1),
     rvp=(0, 0, 1, 1), ncurx=0, ncy=0),
    # wide-map: different width/coords/surface
    'wide-map': dict(tile_ok=1, life=100, fade=0, mid=0xFF, picked=0xEE,
     alwaysdither=0, forced=0, intersect=1, height=12, tint=0xABCDEF,
     px=5000, py=8000, posz=99, listtype=2, nsurf=3, width=100,
     rfx=(0, 0, 64, 64), ptref=(11, 22), gcb=(200, 150, 500, 400),
     rvp=(0, 0, 640, 480), ncurx=100, ncy=50),
}
