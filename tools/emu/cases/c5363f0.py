"""0x5363F0 CProjectile84E9C0::Render(pArea, pVidMode, a3) -- arrow/projectile
draw (the CVidCell+CVidBitmap palette variant). exe 0x5363F0 vs ours
?Render@CProjectile84E9C0@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z
(src/CProjectile84E9C0.cpp Render).

Seam map (exe disasm 0x5363F0..0x5366E1, ret 0xc):
  [esp+8] pVidMode test -> UtilAssert 0x780C00 block (line 0x2669; undriven:
        arg non-NULL; NDEBUG compiles ours' UTIL_ASSERT out).
  NO delay gate here (850F9C's Render has one; this variant does not --
        first gate after the assert is the visibility cull).
  tile = (m_pos.y/32)*word[area+0x866] + m_pos.x/32 with byte
        [0x84edd6]/[0x84edd7]=32 (0x53641a..0x536453); word[area+0x866] is
        zero in the fixture so tile = 200/32 = 6 -- matches ours'
        PointToTile inline_ok stub ret 6 (exe inlines the math, ours calls
        CVisibilityMap::PointToTile). Tile COMPARED.
  CVisibilityMap::IsTileVisible(ecx=area+0x860, tile) 0x553C00; ret 0 ->
        bail 0x5366da. Receiver masked: exe area+0x860 vs ours area+live.
  rView built inline from pInfinity = area+0x4CC: nCurrentX/Y at +0x90/+0x94,
        rViewPort CRect at +0x48..+0x54 (0x536470..0x536468). Exe reads the
        zero-filled area (rView all-zero; feeds only masked IntersectRect
        args); ours plants live nested rViewPort (0,0,400,300) when
        overlap=1 so ours' INLINE gate sees a non-empty view.
  GetHeightOffset 0x470D80(ecx=m_pArea VALUE, &m_pos, m_listType): unmasked
        like c57cfb0/c52b190 -- ours' live m_pos is +6 (proven by c52b190's
        unmasked GHO arg1, 8/8 EQUAL); arg2 listType zero-ext.
  ptPos.y = GHO + m_pos.y - m_posZ; ptPos.x = m_pos.x (locals).
  m_animation.GetCurrentCenterPoint/GetCurrentFrameSize 0x7AD520/0x7AD800
        (ecx=&m_animation = this+0x192 exe vs this+live ours -- masked; out
        CPoint/Size are each side's own stack locals -- masked; stub writes
        (100,75)/(200,150) into them via slot-0 writes; flag BYTE compared).
  SetRect IAT 0x8474CC -> rFx=(0,0,fs.cx,fs.cy) (write_args; ours inlines
        the CRect ctor, same tracker-visible values).
  inline rBounds math (0x536502..0x536543); IntersectRect IAT 0x8474D0
        (&rVisible,&rBounds,&rView): exe ignores ret, copies lpDst to
        locals nothing compared reads -- no rets_writes; ours inlines the
        intersection over its real rBounds and planted rView.
  IsRectEmpty IAT 0x8474C0(rVisible): stub ret keyed off inp['overlap'] to
        mirror ours' INLINE IsRectEmpty outcome (docstring).
  dwFlags = [this+0x326] (DIRECT member here, unlike 850F9C's nested
        IcewindCVisualEffect): 0x536586 test eax,eax / je skip /
        or eax,[0x851934](0x80 FXPREP_COPYFROMBACK) / mov [esi+0x326],eax --
        MEMBER WRITE-BACK tracked by field_mapped; ours has the same
        if(m_dwFlags!=0) m_dwFlags |= FXPREP_COPYFROMBACK mutation. With
        dwflags=2 the whole body sees 0x82; with dwflags=0 the OR is
        SKIPPED and FXPrep slot2/FXRCP slot7/FXBltFrom slot7 all see 0
        (850F9C's else-arm picks 0x100 CLEARFILL instead -- different exe
        shape, and this case pins it).
  FXPrep 0x5CE130(rFx,dwFlags,a3,&ptPos,&ptReference); FXLock 0x5CE1F0
        ret 0 -> bail; then m_bPalette byte [this+0x32A] branch:
    palette lane (0x5365e6..0x536645, same callee set as c52b190):
        CResBitmap::Demand 0x77EC60(ecx=[this+0x310] = m_palette+pRes:
        CResHelper subobject at +0xA0 within CVidBitmap, pRes at +4,
        src/CRes.h comment -- planted both sides), type word [0x85e848]
        pre-pushed, GetColorCount 0x77ECC0 (slot0 = the pre-pushed type,
        masked, pop 0), GetColorTable 0x77ECE0 (slots = type+count, masked,
        pop 0), CVidCell::SetPalette 0x7AE2B0(ecx=&m_animation,
        table/count/type, pop 12), FXRender 0x5CE280, CResBitmap::Release
        0x77F190 (slot0 masked = ret-addr slot on the exe's empty stack,
        pop 0).
    no-palette (0x536647..0x536664): FXRender straight, no res calls.
  FXRenderClippingPolys 0x5CE350(ptPos.x,ptPos.y,0,&ptRef,&rBounds,FALSE,
        dwFlags); FXUnlock 0x5CE930(dwFlags,NULL,&pt0) -- 536695 lea
        [esp+0x28] then 53669e/5366a2 zero that 8 bytes: a stack
        CPoint(0,0) temp, ours' literal CPoint(0,0); NOT &rBounds
        (rBounds lives at [esp+0x48], full read 0x5363F0..0x5366E1). FXBltFrom
        0x5CE0A0(a3,&rFx,ptPos.x,ptPos.y,ptRef.x,ptRef.y,dwFlags) --
        post-OR member value, no |1 here. All FX receivers masked (exe
        area+0x4CC vs ours nested m_cInfinity; m_animation ptr differs);
        value args COMPARED (incl. the dwFlags arm -> the s04 0-vs-0x82
        flip and FXBltFrom's 0x83).

No virtual calls in either body: no vtable plant, vptr stays zero both
sides. GetRes() is in-class inline (src/CRes.h) -> no stub.

Flips proven with --verbose: s02 itv=0 stops at IsTileVisible (1/1);
s03 m_bPalette=0 drops the 5 res calls (record diff vs s01); s04 dwflags=0
skips the OR (FXPrep slot2 0x82 -> 0); s05 IsRectEmpty ret 1 bails before
the FX tail (2/2); s06 FXLock ret 0 stops after FXPrep (4/4).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile84E9C0::Render',
    'short': 'Proj84E9C0::Render',
    'exe': 0x5363F0,
    'ours': 'CProjectile84E9C0::Render',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E9C0',
    'this_size': 0x380,
    'members': ('m_pos', 'm_posZ', 'm_listType', 'm_pArea', 'm_animation',
                'm_palette', 'm_dwFlags', 'm_bPalette', 'm_nTransValue'),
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
        'demand_orig': 0x77EC60,
        'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),
        'resgcc_orig': 0x77ECC0,
        'resgcc_ours': ('map', '?GetColorCount@CResBitmap@@QAEHXZ'),
        'gct_orig': 0x77ECE0,
        'gct_ours': ('map', '?GetColorTable@CResBitmap@@QAEPAURGBQUAD@@XZ'),
        'setpal_orig': 0x7AE2B0,
        'setpal_ours': ('map', '?SetPalette@CVidCell@@QAEXPAURGBQUAD@@HG@Z'),
        'release_orig': 0x77F190,
        'release_ours': ('map', '?Release@CResBitmap@@QAEHXZ'),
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
    res = blk_alloc(0x40)               # fake CResBitmap: receivers never deref
    i3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x380,
                [('area', area, 0x900, 'ref'), ('mode', mode, 0x40, 'ref'),
                 ('int3', i3, 4, 'val')])
    m.set_arg('int3', 0, struct.pack('<i', inp['int3']))

    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<i', inp['posz']))
    m.set_this(off['m_listType'], struct.pack('<B', inp['listtype']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_dwFlags'], struct.pack('<I', inp['dwflags']))
    m.set_this(off['m_bPalette'], struct.pack('<B', inp['bpalette']))
    m.set_this(off['m_nTransValue'], struct.pack('<B', inp['ntrans']))
    # m_palette.pRes: exe = 0x26C + 0xA4 (CResHelper subobject +0xA0, pRes
    # +0x4, src/CRes.h) = 0x310 -- matches exe read [esi+0x310] at 0x5365e6;
    # ours = live nested offset. Same RES value both sides so even the
    # masked receivers agree.
    m.set_this(off['m_palette'] + 0xA4, struct.pack('<I', res))
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pres = layout.nested_offset(pdb, 'CProjectile84E9C0', ('m_palette', 'pRes'))
        m.set_this(pres, struct.pack('<I', res))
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
    # out CPoint/Size are each side's own stack locals (masked slots) -- the
    # writes still land (masking never suppresses writes) and the caller's
    # pushes of the written values are compared downstream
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
    # palette lane -- stub shapes verbatim from c52b190 (same exe callees):
    # gcc/gct pop 0 leave the pre-pushed type/count stacked for SetPalette
    m.add_stub({'name': 'CResBitmap::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0x12340000}})
    m.add_stub({'name': 'CResBitmap::GetColorCount', 'kind': 'code',
                'addr': addrs['resgcc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 16}})
    # slot0 above the ret addr is SetPalette's pre-pushed nCount on the exe
    # (push eax at 0x536608 before call 0x77ECE0) -- callee reads only
    # [ecx+0x58] and rets 0, slot dead both sides: masked (c52b190 note)
    m.add_stub({'name': 'CResBitmap::GetColorTable', 'kind': 'code',
                'addr': addrs['gct_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                'default': {'ret': 0x12350000}})
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['setpal_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12, 'arg_masks': [0, None, None, None]})
    m.add_stub({'name': 'CResBitmap::Release', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'arg_masks': [0], 'default': {'ret': 1}})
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


_Z = dict(int3=0, px=200, py=200, posz=10, listtype=0,
          itv=1, fxlock=1, overlap=1, dwflags=2, ntrans=200, bpalette=1)


def _s(**kw):
    d = dict(_Z)
    d.update(kw)
    return d


SETS = {
    # 1. full palette draw: visible, non-empty view, FXLock ok, m_bPalette=1,
    #    dwFlags=2 -> OR arm (0x82): Demand/GetColorCount/GetColorTable/
    #    SetPalette/FXRender/Release + the whole FX tail (ptPos.y =
    #    0x30 + 200 - 10 = 238)
    's01-full-palette': _s(),
    # 2. IsTileVisible ret 0: cull right after the visibility check (flip
    #    proof via --verbose: one call only, nothing from the FX tail)
    's02-not-visible': _s(itv=0),
    # 3. m_bPalette=0: no-palette FXRender path -- the 5 res calls vanish
    #    (record diff vs s01 proves the m_bPalette branch on both sides)
    's03-no-palette': _s(bpalette=0),
    # 4. dwFlags==0 -> the OR is SKIPPED (exe je 0x53659c): FXPrep slot2,
    #    FXRCP slot7, FXBltFrom slot7 all flip 0x82 -> 0 (850F9C's Render
    #    would pick 0x100 CLEARFILL here -- this exe shape is different)
    's04-dwflags-zero': _s(bpalette=0, dwflags=0),
    # 5. empty view (no ours-side rViewPort plant): ours' inline IsRectEmpty
    #    over the intersected empty rect bails; exe IsRectEmpty stub ret 1
    #    bails -- tail stops after the gate (IsTileVisible + GHO only)
    's05-bail-isect': _s(overlap=0),
    # 6. FXLock ret 0: stops after FXPrep, before the m_bPalette branch
    's06-fxlock-fail': _s(fxlock=0),
    # 7. listType 3 (GHO arg2 compared), negative posZ (ptPos.y =
    #    0x30 + 200 + 50 = 280), palette lane on
    's07-listtype-posz': _s(listtype=3, posz=-50),
    # 8. extremes: INT_MAX a3, nTrans 0xFF (byte member), dwFlags 0xFFFFFFFF
    #    (OR arm, unchanged value), listType 0xFF, no-palette path
    's08-extremes': _s(bpalette=0, int3=0x7FFFFFFF, ntrans=0xFF,
                       dwflags=0xFFFFFFFF, listtype=0xFF),
}
