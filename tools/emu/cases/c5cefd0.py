"""0x5CEFD0 CInfinity::Render(pVidMode, nSurface, nScrollState,
pVisibilityMap) -- the view's frame (evidence docs/evidence/5CEFD0.md).

thiscall, ret 0x10.  The case drives the part that decides WHERE the view
is: the scroll dispatch (0x5CF09F-0x5CF0DC), the screen shake
(0x5CF110-0x5CF225), the tile arithmetic (0x5CF5F8-0x5CF73A), the request
and attach rects (0x5CF559-0x5CF7C3), the tile walk's coordinates
(0x5CF7C3-0x5CFAA6, every GetTileData answers NULL so each tile is one
RenderBlack) and the end of the shake (0x5CFAA6-0x5CFAF8).  The day/night
reload is off (m_oldRenderDayNightCode equals the current code), the 3D
branches are off, the area has no weather bit.  Not driven: the tile layer
draws (0x5CF85A-0x5CFA43) and the WED reload (0x5CF235-0x5CF428).

Every callee that receives a position is a compared stub: Scroll,
AdjustViewPosition, SetViewPosition, RequestRect, ScrollingRequestRect,
AttachVRamRect, CancelRequestRect, DetachVRamRect, GetTileData,
RenderBlack, rand.  SetViewPosition is a stub, so nNewX/nNewY keep the
values planted here; the exe reads them back after the shake (0x5CF428).

2026-12-25: this case is what the five fixes of that day are held to (the
shake drift, its end, its vertical flip, nVisibleTilesY, the reload
margins).
"""

import struct
from pathlib import Path

_M = ('pTileSets', 'pResWED', 'pVRPool', 'pVidMode', 'bRefreshVRamRect',
      'bInitialized', 'nOffsetX', 'nOffsetY', 'nTilesX', 'nNewX', 'nNewY',
      'rViewPort', 'nVisibleTilesX', 'nVisibleTilesY', 'nCurrentTileX',
      'nCurrentTileY', 'nCurrentX', 'nCurrentY', 'm_areaType',
      'm_renderDayNightCode', 'm_oldRenderDayNightCode', 'field_15E',
      'm_bResizedViewPort', 'm_autoScrollSpeed', 'm_ptScrollDest',
      'field_196', 'm_rgbGlobalLighting', 'm_bRenderMessage',
      'm_bScreenShake', 'm_screenShakeDelta', 'm_screenShakeDecrease')

