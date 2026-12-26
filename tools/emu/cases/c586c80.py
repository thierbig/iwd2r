"""0x586C80 Icewind586B70::Destroy

An existing instance (exe 0x8E6400) loses its table (0x57AB40, the vector's
teardown, runs for real) and is freed, in that order; without one nothing
happens.  Neither side clears the
pointer: the one caller is ~CInfGame (0x59EE26).
"""
CASE = {
    'name': 'Icewind586B70::Destroy',
    'short': 'Icewind586B70::Destroy',
    'exe': 0x586C80,
    'ours': ('map', '?Destroy@Icewind586B70@@SAXXZ'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'instance_orig': 0x8E6400,
        'instance_ours': ('map', '?mInstance@Icewind586B70@@2PAV1@A'),

        'delete_orig': 0x7FC984,
        'delete_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
    'image': [{'name': 'mInstance', 'orig': 0x8E6400,
               'ours': ('map', '?mInstance@Icewind586B70@@2PAV1@A'), 'size': 4}],
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke, stub
    m, addr = make(CASE, side, pe, addrs, ctx, blocks=[('instance', 0x10), ('table', 0x60)])
    poke(m, addrs['instance_' + side], addr['instance'] if inp['made'] else 0)
    first = 4 if side == 'orig' else 0
    poke(m, addr['instance'] + first, addr['table'], addr['table'] + 60, addr['table'] + 60)
    stub(m, 'operator delete', addrs['delete_' + side], 'cdecl', 1)
    return m


SETS = {
    'never-made': dict(made=False),
    'made':       dict(made=True),
}
