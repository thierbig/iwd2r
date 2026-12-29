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
# Second read (2026-12-29), whole listing 0x535a40-0x535d1f against
# src/CProjectile84E940.cpp:93: same, no src change.  What the first
# case could not see, and what decides it now:
# - every call records its receiver as a MEMBER NAME (area,
#   area.m_visibility, area.m_cInfinity, this.m_pos, this.m_animation),
#   every CRect / CPoint reference argument as its CONTENT and every
#   int argument as a value (flags, a3, trans, the tile index, FALSE).
# - rView {nCurrentX, nCurrentY, rViewPort.right - left + nCurrentX,
#   bottom - top + nCurrentY} (0x535acd-0x535b01): the view fields are
#   seeded with DISTINCT values (5, 7, {20, 30, 220, 190} -> rView
#   {5, 7, 205, 167}).  The first read had nCurrentX == rViewPort.left
#   and nCurrentY == rViewPort.top, so a read of the wrong member
#   could not show.
# - SetRect/IntersectRect/IsRectEmpty: the exe calls them through the
#   IAT, ours inlines the arithmetic.  The orig-only IAT stubs are the
#   real API over the memory the exe passes (dst = max/min of both
#   sources, zeroed + FALSE when empty; no width or height IS empty),
#   so each side intersects ITS OWN rBounds with ITS OWN rView.  (The
#   first case computed the answer from the fixture: nothing read the
#   exe's rView.)  Sets H-O: a ONE-PIXEL rBounds on each side of each
#   rView edge (inside at 5,7 and 204,166; out at 205, 167, 4, 6), the
#   same far corner from negative inputs, and the palette arm on the
#   view's top-left pixel.
# - exe flips that turn a set DIFF: 0x535ae7 sub->add (J, right edge),
#   0x535acd nCurrentX from rViewPort.left (H), 0x535ad7 nCurrentY
#   from rViewPort.top (H), 0x535aef bottom from rViewPort.top (I),
#   0x535afa nop (K, bottom edge), 0x535b6e sub->add (G, rBounds.left),
#   0x535cf0 ptRef.x := ptPos.x in FXBltFrom (E, content only).
# The palette arm's stubs all compare their arguments: Demand,
# GetColorCount, GetColorTable and Release their receiver (the same
# planted bitmap on both sides), SetPalette(table, count, type) all of
# them, with its receiver this+0x192.  Ours' epilogue calls
# __security_check_cookie 0x40c6e9 (inline-ok, ours-only).
# Not tested: the pVidMode == NULL assert arm (0x535a51/0x535a67); the
# bodies of the callees (IsTileVisible, GetHeightOffset, the FX* and
# palette functions); our PointToTile runs for real against the tile
# index the exe inlines.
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

# The CInfinity view fields are seeded with DISTINCT values (nCurrentX 5,
# nCurrentY 7, rViewPort {20,30,220,190} -> rView {5,7,205,167}): the first
# read had nCurrentX == rViewPort.left and nCurrentY == rViewPort.top, so a
# left/top read from the wrong member could not show.  m_posZ 10.
_POSZ = 10
_CUR = (5, 7)
_RVP = (20, 30, 220, 190)


