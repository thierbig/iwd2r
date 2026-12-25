"""0x587500 Icewind586B70::Entry::Clear

Zeroes +0, +4 and the byte +8, nothing after it.
"""
CASE = {
    'name': 'Icewind586B70::Entry::Clear',
    'short': 'Icewind586B70::Entry::Clear',
    'exe': 0x587500,
    'ours': ('map', '?Clear@Entry@Icewind586B70@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xc,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx)
    return m


SETS = {
    'all': {},
}
