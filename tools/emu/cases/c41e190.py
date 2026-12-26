"""Differential case for CAIAction::GetSpecifics2 (exe 0x41E190;
evidence docs/evidence/41E190.md).

  41e190  mov eax,DWORD PTR [ecx+0xba]
  41e196  ret

Returns m_specificID2.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CAIAction::GetSpecifics2',
    'short': 'CAIAction::GetSpecifics2',
    'exe': 0x41E190,
    'ours': ('map', '?GetSpecifics2@CAIAction@@QBEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD8,
    'members': ('m_specificID2',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_specificID2')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
