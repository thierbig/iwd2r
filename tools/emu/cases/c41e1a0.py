"""Differential case for CAIAction::GetSpecifics3 (exe 0x41E1A0;
evidence docs/evidence/41E1A0.md).

  41e1a0  mov eax,DWORD PTR [ecx+0xbe]
  41e1a6  ret

Returns m_specificID3.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CAIAction::GetSpecifics3',
    'short': 'CAIAction::GetSpecifics3',
    'exe': 0x41E1A0,
    'ours': ('map', '?GetSpecifics3@CAIAction@@QBEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD8,
    'members': ('m_specificID3',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_specificID3')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
