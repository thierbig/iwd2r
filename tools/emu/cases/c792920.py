"""0x792920 TimerFunction(UINT, UINT, DWORD_PTR, DWORD_PTR, DWORD_PTR) -> void [static, stdcall].

Exe: SetEvent([g_pChitin+0x2f8] (m_eventTimer)) through the import at 0x847110;
ret 0x14.

The event handle is planted at each side's own offset; the five arguments
are not read.
"""

import struct

CASE = {
    'name': 'TimerFunction',
    'short': 'TimerFunction',
    'exe': 0x792920,
    'ours': ('map', '?TimerFunction@@YGXIIIII@Z'),
    'convention': 'cdecl',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': ('m_eventTimer',),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'set_orig': 0x847110,
        'set_ours': ('map', '?SetEvent@@YAHPAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    chitin = blk_alloc(size)
    cells = [blk_alloc(4) for _ in range(5)]
    m = Machine(side, pe, addrs[side], 'cdecl', chitin, size,
                [(f'a{i}', c, 4, 'val') for i, c in enumerate(cells)])
    m.uc.mem_write(chitin, b'\xEE' * size)
    m.set_this(ctx['off'][side]['m_eventTimer'],
               struct.pack('<I', inp['event']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    orig = side == 'orig'
    m.add_stub({'name': 'SetEvent', 'kind': 'iat' if orig else 'code',
                'addr': addrs['set_' + side],
                'conv': 'stdcall' if orig else 'cdecl',
                'nargs': 1, 'pop': 4 if orig else 0, 'default': {'ret': 1}})
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'event': {'event': 420},
    'no-event': {'event': 0},
}
