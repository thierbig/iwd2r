"""Differential case for CGameArea::GetVariables (exe 0x453090;
evidence docs/evidence/453090.md).

  453090  lea eax,[ecx+0xace]
  453096  ret

Returns the address of m_variables.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CGameArea::GetVariables',
    'short': 'CGameArea::GetVariables',
    'exe': 0x453090,
    'ours': ('map', '?GetVariables@CGameArea@@QAEPAVCVariableHash@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB1C,
    'members': ('m_variables',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_variables')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
