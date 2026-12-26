"""Differential case for CAITrigger::GetSpecifics (exe 0x41E1F0;
evidence docs/evidence/41E1F0.md).

  41e1f0  mov eax,DWORD PTR [ecx+0x2]
  41e1f3  ret

Returns m_specificID.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CAITrigger::GetSpecifics',
    'short': 'CAITrigger::GetSpecifics',
    'exe': 0x41E1F0,
    'ours': ('map', '?GetSpecifics@CAITrigger@@QBEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x58,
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
