"""0x4F6920 CMessage84::CMessage84(resRef, caller, target).

The subtype-84 twin of c4f68a0 (docs/evidence/4F6920 disassembly, this
file's survey row): identical body -- [esi+8] = arg2 (caller), [esi+4]
= arg3 (target), in-flight vptr 0x847B40, CResRef default-ctor 0x78A960
on m_resRef [+0xC], operator= 0x78AC30 from *arg1, final vtable
0x84D30C (CMessage84's own, vs CMessage83's 0x84CFFC), ret 0xC.

CResRef helpers run REAL on both sides (c5140d0 idiom), no stubs;
comparison surface = this region (ids + 8 name bytes at +0xC) with
vptr_norm over the double vptr store.  Clone of c4f68a0.
"""

import struct

CASE = {
    'name': 'CMessage84::CMessage84',
    'short': 'CMessage84-ctor',
    'exe': 0x4F6920,
    'ours': 'CMessage84::CMessage84',
    'convention': 'thiscall',
    'this_class': 'CMessage84',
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
    'set1-normal': dict(name='AR4103', caller=2001, target=2002),
    # empty name (all zero bytes)
    'set2-empty': dict(name='', caller=0, target=0),
    # full-width 8 chars, no NUL
    'set3-fullwidth': dict(name='SPWHOST', caller=-1, target=-1),
    # 1-char name, rest NUL
    'set4-minimal': dict(name='Z', caller=0x7FFFFFFF, target=-0x80000000),
}
