"""Differential case for CGameArea::GetInfinity (exe 0x453080;
evidence docs/evidence/453080.md).

  453080  lea eax,[ecx+0x4cc]
  453086  ret

Returns the address of m_cInfinity.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CGameArea::GetInfinity',
    'short': 'CGameArea::GetInfinity',
    'exe': 0x453080,
    'ours': ('map', '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB1C,
    'members': ('m_cInfinity',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_cInfinity')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
