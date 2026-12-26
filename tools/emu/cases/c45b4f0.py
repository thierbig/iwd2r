"""Differential case for CAITrigger::GetString2 (exe 0x45B4F0;
evidence docs/evidence/45B4F0.md).

  45b4f0  lea eax,[ecx+0x52]
  45b4f3  ret

Returns the address of m_string2.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CAITrigger::GetString2',
    'short': 'CAITrigger::GetString2',
    'exe': 0x45B4F0,
    'ours': ('map', '?GetString2@CAITrigger@@QBEABVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x58,
    'members': ('m_string2',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_string2')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
