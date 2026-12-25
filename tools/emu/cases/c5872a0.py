"""0x5872A0 Icewind586B70::Clear

Six entries behind the vector pointer (exe `[ecx+4]`, 0x5872A5) each lose
their two dwords and the byte +8.  The exe's entry is packed to 10 bytes and
its VC6 vector keeps the first pointer at +4; ours has 12-byte entries and the
pointer at +0, so the table is compared entry by entry, with the first bytes
after the sixth entry as the guard.
"""
CASE = {
    'name': 'Icewind586B70::Clear',
    'short': 'Icewind586B70::Clear',
    'exe': 0x5872A0,
    'ours': ('map', '?Clear@Icewind586B70@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke
    m, addr = make(CASE, side, pe, addrs, ctx, blocks=[('table', 0x60)])
    step, first = (10, 4) if side == 'orig' else (12, 0)
    table = addr['table']
    m.uc.mem_write(table, b'\xA5' * 0x60)
    poke(m, m.this_addr + first, table, table + 6 * step, table + 6 * step)
    m.this_init = b''                      # each side's own vector, never written

    def entries():
        raw = [bytes(m.uc.mem_read(table + i * step, 9)).hex() for i in range(7)]
        return ['table', raw[:6] + [raw[6][:4]]]
    m.at_end.append(entries)
    return m


SETS = {
    'all': {},
}
