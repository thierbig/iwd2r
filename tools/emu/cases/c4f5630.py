"""0x4F5630 CMessageEnterStoreMode::~CMessageEnterStoreMode.

Vanilla (evidence docs/evidence/4F5630.md): SEH frame (tib+stack writes,
dropped), then TWO CString_Destruct calls -- VC6 inlined both member
~CAIObjectType bodies, leaving direct CString_Destruct at the embedded
CStrings (CAIObjectType m_sName at its +0): receivers this+0x48
(m_cAICustomer, reverse member order) and this+0xC (m_cAIProprietor) --
then the base vtable store `mov [ecx], 0x847b40` and a bare ret.
Ours (src/CMessage.cpp:14680) has an empty dtor body: the generated code
runs the same reverse-order member destruction (~CAIObjectType x2, each
empty, destroying only its m_sName) and ~CResRef is trivial.

The CString member dtor is a real compared call on both sides: exe
CString_Destruct 0x7FCC1A, ours the map-named ??1CString@@QAE@XZ --
both intercepted under the same stub name 'CString::~CString' at their
own addresses.  vptr_norm so the vtable store compares as "a vptr was
stored at offset 0"; returns 'void' (bare ret).  sizeof 0x8C both sides
(m_cAIProprietor 0x0C..0x47, m_cAICustomer 0x48..0x83, m_cResStore
0x84..0x8B; CMessage.h:988).

Sets: all-zero this and garbage-preseeded this (35 dwords) -- no branch
on member content (the VC6 refcount/heap release lives inside the
stubbed member dtor on both sides).
"""

import struct

CASE = {
    'name': 'CMessageEnterStoreMode::~CMessageEnterStoreMode',
    'short': 'MsgEnterStoreMode::dtor',
    'exe': 0x4F5630,
    'ours': 'CMessageEnterStoreMode::~CMessageEnterStoreMode',
    'convention': 'thiscall',
    'this_class': 'CMessageEnterStoreMode',
    'this_size': 0x8C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'str_orig': 0x7FCC1A,
              'str_ours': ('map', '??1CString@@QAE@XZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp.get('seed') is not None:
        m.set_this(0, struct.pack('<35I', *inp['seed']))
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['str_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0})
    return m


SETS = {
    'set1-zeroed': dict(seed=None),
    'set2-garbage': dict(seed=[0xDEADBEEF, 0x11111111, 0x22222222,
                               0x33333333, 0x44444444, 0x55555555,
                               0x66666666, 0x77777777, 0x88888888,
                               0x99999999, 0xAAAAAAAA, 0xBBBBBBBB,
                               0xCCCCCCCC, 0xDDDDDDDD, 0xEEEEEEEE,
                               0x12345678, 0x23456789, 0x3456789A,
                               0x456789AB, 0x56789ABC, 0x6789ABCD,
                               0x789ABCDE, 0x89ABCDEF, 0x9ABCDEF0,
                               0xABCDEF01, 0xBCDEF012, 0xCDEF0123,
                               0xDEF01234, 0xEF012345, 0xF0123456,
                               0x01234567, 0x13579BDF, 0x2468ACE0,
                               0x7FCC1AA, 0x7FCD07B]),
}
