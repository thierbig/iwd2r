"""0x534DD0 CProjectileShaft::Render (differential-emulation case).

Exe listing (0x534DD0..0x5350fb, x534dd0.txt): thiscall ret 0xc
(pArea, pVidMode, a3).  NULL-pVidMode path (0x534de4-0x534dfa) calls the
retail assert 0x780c00(0x2378, "CProjectile.cpp"-ish, 0x8a8938, 0) and
FALLS THROUGH (pVidMode is otherwise unused); ours keeps the source
UTIL_ASSERT (CProjectileShaft.cpp:107) which terminates under the
emulator, so the NULL arm is a documented project-wide assert-semantics
divergence and is deliberately NOT a set (same policy as every
UTIL_ASSERT row).  Body: m_pArea [this+0xea] -> nCurrentX [area+0x55c],
rView = {nCurrentX, [inf+0x94], +[inf+0x50]-[inf+0x48], +[inf+0x54]-[inf+0x4c]}
with inf = area+0x4cc; ptPos = {m_pos.x [this+6], GetHeightOffset 0x470d80
(&m_pos, m_listType byte [this+0x1a]) + m_pos.y}; clamp vs nAreaY
[inf+0x84]; loop over sequences (GetNumberSequences 0x7adf40(0)): skip on
ptPos.y < 0, skip when IsTileVisible 0x553c00(ptPos
PointToTile-inlined: y/byte[0x84edd7] * word [area+0x866] + x/byte
[0x84edd6]) is 0; SequenceSet 0x7ae290(nSequence byte); GetCurrentCenter
Point 0x7ad520(&ptReference, 0) + GetCurrentFrameSize 0x7ad800(&size, 0);
SetRect IAT 0x8474cc(&rFx, 0, 0, size); rBounds = {ptPos.x-ptRef.x,
m_posZ [this+0xe]-ptRef.y+ptPos.y, +size}; IntersectRect IAT 0x8474d0
(rBounds, rView) copied to a local; IsRectEmpty IAT 0x8474c0 -> skip;
flags from [0x851934]|0x20200 (m_bTransparent [this+0x290]) or
[0x851938]|0x20001; FXPrep 0x5ce130(&rFx, flags, a3 [esp+0xa8], &ptPos,
&ptRef); FXLock 0x5ce1f0(flags, &rFx) gates FXRender 0x5ce280(&anim
[this+0x192], ptRef.x, ptRef.y, flags, 0), FXRenderClippingPolys
0x5ce350(ptStart.x, m_posZ+ptStart.y, -m_posZ, &ptRef-ish, &clip,
FALSE, flags), FXUnlock 0x5ce930(flags, 0, &pt0), FXBltFrom 0x5ce0a0(a3,
&rFx, ptPos.x, ptPos.y, ptRef.x, ptRef.y, flags); tail ptPos.y -=
ptRef.y, ++nSequence, loop while nSequence < GetNumberSequences(0).

Ours (iwd2r.map): ?Render@CProjectileShaft@@UAEXPAVCGameArea@@PAVCVidMode
@@H@Z 0x6df480, same call set via ILT thunks with our layout (m_pArea
+0xfc, m_pos +8/+0xc, m_listType +0x1c, m_posZ +0x10, m_bTransparent
+0x2a8, m_animation +0x1a8, inf = area+0x490, vis width word at
area+0x856): GetHeightOffset ?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z
0x52cec0, GetNumberSequences ?GetNumberSequences@CVidCell@@QAEFE@Z
0x81f480, IsTileVisible ?IsTileVisible@CVisibilityMap@@QAEEH@Z 0x849390,
SequenceSet ?SequenceSet@CVidCell@@QAEHF@Z 0x821e10,
GetCurrentCenterPoint ?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z
0x81eb90, GetCurrentFrameSize ?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize
@@E@Z 0x81ed70, FXPrep/FXLock/FXRender/FXRenderClippingPolys/FXUnlock/
FXBltFrom 0x65fbc0/0x65fba0/0x65fcc0/0x65fda0/0x660330/0x65fb00.
Ours calls m_pArea->m_visibility.PointToTile 0x849c90 FOR REAL (unstubbed,
free parity check of the tile value at IsTileVisible's compared arg; the
exe inlines it with the same 32/32 divisors baked in - [0x84edd6]=32,
[0x84edd7]=32 both images) and inlines SetRect/IntersectRect/IsRectEmpty
as min/max + two `jle` exits; the exe's three IAT calls are stubbed
inline_ok with the build() side computing exactly what the real API
returns over the fixture both sides see (SetRect write_args, Intersect
Rect writes the true intersection, IsRectEmpty 1 iff right<=left or
bottom<=top).  Ours' epilogue calls __security_check_cookie
(map-resolved, ours-only, inline_ok).

Stub plan: every callee above compared (arg_masks [0] for the ecx
this-pointers, which sit at different area/this offsets per side;
&ptReference/&size out-params drift the same way; FXRender's &m_animation
arg drifts +0x192 vs +0x1a8 -> masked; the genuine VALUE args - listType,
tile, nSequence, flags, a3, ptPos.x/.y, ptRef.x/.y, m_posZ-derived
clip args - are compared full-width).  GetCurrentCenterPoint/
GetCurrentFrameSize write their out-params through the recorded
stack-arg pointer ('writes': [(0, [..])]) so the exe's rect math sees
real fixture data.  Fixture: rView {20,30,220,190} (nCurrentX 20,
nCurrentY 30, viewport {20,30,220,190}, nAreaY 300), vis width word 100,
m_posZ 10, m_listType 3, a3 0x2A.  No writes land outside the stack on
either side, so the expected verdict is EQUAL per set.

SETS cover every arm: A zero sequences (entry jbe exit), B ptPos.y < 0
(loop-head exit), C IsTileVisible 0, D empty intersection (IsRectEmpty
exit; ours' inline jle exit, exe leaves IsRectEmpty's 1 in EAX vs ours'
GCFS 0 - not part of the contract for 'void'), E FXLock 0 (skip the
render quartet, do-while tail), F one full transparent iteration (flags
0x80020200), G two opaque iterations (flags 0x30001; ptRef.y 22 makes
iteration 2 a different tile 101 vs 201 through the real PointToTile).

MEASURED: python3 tools/oracle.py emu 0x534DD0 --verbose -> 7/7 sets
EQUAL.  calls ours/exe: A 2/2, B 2/2, C 3/3, D 6/6, E 9/9, F 13/13,
G 24/24 (G-head GetHeightOffset, then per iteration GetNumberSequences /
IsTileVisible / SequenceSet / GetCurrentCenterPoint / GetCurrentFrameSize
/ FXPrep / FXLock / FXRender / FXRenderClippingPolys / FXUnlock /
FXBltFrom, then the tail GetNumberSequences; SetRect/IntersectRect/
IsRectEmpty and __security_check_cookie are inline-ok one-sided).
icount 54/67 .. 444/465, writes 18/24 .. 192/176 kept 0.  G verifies the
math end to end: FXBltFrom ptPos.y 0x40 then 0x2a (per-iteration
ptPos.y -= ptRef.y 22), FXRenderClippingPolys [0, 0x32, 0x4a, 0xfffffff6],
IsTileVisible tile 0xc9=201 then 0x65=101 through ours' REAL PointToTile,
flags 0x20101 opaque, tail GetNumberSequences ret 2.

Debugging lessons (both premature-stop bugs were fixture seeds, NOT code
divergence - source CProjectileShaft.cpp:111-115 computes rView exactly
like the exe): (1) machine.py plain stubs need 'default': {...} - the
top-level 'ret'/'writes' keys are silently ignored; (2) orig nAreaY is
[inf+0x84] = area+0x550 (a read at the wrong offset returned 0 and the
clamp made ptPos.y = -1, exiting at the loop head); (3) ours and orig
CInfinity inf-relative offsets are IDENTICAL (rViewPort L/T/R/B inf+
0x48/0x4c/0x50/0x54, nAreaY +0x84, nCurrentX +0x90, nCurrentY +0x94) but
the EMBEDDING BASE differs - ours CGameArea inf base area+0x490 vs orig
area+0x4cc, so equal-VALUE seeds sit at different area offsets per side;
seeding ours' rvp.right (area+0x4e0) with nCurrentX's value and vice
versa collapsed ours' rView to width 0 and stopped after one iteration
at ours' inline jle exit - diagnosed with a Unicorn UC_HOOK_CODE tracer
probe (m.calls tail + EIP history) pinning each side's exact exit point.
"""
CASE = {
    'name': 'CProjectileShaft::Render',
    'short': 'CProjectileShaft::Render',
    'exe': 0x534DD0,
    'ours': '?Render@CProjectileShaft@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileShaft',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gho_orig': 0x470D80,
        'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
        'gns_orig': 0x7ADF40,
        'gns_ours': ('map', '?GetNumberSequences@CVidCell@@QAEFE@Z'),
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

    # CGameArea / CInfinity fixture - identical VALUES, per-side offsets.
    # Exe side frozen (listing literals); ours resolves LIVE from the
    # build PDB (task-94c): m_pArea and the sprite fields moved with the
    # CProjectile/CGameObjectArray shuffle (m_pArea 0xfc -> 0x108), and
    # the CInfinity embed base moved inside CGameArea (0x490 -> 0x4d0)
    # when CCriticalSection grew to 32 bytes — frozen ours literals
    # faulted before the first stub call (UC_ERR_READ_UNMAPPED at
    # 0x6e0c08, mov 0x520(%ecx) through a null m_pArea).
    if side == 'orig':
        for off, v in ((0x55c, 20), (0x560, 30), (0x514, 20), (0x51c, 220),
                       (0x518, 30), (0x520, 190), (0x550, 300)):
            m.set_arg('area', off, p('<I', v))
        m.set_arg('area', 0x866, p('<H', 100))   # m_visibility width word
        o = dict(mparea=0xea, px=6, py=0xa, lt=0x1a, pz=0xe, tr=0x290)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        inf = ga['m_cInfinity'][0]
        cvm = layout.our_offsets(pdb, 'CVisibilityMap')
        spr = layout.our_offsets(pdb, 'CProjectileShaft')
        for off, v in ((inf + 0x50, 220), (inf + 0x94, 30), (inf + 0x48, 20),
                       (inf + 0x90, 20), (inf + 0x4c, 30), (inf + 0x54, 190),
                       (inf + 0x84, 300)):
            m.set_arg('area', off, p('<I', v))
        # m_visibility.m_nWidth (the PointToTile width word)
        m.set_arg('area', ga['m_visibility'][0] + cvm['m_nWidth'][0],
                  p('<H', 100))
        o = dict(mparea=spr['m_pArea'][0], px=spr['m_pos'][0],
                 py=spr['m_pos'][0] + 4, lt=spr['m_listType'][0],
                 pz=spr['m_posZ'][0], tr=spr['m_bTransparent'][0])
    m.set_this(o['mparea'], p('<I', area))       # m_pArea
    m.set_this(o['px'], p('<ii', inp['mx'], inp['my']))   # m_pos
    m.set_this(o['lt'], p('<B', 3))              # m_listType
    m.set_this(o['pz'], p('<i', _POSZ))          # m_posZ
    m.set_this(o['tr'], p('<I', inp['transp']))  # m_bTransparent

    # NOTE machine.py _apply_stub: plain stubs read ret/writes from
    # spec['default'], NOT from top-level keys.
    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gho_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': inp['height']}})
    m.add_stub({'name': 'CVidCell::GetNumberSequences', 'kind': 'code',
                'addr': addrs['gns_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['gns']}})
    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['itv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['itv']}})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['sqs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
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
    'A-zero-sequences': dict(mx=100, my=50, height=0, gns=0, itv=1,
                             transp=0, fxlock=1, refx=8, refy=6,
                             cx=64, cy=48, a3=0x2A),
    'B-negative-y': dict(mx=100, my=-100, height=5, gns=1, itv=1,
                         transp=0, fxlock=1, refx=8, refy=6,
                         cx=64, cy=48, a3=0x2A),
    'C-not-visible': dict(mx=50, my=80, height=0, gns=1, itv=0,
                          transp=0, fxlock=1, refx=8, refy=6,
                          cx=64, cy=48, a3=0x2A),
    'D-empty-rect': dict(mx=500, my=200, height=0, gns=1, itv=1,
                         transp=0, fxlock=1, refx=0, refy=0,
                         cx=64, cy=48, a3=0x2A),
    'E-fxlock-fails': dict(mx=50, my=80, height=0, gns=1, itv=1,
                           transp=1, fxlock=0, refx=8, refy=6,
                           cx=64, cy=48, a3=0x2A),
    'F-one-iter-transparent': dict(mx=50, my=80, height=0, gns=1, itv=1,
                                   transp=1, fxlock=1, refx=8, refy=6,
                                   cx=64, cy=48, a3=0x2A),
    'G-two-iter-opaque': dict(mx=50, my=64, height=0, gns=2, itv=1,
                              transp=0, fxlock=1, refx=8, refy=22,
                              cx=64, cy=48, a3=0x2A),
}
