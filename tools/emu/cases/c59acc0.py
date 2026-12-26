"""0x59ACC0 CGameRemoteObjectArray::CGameRemoteObjectArray(short nSize)
-> this -- the ctor.

Vanilla (0x59ACC0-0x59ADC9): SEH prologue, 6x CResRef::CResRef 0x78A960
on this+0x12 (0x59ACEC-0x59ACF7, +8 per iter), CCriticalSection subobject
ctor 0x7E6C5E at this+0x66 (push 0 flag path, call 0x59AD01, helper runs
native under watch and zeroes the m_hObject dword at +0x6A),
CCriticalSection vptr 0x848218 into +0x66 (0x59AD06),
InitializeCriticalSection on this+0x6E via IAT 0x8472D4 (0x59AD10),
operator new(nSize<<2) 0x7FC95B (call 0x59AD26, size = sign-extended
short * 4), m_pArray +0, NULL arm -> UtilAssert 0x780C00 (0x59AD44,
unreached -- the bump_new stub never fails), m_nArraySize +4 (0x59AD53),
bucket zero-fill loop, +6 word / +8 / +C dwords / +0x10 word zeroed
(0x59AD68-0x59AD74), tail loop from this+0x5A (0x59AD76): 6x CResRef
assign-from-static 0x78AD40 (call 0x59AD90; the source string at
0x8C5CF8 is empty -- first byte NUL -- so every name slot stays zeroed;
the helper's return OR'd with 0xffffffff always yields the 0xffff
firstObject store at 0x59ADA0), playerNum dword 0 x6, firstObject word
0xffff x6, `mov eax,esi; ret 4` (0x59ADC9).

Ours (map ??0CGameRemoteObjectArray@@QAE@F@Z, the CGameRemoteObjectArray
ctor in src/CGameRemoteObjectArray.cpp): same 6x CResRef ctor loop,
compat CCriticalSection vptr into +0x66, operator new(0x30) heap-impl
alloc through the scalar ??2@YAPAXI@Z with a NULL arm (test eax,eax;
je) storing m_pvMutex +0x6A, sign-extended size * 4 with an overflow
cmovb to 0xffffffff, array alloc through ??_U@YAPAXI@Z -- a DISTINCT
symbol from the scalar new, so the two ours-side allocations can be
stubbed independently -- m_pArray +0 / m_nArraySize +4, bucket
zero-fill, +6/+8/+C/+0x10, tail loop with the same assign-from-static
(ours' source static first byte is also NUL) and the 0xffff firstObject
store.

Compat divergence (disclosed, c547900 pattern): the exe keeps a live
Win32 CRITICAL_SECTION inside the object at +0x6E..+0x85 behind the
CSyncObject/CCriticalSection vptr at +0x66, with m_hObject zeroed at
+0x6A; our compat CCriticalSection keeps {vptr, heap impl*} at
+0x66/+0x6A and the 0x30-byte impl lives on the heap.  Both lock
representations are kept out of the comparison: the exe's CSyncObject
ctor is watched inline_ok (its +0x6A zero matches ours), the exe's
InitializeCriticalSection IAT call is stubbed no-op inline_ok (real OS
lock state is not emulatable), ours' scalar operator new is stubbed
NULL one-sided (c4102b0/c547900 precedent) so the NULL arm runs and no
heap impl is planted (nothing leaks -- nothing was allocated), and the
array allocations pair 1:1 as 'operator new' bump_new events (same
size both sides -> same bump pointer).  thiscall, one stack arg
(short, 'val' cell), returns 'ptr'; vptr_norm.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::CGameRemoteObjectArray',
    'short': 'CGameRemoteObjectArray::ctor(short) -> this',
    'exe': 0x59ACC0,
    'ours': ('map', '??0CGameRemoteObjectArray@@QAE@F@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 0x86,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'csync_orig': 0x7E6C5E,
        'ics_orig': 0x8472D4,
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'opnewa_ours': ('map', '??_U@YAPAXI@Z'),
    },
    'returns': 'ptr',
}

SETS = {
    'ctor-size8':  dict(size=8),
    'ctor-size16': dict(size=16),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    szcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('size', szcell, 4, 'val')])
    m.uc.mem_write(szcell, pack('<I', inp['size']))

    if side == 'orig':
        m.add_watch({'name': 'CSyncObject::CSyncObject',
                     'addr': addrs['csync_orig'], 'conv': 'thiscall',
                     'nargs': 2, 'inline_ok': True})
        m.add_stub({'name': 'InitializeCriticalSection', 'kind': 'iat',
                    'addr': addrs['ics_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnew_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    else:
        # scalar new = the compat CCriticalSection heap impl: fail it so
        # the NULL arm keeps m_pvMutex == 0 == exe (c4102b0/c547900)
        m.add_stub({'name': 'operator new (impl)', 'kind': 'code',
                    'addr': addrs['opnew_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # array new = the m_pArray bucket allocation: real bump, pairs
        # 1:1 with the exe's 'operator new' event
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnewa_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new'})

    return m
