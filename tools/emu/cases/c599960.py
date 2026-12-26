"""0x599960 CGameObjectArray::~CGameObjectArray -> void, differential emu.

Vanilla (0x599960-0x599A46): SEH prologue, loop while (short)m_nMaxArrayIndex
+0x28 >= 0 (0x599981 jl / 0x5999FD jge): entry = m_pArray +0x20 + idx*12; if
m_objectId word +6 != -1 (0x59999A) -> if m_objectPtr dword +8 non-null
(0x5999A7) call its virtual scalar-deleting dtor through slot 0 of the
object's vtable with flag 1 (0x5999AB-0x5999B1, `push 1; call [edx]`);
then reset +8 = -1 dword (0x5999BD), +6 = -1 word (0x5999CB), shareCounts
word +0 / byte +2 (0x5999DF/0x5999E2), denyCounts word +3 / byte +5
(0x5999F3/0x5999F6) all zero; `dec word [esi+0x28]` (0x5999F9).  Teardown:
if m_pArray non-null `push eax; call 0x7FC984` 1-arg array delete (0x599A0C,
cdecl, caller pops) and +0x20 = 0; DeleteCriticalSection(this+8) via IAT
0x8472D0 (0x599A29); CCriticalSection subobject dtor 0x7E6C89 (0x599A31);
vptr 0x848218 restored at 0x599A23; plain `ret`.

Ours (map ??1CGameObjectArray@@QAE@XZ, ~CGameObjectArray in
src/CGameObjectArray.cpp): loop with the same predicate shapes
(movzx/test ax/js 0x59C1CB, movzx/dec/test cx/jns tail 0x59C23C-0x59C24E),
same m_objectId word compare `cmp word [+6],-1` (0x59C1DE), same null-ptr
guard and the SAME virtual slot-0 dtor dispatch `push 1; call [eax]`
(0x59C1EE-0x59C1F2), then the same five reset stores +8 dword -1 (0x59C200),
+6 word bx, +0 word dx / +2 byte dl, +3 word / +5 byte (0x59C212-0x59C238)
-- identical addresses, widths, values and ORDER to the exe's, so the write
streams match 1:1 including `dec word [esi+0x28]` (0x59C245).  Teardown:
same null-guarded m_pArray delete through thunk 0x404B92 -> jmp 0xBA1B53 =
??3@YAXPAXI@Z (2-arg sized delete, callee is cdecl-shaped here: caller does
`add esp,8`; stubbed action 'free' inline_ok), +0x20 = 0; then the compat
CCriticalSection dtor INLINED (same TU compat/mfc_sync.h): vptr 0xc526dc
into +0 (vptr_norm zaps, exe's 0x848218 store likewise) and
`delete (std::recursive_mutex*)m_pvMutex` as `push 0x30; push [+4]` through
the same ??3@YAXPAXI@Z thunk -- where the exe instead tears down the Win32
CRITICAL_SECTION (DeleteCriticalSection IAT 0x8472D0 no-op inline_ok) and
calls the subobject dtor 0x7E6C89 (no-op inline_ok).  Compat divergence
disclosed (c599870 pattern): ours' m_pvMutex +4 is 0 in this fixture (the
ctor case failed the impl new one-sided), so the ours-side delete is
delete(NULL, 0x30) -- a no-op, and the whole critsect payload +4..+0x20 is
kept out of the comparison on both sides.

Fixture: 0x2E receiver planted with m_pArray -> an arena bucket of n
12-byte entries, m_nMaxArrayIndex +0x28 = n-1 (-1 when n=0); entries get
m_objectId words and, where ptrs[i], a 4-byte fake object whose [obj] is a
1-slot fake vtable whose slot 0 is a shared STUB_PAGE vstub (same address
on both sides, thiscall nargs 1 pop 4, no action) so the virtual dispatch
is compared 1:1 while the real deleting dtor (which would free the fake
object) is modelled symmetrically as nothing.  vptr_norm; returns 'void'.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObjectArray::~CGameObjectArray',
    'short': 'CGameObjectArray::~CGameObjectArray -> void',
    'exe': 0x599960,
    'ours': ('map', '??1CGameObjectArray@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'dcs_orig': 0x8472D0,          # IAT DeleteCriticalSection
        'csdtor_orig': 0x7E6C89,       # CCriticalSection subobject dtor
        'sdel_orig': 0x7FC984,         # 1-arg array delete
        'sdel_ours': ('map', '??3@YAXPAXI@Z'),  # 2-arg sized delete (0x404B92)
        'adel_ours': ('map', '??_V@YAXPAX@Z'),  # m_pArray's delete[]
    },
    'returns': 'void',
}

VT_DTOR = 0x800     # shared fake-object slot-0 dtor vstub (STUB_PAGE + this)

SETS = {
    'dtor-2obj':   dict(n=2, ids=[1, 2], ptrs=[1, 1]),
    'dtor-mixed':  dict(n=3, ids=[5, -1, 7], ptrs=[1, 0, 0]),
    'dtor-empty':  dict(n=0, ids=[], ptrs=[]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    n = inp['n']
    arr = blk_alloc(n * 12) if n else 0
    vt = 0
    objs = []
    objs = [blk_alloc(4) for p in inp['ptrs'] if p]
    if objs:
        vt = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    m.uc.mem_write(this + 0x24, pack('<h', n))          # m_nArraySize
    m.uc.mem_write(this + 0x28, pack('<h', n - 1))      # m_nMaxArrayIndex
    m.uc.mem_write(this + 0x20, pack('<I', arr))        # m_pArray
    if vt:
        m.uc.mem_write(vt, pack('<I', STUB_PAGE + VT_DTOR))
    oi = 0
    for i in range(n):
        base = arr + i * 12
        m.uc.mem_write(base + 6, pack('<h', inp['ids'][i]))
        if inp['ptrs'][i]:
            m.uc.mem_write(base + 8, pack('<I', objs[oi]))
            m.uc.mem_write(objs[oi], pack('<I', vt))
            oi += 1

    if side == 'orig':
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['dcs_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
        m.add_stub({'name': 'CCriticalSection dtor', 'kind': 'code',
                    'addr': addrs['csdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['sdel_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True, 'default': {}})
    else:
        # m_pArray goes through delete[], the 0x30-byte compat impl
        # through the sized scalar delete
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['adel_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True, 'default': {}})
        m.add_stub({'name': 'sized delete', 'kind': 'code',
                    'addr': addrs['sdel_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True, 'default': {}})

    # shared fake-object vstub: the virtual dtor dispatch itself is real
    # compared work; the deleting dtor body is modelled as nothing on
    # both sides
    m.add_stub({'name': 'FakeObj scalar dtor', 'kind': 'code',
                'addr': STUB_PAGE + VT_DTOR, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})

    return m
