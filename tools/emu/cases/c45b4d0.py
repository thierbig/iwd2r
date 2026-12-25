"""Differential case for CAITrigger::GetInt2 (exe 0x45B4D0;
evidence docs/evidence/45B4D0.md).

  45b4d0  mov eax,DWORD PTR [ecx+0x4a]
  45b4d3  ret

Returns m_specific3.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CAITrigger::GetInt2',
    'short': 'CAITrigger::GetInt2',
    'exe': 0x45B4D0,
    'ours': ('map', '?GetInt2@CAITrigger@@QBEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x58,
    'members': ('m_specific3',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_specific3')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
