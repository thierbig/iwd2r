"""CMessageSetAreaRestEncounter::CMessageSetAreaRestEncounter (exe 0x453700) - thiscall(WORD day,
WORD night, caller, target): +4 target, +8 caller, +0xC and +0xE the two chances.

The arguments are pushed as full dwords with something in the upper bits, so a
member of the wrong width or in the wrong place shows in the object.  The vtable
pointer is each image's own and compared as "stored at +0".
"""
import struct

CASE = {
    'name': 'CMessageSetAreaRestEncounter::CMessageSetAreaRestEncounter',
    'short': 'CMessageSetAreaRestEncounter constructor',
    'exe': 0x453700,
    'ours': ('map', '??0CMessageSetAreaRestEncounter@@QAE@GGHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'ptr',
}

ARGS = ('day', 'night', 'caller', 'target')
SETS = {
    'distinct': dict(day=0x71111, night=0x82222, caller=0x93333, target=0xa4444),
    'zero': dict(day=0x0, night=0x0, caller=0x0, target=0x0),
    'ones': dict(day=0xffffffff, night=0xffffffff, caller=0xffffffff, target=0xffffffff),
    'high-bits': dict(day=0x80000080, night=0x80000081, caller=0x80000082, target=0x80000083),
    'wide-low': dict(day=0x12340000, night=0x12340001, caller=0x12340002, target=0x12340003),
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
