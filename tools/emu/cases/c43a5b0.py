"""Differential case for CGameArea::GetAreaNotes (exe 0x43A5B0;
evidence docs/evidence/43A5B0.md).

  43a5b0  lea eax,[ecx+0x43c]
  43a5b6  ret

Returns the address of m_cGameAreaNotes.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CGameArea::GetAreaNotes',
    'short': 'CGameArea::GetAreaNotes',
    'exe': 0x43A5B0,
    'ours': ('map', '?GetAreaNotes@CGameArea@@QAEPAVCGameAreaNotes@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB1C,
    'members': ('m_cGameAreaNotes',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_cGameAreaNotes')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
