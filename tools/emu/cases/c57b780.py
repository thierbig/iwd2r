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
FXBltFrom x/y/nRefPointX/Y) and GetHeightOffset's listType and m_pos.  The
rect / point REFERENCES themselves are 'STACK*' tokens (frame layouts
differ by design); since task 259 the stubs also record their CONTENT on
both sides (arg_dwords), see below.  IsTileVisible and FXLock rets are
control-flow-driving and ARE flipped by S5 / S6; IsRectEmpty's answer is
now flipped by the geometry (S10-S13 empty against S1 / S14).

USER32: the exe calls SetRect / IntersectRect / IsRectEmpty through IAT
slots 0x8474CC/D0/C0, ours expands them inline, so they are single-side
inline_ok stubs on the exe only.  Since task 259 the three are MODELLED over
the emulated rects with USER32's semantics -- SetRect stores its four
edges, IntersectRect stores the intersection (all zeros when there is none)
and returns 0 for an empty one (empty = left >= right or top >= bottom, so
two rects that only touch do not intersect), IsRectEmpty answers from the
rect it is handed -- so the exe's loop takes the "outside the viewport"
arm from its own geometry, exactly like ours' inline code; before, SetRect
stored nothing (the exe's bounds stayed 0,0,0,0 while ours' were 0,0,cx,cy)
and IsRectEmpty answered whatever the set fed it, which for the eight old
sets was always "not empty" -- that arm 0x57B9CD was never taken.  The
fixture of c581520.py (the twin) still FEEDS the answer with 'ire' /
'ire_seq' (one 0/1 per IsRectEmpty call in call order, IntersectRect the
opposite); a fed answer wins over the model.

Second read (task 259), listing 0x57B780-0x57BB46 against
src/CProjectile.cpp:5290-5358: same, store for store, call for call.  The
two `continue`s jump to 0x57BB20, PAST the walk (0x57BA87-0x57BB1E): an
invisible tile or an empty intersection leaves the point where it was,
as ours; a failed FXLock falls into the walk.  Constants read from the
image all match ours: SQUARE_SIZEX / SQUARE_SIZEY 32 / 32 (0x84EDD6 / D7),
EXACT_SCALE 10 (0x85EB66), DIR_W / DIR_N / DIR_E 4 / 8 / 12 (0x85BB3A /
3C / 3E), FXPREP_COPYFROMBACK 0x80, MIRROR_FX 0x10, MIRROR_FX_UPDOWN 0x20
(0x851934 / 3C / 40).  The rect / point arguments of the FX chain are now
recorded by CONTENT on both sides (arg_dwords behind the reference):
bounds, point, reference and gcBounds as four / two signed dwords.
Sets added: S9 dz 1 (the other clamp arm, step >= m_deltaZ > 0 at
0x57BB06); S10-S13 the empty intersection from four sides -- right of the
viewport, head drawn and the rest outside (the viewport starts at
nCurrentX 50), head below the bottom edge, gcBounds.left == viewport.right
(touching = empty, S13) against one pixel wider (S14); S15 a drawn head at
negative coordinates (signed tile math, negative RECTs); S16 m_nWidth 3120,
where the 16-bit tile index wraps (21 * 3120 + 18 -> 2).  Blocks of the
original reached: 43 of 45.
NOT TESTED: the assert (pVidMode NULL, 0x57B791 / 0x57B7A7), the bodies of
the ten callees, m_animation (a blob, only its address is compared), a
GetHeightOffset answer that changes between the calls.
returns 'void'.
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


def _set_rect(m, raw):
    # USER32::SetRect(lprc, left, top, right, bottom)
    lprc, left, top, right, bottom = raw
    data = struct.pack('<iiii', left, top, right, bottom)
    m.uc.mem_write(lprc, data)
    m._rec_write_bytes(lprc, data)
    # rec None: the call is recorded from the arguments and flagged inline
    # (one-sided: ours has no call to line up with), so it is not compared
    return 1, None


def _rect(m, r):
    return struct.unpack('<iiii', m.uc.mem_read(r, 16))


def _intersect_rect(m, raw):
    # USER32::IntersectRect(dst, a, b): stores the intersection, or all
    # zeros when there is none; returns 0 exactly when there is none.
    dst, pa, pb = raw
    a, b = _rect(m, pa), _rect(m, pb)
    l, t = max(a[0], b[0]), max(a[1], b[1])
    r, bo = min(a[2], b[2]), min(a[3], b[3])
    hit = l < r and t < bo
    data = struct.pack('<iiii', *((l, t, r, bo) if hit else (0, 0, 0, 0)))
    m.uc.mem_write(dst, data)
    m._rec_write_bytes(dst, data)
    return int(hit), None


