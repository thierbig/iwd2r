"""0x57B780 IcewindCProjectileScorcher::Render(pArea, pVidMode, nSurface)
(thiscall) -- draws the flame trail: m_nSegments copies of the animation
frame walking away from the projectile position (imported from
Deoroot/iwd2-re; ours src/CProjectile.cpp).

Exe 0x57B780: asserts pVidMode != NULL (CUtil::UtilAssert 207, never taken
here).  pInfinity = m_pArea->GetInfinity() -- the exe INLINES it
(`mov 0xea(%esi),%edi` m_pArea, `lea 0x4cc(%edi)` m_cInfinity, 0x57B7BC-C2);
ours calls the real CGameArea::GetInfinity() 0x453080, which returns
&m_cInfinity -- the same blob both sides.  Blit flags 0x200, |MIRROR_FX when
field_1DA > DIR_N (exe reads the .rdata compass at 0x85bb3c: DIR_W=4
@0x85bb3a, DIR_N=8 @0x85bb3c, DIR_E=12 @0x85bb3e), |MIRROR_FX_UPDOWN when
DIR_W < field_1DA < DIR_E.  Viewport from nCurrentX/Y + rViewPort; first
point from m_pos - m_posZ + GetHeightOffset(m_pos, m_listType); reference +
frame size from the m_animation CVidCell (direct calls 0x7AD520/0x7AD800,
stubbed: their 'writes' action fills the caller's reference/frame locals,
whose contents then flow into the FX calls).  Per segment: visibility-map
skip (16-bit tile math against m_visibility.m_nWidth -- exe sub-object at
area+0x860, m_nWidth at area+0x866; ours from the PDB), mirrored gcBounds
selects, viewport reject, then the FX chain FXPrep/FXLock/FXRender/
FXRenderClippingPolys/FXUnlock/FXBltFrom (all stubbed at their real
addresses both sides; the observed-calls lane is the comparison surface),
then the step walk (m_deltaX/m_posExactX, m_deltaY/m_posExactY with the 3/4
pre-scale) and the deltaZ drift (signed clamp up, unsigned-negate clamp
down).

Comparison surface: all ten callees are 'code' stubs at each side's real
address, so the lane compares call ORDER and every by-value argument per
segment -- the mirror flags in dwFlags, nSurface, the walked point
coordinates (FXRender nRefPointX/Y, FXRenderClippingPolys nPosX/Y,
FXBltFrom x/y/nRefPointX/Y) and GetHeightOffset's listType -- while rect /
point REFERENCES collapse to the 'STACK*' token (frame layouts differ by
design; their contents reach the lane only through the CVidCell getters'
planted writes and the by-value copies the exe makes of them).  IsTileVisible
and FXLock rets are control-flow-driving and ARE flipped by S5 / S6.
returns 'void'.

USER32 (added for the sets of c581520.py, which drive the twin 0x581520 with
this fixture): the exe calls SetRect / IntersectRect / IsRectEmpty through
IAT slots 0x8474CC/D0/C0, ours expands them inline, so they are single-side
inline_ok stubs on the exe only.  A set feeds IsRectEmpty the answer its
geometry gives: 'ire' for every call (default 0 = not empty) or 'ire_seq',
one 0/1 per call; IntersectRect answers the opposite.  Nothing compares
ours' inline rect code against USER32 itself.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'IcewindCProjectileScorcher::Render',
    'short': 'Scorcher::Render',
    'exe': 0x57B780,
    'ours': ('map', '?Render@IcewindCProjectileScorcher@@'
                    'UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileScorcher',
    'this_size': 0x2D6,
    'members': ('m_pos', 'm_posZ', 'm_listType', 'field_1DA', 'm_deltaX',
                'm_deltaY', 'm_posExactX', 'm_posExactY', 'm_deltaZ',
                'm_nSegments', 'm_animation', 'm_pArea'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'gho_orig': 0x470D80,
        'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
        'gcc_orig': 0x7AD520,
        'gcc_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'gfs_orig': 0x7AD800,
        'gfs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'itv_orig': 0x553C00,
        'itv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'fxp_orig': 0x5CE130,
        'fxp_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxl_orig': 0x5CE1F0,
        'fxl_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxr_orig': 0x5CE280,
        'fxr_ours': ('map', '?FXRender@CInfinity@@QAEHPAVCVidCell@@HHIH@Z'),
        'fxc_orig': 0x5CE350,
        'fxc_ours': ('map', '?FXRenderClippingPolys@CInfinity@@'
                            'QAEHHHHABVCPoint@@ABVCRect@@EI@Z'),
        'fxu_orig': 0x5CE930,
        'fxu_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxb_orig': 0x5CE0A0,
        'fxb_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
    },
    'returns': 'void',
}

# exe pins (docs/evidence/57B780.md + disasm 0x57B7BC-0x57B8EE).  Ours
# resolves the same four anchors from the build PDB; the exe and our header
# agree on all of them (CGameArea.h:298/300, CInfinity.h:248/260-261,
# CVisibility.h:97), but the ours side is never taken from these numbers.
EXE_INFINITY = 0x4CC      # lea 0x4cc(%edi)      CGameArea::m_cInfinity
EXE_RVIEWPORT = 0x48      # CInfinity::rViewPort left/top/right/bottom
EXE_NCUR = 0x90           # CInfinity::nCurrentX / +4 nCurrentY
EXE_VISIBILITY = 0x860    # lea 0x860(%edi)      CGameArea::m_visibility
EXE_NWIDTH = 0x866        # imul 0x866(%edi),%bp m_visibility.m_nWidth

AREA_SZ = 0x1000


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    p = struct.pack
    # fixed-size blobs first so both sides share every block address; the
    # this blob (whose size tracks each side's own layout) comes last.
    area = blk_alloc(AREA_SZ)
    viscell = blk_alloc(0x10)          # m_animation: never dereferenced
    cells = [blk_alloc(4) for _ in range(3)]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('pArea', cells[0], 4, 'val'),
        ('pVidMode', cells[1], 4, 'val'),
        ('nSurface', cells[2], 4, 'val'),
    ])
    off = ctx['off'][side]

    if side == 'orig':
        inf, rv = EXE_INFINITY, EXE_RVIEWPORT
        ncx, visv, nwv = EXE_NCUR, EXE_VISIBILITY, EXE_NWIDTH
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        ci = layout.our_offsets(pdb, 'CInfinity')
        cv = layout.our_offsets(pdb, 'CVisibilityMap')
        inf = ga['m_cInfinity'][0]
        rv = ci['rViewPort'][0]
        ncx = ci['nCurrentX'][0]
        visv = ga['m_visibility'][0]
        nwv = visv + cv['m_nWidth'][0]

    m.uc.mem_write(area + inf + ncx, p('<i', inp['ncx']))
    m.uc.mem_write(area + inf + ncx + 4, p('<i', inp['ncy']))
    m.uc.mem_write(area + inf + rv,
                   p('<iiii', inp['vl'], inp['vt'], inp['vr'], inp['vb']))
    m.uc.mem_write(area + nwv, p('<h', inp.get('nw', 32)))

    m.uc.mem_write(cells[0], p('<I', area))      # pArea
    m.uc.mem_write(cells[1], p('<I', 0x80000))   # pVidMode: non-NULL
    m.uc.mem_write(cells[2], p('<i', inp['nsf']))

    m.set_this(off['m_pArea'], p('<I', area))
    m.set_this(off['m_animation'], p('<I', viscell))
    m.set_this(off['m_pos'], p('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], p('<i', inp['pz']))
    m.set_this(off['m_listType'], p('<B', inp.get('lt', 1)))
    m.set_this(off['field_1DA'], p('<H', inp['dir']))
    m.set_this(off['m_deltaX'], p('<i', inp['dx']))
    m.set_this(off['m_deltaY'], p('<i', inp['dy']))
    m.set_this(off['m_posExactX'], p('<i', inp['ex']))
    m.set_this(off['m_posExactY'], p('<i', inp['ey']))
    m.set_this(off['m_deltaZ'], p('<i', inp['dz']))
    m.set_this(off['m_nSegments'], p('<B', inp['seg']))

    def stub(name, addr, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': addr, 'conv': 'thiscall',
                'nargs': nargs, 'pop': pop}
        spec.update(kw)
        if 'default' not in spec and 'rets' not in spec:
            spec['default'] = {'ret': 0}
        m.add_stub(spec)

    stub('CGameArea::GetHeightOffset', addrs['gho_' + side], 2, 8,
         default={'ret': inp['gho']})
    stub('CVidCell::GetCurrentCenterPoint', addrs['gcc_' + side], 2, 8,
         default={'writes': [(0, [inp['rx'], inp['ry']])], 'ret': 1})
    stub('CVidCell::GetCurrentFrameSize', addrs['gfs_' + side], 2, 8,
         default={'writes': [(0, [inp['fw'], inp['fh']])], 'ret': 1})
    stub('CVisibilityMap::IsTileVisible', addrs['itv_' + side], 1, 4,
         default={'ret': inp['itv']})
    stub('CInfinity::FXPrep', addrs['fxp_' + side], 5, 20)
    stub('CInfinity::FXLock', addrs['fxl_' + side], 2, 8,
         default={'ret': inp['fxl']})
    stub('CInfinity::FXRender', addrs['fxr_' + side], 5, 20)
    stub('CInfinity::FXRenderClippingPolys', addrs['fxc_' + side], 7, 28)
    stub('CInfinity::FXUnlock', addrs['fxu_' + side], 3, 12)
    stub('CInfinity::FXBltFrom', addrs['fxb_' + side], 7, 28)
    if side == 'orig':
        # The exe routes three RECT helpers through USER32 IAT slots
        # 0x8474CC/C0/D0 (call *0x8474cc SetRect at 0x57B897, *0x8474d0
        # IntersectRect at 0x57B994, *0x8474c0 IsRectEmpty at 0x57B9C5);
        # ours expands them inline (compat MFC shims), so these are
        # single-side iat stubs marked inline_ok.  The stubs cannot read the
        # RECT, so a set tells them the answer USER32::IsRectEmpty gives for
        # its geometry -- 'ire' for every call (0 = non-empty, the default:
        # the base viewport is sized so every walked point intersects it), or
        # 'ire_seq', one 0/1 per call in call order (a trail that leaves the
        # viewport midway); IntersectRect answers the opposite.  Ours' inline
        # check must arrive at the same answer from the rects alone.
        seq = inp.get('ire_seq')
        empty = {'default': {'ret': inp.get('ire', 0)}}
        cross = {'default': {'ret': 0 if inp.get('ire') else 1}}
        if seq is not None:
            empty = {'rets': list(seq)}
            cross = {'rets': [0 if v else 1 for v in seq]}
        m.add_stub({'name': 'USER32::SetRect', 'kind': 'iat',
                    'addr': 0x8474CC, 'conv': 'stdcall', 'nargs': 5,
                    'pop': 20, 'inline_ok': True, 'default': {'ret': 1}})
        m.add_stub(dict({'name': 'USER32::IntersectRect', 'kind': 'iat',
                         'addr': 0x8474D0, 'conv': 'stdcall', 'nargs': 3,
                         'pop': 12, 'inline_ok': True}, **cross))
        m.add_stub(dict({'name': 'USER32::IsRectEmpty', 'kind': 'iat',
                         'addr': 0x8474C0, 'conv': 'stdcall', 'nargs': 1,
                         'pop': 4, 'inline_ok': True}, **empty))
    return m


def _s(**kw):
    base = dict(px=600, py=700, pz=5, lt=1, dir=9, dx=-15, dy=-25,
                ex=900, ey=1400, dz=40, seg=3, nsf=0, gho=7, itv=1, fxl=1,
                ncx=0, ncy=0, vl=0, vt=0, vr=2000, vb=2000,
                rx=30, ry=40, fw=50, fh=60)
    base.update(kw)
    return base


SETS = {
    'S1-both-mirrors-3seg': _s(),
    'S2-no-mirror-negdz': _s(dir=3, seg=1, dz=-30, gho=-5, nsf=2),
    'S3-updown-only': _s(dir=6, seg=2, dz=0, gho=0),
    'S4-mirrorfx-only': _s(dir=12, seg=1, nsf=3),
    'S5-invisible-skip': _s(itv=0, seg=2),
    'S6-fxlock-fails': _s(fxl=0, seg=2),
    'S7-zero-segments': _s(seg=0),
    'S8-dir-w-edge': _s(dir=4, seg=2, dz=-1, nw=17),
}
