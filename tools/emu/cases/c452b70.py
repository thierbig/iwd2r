"""Differential case for CAIAction::GetDest (exe 0x452B70;
evidence docs/evidence/452B70.md).

  452b70  lea eax,[ecx+0xca]
  452b76  ret

Returns the address of m_dest.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CAIAction::GetDest',
    'short': 'CAIAction::GetDest',
    'exe': 0x452B70,
    'ours': ('map', '?GetDest@CAIAction@@QBEABVCPoint@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD8,
    'members': ('m_dest',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_dest')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