CASE = {
    'name': 'CInfinity::Render',
    'short': 'CInfinity::Render position, shake, tile walk',
    'exe': 0x5CEFD0,
    'ours': ('map', '?Render@CInfinity@@QAEIPAVCVidMode@@HHPAVCVisibilityMap@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2A0,
    'members': _M,
    'field_mapped': True,
    'extra': {
        'gb_orig': 0x8CF6DC, 'gb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gc_orig': 0x8CF6D8, 'gc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'scroll_orig': 0x5D1380, 'scroll_ours': ('map', '?Scroll@CInfinity@@QAEXVCPoint@@F@Z'),
        'adj_orig': 0x5D1C30, 'adj_ours': ('map', '?AdjustViewPosition@CInfinity@@QAEXE@Z'),
        'svp_orig': 0x5D11F0, 'svp_ours': ('map', '?SetViewPosition@CInfinity@@QAEHHHE@Z'),
        'light_orig': 0x5CE960, 'light_ours': ('map', '?GetGlobalLighting@CInfinity@@QAEIXZ'),
        'req_orig': 0x5CFE80, 'req_ours': ('map', '?RequestRect@CInfinity@@QAEHHHHH@Z'),
        'sreq_orig': 0x5D00C0, 'sreq_ours': ('map', '?ScrollingRequestRect@CInfinity@@QAEHHHHHH@Z'),
        'att_orig': 0x5CCE90, 'att_ours': ('map', '?AttachVRamRect@CInfinity@@QAEHHHHH@Z'),
        'can_orig': 0x5CD2E0, 'can_ours': ('map', '?CancelRequestRect@CInfinity@@QAEHE@Z'),
        'det_orig': 0x5CDA70, 'det_ours': ('map', '?DetachVRamRect@CInfinity@@QAEHXZ'),
        'td_orig': 0x4011C0, 'td_ours': ('map', '?GetTileData@CResWED@@QAEPAUWED_TileData_st@@IHH@Z'),
        'rb_orig': 0x5CB630, 'rb_ours': ('map', '?RenderBlack@CInfTileSet@@QAEHPAVCVidMode@@HABVCRect@@HH@Z'),
        'clip_orig': 0x7BC110, 'clip_ours': ('map', '?Set3dClipRect@CVidMode@@SAXABVCRect@@@Z'),
        'rand_orig': 0x7E8160, 'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'smooth_ours': ('map', '?BeginFrame@smooth_creatures@render@@YAXXZ'),
        'hdbegin_ours': ('map', '?BeginFrame@hd_map@render@@YAXXZ'),
        'hdend_ours': ('map', '?EndTiles@hd_map@render@@YAXAAVCInfinity@@PAVCVidMode@@AAVCVisibilityMap@@@Z'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gwt_ours': ('map', '?GetWorldTimer@CInfGame@@QAEPAVCTimerWorld@@XZ'),
        'is3d_ours': ('map', '?Is3dAccelerated@CVideo@@QAEHXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, HEAP_LO, HEAP_SZ, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    p = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # too big for the block area; nothing here allocates
    chitin = HEAP_LO + HEAP_SZ - 0xA000
    game = HEAP_LO + HEAP_SZ - 0x7000
    vm = blk_alloc(0x100)
    wed = blk_alloc(0x40)
    tset = blk_alloc(0x100)
    vis = blk_alloc(0x40)
    cells = [blk_alloc(4) for _ in range(4)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pVidMode', cells[0], 4, 'val'),
                 ('nSurface', cells[1], 4, 'val'),
                 ('nScrollState', cells[2], 4, 'val'),
                 ('pVis', cells[3], 4, 'val')])
    m.set_arg('pVidMode', 0, p('<I', vm))
    m.set_arg('nSurface', 0, p('<I', 2))
    m.set_arg('nScrollState', 0, p('<i', inp['scroll']))
    m.set_arg('pVis', 0, p('<I', vis))

    game_off, tint = 0x1C54, 0xA4
    wt, ts = 0x1B78, 0x4B40
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_off = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        go = layout.our_offsets(pdb, 'CInfGame')
        wt, ts = go['m_worldTime'][0], go['m_nTimeStop'][0]
        tint = layout.our_offsets(pdb, 'CVidMode')['rgbGlobalTint'][0]
    m.uc.mem_write(addrs['gb_' + side], p('<I', chitin))
    m.uc.mem_write(addrs['gc_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + game_off, p('<I', game))
    m.uc.mem_write(game + wt, p('<IB', inp['time'], inp['active']))
    m.uc.mem_write(game + ts, p('<I', inp['stop']))
    # the exe's tint slot is where ours may keep something else: planted
    # equal to what is written, so only the write itself is seen
    m.uc.mem_write(vm + tint, p('<I', 0x102030))

    o = ctx['off'][side]

    def put(name, fmt, *v):
        m.set_this(o[name], p('<' + fmt, *v))

    put('pTileSets', '5I', *([tset] * 5))
    put('pResWED', 'I', wed)
    put('pVRPool', 'I', 0)
    put('pVidMode', 'I', 0)
    put('bRefreshVRamRect', 'I', inp['refresh'])
    put('bInitialized', 'I', inp['init'])
    put('nOffsetX', '2i', *inp['off'])
    put('nTilesX', 'i', 80)
    put('nNewX', '2i', *inp['new'])
    put('rViewPort', '4i', *inp['view'])
    put('nVisibleTilesX', '2i', *inp['vis'])
    put('nCurrentTileX', '2i', 0, 0)
    put('nCurrentX', '2i', *inp['cur'])
    put('m_areaType', 'H', 1)
    put('m_renderDayNightCode', 'B', 1)
    put('m_oldRenderDayNightCode', 'B', 1)
    put('field_15E', 'B', 7)
    put('m_bResizedViewPort', 'B', inp['resized'])
    put('m_autoScrollSpeed', 'h', 33)
    put('m_ptScrollDest', '2i', *inp['dest'])
    put('field_196', 'i', inp['f196'])
    put('m_rgbGlobalLighting', 'I', 0x405060)
    put('m_bRenderMessage', 'B', 0)
    put('m_bScreenShake', 'I', inp['shake'])
    put('m_screenShakeDelta', '2i', *inp['delta'])
    put('m_screenShakeDecrease', '2i', *inp['dec'])

    def stub(name, key, nargs, ret=1, conv='thiscall', **kw):
        s = {'name': name, 'kind': 'code', 'addr': addrs[key + '_' + side],
             'conv': conv, 'nargs': nargs,
             'pop': 0 if conv == 'cdecl' else nargs * 4,
             'default': {'ret': ret}}
        s.update(kw)
        m.add_stub(s)

    byte1 = [0, 0xFF]
    stub('CInfinity::Scroll', 'scroll', 3, arg_masks=[0, None, None, 0xFFFF])
    stub('CInfinity::AdjustViewPosition', 'adj', 1, arg_masks=byte1)
    stub('CInfinity::SetViewPosition', 'svp', 3,
         arg_masks=[0, None, None, 0xFF])
    stub('CInfinity::GetGlobalLighting', 'light', 0, ret=0x405060)
    stub('CInfinity::RequestRect', 'req', 4)
    stub('CInfinity::ScrollingRequestRect', 'sreq', 5)
    stub('CInfinity::AttachVRamRect', 'att', 4)
    stub('CInfinity::CancelRequestRect', 'can', 1, arg_masks=byte1)
    stub('CInfinity::DetachVRamRect', 'det', 0)
    stub('CResWED::GetTileData', 'td', 3, ret=0)
    # &rViewPort is inside this, at each side's own offset
    stub('CInfTileSet::RenderBlack', 'rb', 5,
         arg_masks=[None, None, None, 0, None, None])
    stub('CVidMode::Set3dClipRect', 'clip', 1, conv='cdecl',
         arg_masks=[0, 0])
    stub('rand', 'rand', 0, conv='cdecl', arg_masks=[0],
         rets=list(inp['rand']))
    if side == 'ours':
        for nm, key, r, conv in (
                ('render::smooth_creatures::BeginFrame', 'smooth', 0, 'cdecl'),
                ('CBaldurChitin::GetObjectGame', 'gog', game, 'thiscall'),
                ('CInfGame::GetWorldTimer', 'gwt', game + wt, 'thiscall'),
                ('CVideo::Is3dAccelerated', 'is3d', 0, 'thiscall')):
            stub(nm, key, 0, ret=r, conv=conv, inline_ok=True)
        # The HD pack's maps: ours only.
        stub('render::hd_map::BeginFrame', 'hdbegin', 0, conv='cdecl', inline_ok=True)
        stub('render::hd_map::EndTiles', 'hdend', 3, conv='cdecl', inline_ok=True)
    return m


def _s(**kw):
    base = dict(scroll=0, time=8, active=1, stop=0, init=1, refresh=0,
                resized=0, f196=0, new=(200, 130), cur=(0, 0),
                view=(0, 0, 256, 192), vis=(2, 2), off=(0, 0),
                dest=(-1, -1), shake=0, delta=(0, 0), dec=(0, 0), rand=(0, 0))
    base.update(kw)
    return base


SETS = {
    'not-initialised': _s(init=0),
    'moved': _s(),
    'moved-aligned': _s(new=(128, 64), cur=(1, 1)),
    'moved-negative': _s(new=(-70, -130)),
    'refresh-and-resize': _s(refresh=1, resized=1, new=(5, 7), cur=(5, 7)),
    'odd-viewport': _s(view=(10, 20, 170, 121), new=(33, 90)),
    'scrolling-state-3': _s(scroll=3),
    'scrolling-state-9': _s(scroll=9),
    'autoscroll': _s(dest=(900, 700)),
    'still': _s(new=(64, 64), cur=(64, 64)),
    'still-reload': _s(new=(300, 200), cur=(300, 200), f196=1),
    'still-reload-negative': _s(new=(-5, -65), cur=(-5, -65), f196=1),
    # the shake: decreasing half of the 8 ticks, both coins, both axes
    'shake-both-coins-0': _s(shake=1, delta=(4096, 8192), dec=(100, 200),
                             rand=(0, 2)),
    'shake-both-coins-1': _s(shake=1, delta=(4096, 8192), dec=(100, 200),
                             rand=(1, 3)),
    'shake-negative-coin': _s(shake=1, delta=(4096, 8192), dec=(9000, 9000),
                              rand=(-3, -2)),
    'shake-other-half': _s(shake=1, time=13, delta=(4096, -8192),
                           dec=(100, 200)),
    'shake-x-at-rest': _s(shake=1, delta=(0, 8192), dec=(0, 200),
                          rand=(1,)),
    'shake-y-at-rest': _s(shake=1, delta=(5000, 0), dec=(20, 0),
                          rand=(1,)),
    'shake-over': _s(shake=1, delta=(0, 0)),
    'shake-paused': _s(shake=1, active=0, delta=(4096, 8192)),
    'shake-timestop': _s(shake=1, stop=1, delta=(4096, 8192)),
    'shake-unplaced': _s(shake=1, delta=(0, 0), new=(-1, 30)),
}