def _is_rect_empty(m, raw):
    # USER32::IsRectEmpty(lprc): TRUE when left >= right or top >= bottom.
    r = _rect(m, raw[0])
    return int(r[0] >= r[2] or r[1] >= r[3]), None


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

    # rect / point references are recorded by content (arg_dwords behind
    # the pointer, signed dwords): bounds (4), point (2), reference (2),
    # gcBounds (4), and m_pos behind GetHeightOffset's CPoint&.
    stub('CGameArea::GetHeightOffset', addrs['gho_' + side], 2, 8,
         default={'ret': inp['gho']}, arg_dwords={1: [0, 4]})
    stub('CVidCell::GetCurrentCenterPoint', addrs['gcc_' + side], 2, 8,
         default={'writes': [(0, [inp['rx'], inp['ry']])], 'ret': 1})
    stub('CVidCell::GetCurrentFrameSize', addrs['gfs_' + side], 2, 8,
         default={'writes': [(0, [inp['fw'], inp['fh']])], 'ret': 1})
    stub('CVisibilityMap::IsTileVisible', addrs['itv_' + side], 1, 4,
         default={'ret': inp['itv']})
    stub('CInfinity::FXPrep', addrs['fxp_' + side], 5, 20,
         arg_dwords={1: [0, 4, 8, 12], 4: [0, 4], 5: [0, 4]})
    stub('CInfinity::FXLock', addrs['fxl_' + side], 2, 8,
         default={'ret': inp['fxl']}, arg_dwords={1: [0, 4, 8, 12]})
    stub('CInfinity::FXRender', addrs['fxr_' + side], 5, 20)
    stub('CInfinity::FXRenderClippingPolys', addrs['fxc_' + side], 7, 28,
         arg_dwords={4: [0, 4], 5: [0, 4, 8, 12]})
    stub('CInfinity::FXUnlock', addrs['fxu_' + side], 3, 12,
         arg_dwords={3: [0, 4]})
    stub('CInfinity::FXBltFrom', addrs['fxb_' + side], 7, 28,
         arg_dwords={2: [0, 4, 8, 12]})
    if side == 'orig':
        # The exe routes three RECT helpers through USER32 IAT slots
        # 0x8474CC/C0/D0 (call *0x8474cc SetRect at 0x57B897, *0x8474d0
        # IntersectRect at 0x57B994, *0x8474c0 IsRectEmpty at 0x57B9C5);
        # ours expands them inline (compat MFC shims), so these are
        # single-side iat stubs marked inline_ok.  Default: the two that
        # decide are modelled over the emulated rects (module docstring).
        # A set of the twin (c581520.py) may still FEED the answer instead:
        # 'ire' for every IsRectEmpty call, or 'ire_seq', one 0/1 per call
        # in call order; IntersectRect answers the opposite.
        seq = inp.get('ire_seq')
        fed = seq is not None or 'ire' in inp
        empty = {'default': {'ret': inp.get('ire', 0)}}
        cross = {'default': {'ret': 0 if inp.get('ire') else 1}}
        if seq is not None:
            empty = {'rets': list(seq)}
            cross = {'rets': [0 if v else 1 for v in seq]}
        m.add_stub({'name': 'USER32::SetRect', 'kind': 'iat',
                    'addr': 0x8474CC, 'conv': 'stdcall', 'nargs': 5,
                    'pop': 20, 'inline_ok': True, 'action': _set_rect,
                    'arg_masks': [0, 0, 0, 0, 0]})
        m.add_stub(dict({'name': 'USER32::IntersectRect', 'kind': 'iat',
                         'addr': 0x8474D0, 'conv': 'stdcall', 'nargs': 3,
                         'pop': 12, 'inline_ok': True,
                         'arg_dwords': {0: [0, 4, 8, 12], 1: [0, 4, 8, 12],
                                        2: [0, 4, 8, 12]}},
                        **(cross if fed else {'action': _intersect_rect})))
        m.add_stub(dict({'name': 'USER32::IsRectEmpty', 'kind': 'iat',
                         'addr': 0x8474C0, 'conv': 'stdcall', 'nargs': 1,
                         'pop': 4, 'inline_ok': True,
                         'arg_dwords': {0: [0, 4, 8, 12]}},
                        **(empty if fed else {'action': _is_rect_empty})))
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
    # task 259: the other clamp arm (step >= m_deltaZ > 0: 0x57BB06), and
    # the "outside the viewport" arm 0x57B9CD, which the real IsRectEmpty
    # model now takes from the geometry
    'S9-dz-step-clamp': _s(dz=1, seg=2),
    # The walk is PAST both `continue`s: a segment outside the viewport
    # leaves the point where it was, so every later segment is tested at
    # the same place (a head outside means no trail at all, even where the
    # segments behind it would be inside).
    'S10-offscreen': _s(vr=100, vb=100),          # right of the viewport
    'S11-trail-leaves-viewport': _s(ncx=50, ncy=50),  # head drawn, rest not
    'S12-head-below-edge': _s(vb=100),            # the rest would fit
    # edges exactly touching (gcBounds.left 570 == viewport.right): USER32
    # says empty -> no FX call; one pixel wider -> the call happens
    'S13-touching-empty': _s(dir=3, vr=570),
    'S14-touching-onepx': _s(dir=3, vr=571),
    'S15-negative-point': _s(px=-600, py=-700, ncx=-2000, ncy=-2000,
                             vl=-2000, vt=-2000),
    # the tile index is cut to 16 bits: 21 * 3120 + 18 = 0x10002 -> 2
    'S16-width-trunc': _s(nw=3120),
}
