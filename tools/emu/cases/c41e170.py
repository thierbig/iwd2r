"""Differential case for CAIAction::GetActee2 (exe 0x41E170;
evidence docs/evidence/41E170.md).

  41e170  lea eax,[ecx+0x7a]
  41e173  ret

Returns the address of m_acteeID2.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CAIAction::GetActee2',
    'short': 'CAIAction::GetActee2',
    'exe': 0x41E170,
    'ours': ('map', '?GetActee2@CAIAction@@QBEABVCAIObjectType@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD8,
    'members': ('m_acteeID2',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_acteeID2')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
