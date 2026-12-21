# Emulation case for 0x535A40 CProjectile84E940::Render
# (?Render@CProjectile84E940@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z).
#
# thiscall(this, pArea, pVidMode, a3), ret 0xc.  pVidMode is only
# null-checked (assert CProjectile.cpp:9365); pArea unused (area comes
# from this->m_pArea).  Flow (exe 0x535a6a..0x535d1c): tile =
# (short)((short)(m_pos.y/32) * word[area+0x866] + (short)(m_pos.x/32))
# -> CVisibilityMap::IsTileVisible 0x553C00 (this area+0x860) [the exe
# inlines the PointToTile math; ours calls its real PointToTile as a
# free parity check]; rView from inf=area+0x4cc {nCurrentX +0x90,
# nCurrentY +0x94, viewport L/T/R/B +0x48/+0x4c/+0x50/+0x54};
# ptPos = {m_pos.x, GetHeightOffset(&m_pos, m_listType) + m_pos.y -
# m_posZ}; GetCurrentCenterPoint/GetCurrentFrameSize on &m_animation
# (this+0x192); SetRect IAT 0x8474cc(&rFx, 0, 0, size); rBounds =
# {ptPos-ptRef, +size}; IntersectRect IAT 0x8474d0(rBounds, rView)
# copied to a local; IsRectEmpty IAT 0x8474c0 -> skip;
# flags = m_dwFlags==0 ? [0x851938]|1 : m_dwFlags|[0x851934] (the exe
# reads .data dwords 0x100/0x80 == ours' CVIDCELL_FXPREP_CLEARFILL/
# COPYFROMBACK, so both sides land on 0x101 / dwFlags|0x80);
# FXPrep 0x5ce130, FXLock 0x5ce1f0 gate; then either plain FXRender
# 0x5ce280 or the palette arm (m_bPalette at this+0x32a):
# [this+0x310]->Demand 0x77ec60, GetColorCount 0x77ecc0(word .data
# global, low word 0), GetColorTable 0x77ece0, CVidCell::SetPalette
# 0x7ae2b0, FXRender, Release 0x77f190 (Ghidra names it
# CResBitmap_DecrementDemands; ours' src calls CResBitmap::Release);
# FXRenderClippingPolys 0x5ce350(ptPos.x, ptPos.y, 0, &ptRef,
# &rBounds, 0, flags), FXUnlock 0x5ce930(flags, 0, &{0,0}),
# FXBltFrom 0x5ce0a0(a3, &rFx, ptPos.x, ptPos.y, ptRef.x, ptRef.y,
# flags).  ret 0xc.
#
# Differences vs the CProjectileShaft::Render donor (c534dd0, 7/7
# EQUAL): no GetNumberSequences/SequenceSet sequence loop and no
# nAreaY clamp (so a negative m_pos.y only reaches the rect math);
# the palette arm is new.  The pVidMode==0 UtilAssert arm is excluded
# as a set per the project-wide UTIL_ASSERT policy (ours terminates
# under the emulator); no set passes a null pVidMode.
#
# Stub arities: exe calls GetColorCount/GetColorTable with 1 stack
# arg each (pop 4) and SetPalette with 1 (pop 4); ours' overloads are
# GetColorCount()/GetColorTable() 0-arg and SetPalette(table, count,
# TYPE_RESOURCE) 3-arg (pop 0xc).  Arity-mismatched pairs are
# inline_ok on both sides (per-side pops); Demand and Release match
# 0-arg both sides and stay recorded.  SetRect/IntersectRect/
# IsRectEmpty: exe calls them through the IAT, ours inlines the same
# min/max arithmetic - the orig-only IAT stubs write/return exactly
# what the real APIs return over this set's fixture.  Ours' epilogue
# calls __security_check_cookie 0x40c6e9 (inline-ok, ours-only).
# This is the second Render of this shape cloned from c534dd0.
CASE = {
    'name': 'CProjectile84E940::Render',
    'short': 'CProjectile84E940::Render',
    'exe': 0x535A40,
    'ours': '?Render@CProjectile84E940@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E940',
    'this_size': 0x334,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gho_orig': 0x470D80,
        'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
        'itv_orig': 0x553C00,
        'itv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'gccp_orig': 0x7AD520,
        'gccp_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'gcfs_orig': 0x7AD800,
        'gcfs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'fxprep_orig': 0x5CE130,
        'fxprep_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxlock_orig': 0x5CE1F0,
        'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxrend_orig': 0x5CE280,
        'fxrend_ours': ('map', '?FXRender@CInfinity@@QAEHPAVCVidCell@@HHIH@Z'),
        'fxrcp_orig': 0x5CE350,
        'fxrcp_ours': ('map', '?FXRenderClippingPolys@CInfinity@@QAEHHHHABVCPoint@@ABVCRect@@EI@Z'),
        'fxunl_orig': 0x5CE930,
        'fxunl_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxbft_orig': 0x5CE0A0,
        'fxbft_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
        'demand_orig': 0x77EC60,
        'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),
        'rel_orig': 0x77F190,
        'rel_ours': ('map', '?Release@CResBitmap@@QAEHXZ'),
        'gccnt_orig': 0x77ECC0,
        'gccnt_ours': ('map', '?GetColorCount@CResBitmap@@QAEHXZ'),
        'gctab_orig': 0x77ECE0,
        'gctab_ours': ('map', '?GetColorTable@CResBitmap@@QAEPAURGBQUAD@@XZ'),
        'setpal_orig': 0x7AE2B0,
        'setpal_ours': ('map', '?SetPalette@CVidCell@@QAEXPAURGBQUAD@@HG@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

# rView the fixture computes on both sides (nCurrentX 20 + viewport
# {20,30,220,190} spans); m_posZ 10; used by the exe-only rect-API stubs.
_VIEW = (20, 30, 220, 190)
_POSZ = 10


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    area = blk_alloc(0x900)
    vidmode = blk_alloc(0x40)
    a3blk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('area', area, 0x900, 'ref'),
                 ('vidmode', vidmode, 0x40, 'ref'),
                 ('a3', a3blk, 4, 'val')])
    m.set_arg('a3', 0, p('<I', inp['a3']))

    # CGameArea / CInfinity fixture - identical VALUES, per-side offsets
    # (same policy as the donor: exe frozen listing literals, ours LIVE
    # from the build PDB).  No nAreaY seed: this Render has no clamp.
    if side == 'orig':
        for off, v in ((0x55c, 20), (0x560, 30), (0x514, 20), (0x51c, 220),
                       (0x518, 30), (0x520, 190)):
            m.set_arg('area', off, p('<I', v))
        m.set_arg('area', 0x866, p('<H', 100))   # m_visibility width word
        o = dict(mparea=0xea, px=6, py=0xa, lt=0x1a, pz=0xe,
                 dwf=0x326, bp=0x32a, tr=0x32b, pres=0x310)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        inf = ga['m_cInfinity'][0]
        cvm = layout.our_offsets(pdb, 'CVisibilityMap')
        spr = None
        for cls in ('CProjectile84E940', 'CProjectile'):
            try:
                spr = layout.our_offsets(pdb, cls)
                if 'm_pArea' in spr and 'm_dwFlags' in spr:
                    break
            except Exception:
                spr = None
        for off, v in ((inf + 0x50, 220), (inf + 0x94, 30), (inf + 0x48, 20),
                       (inf + 0x90, 20), (inf + 0x4c, 30), (inf + 0x54, 190)):
            m.set_arg('area', off, p('<I', v))
        # m_visibility.m_nWidth (the PointToTile width word)
        m.set_arg('area', ga['m_visibility'][0] + cvm['m_nWidth'][0],
                  p('<H', 100))
        pal = spr['m_palette'][0] if 'm_palette' in spr else None
        if pal is None:
            pal = layout.our_offsets(pdb, 'CProjectile')['m_palette'][0]
        cvp = layout.our_offsets(pdb, 'CVidPalette')
        pres = None
        for nm in ('m_pPalette', 'pRes', 'm_pRes'):
            if nm in cvp:
                pres = pal + cvp[nm][0]
                break
        o = dict(mparea=spr['m_pArea'][0], px=spr['m_pos'][0],
                 py=spr['m_pos'][0] + 4, lt=spr['m_listType'][0],
                 pz=spr['m_posZ'][0], dwf=spr['m_dwFlags'][0],
                 bp=spr['m_bPalette'][0], tr=spr['m_nTransValue'][0],
                 pres=pres)
    m.set_this(o['mparea'], p('<I', area))       # m_pArea
    m.set_this(o['px'], p('<ii', inp['mx'], inp['my']))   # m_pos
    m.set_this(o['lt'], p('<B', 3))              # m_listType
    m.set_this(o['pz'], p('<i', _POSZ))          # m_posZ
    m.set_this(o['dwf'], p('<I', inp['dwf']))    # m_dwFlags
    m.set_this(o['bp'], p('<B', inp['bp']))      # m_bPalette
    m.set_this(o['tr'], p('<B', inp['tr']))      # m_nTransValue
    m.set_this(o['pres'], p('<I', 0x11223344))   # m_palette pRes (stubbed)

    # NOTE machine.py _apply_stub: plain stubs read ret/writes from
    # spec['default'], NOT from top-level keys.
    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gho_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': inp['height']}})
    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['itv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['itv']}})
    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['gccp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0,
                            'writes': [(0, [inp['refx'], inp['refy']])]}})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['gcfs_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0,
                            'writes': [(0, [inp['cx'], inp['cy']])]}})
    m.add_stub({'name': 'CInfinity::FXPrep', 'kind': 'code',
                'addr': addrs['fxprep_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14,
                'arg_masks': [0, None, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::FXLock', 'kind': 'code',
                'addr': addrs['fxlock_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': inp['fxlock']}})
    m.add_stub({'name': 'CInfinity::FXRender', 'kind': 'code',
                'addr': addrs['fxrend_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14,
                'arg_masks': [0, 0, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::FXRenderClippingPolys', 'kind': 'code',
                'addr': addrs['fxrcp_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1c,
                'arg_masks': [0] + [None] * 7,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::FXUnlock', 'kind': 'code',
                'addr': addrs['fxunl_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xc,
                'arg_masks': [0] + [None] * 3,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::FXBltFrom', 'kind': 'code',
                'addr': addrs['fxbft_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1c,
                'arg_masks': [0] + [None] * 7,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CResBitmap::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CResBitmap::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    # Arity-mismatched pairs: exe pushes 1 stack arg for
    # GetColorCount/GetColorTable/SetPalette, ours pushes 0/0/3 - keep
    # inline_ok on both sides so the records stay comparable; the
    # values that flow through them (count, table ptr) come from the
    # recorded Demand stub's fixture and are re-checked via FXRender's
    # compared args.
    m.add_stub({'name': 'CResBitmap::GetColorCount', 'kind': 'code',
                'addr': addrs['gccnt_' + side], 'conv': 'thiscall',
                'nargs': 1 if side == 'orig' else 0,
                'pop': 4 if side == 'orig' else 0,
                'arg_masks': [0, None], 'inline_ok': True,
                'default': {'ret': 16}})
    m.add_stub({'name': 'CResBitmap::GetColorTable', 'kind': 'code',
                'addr': addrs['gctab_' + side], 'conv': 'thiscall',
                'nargs': 1 if side == 'orig' else 0,
                'pop': 4 if side == 'orig' else 0,
                'arg_masks': [0, None], 'inline_ok': True,
                'default': {'ret': 0x11220010}})
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['setpal_' + side], 'conv': 'thiscall',
                'nargs': 1 if side == 'orig' else 3,
                'pop': 4 if side == 'orig' else 0xc,
                'arg_masks': [0] + [None] * 3, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'orig':
        # The three rect APIs the exe calls through the IAT and ours
        # inlines: each stub returns/writes exactly what the real API
        # returns over this set's fixture (same arithmetic ours' inline
        # cmovs perform).  ptPos.y folded as (my + height) - m_posZ.
        py = inp['my'] + inp['height']
        bnd = (inp['mx'] - inp['refx'], _POSZ - inp['refy'] + py,
               inp['cx'] + inp['mx'] - inp['refx'],
               inp['cy'] + _POSZ - inp['refy'] + py)
        il = max(bnd[0], _VIEW[0])
        it = max(bnd[1], _VIEW[1])
        ir = min(bnd[2], _VIEW[2])
        ib = min(bnd[3], _VIEW[3])
        empty = ir <= il or ib <= it
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': 0x8474CC,
                    'conv': 'cdecl', 'nargs': 5, 'pop': 0x14,
                    'action': 'write_args', 'ret': 1, 'inline_ok': True})
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat', 'addr': 0x8474D0,
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0xc, 'inline_ok': True,
                    'default': {'writes': [(0, [il, it, ir, ib])],
                                'ret': 0 if empty else 1}})
        m.add_stub({'name': 'IsRectEmpty', 'kind': 'iat', 'addr': 0x8474C0,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 1 if empty else 0}})
    else:
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': addrs['secchk_ours'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'inline_ok': True})
    return m


SETS = {
    'A-not-visible': dict(mx=50, my=80, height=0, itv=0, fxlock=1,
                          dwf=0, bp=0, tr=0xCD, refx=8, refy=6,
                          cx=64, cy=48, a3=0x2A),
    'B-empty-rect': dict(mx=500, my=200, height=0, itv=1, fxlock=1,
                         dwf=0, bp=0, tr=0xCD, refx=8, refy=6,
                         cx=64, cy=48, a3=0x2A),
    'C-fxlock-fails': dict(mx=50, my=80, height=0, itv=1, fxlock=0,
                           dwf=0x2000, bp=0, tr=0xCD, refx=8, refy=6,
                           cx=64, cy=48, a3=0x2A),
    'D-zero-flags-opaque': dict(mx=50, my=80, height=0, itv=1, fxlock=1,
                                dwf=0, bp=0, tr=0xCD, refx=8, refy=6,
                                cx=64, cy=48, a3=0x2A),
    'E-nonzero-flags-opaque': dict(mx=50, my=80, height=0, itv=1, fxlock=1,
                                   dwf=0x2000, bp=0, tr=0xCD, refx=8, refy=6,
                                   cx=64, cy=48, a3=0x2A),
    'F-palette-path': dict(mx=50, my=80, height=0, itv=1, fxlock=1,
                           dwf=0x2000, bp=1, tr=0x9B, refx=8, refy=6,
                           cx=64, cy=48, a3=0x31),
    'G-negative-y-full': dict(mx=100, my=-100, height=145, itv=1, fxlock=1,
                              dwf=0x2000, bp=0, tr=0xCD, refx=90, refy=50,
                              cx=64, cy=48, a3=0x2A),
}