def _probe(x, y, **kw):
    # A one-pixel rBounds whose top-left corner is (x, y): mx - refx = x
    # and my + height - refy - m_posZ = y.
    d = dict(mx=x, my=y + _POSZ, height=0, itv=1, fxlock=1, dwf=0x100,
             bp=0, tr=0xCD, refx=0, refy=0, cx=1, cy=1, a3=0x11)
    d.update(kw)
    return d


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
    # 0x514/0x518/0x51c/0x520 = m_cInfinity 0x4cc + rViewPort
    # {left,top,right,bottom} (0x535ae1/0x535af2/0x535ae4/0x535aef),
    # 0x55c/0x560 = + nCurrentX/nCurrentY (0x535acd/0x535ad7).
    if side == 'orig':
        for off, v in ((0x55c, _CUR[0]), (0x560, _CUR[1]), (0x514, _RVP[0]),
                       (0x518, _RVP[1]), (0x51c, _RVP[2]), (0x520, _RVP[3])):
            m.set_arg('area', off, p('<i', v))
        m.set_arg('area', 0x866, p('<H', 100))   # m_visibility width word
        o = dict(mparea=0xea, px=6, py=0xa, lt=0x1a, pz=0xe,
                 dwf=0x326, bp=0x32a, tr=0x32b, pres=0x310)
        vis_off, inf_off, anim_off = 0x860, 0x4cc, 0x192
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
        cin = layout.our_offsets(pdb, 'CInfinity')
        rvp = cin['rViewPort'][0]
        for off, v in ((inf + cin['nCurrentX'][0], _CUR[0]),
                       (inf + cin['nCurrentY'][0], _CUR[1]),
                       (inf + rvp, _RVP[0]), (inf + rvp + 4, _RVP[1]),
                       (inf + rvp + 8, _RVP[2]), (inf + rvp + 12, _RVP[3])):
            m.set_arg('area', off, p('<i', v))
        # m_visibility.m_nWidth (the PointToTile width word)
        m.set_arg('area', ga['m_visibility'][0] + cvm['m_nWidth'][0],
                  p('<H', 100))
        pal = spr['m_palette'][0] if 'm_palette' in spr else None
        if pal is None:
            pal = layout.our_offsets(pdb, 'CProjectile')['m_palette'][0]
        pres = pal + layout.our_offsets(pdb, 'CVidBitmap')['pRes'][0]
        vis_off, inf_off, anim_off = (ga['m_visibility'][0], inf,
                                      spr['m_animation'][0])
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

    # Second read: every receiver and every reference argument of the
    # area / animation / infinity calls is compared.  The receivers are
    # member addresses (per-side offsets), so a wrong member is a
    # '!addr' token; the CRect / CPoint references are stack temps of
    # each side's own frame, so their CONTENT is recorded ('S->').
    members = {'area': area,
               'area.m_visibility': area + vis_off,
               'area.m_cInfinity': area + inf_off,
               'this.m_pos': this + o['px'],
               'this.m_animation': this + anim_off}

    def lane(ret, plan):
        def action(mm, raw):
            out = []
            for a, kind in zip(raw, plan):
                if kind == 'i':
                    out.append('0x%08x' % (a & 0xFFFFFFFF))
                elif isinstance(kind, int):
                    out.append('S->' + ','.join(
                        '%08x' % struct.unpack('<I', mm.uc.mem_read(a + 4 * k, 4))[0]
                        for k in range(kind)))
                else:
                    hit = [k for k, v in members.items() if v == a]
                    out.append(hit[0] if hit else '!%08x' % a)
            return ret, out
        return action

    # NOTE machine.py _apply_stub: plain stubs read ret/writes from
    # spec['default'], NOT from top-level keys.
    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gho_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'action': lane(inp['height'], ['area', 'this.m_pos', 'i'])})
    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['itv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'action': lane(inp['itv'], ['area.m_visibility', 'i'])})
    for name, key, vals in (('GetCurrentCenterPoint', 'gccp', [inp['refx'], inp['refy']]),
                            ('GetCurrentFrameSize', 'gcfs', [inp['cx'], inp['cy']])):
        m.add_stub({'name': 'CVidCell::' + name, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [None, 0, None],
                    'default': {'ret': 0, 'writes': [(0, vals)]}})
    for name, key, nargs, pop, ret, plan in (
            ('FXPrep', 'fxprep', 5, 0x14, 0, ['area.m_cInfinity', 4, 'i', 'i', 2, 2]),
            ('FXLock', 'fxlock', 2, 8, inp['fxlock'], ['area.m_cInfinity', 2, 'i']),
            ('FXRender', 'fxrend', 5, 0x14, 0,
             ['area.m_cInfinity', 'this.m_animation', 'i', 'i', 'i', 'i']),
            ('FXRenderClippingPolys', 'fxrcp', 7, 0x1c, 0,
             ['area.m_cInfinity', 'i', 'i', 'i', 2, 4, 'i', 'i']),
            ('FXUnlock', 'fxunl', 3, 0xc, 0, ['area.m_cInfinity', 'i', 'i', 2]),
            ('FXBltFrom', 'fxbft', 7, 0x1c, 0,
             ['area.m_cInfinity', 'i', 4, 'i', 'i', 'i', 'i', 'i'])):
        m.add_stub({'name': 'CInfinity::' + name, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': nargs, 'pop': pop, 'action': lane(ret, plan)})
    m.add_stub({'name': 'CResBitmap::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CResBitmap::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    # SetPalette(table, count, type) is the only one of the three with
    # stack arguments: the exe pushes them early, between the two getters
    # (type 0x535C56, count 0x535C63, table 0x535C69).
    m.add_stub({'name': 'CResBitmap::GetColorCount', 'kind': 'code',
                'addr': addrs['gccnt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 16}})
    m.add_stub({'name': 'CResBitmap::GetColorTable', 'kind': 'code',
                'addr': addrs['gctab_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0x11220010}})
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['setpal_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xc, 'arg_masks': [None] * 4,
                'default': {'ret': 0}})
    if side == 'orig':
        # The three rect APIs the exe calls through the IAT and ours
        # inlines: real API semantics over the memory the exe passes
        # (dst = max/min of the two sources, zeroed + FALSE when empty; a
        # rect with no width or height IS empty), so each side intersects
        # ITS OWN rBounds with ITS OWN rView.  (The first read computed
        # the answer here from the fixture: the exe's rView fields were
        # never read by anything.)  One-sided calls, inline-ok.
        def put_rect(mm, a, r):
            for k, v in enumerate(r):
                mm.uc.mem_write(a + 4 * k, p('<I', v & 0xFFFFFFFF))
                mm._rec_write(a + 4 * k, 4, v)

        def intersect(mm, raw):
            r1 = struct.unpack('<4i', mm.uc.mem_read(raw[1], 16))
            r2 = struct.unpack('<4i', mm.uc.mem_read(raw[2], 16))
            il, it = max(r1[0], r2[0]), max(r1[1], r2[1])
            ir, ib = min(r1[2], r2[2]), min(r1[3], r2[3])
            hit = ir > il and ib > it
            put_rect(mm, raw[0], [il, it, ir, ib] if hit else [0, 0, 0, 0])
            return (1 if hit else 0), None      # None: one-sided, inline-ok

        def is_empty(mm, raw):
            l, t, r, b = struct.unpack('<4i', mm.uc.mem_read(raw[0], 16))
            return (1 if r <= l or b <= t else 0), None

        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': 0x8474CC,
                    'conv': 'cdecl', 'nargs': 5, 'pop': 0x14,
                    'action': 'write_args', 'ret': 1, 'inline_ok': True})
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat', 'addr': 0x8474D0,
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0xc,
                    'inline_ok': True, 'action': intersect,
                    'arg_dwords': {0: [0, 4, 8, 12], 1: [0, 4, 8, 12],
                                   2: [0, 4, 8, 12]}})
        m.add_stub({'name': 'IsRectEmpty', 'kind': 'iat', 'addr': 0x8474C0,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'action': is_empty,
                    'arg_dwords': {0: [0, 4, 8, 12]}})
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
    # rView {5,7,205,167} probes: a ONE-PIXEL rBounds with its top-left
    # corner on (x, y) - visible iff left <= x < right and top <= y <
    # bottom, so each edge is pinned from both sides by one set inside
    # and one on the far side of it.
    'H-view-tl-inside': _probe(5, 7),
    'I-view-br-inside': _probe(204, 166),
    'J-view-right-out': _probe(205, 20),
    'K-view-bottom-out': _probe(100, 167),
    'L-view-left-out': _probe(4, 7),
    'M-view-top-out': _probe(100, 6),
    'N-view-br-neg-inputs': _probe(204, 166, mx=-100, refx=-304,
                                   my=-200, height=376),
    'O-view-tl-palette': _probe(5, 7, bp=1, tr=0x9B, a3=0x31),
    # a frame with no width or height: rBounds is a point, and
    # IsRectEmpty (right <= left) sends it home before FXPrep
    'P-zero-frame-empty': _probe(100, 50, cx=0, cy=0),
}
