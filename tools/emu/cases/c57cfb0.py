"""0x57CFB0 CProjectile850F9C::Render(pArea, pVidMode, a3) -- Mold Touch-like
projectile draw. exe 0x57CFB0 vs ours ?Render@CProjectile850F9C@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z
(src/CProjectile850F9C.cpp Render).

Seam map (exe disasm 0x57CFB0..0x57D22D, ret 0xc):
  [esp+8] pVidMode test -> UtilAssert 0x780C00 block (undriven: arg non-NULL;
        NDEBUG compiles ours' UTIL_ASSERT out).
  m_nDelay byte [this+0x32D] > 0 -> bail 0x57D226 (no calls).
  pInfinity = lea esi,[area+0x4CC]  (exe's embedded CInfinity subobject).
  tile = (m_pos.y/32)*word[area+0x866] + m_pos.x/32 with byte [0x84edd6/7]=32;
        word[area+0x866] is zero in the fixture so tile = 200/32+0*0 = 6 --
        matches ours' PointToTile inline_ok stub ret 6 (exe inlines the math,
        ours calls CVisibilityMap::PointToTile). Tile COMPARED.
  CVisibilityMap::IsTileVisible(ecx=area+0x860, tile) 0x553C00; ret 0 -> bail.
        Receiver masked: exe area+0x860 vs ours area+live off.
  rView built inline from pInfinity: nCurrentX/Y at +0x90/+0x94, rViewPort
        CRect at +0x48..+0x54 (right=nCurX+R-L, bottom=nCurY+B-T). Exe reads
        zero-filled area (rView all-zero; its value only feeds masked
        IntersectRect args); ours plants live nested rViewPort (0,0,400,300)
        when overlap=1 so ours' INLINE gate sees a non-empty view.
  GetHeightOffset 0x470D80(this=m_pArea VALUE, &m_pos, m_listType): unmasked
        like c52b190 -- ours' live m_pos is +6 (c52b190's unmasked GHO arg1
        compared EQUAL 8/8, so no +6/+8 drift to mask); arg2 listType zero-ext.
  ptPos.y = GHO + m_pos.y - m_posZ; ptPos.x = m_pos.x (locals, stack addrs).
  m_glow.GetCurrentCenterPoint/GetCurrentFrameSize 0x7AD520/0x7AD800
        (ecx=&m_glow = this+0x192 exe vs this+live ours -- masked; out CPoint
        stack local -- masked; writes (100,75)/(200,150) into each side's own
        local via slot-0 writes; flag BYTE compared).
  SetRect IAT 0x8474CC -> rFx=(0,0,fs.cx,fs.cy) (write_args; ours inlines the
        CRect ctor, same tracker-visible values).
  inline rBounds math; IntersectRect IAT 0x8474D0(&rVisible,&rBounds,&rView):
        exe ignores ret and copies lpDst to locals nothing compared reads --
        no rets_writes; ours inlines the intersection over its real rBounds
        and planted rView (0,0,400,300).
  IsRectEmpty IAT 0x8474C0(rVisible): stub ret keyed off inp['overlap'] to
        mirror ours' INLINE IsRectEmpty outcome (overlap=1 -> ret 0 proceed,
        overlap=0 -> ours' zero rView intersects empty -> ret 1 bail).
  dwFlags = m_visualEffect.m_dwFlags [this+0x336] != 0 ? [0x851934](0x80
        FXPREP_COPYFROMBACK) : [0x851938](0x100 FXPREP_CLEARFILL) -- globals
        match ours' CInfinity constants; COMPARED at FXPrep slot2 (s04 flip).
  FXPrep 0x5CE130(rFx,dwFlags,a3,&ptPos,&ptReference); FXLock 0x5CE1F0 ret 0
        -> bail; FXRender 0x5CE280(&m_glow,ptRef.x,ptRef.y,dwFlags,nTrans);
        FXRenderClippingPolys 0x5CE350(ptPos.x,ptPos.y,0,&ptRef,&rBounds,
        FALSE,dwFlags); FXUnlock 0x5CE930(dwFlags,NULL,CPoint(0,0));
        FXBltFrom 0x5CE0A0(a3,rFx,ptPos.x,ptPos.y,ptRef.x,ptRef.y,dwFlags|1).
        All FX receivers masked (exe area+0x4CC vs ours nested m_cInfinity);
        value args COMPARED (incl. the dwFlags arm -> FXBltFrom's |1).

No virtual calls in either body: no vtable plant, vptr stays zero both sides.
m_visualEffect.m_dwFlags/m_nTransValue planted exe-side at member+8/+4
(IcewindCVisualEffect.h comments), ours-side via nested_offset (live).

Flips proven with --verbose: s02 itv=0 stops at IsTileVisible; s03 delay=1
records no cull call; s04 FXPrep slot2 0x80 -> 0x100; s05 IsRectEmpty ret 1
bails before the FX tail; s06 FXLock ret 0 stops after FXPrep.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile850F9C::Render',
    'short': 'Proj850F9C::Render',
    'exe': 0x57CFB0,
    'ours': 'CProjectile850F9C::Render',
    'convention': 'thiscall',
    'this_class': 'CProjectile850F9C',
    'this_size': 0x380,
    'members': ('m_pos', 'm_posZ', 'm_listType', 'm_pArea', 'm_glow',
                'm_nDelay', 'm_visualEffect'),
    'field_mapped': True,
    'extra': {
        'ptt_ours': ('map', '?PointToTile@CVisibilityMap@@QAEFABVCPoint@@@Z'),
        'itv_orig': 0x553C00,
        'itv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'gho_orig': 0x470D80,
        'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
        'gcc_orig': 0x7AD520,
        'gcc_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'fs_orig': 0x7AD800,
        'fs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'fxprep_orig': 0x5CE130,
        'fxprep_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxlock_orig': 0x5CE1F0,
        'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxrender_orig': 0x5CE280,
        'fxrender_ours': ('map', '?FXRender@CInfinity@@QAEHPAVCVidCell@@HHIH@Z'),
        'fxrcp_orig': 0x5CE350,
        'fxrcp_ours': ('map', '?FXRenderClippingPolys@CInfinity@@QAEHHHHABVCPoint@@ABVCRect@@EI@Z'),
        'fxunlock_orig': 0x5CE930,
        'fxunlock_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxblt_orig': 0x5CE0A0,
        'fxblt_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
        'setrect_orig': 0x8474CC,   # exe IAT: USER32!SetRect
        'isect_orig': 0x8474D0,     # exe IAT: USER32!IntersectRect
        'isre_orig': 0x8474C0,      # exe IAT: USER32!IsRectEmpty
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x380)
    area = blk_alloc(0x900)             # zero-filled: culls, rView reads, pInfinity
    mode = blk_alloc(0x40)
    i3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x380,
                [('area', area, 0x900, 'ref'), ('mode', mode, 0x40, 'ref'),
                 ('int3', i3, 4, 'val')])
    m.set_arg('int3', 0, struct.pack('<i', inp['int3']))

    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<i', inp['posz']))
    m.set_this(off['m_listType'], struct.pack('<B', inp['listtype']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_nDelay'], struct.pack('<B', inp['delay']))
    # IcewindCVisualEffect subobject: exe = m_visualEffect + header-comment
    # deltas (+4 nTransValue, +8 dwFlags); ours = live nested offsets.
    mv = off['m_visualEffect']
    m.set_this(mv + 4, struct.pack('<i', inp['ntrans']))
    m.set_this(mv + 8, struct.pack('<I', inp['dwflags']))
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        mv_u = layout.nested_offset(pdb, 'CProjectile850F9C', ('m_visualEffect',))
        m.set_this(mv_u + 4, struct.pack('<i', inp['ntrans']))
        m.set_this(mv_u + 8, struct.pack('<I', inp['dwflags']))
        vp = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'rViewPort'))
        if inp['overlap']:
            # ours' inline gate intersects this against its stub-fed rBounds;
            # the exe decides the gate by its IsRectEmpty stub ret (docstring)
            m.uc.mem_write(area + vp, struct.pack('<iiii', 0, 0, 400, 300))

    if side == 'ours':
        # exe inlines the tile math (zeros at word[area+0x866] make it 6);
        # ours calls PointToTile -- masked args, ret feeds IsTileVisible's
        # COMPARED tile arg
        m.add_stub({'name': 'CVisibilityMap::PointToTile', 'kind': 'code',
                    'addr': addrs['ptt_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 4,
                    'arg_masks': [0, None], 'default': {'ret': 6},
                    'inline_ok': True})
    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['itv_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': inp['itv']}})
    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gho_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'default': {'ret': 0x30}})
    # out CPoint is each side's own stack local (masked slot) -- the write
    # still lands (masking never suppresses writes) and the caller's pushes
    # of the written values are compared downstream
    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['gcc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': 1, 'writes': [(0, [100, 75])]},
                'inline_ok': True})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': 1, 'writes': [(0, [200, 150])]},
                'inline_ok': True})
    m.add_stub({'name': 'CInfinity::FXPrep', 'kind': 'code',
                'addr': addrs['fxprep_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 20,
                'arg_masks': [0, 0, None, None, 0, 0], 'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXLock', 'kind': 'code',
                'addr': addrs['fxlock_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8,
                'arg_masks': [0, 0, None], 'default': {'ret': inp['fxlock']}})
    m.add_stub({'name': 'CInfinity::FXRender', 'kind': 'code',
                'addr': addrs['fxrender_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 20,
                'arg_masks': [0, 0, None, None, None, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXRenderClippingPolys', 'kind': 'code',
                'addr': addrs['fxrcp_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 28,
                'arg_masks': [0, None, None, None, 0, 0, None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXUnlock', 'kind': 'code',
                'addr': addrs['fxunlock_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12,
                'arg_masks': [0, None, None, 0], 'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXBltFrom', 'kind': 'code',
                'addr': addrs['fxblt_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 28,
                'arg_masks': [0, None, 0, None, None, None, None, None],
                'default': {'ret': 1}})
    if side == 'orig':
        # exe IAT calls; ours inlines both (CRect ctor / CRect::IntersectRect).
        # exe reads nothing compared out of lpDst -> no rets_writes.
        m.add_stub({'name': 'SetRect', 'kind': 'iat',
                    'addr': addrs['setrect_orig'], 'conv': 'cdecl',
                    'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True})
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat',
                    'addr': addrs['isect_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0],
                    'default': {'ret': inp['overlap']}, 'inline_ok': True})
        # ours decides this gate inline over its real rVisible; key the stub
        # off overlap so the exe mirrors ours' inline outcome (docstring)
        m.add_stub({'name': 'IsRectEmpty', 'kind': 'iat',
                    'addr': addrs['isre_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0],
                    'default': {'ret': 0 if inp['overlap'] else 1},
                    'inline_ok': True})
    return m


_Z = dict(int3=0, px=200, py=200, posz=10, delay=0, listtype=0,
          itv=1, fxlock=1, overlap=1, dwflags=2, ntrans=200)


def _s(**kw):
    d = dict(_Z)
    d.update(kw)
    return d


SETS = {
    # 1. full draw: visible, non-empty view, FXLock ok, dwFlags=2 ->
    #    FXPREP_COPYFROMBACK arm; the whole 15-call tail live (ptPos.y =
    #    0x30 + 200 - 10 = 238)
    's01-full-draw': _s(),
    # 2. IsTileVisible ret 0: cull right after the visibility check (flip
    #    proof via --verbose: three calls only, nothing from the FX tail)
    's02-not-visible': _s(itv=0),
    # 3. m_nDelay > 0: bail before ANY call (records show no cull call --
    #    proves the delay gate is checked first on both sides)
    's03-delay-hidden': _s(delay=1),
    # 4. m_visualEffect.m_dwFlags == 0 -> FXPREP_CLEARFILL: FXPrep slot2 and
    #    FXRCP slot7 flip 0x80 -> 0x100 (the dwFlags-arm flip proof)
    's04-clearfill': _s(dwflags=0),
    # 5. empty view (no ours-side rViewPort plant): ours' inline
    #    IsRectEmpty over the intersected empty rect bails; exe IsRectEmpty
    #    stub ret 1 bails -- tail stops after the gate
    's05-bail-isect': _s(overlap=0),
    # 6. FXLock ret 0: stops after FXPrep, before FXRender
    's06-fxlock-fail': _s(fxlock=0),
    # 7. listType 3 (GHO arg2 compared), negative posZ (ptPos.y =
    #    0x30 + 200 + 50 = 298)
    's07-listtype-posz': _s(listtype=3, posz=-50),
    # 8. extremes: INT_MAX a3/nTrans, dwFlags 0xFFFFFFFF (COPYFROMBACK arm,
    #    FXBltFrom's |1 still 0xFFFFFFFF), listType 0xFF
    's08-extremes': _s(int3=0x7FFFFFFF, ntrans=0x7FFFFFFF,
                       dwflags=0xFFFFFFFF, listtype=0xFF),
}
