"""0x7123B0 CCreatureFile::GetData

Without a resource (+4) returns NULL; otherwise tail-calls CResCRE::Demand
0x401F10 and hands its pointer on.
"""
CASE = {
    'name': 'CCreatureFile::GetData',
    'short': 'CCreatureFile::GetData',
    'exe': 0x7123B0,
    'ours': ('map', '?GetData@CCreatureFile@@QAEPAEXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x401F10,
        'callee_ours': ('map', '?Demand@CResCRE@@QAEPAXXZ'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke, stub
    m, addr = make(CASE, side, pe, addrs, ctx, blocks=[('res', 0x10)])
    poke(m, m.this_addr + 4, addr['res'] if inp['loaded'] else 0)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    stub(m, 'CResCRE::Demand', addrs['callee_' + side], 'thiscall', 0, ret=inp['ret'])
    return m


SETS = {
    'no-resource': dict(loaded=False, ret=0x7777),
    'loaded':      dict(loaded=True, ret=0x12004000),
    'callee-0':    dict(loaded=True, ret=0),
}
