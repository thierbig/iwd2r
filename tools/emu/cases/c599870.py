"""0x599870 CGameObjectArray::CGameObjectArray(short, short) -> this,
differential emu.

Vanilla (0x599870-0x59995C): SEH prologue, CCriticalSection subobject
ctor 0x7E6C5E at this+0 (push 0 flag path, watched inline_ok, zeroes
the m_hObject dword at +4), CCriticalSection vptr 0x848218 into +0
(0x59989C), InitializeCriticalSection on this+8 via IAT 0x8472D4
(0x5998A2, stubbed no-op inline_ok -- real OS lock state is not
emulatable and ours' m_sect stays planted-zero), m_nArrayGrowSize +0x26
(0x5998B9), UtilAssert 0x780C00 arm when !(startSize>=0 && growSize>0)
(0x5998C4, unreached), m_nArraySize +0x24 = 0, m_nMaxArrayIndex +0x28 =
-1 (word), m_nNextObjectId +0x2A = 0, m_deletedListHead +0x2C = -1
(word), operator new(startSize*12) 0x7FC95B (call 0x5998F9, entry is
12 bytes pack(2)), NULL arm (0x599901-0x59993A: m_pArray +0x20 = eax,
m_nArraySize only set when non-null), inline CGameObjectArrayEntry
ctor loop writing word/byte 0 at +0..+5, word -1 at +6, dword -1 at
+8, stride 0xC (0x59990C-0x599930), `mov eax,esi; ret 8`.

Ours (map ??0CGameObjectArray@@QAE@FF@Z, the ctor in
src/CGameObjectArray.cpp): /GS prologue, CCriticalSection ctor INLINED
(same TU compat/mfc_sync.h): vptr 0xc526dc into +0 (vptr_norm zaps),
`new std::recursive_mutex` (0x30 bytes) through the scalar
??2@YAPAXI@Z MSVCRT import -- stubbed NULL one-sided (arg_masks [0],
c4102b0/c547900 precedent) so the null arm skips the mutex init and
m_pvMutex +4 lands 0 == exe's m_hObject zero, m_nArrayGrowSize +0x26,
same assert arm (unreached), m_nArraySize/m_nMaxArrayIndex/
m_nNextObjectId/m_deletedListHead (+0x24/+0x28/+0x2A/+0x2C) with the
same word shapes, array new through ??_U@YAPAXI@Z -- a DISTINCT
import from the scalar new, stubbed bump_new so it pairs 1:1 with the
exe's 'operator new' event (same size -> same arena pointer), a
SHORT*12 overflow cmovb arm that is unreachable for any in-range
short, then the per-element ctor loop through the incremental-link
thunk 0x407D79 -> 0x59C190: that body is pure movs with the SAME
word/byte/dword store shapes and stride 0xC as the exe's inline loop,
so it runs native unstubbed and the write streams match 1:1.

Compat divergence (disclosed, c59acc0 pattern): the exe keeps a live
Win32 CRITICAL_SECTION inside the object at +8..+0x20 behind the
CSyncObject/CCriticalSection vptr at +0; our compat CCriticalSection
keeps {vptr, heap impl*} at +0/+4 and the 0x30-byte impl is left
unplanted (the scalar new is failed one-sided).  The impl bytes are
kept out of the comparison: exe CSyncObject ctor watched inline_ok
(its +4 zero matches ours), exe InitializeCriticalSection no-op
inline_ok, ours scalar new NULL inline_ok.  thiscall, two stack args
(shorts pushed as sign-extended dwords, both sides read the low
word), returns 'ptr'; vptr_norm.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObjectArray::CGameObjectArray',
    'short': 'CGameObjectArray::ctor(short, short) -> this',
    'exe': 0x599870,
    'ours': ('map', '??0CGameObjectArray@@QAE@FF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x2E,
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
    'ctor-8x10':   dict(size=8, grow=10),
    'ctor-16x10':  dict(size=16, grow=10),
    'ctor-0x10':   dict(size=0, grow=10),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    scell = blk_alloc(4)
    gcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('start', scell, 4, 'val'), ('grow', gcell, 4, 'val')])
    m.uc.mem_write(scell, pack('<i', inp['size']))
    m.uc.mem_write(gcell, pack('<i', inp['grow']))

    if side == 'orig':
        m.add_watch({'name': 'CCriticalSection::CCriticalSection',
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
        # the null arm keeps m_pvMutex == 0 == exe (c4102b0/c547900)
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
