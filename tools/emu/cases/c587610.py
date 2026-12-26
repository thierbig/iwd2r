"""0x587610 Icewind586B70::GetCount

Counts the entries of the six whose two dwords are both non-zero.  Entry
strides differ (10 bytes packed in the exe, 12 in ours), so each side gets the
same rows at its own stride.
"""
CASE = {
    'name': 'Icewind586B70::GetCount',
    'short': 'Icewind586B70::GetCount',
    'exe': 0x587610,
    'ours': ('map', '?GetCount@Icewind586B70@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke
    m, addr = make(CASE, side, pe, addrs, ctx, blocks=[('table', 0x60)])
    step, first = (10, 4) if side == 'orig' else (12, 0)
    table = addr['table']
    m.uc.mem_write(table, b'\xA5' * 0x60)
    for i, (a, b) in enumerate(inp['rows']):
        poke(m, table + i * step, a, b)
    poke(m, m.this_addr + first, table, table + 6 * step, table + 6 * step)
    m.this_init = b''                      # each side's own vector, never written
    return m


SETS = {
    'none': dict(rows=[(0, 0)] * 6),
    'full': dict(rows=[(1, 2)] * 6),
    'half': dict(rows=[(1, 0), (0, 1), (1, 1), (0, 0), (-1, 5), (7, 0)]),
    'last': dict(rows=[(0, 0)] * 5 + [(9, 9)]),
}
