"""Differential case for CAITrigger::GetString1 (exe 0x45B4E0;
evidence docs/evidence/45B4E0.md).

  45b4e0  lea eax,[ecx+0x4e]
  45b4e3  ret

Returns the address of m_string1.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CAITrigger::GetString1',
    'short': 'CAITrigger::GetString1',
    'exe': 0x45B4E0,
    'ours': ('map', '?GetString1@CAITrigger@@QBEABVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x58,
    'members': ('m_string1',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_string1')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
