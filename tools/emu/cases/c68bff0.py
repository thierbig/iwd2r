"""Differential case for CGameArea::GetHeader (exe 0x68BFF0;
evidence docs/evidence/68BFF0.md).

  68bff0  mov eax,ecx
  68bff2  ret

Returns the address of m_header.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CGameArea::GetHeader',
    'short': 'CGameArea::GetHeader',
    'exe': 0x68BFF0,
    'ours': ('map', '?GetHeader@CGameArea@@QAEPAVCAreaFileHeader@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB1C,
    'members': ('m_header',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_header')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
