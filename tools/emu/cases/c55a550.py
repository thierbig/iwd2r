"""0x55A550 CWorldMapFile::GetData

Without a resource (+4) returns NULL; otherwise tail-calls
CResWorldMap::Demand 0x402800 and hands its pointer on.
"""
CASE = {
    'name': 'CWorldMapFile::GetData',
    'short': 'CWorldMapFile::GetData',
    'exe': 0x55A550,
    'ours': ('map', '?GetData@CWorldMapFile@@QAEPAEXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x402800,
        'callee_ours': ('map', '?Demand@CResWorldMap@@QAEPAXXZ'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke, stub
    m, addr = make(CASE, side, pe, addrs, ctx, blocks=[('res', 0x10)])
    poke(m, m.this_addr + 4, addr['res'] if inp['loaded'] else 0)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    stub(m, 'CResWorldMap::Demand', addrs['callee_' + side], 'thiscall', 0, ret=inp['ret'])
    return m


SETS = {
    'no-resource': dict(loaded=False, ret=0x7777),
    'loaded':      dict(loaded=True, ret=0x12004000),
    'callee-0':    dict(loaded=True, ret=0),
}
