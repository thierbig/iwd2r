"""0x79BE90 CVidInf::DestroySurfaces -- differential emu case.

thiscall, no args, void.  Releases the nine IDirectDrawSurface slots of
pSurfaces (this+0xA0): FRONT(+4), then BACK(+0) ONLY when
!g_pChitin->m_bFullscreen (byte at chitin+0xE1, exe 0x79BEBF
`cmp byte [eax+0xE1],bl` / jne 0x79BEE2 skips slot +0), then 2(+8),
3(+0xC), 6(+0x18), 7(+0x1C), 4(+0x10), 5(+0x14), 8(+0x20) -- note the
6,7,4,5 order -- each `mov edx,[obj]; push obj; mov edx,[edx];
call [edx+8]` (IUnknown::Release, vtable slot 2) followed by a NULL
store.  Then the VRam sweep: m_pVRamSurfaces (this+0x678, exe
0x79BF9D `cmp dword [esi+0x678],0`) / m_nVRamSurfaces (this+0x67C,
`jle 0x79BFDE` signed gate): Release each element, NULL it
(`inc edi; mov [eax+edi*4-4],ebx`), and finally m_nVRamSurfaces = 0 at
0x79BFDE unconditionally (ours: CVidInf.cpp:565, outside the NULL
checks -- matches).

Ours calls a DIFFERENT ABI at a DIFFERENT slot (built exe
0x83123a `mov eax,[ecx]; call [eax+4]` with this in ECX -- Release at
vtable+4, plain thiscall, nothing pushed), while the exe is COM
__stdcall (`push obj; mov edx,[obj]; call [edx+8]` -- Release at
vtable+8, this pushed, callee rets 4).  So the shared fake vtable
carries BOTH slots (+4 -> ours' STUB_PAGE stub, +8 -> exe's), one
per-side stub each (c405f60 critvt_o/critvt_m pattern).  Distinct fake
surface objects per slot so the calls stream pins the release ORDER.

Sets cover: all-null, fullscreen gate both arms (BACK released vs
skipped), all nine (order pin), pSurfaces==NULL, VRam 0/1/2 entries,
missing VRam array.  exe has NO per-element guard inside the VRam loop
(0x79BFB0 `mov eax,[eax+edi*4]` then straight to Release), so entries
below vn are always non-NULL on both sides.
"""

from struct import pack

CASE = {
    'name': 'CVidInf::DestroySurfaces',
    'short': 'c79be90',
    'exe': 0x79BE90,
    'ours': 'CVidInf::DestroySurfaces',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x700,   # covers pSurfaces 0xA0 .. m_nVRamSurfaces 0x67C
    'members': [],
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    'gpchitin': 0x8CF6D8,  # 0x79BEB5 mov eax,[0x8cf6d8]
    'psurf': 0xA0,         # 0x79BE9B mov eax,[esi+0xa0]
    'bfs': 0xE1,           # chitin byte; 0x79BEBF cmp byte [eax+0xe1],bl
    'vram': 0x678,         # 0x79BF9D cmp dword [esi+0x678],0
    'nvram': 0x67C,        # 0x79BFA4 mov eax,[esi+0x67c]
}

_SETS_BASE = {
    'fs': 0,       # g_pChitin->m_bFullscreen
    'ps': 1,       # pSurfaces array present
    's0': 0, 's1': 0, 's2': 0, 's3': 0,
    's4': 0, 's5': 0, 's6': 0, 's7': 0, 's8': 0,
    'va': 0,       # m_pVRamSurfaces array present
    'vn': 0,       # m_nVRamSurfaces
}

