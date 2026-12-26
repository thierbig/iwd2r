"""0x796050 CVidMode::DrawEllipse (4-arg entry) -- 3d gate + clip + lock.

exe shape (listing /tmp/t110/exe796050.txt): thiscall, ret 0x10, 4 stack
args &CPoint pt &CSize axis &CRect rClip COLORREF color.  Flow:
(1) g_pChitin [0x8cf6d8] dword [chitin+0x91c] m_bIs3dAccelerated nonzero
-> call 0x7BC580 DrawEllipse3d(&pt,&axis,&rClip,color) and RETURN ITS EAX
(callee-cleans thiscall: NO add esp,0x10 after the call at 0x79608c --
796091 pop edi/796092 pop esi/796093 pop ebx/796094 add esp,0xa4/
79609a ret 0x10).  ours' thunk 0x40794b hits its real
?DrawEllipse3d@CVidMode@@QAEHABVCPoint@@ABVCSize@@ABVCRect@@I@Z
(CVideo3d.obj 0x82a200), same thiscall-clean signature, and passes
POINTERS TO ITS OWN FRAME COPIES ([ebp-0x84]/[ebp-0x8c]/[ebp-0x88],
0x83dc8c..0x83dc97) where the exe passes the planted arg blocks -- so
the DrawEllipse3d stub masks all three pointer args (the ret token is
the pinned contract).  ours also has an EXTRA PRELUDE (0x83dc13..0x83dc78):
global 0xecbf94 != NULL -> vcall [obj+0x10], then a vcall [obj+0x28]
(pt.x, pt.y, axis.cx, axis.cy, color) whose BOOL short-circuits to the
common exit; that global is BSS under the emulator, so the whole prelude
is skipped on ours by construction (disclosed; the exe has no analog).
(2) both sides' 3d gate reads [g_pChitin+0x91c] -- the exe literal at
0x79605e and OURS at 0x83dc83 (cmp dword ptr [eax+0x91c],0): same slot,
written via the live nested offset (layout cVideo/m_bIs3dAccelerated),
which lands on 0x91c.  (3) 2d: SetRect (&r, x-cx-1, y-cy-1, x+cx+1,
y+cy+1) via IAT [0x8474cc] at 0x7960cd.  ours INLINES the four-int
arithmetic (0x83dcb0..0x83dcf5 straight into its frame, no SetRect
call, verified in ours' disassembly), so SetRect is stubbed orig-side
only with inline_ok and the values are pinned BEHAVIORALLY: see the
IntersectRect/EqualRect note below.  (4) IntersectRect via IAT
[0x8474d0] at 0x7960e5 (&rClipped,&r,rClip); FALSE -> je 0x7961b6,
common epilogue sets eax=1.  ours calls the compat GLOBAL ::IntersectRect
(?IntersectRect@@YAHPAURECT@@PBU1@1@Z, cdecl caller-cleans,
call 0x412bc5 -> `add esp,0xc` at 0x83dd0f) and lets it run REAL against
the planted rClip -- t4 plants a rect that cannot intersect rClip, and
if ours' inlined SetRect arithmetic were off the real call would return
nonzero and ours would make lock/draw5 calls the exe never makes (DIFF).
(5) ddsd (0x6c bytes) at [esp-0x6c] exe / [ebp-0x80] ours: dwSize=0x6c
(0x796102 mov [esp+0x50],0x6c / 0x83dd2a mov [ebp-0x80],0x6c), then
LockSurface(0,&ddsd,&rClipped) 0x799FA0 at 0x79610a / ours thunk
0x40cdec; FALSE -> eax=0 ret.  (6) EqualRect via IAT [0x8474f4] at
0x796125 (rClip,&r); TRUE -> xor eax (pTemp=NULL) jmp 0x796167, FALSE
-> rTemp = rClipped minus r.left/r.top on ALL FOUR fields (exe
0x796133..0x796163, ours 0x83dd6e..0x83ddaa with the rTemp frame slot
pre-zeroed at 0x83dd5d), pTemp=&rTemp.  ours runs its REAL CRect::
EqualRect (?EqualRect@CRect@@QBEHPBURECT@@@Z, thunk 0x41fdf7) on the
planted rClip pointer (kept in [ebp-0x88] as the POINTER, 0x83dc3e):
t2 plants rClip == the listing arithmetic result so ours' real
EqualRect must return TRUE -- any wrong +/-1 in ours' inlined SetRect
flips ours' pTemp from NULL to STACK* inside the recorded draw5 call
(DIFF).  (7) vcall DrawEllipse5(&tmp, axis, &ddsd, pTemp, color) with
tmp={axis.cx, axis.cy} (exe [esp-0xa4], ours [ebp-0x94] built from the
axis copy 0x83ddbb..0x83ddc7) -- EXE slot 0x84 (call [edx+0x84]
0x79618c), OURS slot 0x88 (call [eax+0x88] 0x83ddd8; different vtable
layouts per side, each side's synthetic vtable carries the iat stub on
the slot ITS side uses); &tmp/&ddsd are stack locals (masked), axis and
color compare as real tokens, and pTemp is LEFT UNMASKED as a raw
token: NULL records 0x0 on both sides in t2/t6, the rTemp stack
pointer records STACK* on both sides in t3 -- exactly the EqualRect
verdict pin.  (8) unlock tail INLINED in the exe: [ebx+0x9c]
m_nSurfaces test jbe-skip, [ebx+0xa0] pSurfaces[0] je-skip, COM Unlock
vcall [surf_vtbl+0x80] stdcall (surf + lpSurface on the stack;
lpSurface read from ddsd+0x24 -- exe 0x7961a8 mov edx,[esp+0x68] is
ddsd[0x24], ours 0x83ddde push [ebp-0x5c] with ddsd at [ebp-0x80] is
the SAME +0x24 field -- and stays 0 on BOTH sides: the LockSurface
stub never fills it).  ours runs REAL UnLockSurface (map
?UnLockSurface@CVidMode@@QAEHIPAX@Z, src/CVidMode.cpp 1699
"NOTE: Uninline.", thunk 0x40b131) whose body holds the same guards
and ends in the shim vcall slot +0x0C -- identical row-11/row-17
wiring.  IntersectRect / EqualRect are stubbed ORIG-side only,
ret-only with inline_ok (the fixture supplies the USER32 answers the
exe would get); ours runs the real compat math so no ours-side record
exists.  Plain stubs return via 'default': {'ret': v} -- machine.py's
_apply_stub plain-action branch reads spec['default']['ret'] (a bare
spec['ret'] on a no-action stub is clobbered to 0; machine.py
668-673).  The pinned contract: call order (LockSurface, draw5,
unlock; or DrawEllipse3d alone; or lock+draw5 without unlock; or
nothing on the skip paths), the intersect/equal/lock branch decisions
with ours' half carried by REAL rect math, the draw5 color + pTemp
NULL/STACK* token, the unlock tail guards, and the return.

Sets (rclip = the planted const CRect& arg, chosen per set; the
computed rect is (x-cx-1, y-cy-1, x+cx+1, y+cy+1)):
t1 3d rc passthrough; t2 rClip==(79,34,121,66) == the rect for
pt=(100,50) axis=(20,15) (real EqualRect TRUE, pTemp NULL, draw5+
unlock); t3 rClip=(10,12,90,70) vs rect (-36,-17,46,35) (real
EqualRect FALSE, rTemp path, draw5 pTemp STACK*, unlock); t4 rClip
cannot intersect rect (-11,-11,11,11) (real IntersectRect returns 0,
body skipped, still returns TRUE, zero stubbed calls); t5 rClip==rect
but LockSurface-FALSE (returns FALSE, draw5+unlock unreached);
t6 nsurf=0 (draw5 runs, unlock tail skipped on both sides).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVidMode::DrawEllipse (4-arg entry)',
    'short': '3d gate / SetRect / IntersectRect / LockSurface / '
             'EqualRect / slot-0x84 draw5 / unlock tail guard',
    'exe': 0x796050,
    'ours': ('map', '?DrawEllipse@CVidMode@@UAEHABVCPoint@@ABVCSize@@'
                    'ABVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,
    'members': ('m_nSurfaces', 'pSurfaces'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,        # g_pChitin
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'd3d_orig': 0x7BC580,            # CVidMode::DrawEllipse3d
        'd3d_ours': ('map', '?DrawEllipse3d@CVidMode@@QAEHABVCPoint@@'
                            'ABVCSize@@ABVCRect@@I@Z'),
        'lock_orig': 0x799FA0,           # CVidMode::LockSurface
        'lock_ours': ('map',
                      '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@'
                      'ABVCRect@@@Z'),
    },
    'returns': 'u32',
}

# exe USER32 IAT slots (listing: call dword ptr [0x8474cc]/[0x8474d0]/
# [0x8474f4] at 0x7960cd/0x7960e5/0x796125; 5-arg rect-set / 3-arg
# rect-inter / 2-arg rect-equal -- the same slots row-17's DrawRecticle
# used).
IAT_SETRECT = 0x8474CC
IAT_ISECT = 0x8474D0
IAT_EQRECT = 0x8474F4

SETS = {
    # 3d accelerated: call DrawEllipse3d, its rc IS the return
    't1-3d': {
        'is3d': 1, 'nsurf': 1, 'slot0': 1,
        'isect': 1, 'lock': 1, 'eq': 1, 'd3': 5, 'draw5': 1,
        'x': 100, 'y': 50, 'cx': 20, 'cy': 15,
        'rclip': (10, 12, 90, 70),
        'color': 0x00F0AA44,  # lint: ok GDI COLORREF draw color
    },
    # happy path: clip ok, lock ok, REAL EqualRect TRUE -> pTemp NULL,
    # draw5 + unlock
    't2-eq-true': {
        'is3d': 0, 'nsurf': 1, 'slot0': 1,
        'isect': 1, 'lock': 1, 'eq': 1, 'd3': 5, 'draw5': 1,
        'x': 100, 'y': 50, 'cx': 20, 'cy': 15,
        'rclip': (79, 34, 121, 66),
        'color': 0x00201030,
    },
    # EqualRect FALSE (ours' REAL EqualRect, rClip != rect)
    # -> rTemp path, pTemp STACK* token, draw5 + unlock
    't3-eq-false': {
        'is3d': 0, 'nsurf': 1, 'slot0': 1,
        'isect': 1, 'lock': 1, 'eq': 0, 'd3': 5, 'draw5': 1,
        'x': 5, 'y': 9, 'cx': 40, 'cy': 25,
        'rclip': (10, 12, 90, 70),
        'color': 0x00334455,
    },
    # IntersectRect FALSE (ours' REAL compat global: rect cannot
    # intersect rClip): body skipped, common epilogue still eax=1
    't4-isect-false': {
        'is3d': 0, 'nsurf': 1, 'slot0': 1,
        'isect': 0, 'lock': 1, 'eq': 1, 'd3': 5, 'draw5': 1,
        'x': 0, 'y': 0, 'cx': 10, 'cy': 10,
        'rclip': (10, 12, 90, 70),
        'color': 0x00445566,
    },
    # LockSurface FALSE: return FALSE, draw5 + unlock unreached
    't5-lock-false': {
        'is3d': 0, 'nsurf': 1, 'slot0': 1,
        'isect': 1, 'lock': 0, 'eq': 1, 'd3': 5, 'draw5': 1,
        'x': 200, 'y': 100, 'cx': 50, 'cy': 40,
        'rclip': (249, 59, 351, 141),
        'color': 0x00667788,
    },
    # m_nSurfaces 0: draw5 runs, unlock tail skipped on both sides
    't6-unlock-skip': {
        'is3d': 0, 'nsurf': 0, 'slot0': 0,
        'isect': 1, 'lock': 1, 'eq': 1, 'd3': 5, 'draw5': 1,
        'x': 300, 'y': 200, 'cx': 10, 'cy': 8,
        'rclip': (289, 191, 311, 209),
        'color': 0x00778899,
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
    vt = blk_alloc(0x100)          # synthetic CVidMode vtable, slots 0x84/0x88
    ch = blk_alloc(0x940)          # CChitin record: +0x91c 3d flag tail
    pt = blk_alloc(8)              # const CPoint& arg
    ax = blk_alloc(8)              # const CSize& arg
    rclip = blk_alloc(0x10)        # const CRect& arg
    sarr = blk_alloc(0x10)         # pSurfaces target
    surf = blk_alloc(0x40)         # fake COM surface object
    svt = blk_alloc(0x100)         # fake surface vtable (unlock slot)
    color = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, size, [
        ('pt', pt, 8, 'ref'),
        ('axis', ax, 8, 'ref'),
        ('rClip', rclip, 0x10, 'ref'),
        ('color', color, 4, 'val'),
    ])

    m.uc.mem_write(color, pack('<I', inp['color']))
    m.uc.mem_write(pt, pack('<2i', inp['x'], inp['y']))
    m.uc.mem_write(ax, pack('<2i', inp['cx'], inp['cy']))
    m.uc.mem_write(rclip, pack('<4i', *inp['rclip']))

    # this: vptr + m_nSurfaces + pSurfaces (ctx['off']: header 009C/00A0
    # literals on the exe side, live PDB offsets on ours)
    m.uc.mem_write(vm, pack('<I', vt))
    m.uc.mem_write(vm + off['m_nSurfaces'], pack('<I', inp['nsurf']))
    m.uc.mem_write(vm + off['pSurfaces'], pack('<I', sarr))
    m.uc.mem_write(sarr + 0, pack('<I', surf if inp['slot0'] else 0))
    m.uc.mem_write(sarr + 4, pack('<I', surf))
    m.uc.mem_write(surf, pack('<I', svt))

    # g_pChitin -> ch; CVideo.m_bIs3dAccelerated (exe +0x91c literal,
    # ours nested live offset -- both sides' compiled gates read +0x91c:
    # exe 0x79605e, ours 0x83dc83)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        choff = layout.our_offsets(pdb, 'CChitin')
        voff = layout.our_offsets(pdb, 'CVideo')
        at3d = choff['cVideo'][0] + voff['m_bIs3dAccelerated'][0]
    else:
        at3d = 0x91C
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', ch))
    m.uc.mem_write(ch + at3d, pack('<I', inp['is3d']))

    # SetRect: exe USER32 stdcall (callee pops 20) through the IAT --
    # stubbed ORIG-side only, inline_ok (ours INLINES the four-int
    # arithmetic at 0x83dcb0..0x83dcf5, no call to intercept; the
    # values are pinned behaviorally via the real intersect/equal math
    # below, see docstring (3)/(4)/(6)).
    if side == 'orig':
        m.add_stub({'name': 'SetRect', 'addr': IAT_SETRECT, 'kind': 'iat',
                    'conv': 'stdcall', 'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True,
                    'arg_masks': [0, None, None, None, None]})
    # IntersectRect / EqualRect: orig-side USER32 twins, ret-only with
    # inline_ok (the fixture supplies the answers USER32 would give);
    # OURS side runs the REAL compat ::IntersectRect global
    # (?IntersectRect@@YAHPAURECT@@PBU1@1@Z, cdecl caller-cleans,
    # call 0x412bc5 -> add esp,0xc at 0x83dd0f) and the REAL
    # CRect::EqualRect (thunk 0x41fdf7) -- no stubs there.
    if side == 'orig':
        m.add_stub({'name': 'IntersectRect', 'addr': IAT_ISECT,
                    'kind': 'iat', 'conv': 'stdcall', 'nargs': 3,
                    'pop': 12, 'default': {'ret': inp['isect']},
                    'inline_ok': True, 'arg_masks': [0, 0, 0]})
        m.add_stub({'name': 'EqualRect', 'addr': IAT_EQRECT,
                    'kind': 'iat', 'conv': 'stdcall', 'nargs': 2,
                    'pop': 8, 'default': {'ret': inp['eq']},
                    'inline_ok': True, 'arg_masks': [0, 0]})
    # DrawEllipse3d(this, &pt, &axis, &rClip, color): exe passes the
    # planted arg blocks, ours passes frame copies
    # ([ebp-0x84]/[ebp-0x8c]/[ebp-0x88], 0x83dc8c..0x83dc97) -- the
    # pointer args are masked, the ret token is the contract.
    m.add_stub({'name': 'DrawEllipse3d', 'addr': addrs['d3d_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 4,
                'pop': 16, 'default': {'ret': inp['d3']},
                'arg_masks': [None, 0, 0, 0]})
    # LockSurface(this, 0, &ddsd, &rClipped): &ddsd stack local ->
    # masked; the 0 and this compare as tokens.
    m.add_stub({'name': 'LockSurface', 'addr': addrs['lock_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'default': {'ret': inp['lock']},
                'arg_masks': [None, None, 0, None]})
    # the 5-arg draw, devirtualized at each side's OWN slot: exe
    # [edx+0x84] (0x79618c), ours [eax+0x88] (0x83ddd8).  &tmp/&ddsd
    # masked; axis + color UNMASKED (real planted block / real value);
    # pTemp deliberately UNMASKED -- NULL (EqualRect TRUE, ours' real
    # verdict) records 0x0, the rTemp stack pointer records STACK* on
    # both sides (t2/t6 vs t3 discriminator).
    disp5 = {'name': 'DrawEllipse5', 'conv': 'thiscall', 'nargs': 5,
             'pop': 20, 'default': {'ret': inp['draw5']},
             'arg_masks': [None, 0, None, 0, None, None]}
    m.add_stub(dict(disp5, addr=vt + (0x88 if side == 'ours' else 0x84),
                    kind='iat'))
    # the unlock: exe COM stdcall Unlock at slot +0x80 (this + lpSurface
    # on the stack; lpSurface read from ddsd+0x24 both sides -- exe
    # 0x7961a8 [esp+0x68], ours 0x83ddde [ebp-0x5c] -- and stays 0: the
    # LockSurface stub never fills it).  ours runs real UnLockSurface
    # (thunk 0x40b131) whose shim vcall hits slot +0x0C thiscall (this
    # in ECX, lpSurface on the stack).  Same recorded tokens: the
    # planted surf block + lpSurface 0.
    if side == 'orig':
        m.add_stub({'name': 'Unlock', 'addr': svt + 0x80, 'kind': 'iat',
                    'conv': 'stdcall', 'nargs': 2, 'pop': 8,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'Unlock', 'addr': svt + 0x0C, 'kind': 'iat',
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'default': {'ret': 0}})
    return m
