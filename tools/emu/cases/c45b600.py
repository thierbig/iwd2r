"""Differential case for CVariable::GetIntValue (exe 0x45B600;
evidence docs/evidence/45B600.md).

  45b600  mov eax,DWORD PTR [ecx+0x28]
  45b603  ret

Returns m_intValue.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CVariable::GetIntValue',
    'short': 'CVariable::GetIntValue',
    'exe': 0x45B600,
    'ours': ('map', '?GetIntValue@CVariable@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CVariable',
    'this_size': 0x54,
    'members': ('m_intValue',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_intValue')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
