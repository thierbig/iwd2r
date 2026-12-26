"""CMessageSetAreaType::CMessageSetAreaType (exe 0x4536B0) - thiscall(WORD type, caller, target):
+4 target, +8 caller, +0xC the type as a word.

The arguments are pushed as full dwords with something in the upper bits, so a
member of the wrong width or in the wrong place shows in the object.  The vtable
pointer is each image's own and compared as "stored at +0".
"""
import struct

CASE = {
    'name': 'CMessageSetAreaType::CMessageSetAreaType',
    'short': 'CMessageSetAreaType constructor',
    'exe': 0x4536b0,
    'ours': ('map', '??0CMessageSetAreaType@@QAE@GHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'ptr',
}

ARGS = ('type', 'caller', 'target')
SETS = {
    'distinct': dict(type=0x71111, caller=0x82222, target=0x93333),
    'zero': dict(type=0x0, caller=0x0, target=0x0),
    'ones': dict(type=0xffffffff, caller=0xffffffff, target=0xffffffff),
    'high-bits': dict(type=0x80000080, caller=0x80000081, target=0x80000082),
    'wide-low': dict(type=0x12340000, caller=0x12340001, target=0x12340002),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [(n, blk_alloc(4), 4, 'val') for n in ARGS])
    for n in ARGS:
        m.set_arg(n, 0, struct.pack('<I', inp[n]))
    return m
