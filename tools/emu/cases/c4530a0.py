"""Differential case for CGameArea::GetHeaderRestEncounter (exe 0x4530A0;
evidence docs/evidence/4530A0.md).

  4530a0  lea eax,[ecx+0xec]
  4530a6  ret

Returns the address of m_headerRestEncounter.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CGameArea::GetHeaderRestEncounter',
    'short': 'CGameArea::GetHeaderRestEncounter',
    'exe': 0x4530A0,
    'ours': ('map', '?GetHeaderRestEncounter@CGameArea@@QAEPAVCAreaFileRestEncounter@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB1C,
    'members': ('m_headerRestEncounter',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_headerRestEncounter')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
