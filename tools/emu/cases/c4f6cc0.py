"""0x4F6CC0 CMessageStoreDemand::CMessageStoreDemand(resRef, caller, target).

Field-store ctor with a CResRef member (docs/evidence/4F6CC0.md):
[this+8] = caller, [this+4] = target (inlined CMessage base ctor),
CResRef default-ctor + operator= copying *arg1 into m_store [+0xC]
(the helper chain 0x78A960/0x78AC30 runs REAL on both sides -- plain
8-byte copies, no allocation), vtable re-store, ret 0xC.  Ours
(src/CMessage.cpp:27161) matches positionally.

Same shape as the 0x4F68A0 CMessage83 case (c4f68a0.py); the class is
a CResRef (8 name bytes) bigger, this_size 0x14.  Verdict rides on
final state (EQUAL(state)).
"""

import struct

CASE = {
    'name': 'CMessageStoreDemand::CMessageStoreDemand',
    'short': 'CMessageStoreDemand-ctor',
    'exe': 0x4F6CC0,
    'ours': 'CMessageStoreDemand::CMessageStoreDemand',
    'convention': 'thiscall',
    'this_class': 'CMessageStoreDemand',
    'this_size': 0x14,
    # exe PDB carries no member name for the CResRef at +0xC (our
    # `m_store` is an inferred name, cf. the CMessageStoreMarkup NOTE in
    # src/CMessage.h) -- the whole-this state compare covers the 8 name
    # bytes either way.
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    resb = blk_alloc(8)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('resRef', resb, 8, 'ref'), ('caller', a2, 4, 'val'),
                 ('target', a3, 4, 'val')])
    m.set_arg('resRef', 0, inp['name'].encode('ascii').ljust(8, b'\0')[:8])
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    # ordinary 8-char store resref
    'set1-normal': dict(name='STO1000', caller=1001, target=1002),
    # empty name (all zero bytes)
    'set2-empty': dict(name='', caller=0, target=0),
    # full-width 8 chars, no NUL
    'set3-fullwidth': dict(name='MWSTORES', caller=-1, target=-1),
    # 1-char name, rest NUL
    'set4-minimal': dict(name='X', caller=0x7FFFFFFF, target=-0x80000000),
}
