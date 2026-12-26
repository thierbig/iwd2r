"""0x402B50 C2DArray::Release

Without a resource (+4) returns 0; with one it calls CResText::Release
0x780A40 on it and returns 1 whatever the callee answered.
"""
CASE = {
    'name': 'C2DArray::Release',
    'short': 'C2DArray::Release',
    'exe': 0x402B50,
    'ours': ('map', '?Release@C2DArray@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x780A40,
        'callee_ours': ('map', '?Release@CResText@@QAEHXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke, stub
    m, addr = make(CASE, side, pe, addrs, ctx, blocks=[('res', 0x10)])
    poke(m, m.this_addr + 4, addr['res'] if inp['loaded'] else 0)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    stub(m, 'CResText::Release', addrs['callee_' + side], 'thiscall', 0, ret=inp['ret'])
    return m


SETS = {
    'no-resource': dict(loaded=False, ret=0x7777),
    'loaded':      dict(loaded=True, ret=0x12004000),
    'callee-0':    dict(loaded=True, ret=0),
}
