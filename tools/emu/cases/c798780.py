"""0x798780 CVidMode::DrawRecticle -- 3-arg wrapper (3d gate + clip + lock).

exe shape (listing /tmp/t110/exe798780.txt): thiscall, ret 0xC, 3 stack
args &CVIDMODE_RECTICLE_DESCRIPTION &CRect(color) color.  Flow:
(1) g_pChitin [0x8cf6d8] dword [chitin+0x91c] m_bIs3dAccelerated nonzero
-> call 0x7BC7A0 DrawRecticle3d(&rd,&rClip,color) and RETURN ITS EAX
(own epilogue pop/pop/pop/pop/add esp,0xb8/ret 0xC at 7987ba-7987c4 --
the common mov eax,1 exit is NOT on this path).  (2) 2d: SetRect
(&r_a4, x-xAxis-pieX-1, y-yAxis-pieY-1, x+xAxis+pieX+1, y+yAxis+pieY+1)
via IAT [0x8474cc] stdcall.  ours' RelWithDebInfo build INLINES the
CRect::SetRect arithmetic (0x8421f5..0x84224d computes the same four
ints straight into its frame -- no SetRect call exists on ours, verified
in ours' disassembly), so SetRect is stubbed orig-side only with
inline_ok and the four computed values are pinned BEHAVIORALLY: see
the IntersectRect/EqualRect note below.  (3) IntersectRect via IAT
[0x8474d0] (&b4,&a4,rClip); FALSE -> skip everything, common epilogue
sets eax=1.  ours calls the compat GLOBAL ::IntersectRect
(?IntersectRect@@YAHPAURECT@@PBU1@1@Z, cdecl caller-cleans,
call 0x412bc5->0x496b70 `add esp,0xc`) and lets it run REAL against
the planted rClip -- so ours' computed rect meets real intersection
math: t4 plants a rect that cannot intersect rClip, and if ours'
SetRect arithmetic were off the real call would return nonzero and
ours would make draw4/unlock calls the exe side never makes (DIFF).  (4) LockSurface(0,&ddsd_5c,&b4) 0x799FA0; FALSE -> eax=0
ret.  (5) rep movsd 6 ints &rd -> copy; copy.ptCenter.x = xAxis+pieX,
copy.ptCenter.y = yAxis+pieY (0x798876/0x798885 add eax,ecx -- NO
ptCenter term; Ghidra's "+ *param_1" was misanalysis, ours matches).
(6) EqualRect via IAT [0x8474f4] (rClip,&a4); TRUE -> pTemp=NULL,
FALSE -> rTemp = b4 translated by (-a4.left, -a4.top) -- the inlined
OffsetRect subtracts a4.left/a4.top for ALL FOUR fields (0x7988c1/0x7988c7
vs 0x7988b7/0x7988bd), ours (r.left/r.top everywhere) matches.  ours
runs its REAL CRect::EqualRect (?EqualRect@CRect@@QBEHPBURECT@@@Z,
thunk 0x41fdf7->0x842b90) against the planted rClip: t2 plants
rClip == the listing arithmetic result so ours' real EqualRect must
return TRUE -- any wrong +/-1 in ours' inlined SetRect flips ours'
pTemp from NULL to STACK* inside the recorded draw4 call (DIFF).
(7) vcall DrawRecticle4(&copy,&ddsd,pTemp,color) -- EXE slot 0x38
(call [edx+0x38] 0x7988ed), OURS slot 0x34 (call [eax+0x34] 0x842344;
different vtable layouts per side, each side's synthetic vtable
carries the iat stub on the slot ITS side uses); &copy/&ddsd/
pTemp are stack locals (side-different -> masked; the NULL-vs-rTemp
distinction is carried by pTemp being LEFT UNMASKED as a raw token:
NULL records 0x0 on both sides in t2, STACK* on both sides in t3 --
that is exactly the EqualRect-verdict pin).  (8) unlock tail INLINED in
the exe: [this+0x9C] m_nSurfaces jbe-skip, pSurfaces[0] je-skip, COM
Unlock vcall [surf_vtbl+0x80] stdcall (surf + ddsd.lpSurface on the
stack; lpSurface stays 0 on BOTH sides -- the LockSurface stub never
fills it).  ours runs REAL UnLockSurface (map ?UnLockSurface@CVidMode@@
QAEHIPAX@Z, src/CVidMode.cpp 1699 "NOTE: Uninline.") whose body holds
the same guards and ends in the shim vcall slot +0x0C -- identical
row-11 wiring.  ours' render::Active() prelude reads a BSS-null global
-> no-op by construction (disclosed row-11 style).  IntersectRect /
EqualRect are stubbed ORIG-side only, ret-only with inline_ok (the
fixture supplies the USER32 answers the exe would get); ours runs the
real compat math so no ours-side record exists.  Plain stubs return
via 'default': {'ret': v} -- machine.py's _apply_stub plain-action
branch reads spec['default']['ret'] (a bare spec['ret'] on a no-action
stub is clobbered to 0; machine.py 668-673).  The pinned contract:
call order (LockSurface, draw4, unlock; or DrawRecticle3d alone; or
nothing on the skip paths), the intersect/equal/lock branch decisions
with ours' half carried by REAL rect math, the draw4 color + pTemp
NULL/STACK* token, the unlock tail guards, and the return.
Desc fields: exe literals 0/4/8/A/10/12 pinned by the listing
([ebx],[ebx+4],[ebx+8],[ebx+A],[ebx+10],[ebx+12]); ours resolved live
via layout.our_offsets / nested_offset (CVIDMODE_RECTICLE_DESCRIPTION).

Sets (rclip = the planted const CRect& arg, chosen per set):
t1 3d rc passthrough; t2 rClip==computed rect (real EqualRect TRUE,
pTemp NULL, draw4+unlock); t3 rClip disjoint-equal FALSE (real
EqualRect FALSE, rTemp path, draw4 pTemp STACK*); t4 rClip cannot
intersect the degenerate rect (real IntersectRect returns 0, body
skipped, still returns TRUE, zero stubbed calls); t5 rClip==rect but
LockSurface-FALSE (returns FALSE, draw4+unlock unreached).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVidMode::DrawRecticle (3-arg wrapper)',
    'short': '3d gate / SetRect / IntersectRect / LockSurface / '
             'EqualRect / slot-0x38 draw4 / unlock tail guard',
    'exe': 0x798780,
    'ours': ('map', '?DrawRecticle@CVidMode@@UAEHABUCVIDMODE_'
                    'RECTICLE_DESCRIPTION@@ABVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,
    'members': ('m_nSurfaces', 'pSurfaces'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,        # g_pChitin
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'd3d_orig': 0x7BC7A0,            # CVidMode::DrawRecticle3d
        'd3d_ours': ('map', '?DrawRecticle3d@CVidMode@@QAEHABUCVIDMODE_'
                            'RECTICLE_DESCRIPTION@@ABVCRect@@I@Z'),
        'lock_orig': 0x799FA0,           # CVidMode::LockSurface
        'lock_ours': ('map',
                      '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@'
                      'ABVCRect@@@Z'),
    },
    'returns': 'u32',
}

# exe USER32 IAT slots (listing: call dword ptr [0x8474cc]/[0x8474d0]/
# [0x8474f4]; 5-arg rect-set / 3-arg rect-inter / 2-arg rect-equal).
IAT_SETRECT = 0x8474CC
IAT_ISECT = 0x8474D0
IAT_EQRECT = 0x8474F4

SETS = {
    # rclip values: t2 = (76,32,124,68) == the SetRect arithmetic result
    # for x=100,y=50,xa=20,ya=15,px=3,py=2 (real EqualRect must say TRUE);
    # t5 = (144,55,256,145) == its rect's own result (intersect non-empty,
    # then LockSurface fails); t3/t4 use (10,12,90,70).
    # 3d accelerated: call DrawRecticle3d, its rc IS the return
    't1-3d': {
        'is3d': 1, 'nsurf': 1, 'slot0': 1,
        'isect': 1, 'lock': 1, 'eq': 1, 'd3d': 5, 'draw4': 1,
        'x': 100, 'y': 50, 'xa': 20, 'ya': 15, 'px': 3, 'py': 2,
        'rclip': (10, 12, 90, 70),
        'color': 0x00F0AA44,  # lint: ok GDI COLORREF draw color
    },
    # happy path: clip ok, lock ok, REAL EqualRect TRUE -> pTemp NULL
    't2-eq-true': {
        'is3d': 0, 'nsurf': 1, 'slot0': 1,
        'isect': 1, 'lock': 1, 'eq': 1, 'd3d': 5, 'draw4': 1,
        'x': 100, 'y': 50, 'xa': 20, 'ya': 15, 'px': 3, 'py': 2,
        'rclip': (76, 32, 124, 68),
        'color': 0x00201030,
    },
    # EqualRect FALSE (ours' REAL EqualRect, rClip != rect)
    # -> rTemp (inlined OffsetRect) path, pTemp STACK* token
    't3-eq-false': {
        'is3d': 0, 'nsurf': 1, 'slot0': 1,
        'isect': 1, 'lock': 1, 'eq': 0, 'd3d': 5, 'draw4': 1,
        'x': 5, 'y': 9, 'xa': 40, 'ya': 25, 'px': 7, 'py': 3,
        'rclip': (10, 12, 90, 70),
        'color': 0x00334455,
    },
    # IntersectRect FALSE (ours' REAL compat global: rect cannot
    # intersect rClip): body skipped, common epilogue still eax=1
    't4-isect-false': {
        'is3d': 0, 'nsurf': 1, 'slot0': 1,
        'isect': 0, 'lock': 1, 'eq': 1, 'd3d': 5, 'draw4': 1,
        'x': 0, 'y': 0, 'xa': 10, 'ya': 10, 'px': 0, 'py': 0,
        'rclip': (10, 12, 90, 70),
        'color': 0x00445566,
    },
    # LockSurface FALSE: return FALSE, draw4 + unlock unreached
    't5-lock-false': {
        'is3d': 0, 'nsurf': 1, 'slot0': 1,
        'isect': 1, 'lock': 0, 'eq': 1, 'd3d': 5, 'draw4': 1,
        'x': 200, 'y': 100, 'xa': 50, 'ya': 40, 'px': 5, 'py': 4,
        'rclip': (144, 55, 256, 145),
        'color': 0x00667788,
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    vt = blk_alloc(0x100)          # synthetic CVidMode vtable, slot 0x38
    ch = blk_alloc(0x940)          # CChitin record: +0x91c 3d flag tail
    rd = blk_alloc(0x20)           # const CVIDMODE_RECTICLE_DESCRIPTION&
    rclip = blk_alloc(0x10)        # const CRect& arg
    sarr = blk_alloc(0x10)         # pSurfaces target
    surf = blk_alloc(0x40)         # fake COM surface object
    svt = blk_alloc(0x100)         # fake surface vtable (unlock slot)
    color = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, size, [
        ('rd', rd, 0x20, 'ref'),
        ('rClip', rclip, 0x10, 'ref'),
        ('color', color, 4, 'val'),
    ])

    m.uc.mem_write(color, pack('<I', inp['color']))
    m.uc.mem_write(rclip, pack('<4i', *inp['rclip']))

    # &rd: ptCenter.x/y dwords + xAxis/yAxis/piePieceXOffset/piePieceYOffset
    # shorts.  exe offsets are listing literals; ours resolved live.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        dsc = {k: v[0] for k, v in
               layout.our_offsets(pdb, 'CVIDMODE_RECTICLE_DESCRIPTION')
               .items()}
        at_x = layout.nested_offset(pdb, 'CVIDMODE_RECTICLE_DESCRIPTION',
                                    ('ptCenter', 'x'))
        at_y = layout.nested_offset(pdb, 'CVIDMODE_RECTICLE_DESCRIPTION',
                                    ('ptCenter', 'y'))
        at_xa, at_ya = dsc['xAxis'], dsc['yAxis']
        at_px, at_py = (dsc['piePieceXOffset'],
                        dsc['piePieceYOffset'])
        choff = layout.our_offsets(pdb, 'CChitin')
        voff = layout.our_offsets(pdb, 'CVideo')
        at3d = choff['cVideo'][0] + voff['m_bIs3dAccelerated'][0]
    else:
        at_x, at_y, at_xa, at_ya, at_px, at_py = (0, 4, 0x8, 0xA,
                                                  0x10, 0x12)
        at3d = 0x91C
    m.uc.mem_write(rd + at_x, pack('<i', inp['x']))
    m.uc.mem_write(rd + at_y, pack('<i', inp['y']))
    m.uc.mem_write(rd + at_xa, pack('<h', inp['xa']))
    m.uc.mem_write(rd + at_ya, pack('<h', inp['ya']))
    m.uc.mem_write(rd + at_px, pack('<h', inp['px']))
    m.uc.mem_write(rd + at_py, pack('<h', inp['py']))

    # this: vptr + m_nSurfaces + pSurfaces (ctx['off']: header 009C/00A0
    # literals on the exe side, live PDB offsets on ours)
    m.uc.mem_write(vm, pack('<I', vt))
    m.uc.mem_write(vm + off['m_nSurfaces'], pack('<I', inp['nsurf']))
    m.uc.mem_write(vm + off['pSurfaces'], pack('<I', sarr))
    m.uc.mem_write(sarr + 0, pack('<I', surf if inp['slot0'] else 0))
    m.uc.mem_write(sarr + 4, pack('<I', surf))
    m.uc.mem_write(surf, pack('<I', svt))

    # g_pChitin -> ch; CVideo.m_bIs3dAccelerated (exe +0x91c literal,
    # ours nested live offset)
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', ch))
    m.uc.mem_write(ch + at3d, pack('<I', inp['is3d']))

    # SetRect: exe USER32 stdcall (callee pops 20) through the IAT --
    # stubbed ORIG-side only, inline_ok (ours INLINES the four-int
    # arithmetic at 0x8421f5..0x84224d, no call to intercept; the
    # values are pinned behaviorally via the real intersect/equal math
    # below, see docstring (2)/(3)/(6)).
    if side == 'orig':
        m.add_stub({'name': 'SetRect', 'addr': IAT_SETRECT, 'kind': 'iat',
                    'conv': 'stdcall', 'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True,
                    'arg_masks': [0, None, None, None, None]})
    # IntersectRect / EqualRect: orig-side USER32 twins, ret-only with
    # inline_ok (the fixture supplies the answers USER32 would give);
    # OURS side runs the REAL compat ::IntersectRect global
    # (?IntersectRect@@YAHPAURECT@@PBU1@1@Z 0x496b70) and the REAL
    # CRect::EqualRect (0x842b90) -- no stubs there.
    if side == 'orig':
        m.add_stub({'name': 'IntersectRect', 'addr': IAT_ISECT,
                    'kind': 'iat', 'conv': 'stdcall', 'nargs': 3,
                    'pop': 12, 'default': {'ret': inp['isect']},
                    'inline_ok': True, 'arg_masks': [0, 0, 0]})
        m.add_stub({'name': 'EqualRect', 'addr': IAT_EQRECT,
                    'kind': 'iat', 'conv': 'stdcall', 'nargs': 2,
                    'pop': 8, 'default': {'ret': inp['eq']},
                    'inline_ok': True, 'arg_masks': [0, 0]})
    # DrawRecticle3d(this, &rd, &rClip, color): all real tokens.
    m.add_stub({'name': 'DrawRecticle3d', 'addr': addrs['d3d_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'default': {'ret': inp['d3d']}})
    # LockSurface(this, 0, &ddsd, &rClipped): &ddsd stack local ->
    # masked; the 0 and this compare as tokens.
    m.add_stub({'name': 'LockSurface', 'addr': addrs['lock_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'default': {'ret': inp['lock']},
                'arg_masks': [None, None, 0, None]})
    # the 4-arg draw, devirtualized at each side's OWN slot: exe
    # [edx+0x38] (0x7988ed), ours [eax+0x34] (0x842344).  &copy/&ddsd
    # masked; pTemp deliberately UNMASKED -- NULL (EqualRect TRUE,
    # ours' real verdict) records 0x0, the rTemp stack pointer records
    # STACK* on both sides (t2 vs t3 discriminator); color compares.
    disp4 = {'name': 'DrawRecticle4', 'conv': 'thiscall', 'nargs': 4,
             'pop': 16, 'default': {'ret': inp['draw4']},
             'arg_masks': [None, 0, 0, None, None]}
    m.add_stub(dict(disp4, addr=vt + (0x34 if side == 'ours' else 0x38),
                    kind='iat'))
    # the unlock: exe COM stdcall Unlock at slot +0x80 (this + lpSurface
    # on the stack); ours runs real UnLockSurface whose shim vcall hits
    # slot +0x0C thiscall (this in ECX, lpSurface on the stack).  Same
    # recorded tokens: the planted surf block + lpSurface 0.
    if side == 'orig':
        m.add_stub({'name': 'Unlock', 'addr': svt + 0x80, 'kind': 'iat',
                    'conv': 'stdcall', 'nargs': 2, 'pop': 8,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'Unlock', 'addr': svt + 0x0C, 'kind': 'iat',
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'default': {'ret': 0}})
    return m
