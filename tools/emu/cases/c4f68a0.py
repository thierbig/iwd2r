"""0x4F68A0 CMessage83::CMessage83(resRef, caller, target).

Field-store ctor with a CResRef member (exe 0x4F68A0..0x4F68F5, docs/
evidence/4F68A0.md): [esi+8] = arg2 (caller), [esi+4] = arg3 (target),
vtable 0x847B40 (in-flight ctor vptr), CResRef default-ctor 0x78A960 on
m_resRef [+0xC], then CResRef operator= 0x78AC30 copying *arg1 into
m_resRef, vtable 0x84CFFC re-stored, SEH frame torn down, ret 0xC.

The CResRef helper chain runs REAL on both sides (the c5140d0 idiom --
exe 0x78A960/0x78AC30 vs ours' ported CResRef ctor/operator=, both plain
8-byte copies with no allocation), so no stubs; the comparison surface
is the this region (ids + 8 name bytes at +0xC) plus the vptr_norm'd
double vtable store.
"""

import struct

CASE = {
    'name': 'CMessage83::CMessage83',
    'short': 'CMessage83-ctor',
    'exe': 0x4F68A0,
    'ours': 'CMessage83::CMessage83',
    'convention': 'thiscall',
    'this_class': 'CMessage83',
    'this_size': 0x10,
    'members': ('m_resRef',),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    resb = blk_alloc(8)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('resRef', resb, 8, 'ref'), ('caller', a2, 4, 'val'),
                 ('target', a3, 4, 'val')])
    m.set_arg('resRef', 0, inp['name'].encode('ascii').ljust(8, b'\0')[:8])
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    # ordinary 8-char resref
    'set1-normal': dict(name='AR1000', caller=1001, target=1002),
    # empty name (all zero bytes)
    'set2-empty': dict(name='', caller=0, target=0),
    # full-width 8 chars, no NUL
    'set3-fullwidth': dict(name='MWITEMS', caller=-1, target=-1),
    # 1-char name, rest NUL
    'set4-minimal': dict(name='X', caller=0x7FFFFFFF, target=-0x80000000),
}
