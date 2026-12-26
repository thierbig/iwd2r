"""Differential case for CAIAction::GetSpecifics (exe 0x41E180;
evidence docs/evidence/41E180.md).

  41e180  mov eax,DWORD PTR [ecx+0xb6]
  41e186  ret

Returns m_specificID.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CAIAction::GetSpecifics',
    'short': 'CAIAction::GetSpecifics',
    'exe': 0x41E180,
    'ours': ('map', '?GetSpecifics@CAIAction@@QBEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD8,
    'members': ('m_specificID',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_specificID')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
