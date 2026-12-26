"""0x7928A0 MessageThreadMain(void*) -> void [static, cdecl].

Exe: g_pChitin [0x8cf6d8], push the argument, call [vtable+0x2c]; ret.

A synthetic vtable answers only slot +0x2c; any other slot ends the run
under a different name.  The forwarded argument is compared.
"""

import struct

CASE = {
    'name': 'MessageThreadMain',
    'short': 'MessageThreadMain',
    'exe': 0x7928A0,
    'ours': ('map', '?MessageThreadMain@@YAXPAX@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x10)
    vt = blk_alloc(0x200)
    cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', chitin, 0x10,
                [('userInfo', cell, 4, 'val')])
    target, trip = STUB_PAGE + 0x400, STUB_PAGE + 0x440
    m.uc.mem_write(cell, struct.pack('<I', inp['arg']))
    m.uc.mem_write(vt, struct.pack('<I', trip) * 0x80)
    m.uc.mem_write(vt + 0x2c, struct.pack('<I', target))
    m.uc.mem_write(chitin, struct.pack('<I', vt))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.add_stub({'name': 'CChitin::MessageThreadMain', 'kind': 'code',
                'addr': target, 'conv': 'thiscall', 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'unhooked vtable slot', 'kind': 'code',
                'addr': trip, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    return m


SETS = {
    'null': {'arg': 0},
    'value': {'arg': 305419896},
}
