"""0x587630 Icewind586B70::Entry::Entry

+0 = a1, +4 = a2, byte +8 = 0; returns this.
"""
CASE = {
    'name': 'Icewind586B70::Entry::Entry',
    'short': 'Icewind586B70::Entry::Entry',
    'exe': 0x587630,
    'ours': ('map', '??0Entry@Icewind586B70@@QAE@HH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xc,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx, None,
                [('a1', inp['a']), ('a2', inp['b'])])
    return m


SETS = {
    'pair': dict(a=0x11223344, b=-2),
}
