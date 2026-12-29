"""0x57CFB0 CProjectile850F9C::Render(pArea, pVidMode, a3) -- Mold Touch-like
projectile draw. exe 0x57CFB0 vs ours ?Render@CProjectile850F9C@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z
(src/CProjectile850F9C.cpp Render).

Seam map (exe disasm 0x57CFB0..0x57D22D, ret 0xc):
  [esp+8] pVidMode test -> UtilAssert 0x780C00 block (undriven: arg non-NULL;
        NDEBUG compiles ours' UTIL_ASSERT out).
  m_nDelay byte [this+0x32D] > 0 (unsigned ja) -> bail 0x57D226 (no calls).
  pInfinity = lea esi,[area+0x4CC]  (exe's embedded CInfinity subobject).
  tile = (m_pos.y/32) * (SHORT)m_nWidth + m_pos.x/32 with bytes [0x84edd6/7]=32,
        16-bit wrap, movsx to the IsTileVisible argument 0x57D027.
        Default: word[area+0x866] is zero so tile = 200/32 = 6 -- matches
        ours' PointToTile inline_ok stub ret 6.  Tile COMPARED.
        Sets with ptt_real: ours' REAL CVisibilityMap::PointToTile (0x76B120)
        runs (no stub) and m_nWidth is planted on both sides (exe area+0x866,
        ours live offset) -- the exe's inline math must feed IsTileVisible
        the same tile as ours' function.
  CVisibilityMap::IsTileVisible(ecx=area+0x860, tile) 0x553C00; ret 0 -> bail.
        Receiver masked: exe area+0x860 vs ours area+live off.
  rView built inline from pInfinity: nCurrentX/Y at +0x90/+0x94, rViewPort
        CRect at +0x48..+0x54 (right=nCurX+R-L, bottom=nCurY+B-T).  Planted on
        BOTH sides from the set's 'view' = (nCurX, nCurY, L, T, R, B): exe at
        area+0x4CC+0x90 / area+0x4CC+0x48, ours at the live nested offsets.
  GetHeightOffset 0x470D80(this=m_pArea VALUE, &m_pos, m_listType): ret is the
        set's 'gho' (default 0x30); arg2 listType zero-ext.
  ptPos.y = GHO + m_pos.y - m_posZ; ptPos.x = m_pos.x (locals, stack addrs).
  m_glow.GetCurrentCenterPoint/GetCurrentFrameSize 0x7AD520/0x7AD800
        (ecx=&m_glow = this+0x192 exe vs this+live ours -- masked; out CPoint
        stack local -- masked; per-set values 'cc' (default 100,75) / 'fs'
        (default 200,150) written into each side's own local; flag BYTE
        compared).  What the two calls wrote is compared downstream: rFx,
        rBounds and ptReference contents ride in the strict FX records.
  SetRect IAT 0x8474CC -> rFx=(0,0,fs.cx,fs.cy) (write_args; ours inlines
        the CRect ctor, same tracker-visible values).
  inline rBounds math; IntersectRect IAT 0x8474D0(&rVisible,&rBounds,&rView)
        and IsRectEmpty IAT 0x8474C0(&rVisible copy) are EMULATED on the exe
        side with the Win32 semantics of ours' compat/win_types.h: max/min,
        empty -> dst zeroed + FALSE; IsRectEmpty = right <= left ||
        bottom <= top.  Before task 260 both were scripted from an 'overlap'
        input (ret keyed to the outcome ours' inline gate was expected to
        produce) and the exe's area was zero-filled: the exe-side rect math
        never ran and every full-draw set clipped against the same view.
  dwFlags = m_visualEffect.m_dwFlags [this+0x336] != 0 ? [0x851934](0x80
        FXPREP_COPYFROMBACK) : [0x851938](0x100 FXPREP_CLEARFILL) -- globals
        match ours' CInfinity constants; COMPARED at FXPrep slot2 (s04 flip).
  FX tail -- FXPrep 0x5CE130(rFx,dwFlags,a3,&ptPos,&ptReference); FXLock
        0x5CE1F0 ret 0 -> bail; FXRender 0x5CE280(&m_glow,ptRef.x,ptRef.y,
        m_dwFlags,nTrans); FXRenderClippingPolys 0x5CE350(ptPos.x,ptPos.y,0,
        &ptRef,&rBounds,FALSE,dwFlags); FXUnlock 0x5CE930(dwFlags,NULL,
        CPoint(0,0)); FXBltFrom 0x5CE0A0(a3,rFx,ptPos.x,ptPos.y,ptRef.x,
        ptRef.y,m_dwFlags|1).  FX receivers masked (exe area+0x4CC vs ours
        nested m_cInfinity).  STRICT records (_fx): every CRect& / CPoint&
        argument is recorded by CONTENT (signed ints) and every by-value
        argument is compared.  Before task 260 the rect pointers and all
        by-value arguments of FXRender / FXRenderClippingPolys / FXUnlock /
        FXBltFrom were masked, so rBounds, the CPoint(0,0) and the blit
        coordinates were never compared.

No virtual calls in either body: no vtable plant, vptr stays zero both sides.
m_visualEffect.m_dwFlags/m_nTransValue planted exe-side at member+8/+4
(IcewindCVisualEffect.h comments), ours-side via nested_offset (live).

Flips proven with --verbose: s02 itv=0 stops at IsTileVisible; s03 delay=1
records no cull call; s04 FXPrep slot2 0x80 -> 0x100; s05 (view 1000 px off)
bails at the rect gate; s06 FXLock ret 0 stops after FXPrep; s09/s10 show the
gate's <= (view bottom 163 = rBounds.top bails, 164 draws).
Harness flip (IsRectEmpty never empty + rect bottom + 1 recorded on the
exe side): 24 of the 27 sets DIFF, only s02/s03/s22 (no rect at all) stay
EQUAL; restored 27 EQUAL.  Block counter: 21 of 23 blocks; the two missed
leaders 0x57CFC1/0x57CFD7 are the pVidMode UtilAssert call and the dead
add esp behind it.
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

# exe CInfinity subobject in CGameArea (area+0x4CC): rViewPort / nCurrentX
_INF_VIEWPORT = 0x4CC + 0x48
_INF_CURPOS = 0x4CC + 0x90
# exe CVisibilityMap::m_nWidth (SHORT) in CGameArea (area+0x860)
_VIS_WIDTH = 0x866


def _s32s(mm, addr, n):
    """n signed dwords at addr (CRect / CPoint contents)."""
    return list(struct.unpack('<%di' % n, mm.uc.mem_read(addr, 4 * n)))


def _fx(addr, name, nargs, pop, ret, shape):
    """CInfinity FX stub with a STRICT record on both sides.  shape says per
    raw slot: 0 = pointer token (masked; pInfinity / &m_glow are planted at
    different addresses), 'r' = CRect& -> its 4 signed ints, 'p' = CPoint&
    -> its 2 signed ints, None = the by-value argument itself."""
    def action(mm, raw):
        out = []
        for how, a in zip(shape, raw):
            if how == 0:
                out.append(0)
            elif how == 'r':
                out.extend(_s32s(mm, a, 4))
            elif how == 'p':
                out.extend(_s32s(mm, a, 2))
            else:
                out.append(mm._norm(a))
        return ret, out
    return {'name': name, 'kind': 'code', 'addr': addr, 'conv': 'thiscall',
            'nargs': nargs, 'pop': pop, 'action': action}


def _intersect(mm, raw):
    """USER32!IntersectRect: Win32 semantics (compat/win_types.h)."""
    dst, a, b = raw
    ra, rb = _s32s(mm, a, 4), _s32s(mm, b, 4)
    out = (max(ra[0], rb[0]), max(ra[1], rb[1]), min(ra[2], rb[2]), min(ra[3], rb[3]))
    if out[2] <= out[0] or out[3] <= out[1]:
        mm.uc.mem_write(dst, struct.pack('<4i', 0, 0, 0, 0))
        return 0, None
    mm.uc.mem_write(dst, struct.pack('<4i', *out))
    return 1, None


def _is_rect_empty(mm, raw):
    """USER32!IsRectEmpty: Win32 semantics (compat/win_types.h)."""
    left, top, right, bottom = _s32s(mm, raw[0], 4)
    return (1 if right <= left or bottom <= top else 0), None


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x380)
    area = blk_alloc(0x900)             # zero-filled: culls, pInfinity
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
    cx, cy, left, top, right, bottom = inp['view']
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        mv_u = layout.nested_offset(pdb, 'CProjectile850F9C', ('m_visualEffect',))
        m.set_this(mv_u + 4, struct.pack('<i', inp['ntrans']))
        m.set_this(mv_u + 8, struct.pack('<I', inp['dwflags']))
        m.uc.mem_write(area + layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nCurrentX')),
                       struct.pack('<i', cx))
        m.uc.mem_write(area + layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'nCurrentY')),
                       struct.pack('<i', cy))
        m.uc.mem_write(area + layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity', 'rViewPort')),
                       struct.pack('<4i', left, top, right, bottom))
        if inp.get('ptt_real'):
            m.uc.mem_write(area + layout.nested_offset(pdb, 'CGameArea', ('m_visibility', 'm_nWidth')),
                           struct.pack('<h', inp['width']))
    else:
        m.uc.mem_write(area + _INF_CURPOS, struct.pack('<ii', cx, cy))
        m.uc.mem_write(area + _INF_VIEWPORT, struct.pack('<4i', left, top, right, bottom))
        if inp.get('ptt_real'):
            m.uc.mem_write(area + _VIS_WIDTH, struct.pack('<h', inp['width']))

    if side == 'ours' and not inp.get('ptt_real'):
        # exe inlines the tile math; ours calls PointToTile -- masked args,
        # ret feeds IsTileVisible's COMPARED tile arg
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
                'nargs': 3, 'pop': 8, 'default': {'ret': inp['gho']}})
    # out CPoint is each side's own stack local (masked slot) -- the write
    # still lands (masking never suppresses writes) and the written values
    # ride in the strict FX records downstream
    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['gcc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': 1, 'writes': [(0, list(inp['cc']))]},
                'inline_ok': True})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': 1, 'writes': [(0, list(inp['fs']))]},
                'inline_ok': True})
    # FX tail: STRICT records on both sides
    f = lambda key: addrs[key + '_' + side]
    m.add_stub(_fx(f('fxprep'), 'CInfinity::FXPrep', 6, 20, 1,
                   [0, 'r', None, None, 'p', 'p']))
    m.add_stub(_fx(f('fxlock'), 'CInfinity::FXLock', 3, 8, inp['fxlock'],
                   [0, 'r', None]))
    m.add_stub(_fx(f('fxrender'), 'CInfinity::FXRender', 6, 20, 1,
                   [0, None, None, None, None, None]))
    m.add_stub(_fx(f('fxrcp'), 'CInfinity::FXRenderClippingPolys', 8, 28, 1,
                   [0, None, None, None, 'p', 'r', None, None]))
    m.add_stub(_fx(f('fxunlock'), 'CInfinity::FXUnlock', 4, 12, 1,
                   [0, None, None, 'p']))
    m.add_stub(_fx(f('fxblt'), 'CInfinity::FXBltFrom', 8, 28, 1,
                   [0, None, 'r', None, None, None, None, None]))
    if side == 'orig':
        # exe IAT calls; ours inlines all three (CRect ctor /
        # CRect::IntersectRect / CRect::IsRectEmpty).
        m.add_stub({'name': 'SetRect', 'kind': 'iat',
                    'addr': addrs['setrect_orig'], 'conv': 'cdecl',
                    'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True})
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat',
                    'addr': addrs['isect_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12, 'action': _intersect,
                    'inline_ok': True})
        m.add_stub({'name': 'IsRectEmpty', 'kind': 'iat',
                    'addr': addrs['isre_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'action': _is_rect_empty,
                    'inline_ok': True})
    return m


# default view: rView = (0, 0, 400, 300); rBounds = (100, 163, 300, 313)
_Z = dict(int3=0, px=200, py=200, posz=10, delay=0, listtype=0,
          itv=1, fxlock=1, dwflags=2, ntrans=200, gho=0x30,
          view=(0, 0, 0, 0, 400, 300), cc=(100, 75), fs=(200, 150))


def _s(**kw):
    d = dict(_Z)
    d.update(kw)
    return d


SETS = {
    # 1. full draw: visible, view overlaps, FXLock ok, dwFlags=2 ->
    #    FXPREP_COPYFROMBACK arm; the whole 15-call tail live (ptPos.y =
    #    0x30 + 200 - 10 = 238)
    's01-full-draw': _s(),
    # 2. IsTileVisible ret 0: cull right after the visibility check (flip
    #    proof via --verbose: one call only, nothing from the FX tail)
    's02-not-visible': _s(itv=0),
    # 3. m_nDelay > 0: bail before ANY call (records show no cull call --
    #    proves the delay gate is checked first on both sides)
    's03-delay-hidden': _s(delay=1),
    # 4. m_visualEffect.m_dwFlags == 0 -> FXPREP_CLEARFILL: FXPrep slot2 and
    #    FXRCP slot7 flip 0x80 -> 0x100 (the dwFlags-arm flip proof)
    's04-clearfill': _s(dwflags=0),
    # 5. view 1000 px off: the real intersection is empty on both sides
    #    (exe: emulated IntersectRect zeroes + IsRectEmpty 1; ours: inline)
    's05-bail-isect': _s(view=(1000, 1000, 1000, 1000, 1400, 1300)),
    # 6. FXLock ret 0: stops after FXPrep, before FXRender
    's06-fxlock-fail': _s(fxlock=0),
    # 7. listType 3 (GHO arg2 compared), negative posZ (ptPos.y =
    #    0x30 + 200 + 50 = 298)
    's07-listtype-posz': _s(listtype=3, posz=-50),
    # 8. extremes: INT_MAX a3/nTrans, dwFlags 0xFFFFFFFF (COPYFROMBACK arm,
    #    FXBltFrom's |1 still 0xFFFFFFFF), listType 0xFF
    's08-extremes': _s(int3=0x7FFFFFFF, ntrans=0x7FFFFFFF,
                       dwflags=0xFFFFFFFF, listtype=0xFF),
    # --- rect gate: real Win32 semantics on both sides ---
    # 9. view bottom == rBounds.top (163): IsRectEmpty -> bail at the gate
    's09-edge-touch': _s(view=(0, 0, 0, 0, 400, 163)),
    # 10. one row more: a 1-pixel-high rVisible (100,163,300,164) draws
    's10-edge-1': _s(view=(0, 0, 0, 0, 400, 164)),
    # 11. view left == rBounds.right (300): empty -> bail
    's11-right-touch': _s(view=(300, 0, 0, 0, 400, 300)),
    # 12. view inside rBounds: rVisible = (150,200,300,300)
    's12-view-inside': _s(view=(150, 200, 150, 200, 250, 250)),
    # 13. empty viewport (right < left): rView empty -> bail
    's13-view-empty': _s(view=(0, 0, 50, 0, 40, 300)),
    # 14. camera origin inside rBounds: rView = (120,150,520,450)
    's14-view-origin-in': _s(view=(120, 150, 0, 0, 400, 300)),
    # --- what the two CVidCell calls wrote / GetHeightOffset ---
    # 15. negative GHO: ptPos.y = 140, rBounds = (100, 65, 300, 215)
    's15-gho-negative': _s(gho=-50),
    # 16. GHO INT_MAX with posz 1: ptPos.y wraps (INT_MAX + 200 - 1)
    's16-gho-wrap': _s(gho=0x7FFFFFFF, posz=1),
    # 17. negative center: rBounds = (300, 138, 500, 288) -> clipped
    's17-center-negative': _s(cc=(-100, 100)),
    # 18. zero frame: rBounds (100,163,100,163) empty -> bail
    's18-size-zero': _s(fs=(0, 0)),
    # 19. negative frame: rBounds (100,163,80,133) empty -> bail
    's19-size-negative': _s(fs=(-20, -30)),
    # 20. wide frame, tall frame: rBounds (100,163,1100,1650)
    's20-size-big': _s(fs=(1000, 1500)),
    # 21. world position left/above the origin, negative posZ (ptPos.y =
    #    48 - 900 + 33 = -819), view around it; real PointToTile with
    #    width 0: tile = -700/32 = -21
    's21-pos-negative': _s(ptt_real=1, width=0, px=-700, py=-900, posz=-33,
                           view=(-1000, -1000, -1000, -1000, -600, -700)),
    # 22. delay 0xFF (BYTE, unsigned ja on both sides): no call
    's22-delay-ff': _s(delay=0xFF),
    # --- tile math: ours' real PointToTile vs the exe's inline math ---
    # 23. width 100: tile = 100 * (200/32) + 200/32 = 606
    's23-ptt-real': _s(ptt_real=1, width=100),
    # 24. negative x: -40/32 = 0 (trunc) -> 600
    's24-ptt-neg-x': _s(ptt_real=1, width=100, px=-40),
    # 25. negative y: 100 * (-40/32) + 6 = -94
    's25-ptt-neg-y': _s(ptt_real=1, width=100, py=-40),
    # 26. 16-bit wrap + sign: 300 * (90000/32) + 70000/32 = 845787 ->
    #    SHORT -5925, movsx to 0xFFFFE7DB
    's26-ptt-wrap': _s(ptt_real=1, width=300, px=70000, py=90000),
    # 27. both negative: 100 * (-1000/32) + (-1000/32) = -3131
    's27-ptt-neg-xy': _s(ptt_real=1, width=100, px=-1000, py=-1000),
}
