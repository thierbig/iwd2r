"""0x797A30 CVidMode::DrawLine -- nSurface wrapper (3d gate + lock/unlock).

exe shape (listing /tmp/t110/exe797a30.txt): thiscall, ret 0x1C, 7 stack
args x1 y1 x2 y2 nSurface &rSurface color.  Flow: (1) g_pChitin [0x8cf6d8]
-> byte [chitin+0x91c] m_bIs3dAccelerated nonzero -> tail-call 0x7BC250
DrawLine3d(x1,y1,x2,y2,&rsurf,color) and return its eax.  (2) cdecl
ClipLine(&y2,&x2,&y1,&x1,&rsurf) 0x795980; FALSE -> return FALSE.
(3) nSurface == -1 asserts (0x780c00, ChVideo.cpp:2391) -- that arm is NOT
driven here: it needs each side's assert machinery stubbed and ours wraps
the value in UINT, so the honest comparison is the docstring disclosure,
not a forged pair.  (4) ddsd local (stack, zero-filled in emu); dwSize
store is a stack write (dropped from the verdict per run_case keep());
LockSurface 0x799FA0(this, nSurface, &ddsd, &rsurf); FALSE -> FALSE.
(5) dispatcher vcall [this] slot 0x94 with 8 stack args x1 y1 x2 y2
&ddsd &rsurf color bClipped=1.  (6) unlock tail INLINED in the exe:
idx >= [this+0x9C] m_nSurfaces -> skip; pSurfaces [this+0xA0] slot NULL ->
skip; else COM Unlock vcall [surf_vtbl+0x80] (stdcall, this on stack,
lpSurface from ddsd+0x24 -- 0: the LockSurface stub never fills it, and
that is 0 on BOTH sides, so the token compares).  ours (src/CVidMode.cpp
0x797A30 port) has the same gates; the unlock tail is a REAL call to
UnLockSurface (map ?UnLockSurface@CVidMode@@QAEHIPAX@Z) whose body
(src/CVidMode.cpp 2343) holds the same bounds + NULL guards and ends in
the shim vcall IDirectDrawSurface::Unlock -- ours' shim slot 3 (+0x0C)
vs exe COM slot 29 (+0x80), thiscall vs stdcall -- so UnLockSurface runs
UNSTUBBED on ours and only the shim vcall is observed.  The recorded
tokens (surf block address + 0 lpSurface) compare EQUAL.

Sets: t1 3d short-circuit; t2 happy path (unlock fires); t3 ClipLine
FALSE; t4 LockSurface FALSE; t5 nSurface >= m_nSurfaces (guard skips
unlock both sides); t6 pSurfaces slot NULL.  Stubs: ClipLine (cdecl,
5 args -- all five are caller-frame pointers, side-different by
construction: masked to 0; the recorded check is the stream + the ret
driven branch), LockSurface (&ddsd masked to 0; nSurface and &rsurf
compare: planted tokens), DrawLine3d (all args real), dispatcher vcall
iat at vt+0x94 on BOTH sides (+ ours fallback code stub at the map
address in case ours' codegen direct-calls the overload -- whichever
fires records the same name/args), COM Unlock iat (orig svt+0x80 stdcall
nargs 2 pop 8 / ours svt+0x0C thiscall nargs 1 pop 4, name 'Unlock' on
both).  g_pChitin planted per side (exe literal / map symbol) with the
3d flag at chitin+0x91c vs layout(CChitin cVideo + CVideo
m_bIs3dAccelerated); m_nSurfaces/pSurfaces via ctx['off'] (header
009C/00A0 on the exe side, live PDB on ours).  The render::Active()
prelude on ours reads a BSS-null global -- no-op by construction in emu.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVidMode::DrawLine (nSurface wrapper)',
    'short': '3d gate / ClipLine / LockSurface / slot-0x94 dispatcher / '
             'unlock tail guard',
    'exe': 0x797A30,
    'ours': ('map', '?DrawLine@CVidMode@@UAEHHHHHIABVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,
    'members': ('m_nSurfaces', 'pSurfaces'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,        # g_pChitin
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'clip_orig': 0x795980,           # CVidMode::ClipLine (cdecl)
        'clip_ours': ('map', '?ClipLine@CVidMode@@SAHAAH000ABVCRect@@@Z'),
        'lock_orig': 0x799FA0,           # CVidMode::LockSurface
        'lock_ours': ('map',
                      '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@'
                      'ABVCRect@@@Z'),
        'd3d_orig': 0x7BC250,            # CVidMode::DrawLine3d
        'd3d_ours': ('map', '?DrawLine3d@CVidMode@@QAEHHHHHABVCRect@@I@Z'),
        'disp8_ours': ('map',
                       '?DrawLine@CVidMode@@UAEHHHHHABUDDSURFACEDESC@@'
                       'ABVCRect@@IE@Z'),
    },
    'returns': 'u32',
}

SETS = {
    # 3d accelerated: tail-call DrawLine3d, its rc IS the return
    't1-3d': {
        'is3d': 1, 'nsurf': 1, 'idx': 0, 'slot0': 1,
        'clip': 1, 'lock': 1, 'disp': 7, 'd3d': 5,
        'x1': 10, 'y1': 20, 'x2': 300, 'y2': 200, 'color': 0x00F0AA44,  # lint: ok GDI COLORREF draw color
    },
    # 2d happy path: clip ok, lock ok, dispatcher rc 7 passthrough,
    # unlock tail fires on the planted surface
    't2-2d': {
        'is3d': 0, 'nsurf': 2, 'idx': 0, 'slot0': 1,
        'clip': 1, 'lock': 1, 'disp': 7, 'd3d': 5,
        'x1': 0, 'y1': 0, 'x2': 99, 'y2': 101, 'color': 0x00201030,
    },
    # ClipLine FALSE -> FALSE before the assert/lock
    't3-clipline-false': {
        'is3d': 0, 'nsurf': 2, 'idx': 0, 'slot0': 1,
        'clip': 0, 'lock': 1, 'disp': 7, 'd3d': 5,
        'x1': -5, 'y1': 7, 'x2': 640, 'y2': -9, 'color': 0x00804020,
    },
    # LockSurface FALSE -> FALSE, dispatcher + unlock unreached
    't4-lock-false': {
        'is3d': 0, 'nsurf': 2, 'idx': 0, 'slot0': 1,
        'clip': 1, 'lock': 0, 'disp': 7, 'd3d': 5,
        'x1': 3, 'y1': 4, 'x2': 5, 'y2': 6, 'color': 0x00112233,
    },
    # nSurface (1) >= m_nSurfaces (1): both guards skip the unlock
    't5-surface-oob': {
        'is3d': 0, 'nsurf': 1, 'idx': 1, 'slot0': 1,
        'clip': 1, 'lock': 1, 'disp': 3, 'd3d': 5,
        'x1': 1, 'y1': 2, 'x2': 3, 'y2': 4, 'color': 0x00445566,
    },
    # pSurfaces[0] NULL: both guards skip the unlock
    't6-slot-null': {
        'is3d': 0, 'nsurf': 2, 'idx': 0, 'slot0': 0,
        'clip': 1, 'lock': 1, 'disp': 3, 'd3d': 5,
        'x1': 7, 'y1': 8, 'x2': 9, 'y2': 10, 'color': 0x00AABBCC,  # lint: ok GDI COLORREF draw color
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    ucw = lambda a, b: None  # noqa: E731  (set below once m exists)

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    vt = blk_alloc(0x100)          # synthetic CVidMode vtable, slot 0x94
    ch = blk_alloc(0x940)          # CChitin record: +0x91c 3d flag tail
    rsurf = blk_alloc(0x10)        # the const CRect& arg
    sarr = blk_alloc(0x10)         # pSurfaces target: 4 slots
    surf = blk_alloc(0x40)         # fake COM surface object
    svt = blk_alloc(0x100)         # fake surface vtable (unlock slot)
    cells = {n: blk_alloc(4) for n in
             ('x1', 'y1', 'x2', 'y2', 'nSurface', 'color')}

    m = Machine(side, pe, addrs[side], 'thiscall', vm, size, [
        ('x1', cells['x1'], 4, 'val'),
        ('y1', cells['y1'], 4, 'val'),
        ('x2', cells['x2'], 4, 'val'),
        ('y2', cells['y2'], 4, 'val'),
        ('nSurface', cells['nSurface'], 4, 'val'),
        ('rsurf', rsurf, 0x10, 'ref'),
        ('color', cells['color'], 4, 'val'),
    ])

    for k in ('x1', 'y1', 'x2', 'y2'):
        m.uc.mem_write(cells[k], pack('<i', inp[k]))
    m.uc.mem_write(cells['nSurface'], pack('<I', inp['idx']))
    m.uc.mem_write(cells['color'], pack('<I', inp['color']))
    m.uc.mem_write(rsurf, pack('<4i', 0, 0, 640, 480))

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
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        choff = layout.our_offsets(pdb, 'CChitin')
        voff = layout.our_offsets(pdb, 'CVideo')
        at3d = choff['cVideo'][0] + voff['m_bIs3dAccelerated'][0]
    else:
        at3d = 0x91C
    m.uc.mem_write(ch + at3d, pack('<I', inp['is3d']))

    # ClipLine: cdecl, 5 pointer args into the caller's frame -- the
    # frame-relative addresses differ per side by construction, so all
    # five are masked; the stream + ret-driven branch are the check.
    # CALLER cleans (add esp,0x14 at 0x797ab4) -> the stub pops nothing.
    m.add_stub({'name': 'ClipLine', 'addr': addrs['clip_' + side],
                'kind': 'code', 'conv': 'cdecl', 'nargs': 5, 'pop': 0,
                'ret': inp['clip'], 'arg_masks': [0, 0, 0, 0, 0]})
    # LockSurface(this, nSurface, &ddsd, &rsurf): &ddsd is a stack local
    # (side-different) -> masked; nSurface + &rsurf compare as tokens.
    m.add_stub({'name': 'LockSurface', 'addr': addrs['lock_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'ret': inp['lock'],
                'arg_masks': [None, None, 0, None]})
    # DrawLine3d(this, x1, y1, x2, y2, &rsurf, color): all real tokens.
    m.add_stub({'name': 'DrawLine3d', 'addr': addrs['d3d_' + side],
                'kind': 'code', 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'ret': inp['d3d']})
    # the 8-arg dispatcher, virtual slot 0x94 on BOTH sides (row 11's
    # 0x797B80 case pins ours' vtable layout); &ddsd masked.  ours gets
    # an identical code stub at its map address as a devirtualization
    # fallback -- whichever shape ours' codegen picked records the same
    # call.
    disp = {'name': 'DrawLine8', 'conv': 'thiscall', 'nargs': 8,
            'pop': 32, 'ret': inp['disp'],
            'arg_masks': [None, None, None, None, None, 0, None, None,
                          None]}
    m.add_stub(dict(disp, addr=vt + 0x94, kind='iat'))
    if side == 'ours':
        m.add_stub(dict(disp, addr=addrs['disp8_ours'], kind='code'))
    # the unlock: exe COM stdcall Unlock at slot +0x80 (this + lpSurface
    # on the stack); ours runs real UnLockSurface whose shim vcall hits
    # slot +0x0C thiscall (this in ECX, lpSurface on the stack).  Same
    # recorded tokens: the planted surf block + lpSurface 0.
    if side == 'orig':
        m.add_stub({'name': 'Unlock', 'addr': svt + 0x80, 'kind': 'iat',
                    'conv': 'stdcall', 'nargs': 2, 'pop': 8, 'ret': 0})
    else:
        m.add_stub({'name': 'Unlock', 'addr': svt + 0x0C, 'kind': 'iat',
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'ret': 0})
    return m
