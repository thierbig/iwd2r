"""0x4E71B0 CMoveList::ClearAll

Frees every entry from head to tail, then empties the list
(CPtrList::RemoveAll 0x7FB278, which runs for real).  Which entry is freed and
in which order is compared, and the list header afterwards.
"""
CASE = {
    'name': 'CMoveList::ClearAll',
    'short': 'CMoveList::ClearAll',
    'exe': 0x4E71B0,
    'ours': ('map', '?ClearAll@CMoveList@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1c,
    'members': (),
    'field_mapped': False,
    'extra': {
        'delete_orig': 0x7FC984,
        'delete_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke
    count = inp['count']
    m, addr = make(CASE, side, pe, addrs, ctx,
                   blocks=[('nodes', 0x40), ('entries', 0x80)])
    node = [addr['nodes'] + 0x10 * i for i in range(count)] + [0]
    for i in range(count):
        poke(m, node[i], node[i + 1], node[i - 1] if i else 0,
             addr['entries'] + 0x20 * i)
    poke(m, m.this_addr + 4, node[0], node[count - 1] if count else 0, count, 0, 0)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def delete(mm, raw):
        # ours frees its list nodes one by one, the exe in MFC blocks: not compared
        return 0, None if raw[0] in node else [mm._norm(raw[0])]
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': addrs['delete_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': delete})
    return m


SETS = {
    'empty': dict(count=0),
    'one':   dict(count=1),
    'three': dict(count=3),
}
