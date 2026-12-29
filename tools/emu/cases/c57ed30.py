"""0x57ED30 CProjectileSunray::Render (differential-emulation case).

Exe decompile (docs/evidence/57ED30.md, thiscall ret 0xc, pArea ignored):
NULL-pVidMode path (0x57ee3c-ish) calls the retail assert 0x780c00(0x74b,
__FILE__, "pVidMode == NULL", 0) = IcewindCProjectiles.cpp:1867 and FALLS
THROUGH; ours keeps the source UTIL_ASSERT (CProjectileSunray.cpp:126)
which terminates under the emulator, so the NULL arm is the documented
project-wide assert-semantics divergence and is deliberately NOT a set
(same policy as every UTIL_ASSERT row, incl. the shaft 0x534DD0).  Body:
m_pArea [this+0xea] -> rView {nCurrentX [area+0x55c], nCurrentY
[area+0x560], +[0x51c]-[0x514], +[0x520]-[0x518]}; ptPos = {m_pos.x
[this+6], GetHeightOffset 0x470d80(&m_pos, m_listType byte [this+0x1a])
+ m_pos.y [this+0xa]} clamped to nAreaY [inf+0x550] - 1; ptStart = ptPos
(iStack_58/iStack_54, snapshotted BEFORE the loop); do/while nSequence < 4
(EXACTLY four iterations, no GetNumberSequences - shaft difference #1):
return when ptPos.y < 0; return when IsTileVisible 0x553c00(tile) is 0,
tile = (short)(ptPos.y/0x20) * word [area+0x866] + (short)(ptPos.x/0x20)
(PointToTile inlined in the exe with the same 32/32 divisors ours' REAL
CVisibilityMap::PointToTile 0x849c90 uses); SequenceSet 0x7ae290((short)
m_nState [this+0x29a] << 2 + nSequence) - the state's block of four
(shaft difference #2); GetCurrentCenterPoint 0x7ad520 / GetCurrentFrameSize
0x7ad800; SetRect IAT 0x8474cc(&rFx,0,0,size); rBounds = {ptPos.x-ref.x,
m_posZ [this+0xe]-ref.y+ptPos.y, +size}; IntersectRect IAT 0x8474d0 copied
to a local; IsRectEmpty IAT 0x8474c0 -> return (not continue); flags
ACCUMULATE (uVar5 |= m_bTransparent [this+0x290] ? 0x20280 : 0x20100,
starting from 0 before the loop - CLEARFILL|0x20000, NOT the shaft's
0x20001 recipe, shaft difference #3 / WSO delta at 7820ef2 resolved: exe
passes 0x20100 to FXPrep/Lock/Render/RCP/Unlock and ORs the 1 in only at
FXBltFrom 0x57effc flags|1, which is exactly what ours
CProjectileSunray.cpp:180-196 does); FXPrep 0x5ce130(&rFx, flags, a3
[esp+arg], &ptPos, &ptReference); FXLock 0x5ce1f0(&rFx, flags) gates the
quartet FXRender 0x5ce280(&m_animation [this+0x192], ref.x, ref.y, flags,
0), FXRenderClippingPolys 0x5ce350(ptStart.x, m_posZ+ptStart.y, -m_posZ,
&ptReference, &rClip{bBounds raised by m_posZ}, FALSE, flags), FXUnlock
0x5ce930(flags, 0, &CPoint(0,0)), FXBltFrom 0x5ce0a0(a3, &rFx, ptPos.x,
ptPos.y, ref.x, ref.y, flags|1); tail ptPos.y -= ref.y, ++nSequence.

Ours (iwd2r.map): ?Render@CProjectileSunray@@UAEXPAVCGameArea@@PAVCVidMode
@@H@Z 0x6e98e0, same call set via ILT thunks with live PDB offsets
(m_pArea/m_pos/m_listType/m_posZ inherited from CProjectile, m_animation
0x192 / m_bTransparent 0x290 / m_nState 0x29A per header - all seeded via
layout.our_offsets at runtime, never pinned); CInfinity embed base inside
CGameArea (ours 0x490 vs orig 0x4cc, inf-relative offsets IDENTICAL:
rViewPort L/T/R/B +0x48/4c/50/54, nAreaY +0x84, nCurrentX +0x90,
nCurrentY +0x94); ours calls PointToTile for real (free parity check of
the tile value at IsTileVisible's compared arg) and inlines SetRect/
IntersectRect/IsRectEmpty as min/max + two `jle` returns; the exe's three
IAT calls are stubbed inline_ok with build() computing exactly what the
real API returns over the fixture both sides see (SetRect write_args,
IntersectRect the true intersection, IsRectEmpty 1 iff right<=left or
bottom<=top).  Ours' epilogue __security_check_cookie (map-resolved,
ours-only, inline_ok).

Stub plan: every callee compared (arg_masks [0] for ecx this-pointers at
different area/this offsets per side; FXRender masks its &m_animation
stack arg too, +0x192 vs ours' live offset; &ptReference/&rClip stack
locals sit at the same VAs both sides because the harness builds
identical entry frames - shaft precedent).  The genuine VALUE args - tile,
nSequence (state<<2+n!), flags on FXPrep/Lock/Render/RCP/Unlock (the
0x20100-vs-0x20280 WSO proof) and flags|1 on FXBltFrom, a3, ptPos.x/.y,
ref.x/.y, ptStart.x, m_posZ-derived clip args - are compared full-width.
GCCP/GCFS write their out-params through the recorded stack-arg pointer
('writes': [(0, [...])]).  Fixture: rView {20,30,220,190}, vis width word
100, nAreaY 300 (set H clamps), m_posZ 10, m_listType 3, a3 0x2A.

SETS cover every arm: A four full opaque iterations (flags 0x20100,
FXBltFrom 0x20101, SequenceSet 4..7, tiles 201/201/201/101 through the
real PointToTile as ptPos.y walks 80->74->68->62 by refy 6), B ptPos.y<0
loop-head return, C IsTileVisible 0 return, D empty intersection return
(ours' inline jle exit vs exe IsRectEmpty 1 in EAX - EAX not part of the
'void' contract, shaft precedent), E four full transparent iterations
(flags 0x20280, FXBltFrom 0x20281 - the OR-accumulation is idempotent
since transparency cannot change mid-loop), F FXLock 0 (quartet skipped,
do-while still runs all four iterations and keeps ORing flags), G
m_nState 2 with refy 100 (SequenceSet 8 in iteration 1 - the state<<2
math; ptPos.y 50 -> -50 makes iteration 2 exit at the loop head, proving
the "next sequence stands on this one" tail).  Control flips: F vs A is
stub-ret-driven (FXLock ret 0 vs 1), B/C/D/G are input-driven; all
proven with --verbose.
"""
CASE = {
    'name': 'CProjectileSunray::Render',
    'short': 'CProjectileSunray::Render',
    'exe': 0x57ED30,
    'ours': '?Render@CProjectileSunray@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileSunray',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gho_orig': 0x470D80,
        'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
        'itv_orig': 0x553C00,
        'itv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'sqs_orig': 0x7AE290,
        'sqs_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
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
    # (exe side frozen listing literals; ours LIVE from the build PDB -
    # c534dd0 lesson: frozen ours literals faulted through a null m_pArea).
    if side == 'orig':
        for off, v in ((0x55c, 20), (0x560, 30), (0x514, 20), (0x51c, 220),
                       (0x518, 30), (0x520, 190), (0x550, 300)):
            m.set_arg('area', off, p('<I', v))
        m.set_arg('area', 0x866, p('<H', 100))   # m_visibility width word
        o = dict(mparea=0xea, px=6, py=0xa, lt=0x1a, pz=0xe, tr=0x290,
                 st=0x29a)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        inf = ga['m_cInfinity'][0]
        cvm = layout.our_offsets(pdb, 'CVisibilityMap')
        spr = layout.our_offsets(pdb, 'CProjectileSunray')
        for off, v in ((inf + 0x50, 220), (inf + 0x94, 30), (inf + 0x48, 20),
                       (inf + 0x90, 20), (inf + 0x4c, 30), (inf + 0x54, 190),
                       (inf + 0x84, 300)):
            m.set_arg('area', off, p('<I', v))
        m.set_arg('area', ga['m_visibility'][0] + cvm['m_nWidth'][0],
                  p('<H', 100))
        o = dict(mparea=spr['m_pArea'][0], px=spr['m_pos'][0],
                 py=spr['m_pos'][0] + 4, lt=spr['m_listType'][0],
                 pz=spr['m_posZ'][0], tr=spr['m_bTransparent'][0],
                 st=spr['m_nState'][0])
    m.set_this(o['mparea'], p('<I', area))       # m_pArea
    m.set_this(o['px'], p('<ii', inp['mx'], inp['my']))   # m_pos
    m.set_this(o['lt'], p('<B', 3))              # m_listType
    m.set_this(o['pz'], p('<i', _POSZ))          # m_posZ
    m.set_this(o['tr'], p('<I', inp['transp']))  # m_bTransparent
    m.set_this(o['st'], p('<I', inp['state']))   # m_nState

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
    # SequenceSet's parameter is SHORT (mangled ...QAEHF@Z): the exe pushes
    # the loop counter as CONCAT22 garbage-in-high-word + nSequence-in-low
    # (Ghidra's decompile shows it verbatim; the high word is leftover &ptPos
    # bits in the register, dead because the callee reads the SHORT) while
    # ours sign-extends cleanly - compare at the declared 16-bit width
    # (machine.py _rec_args ABI note; c5348c0 partial-register precedent).
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['sqs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0xFFFF],
                'default': {'ret': 0}})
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
    if side == 'orig':
        # The three rect APIs the exe calls through the IAT and ours
        # inlines: each stub returns/writes exactly what the real API
        # returns over this set's fixture (same arithmetic ours' inline
        # cmovs perform).  ptPos.y has no nAreaY clamp in any set.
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
    'A-four-iter-opaque': dict(mx=50, my=80, height=0, itv=1, transp=0,
                               fxlock=1, refx=8, refy=6, cx=64, cy=48,
                               a3=0x2A, state=1),
    'B-negative-y': dict(mx=100, my=-100, height=5, itv=1, transp=0,
                         fxlock=1, refx=8, refy=6, cx=64, cy=48,
                         a3=0x2A, state=1),
    'C-not-visible': dict(mx=50, my=80, height=0, itv=0, transp=0,
                          fxlock=1, refx=8, refy=6, cx=64, cy=48,
                          a3=0x2A, state=1),
    'D-empty-rect': dict(mx=500, my=200, height=0, itv=1, transp=0,
                         fxlock=1, refx=0, refy=0, cx=64, cy=48,
                         a3=0x2A, state=1),
    'E-four-iter-transparent': dict(mx=50, my=80, height=0, itv=1, transp=1,
                                    fxlock=1, refx=8, refy=6, cx=64, cy=48,
                                    a3=0x2A, state=1),
    'F-fxlock-zero': dict(mx=50, my=80, height=0, itv=1, transp=0,
                          fxlock=0, refx=8, refy=6, cx=64, cy=48,
                          a3=0x2A, state=1),
    'G-state2-one-iter': dict(mx=50, my=50, height=0, itv=1, transp=0,
                              fxlock=1, refx=8, refy=100, cx=64, cy=48,
                              a3=0x2A, state=2),
    # 0x57edbd signed jl: ptPos.y >= nAreaY clamps to nAreaY-1 (300->299) BEFORE
    # the loop; drives FXBltFrom ptPos.y 299/293/287/281, FXRCP ptStart.y
    # m_posZ+299 and the IsTileVisible tile arg. Loses the clamp if ours skips it.
    'H-area-y-clamp': dict(mx=50, my=300, height=21, itv=1, transp=0,
                           fxlock=1, refx=8, refy=6, cx=64, cy=48,
                           a3=0x2A, state=1),
}
