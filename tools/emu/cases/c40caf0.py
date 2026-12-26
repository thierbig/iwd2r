"""Differential case for CGameArea::GetNamedCreatures (exe 0x40CAF0;
evidence docs/evidence/40CAF0.md).

  40caf0  lea eax,[ecx+0xada]
  40caf6  ret

Returns the address of m_namedCreatures.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CGameArea::GetNamedCreatures',
    'short': 'CGameArea::GetNamedCreatures',
    'exe': 0x40CAF0,
    'ours': ('map', '?GetNamedCreatures@CGameArea@@QAEPAVCNamedCreatureVariableHash@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB1C,
    'members': ('m_namedCreatures',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_namedCreatures')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
