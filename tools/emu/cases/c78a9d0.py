"""0x78A9D0 CResRef::CResRef(BYTE* resRef).

exe 0x78a9d0: reads arg [esp+4], reserves an 8-byte local (sret for
operator=), ecx=this, call 0x78ac50 (operator=(BYTE*): copies 8 bytes in,
upcases until NUL, zero-fills the tail with rep stosd/stosb, returns *this
via the sret — the ctor then just returns this; `this` was written in
place). No MakeUpper call in the ctor itself; the upcase happens inside
operator=. The 78ac7d store target is [esp+8] AFTER push esi = the sret
buffer, NOT a write-back into the caller's resRef.

Ours (src/CResRef.cpp 0x78A9D0): `*this = resRef;` ->
operator=(BYTE*) { memcpy(m_resRef, resRef, 8); MakeUpper(); return *this; }
with MakeUpper zero-filling from i+1 — same shape.

Fixture: zero main-function stubs; arg ('b', buf, 8, 'ref') planted
bytes. Stubs: ours' msvcprt memcpy IAT import (exe inlines the copy;
ours' operator= actually inlines memcpy too, the stub is inert) and
ours' memset IAT import used by MakeUpper's zero-fill tail (exe inlines
rep stosd/stosb) — the memset path only runs on sets whose bytes hold a
NUL, which is itself a flip worth having.
"""
import struct

CASE = {
    'name': 'CResRef::CResRef(BYTE*)',
    'short': 'ctor forwards to operator=(BYTE*), no stubs but memcpy import',
    'exe': 0x78A9D0,
    'ours': ('map', '??0CResRef@@QAE@PAE@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'memcpy_ours': ('import', 'memcpy'),
        'memset_ours': ('import', 'memset'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    bbuf = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('b', bbuf, 8, 'ref')])
    m.uc.mem_write(bbuf, inp['b'])
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'addr': addrs['memcpy_' + side],
                    'kind': 'iat', 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'copy'})
        m.add_stub({'name': 'memset', 'addr': addrs['memset_' + side],
                    'kind': 'iat', 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'fill'})
    return m


SETS = {
    'set1-lower': dict(b=b'ar1000\0\0'),
    'set2-exact-8-no-nul': dict(b=b'magmiss!'),
    'set3-embedded-nul': dict(b=b'ab\0Zxefg'),
    'set4-empty': dict(b=b'\0' * 8),
    'set5-edges-60-7b': dict(b=b'`a{z1234'),
    'set6-high-bit-80': dict(b=b'\x80\x60\x7bup'),
    'set7-already-upper': dict(b=b'AR1001\0\0'),
}
