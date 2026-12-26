"""0x7C18B0 CVidPoly::SetPoly

Stores the pointer at +4 and the count, masked to 16 bits (0x7C18B8), at +8.
"""
CASE = {
    'name': 'CVidPoly::SetPoly',
    'short': 'CVidPoly::SetPoly',
    'exe': 0x7C18B0,
    'ours': ('map', '?SetPoly@CVidPoly@@QAEXPAGG@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, word_arg
    m, _ = make(CASE, side, pe, addrs, ctx, None,
                [('pVertices', inp['ptr']), ('nVertices', word_arg(inp['n']))])
    return m


SETS = {
    'quad': dict(ptr=0x12345678, n=4),
    'max':  dict(ptr=0, n=0xFFFF),               # WORD zero-extended into the dword
}
