"""Differential case for CAIAction::GetFlags (exe 0x452BC0;
evidence docs/evidence/452BC0.md).

  452bc0  mov eax,DWORD PTR [ecx+0xd2]
  452bc6  ret

Returns m_internalFlags.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CAIAction::GetFlags',
    'short': 'CAIAction::GetFlags',
    'exe': 0x452BC0,
    'ours': ('map', '?GetFlags@CAIAction@@QBEIXZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD8,
    'members': ('m_internalFlags',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_internalFlags')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
