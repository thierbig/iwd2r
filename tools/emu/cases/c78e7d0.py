"""0x78E7D0 CChitin::GetSavedBitsPerPixel() -> UINT.

Exe: call [vtable+0xa0] (GetIniFileName), then GetPrivateProfileIntA
("Program Options", "BitsPerPixel", word [0x85de2c] = 16, that name) through
the import at 0x847310; its result is returned whole.

A synthetic vtable answers slot +0xa0 with a per-set name and trips on every
other slot.  The ini read is stubbed on both sides and records its four
arguments by content.
"""

import struct

CASE = {
    'name': 'CChitin::GetSavedBitsPerPixel',
    'short': 'GetSavedBitsPerPixel',
    'exe': 0x78E7D0,
    'ours': ('map', '?GetSavedBitsPerPixel@CChitin@@UAEIXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': (),
    'field_mapped': False,
    'extra': {
        'ini_orig': 0x847310,
        'ini_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]
    from machine import STUB_PAGE
    vt = blk_alloc(0x200)
    ini = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    name, trip = STUB_PAGE + 0x400, STUB_PAGE + 0x440
    m.uc.mem_write(ini, inp['ini'] + b'\0')
    m.uc.mem_write(vt, struct.pack('<I', trip) * 0x80)
    m.uc.mem_write(vt + 0xA0, struct.pack('<I', name))
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.add_stub({'name': 'CChitin::GetIniFileName', 'kind': 'code',
                'addr': name, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': ini}})
    m.add_stub({'name': 'unhooked vtable slot', 'kind': 'code',
                'addr': trip, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    orig = side == 'orig'
    m.add_stub({'name': 'GetPrivateProfileIntA',
                'kind': 'iat' if orig else 'code',
                'addr': addrs['ini_' + side],
                'conv': 'stdcall' if orig else 'cdecl',
                'nargs': 4, 'pop': 16 if orig else 0,
                'arg_cstr': [True, True, False, True],
                'default': {'ret': inp['value']}})
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'default': {'ini': b'./Icewind2.ini', 'value': 16},
    '24-bit': {'ini': b'Chitin.ini', 'value': 24},
    'wide-result': {'ini': b'Chitin.ini', 'value': 4294901792},
}