SETS = {
    'all-null': dict(_SETS_BASE),
    'front-only-fullscreen': {**_SETS_BASE, 's1': 1, 'fs': 1},
    'back-released-windowed': {**_SETS_BASE, 's0': 1, 's1': 1},
    'all-nine-windowed': {**_SETS_BASE,
                          **{f's{i}': 1 for i in range(9)}},
    'no-psarray': {**_SETS_BASE, 'ps': 0, 'va': 1, 'vn': 1},
    'vram-two': {**_SETS_BASE, 's2': 1, 'va': 1, 'vn': 2},
    'vram-zero-count': {**_SETS_BASE, 's5': 1, 'va': 1},
    'no-vram-array': {**_SETS_BASE, 's3': 1},
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vi = layout.our_offsets(pdb, 'CVidInf')
        off = {
            'psurf': vi['pSurfaces'][0],
            'vram': vi['m_pVRamSurfaces'][0],
            'nvram': vi['m_nVRamSurfaces'][0],
            'bfs': layout.nested_offset(pdb, 'CChitin', ('m_bFullscreen',)),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # g_pChitin -> one chitin block; only the m_bFullscreen byte is read.
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['bfs'], pack('<B', 1 if inp['fs'] else 0))

    # Shared fake vtable with BOTH Release slots: exe COM __stdcall
    # slot +8 -> STUB_PAGE+0x100 (pushed-this cdecl-shaped stub ret 4),
    # ours thiscall slot +4 -> STUB_PAGE+0x120 (ecx-this stub ret 0).
    # Each image only ever calls its own slot (exe 0x79BED6 [edx+8] /
    # ours 0x83123a [eax+4]).
    rs = STUB_PAGE + 0x100 if side == 'orig' else STUB_PAGE + 0x120
    vt = blk_alloc(0x10)
    m.uc.mem_write(vt + 8, pack('<I', STUB_PAGE + 0x100))
    m.uc.mem_write(vt + 4, pack('<I', STUB_PAGE + 0x120))

    # Nine pSurfaces slots -- objects always allocated (deterministic BLK
    # bump identical on both sides), pointer written per set.  Distinct
    # objects make the calls stream pin the 1,0,2,3,6,7,4,5,8 order.
    objs = [blk_alloc(0x10) for _ in range(9)]
    for i, obj in enumerate(objs):
        m.uc.mem_write(obj, pack('<I', vt))
    psarr = blk_alloc(9 * 4)
    m.uc.mem_write(this + off['psurf'], pack('<I', psarr if inp['ps'] else 0))
    for i in range(9):
        m.uc.mem_write(psarr + 4 * i,
                       pack('<I', objs[i] if inp[f's{i}'] else 0))

    # VRam sweep: array block + three entry objects (exe loop has no
    # per-element NULL guard, so entries below vn stay non-NULL).
    vobjs = [blk_alloc(0x10) for _ in range(3)]
    for obj in vobjs:
        m.uc.mem_write(obj, pack('<I', vt))
    varr = blk_alloc(3 * 4)
    m.uc.mem_write(this + off['vram'], pack('<I', varr if inp['va'] else 0))
    for k in range(3):
        m.uc.mem_write(varr + 4 * k,
                       pack('<I', vobjs[k] if k < inp['vn'] else 0))
    m.uc.mem_write(this + off['nvram'], pack('<i', inp['vn']))

    if side == 'orig':
        m.add_stub({
            'name': 'IDirectDrawSurface::Release', 'kind': 'code',
            'addr': rs, 'conv': 'cdecl', 'nargs': 1, 'pop': 4,
            # COM __stdcall vcall: caller PUSHED this (exe 0x79BED6
            # `push eax; mov edx,[eax]; call [edx+8]`), callee rets 4
            # -- cdecl label reads it as stack arg 0, pop 4 makes the
            # stub ret 4.  Mask the this (same BLK address both sides).
            'arg_masks': [0],
            'default': {'ret': 0},
        })
    else:
        m.add_stub({
            'name': 'IDirectDrawSurface::Release', 'kind': 'code',
            'addr': rs, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            # ours 0x83123a: this in ECX, call [eax+4], nothing pushed
            # -- plain thiscall stub, no pop.
            'arg_masks': [0],
            'default': {'ret': 0},
        })

    return m
