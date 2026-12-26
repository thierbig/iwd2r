"""CMessageChangeStat::CMessageChangeStat (exe 0x453740) - thiscall(WORD stat, DWORD value,
BOOLEAN modify, caller, target): +4 target, +8 caller, +0xC the stat as a word,
+0xE the value (not aligned), +0x12 the flag as a byte.

The arguments are pushed as full dwords with something in the upper bits, so a
member of the wrong width or in the wrong place shows in the object.  The vtable
pointer is each image's own and compared as "stored at +0".
"""
import struct

CASE = {
    'name': 'CMessageChangeStat::CMessageChangeStat',
    'short': 'CMessageChangeStat constructor',
    'exe': 0x453740,
    'ours': ('map', '??0CMessageChangeStat@@QAE@GIEHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x14,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'ptr',
}

ARGS = ('stat', 'value', 'modify', 'caller', 'target')
SETS = {
    'distinct': dict(stat=0x71111, value=0x82222, modify=0x93333, caller=0xa4444, target=0xb5555),
    'zero': dict(stat=0x0, value=0x0, modify=0x0, caller=0x0, target=0x0),
    'ones': dict(stat=0xffffffff, value=0xffffffff, modify=0xffffffff, caller=0xffffffff, target=0xffffffff),
    'high-bits': dict(stat=0x80000080, value=0x80000081, modify=0x80000082, caller=0x80000083, target=0x80000084),
    'wide-low': dict(stat=0x12340000, value=0x12340001, modify=0x12340002, caller=0x12340003, target=0x12340004),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [(n, blk_alloc(4), 4, 'val') for n in ARGS])
    for n in ARGS:
        m.set_arg(n, 0, struct.pack('<I', inp[n]))
    return m
