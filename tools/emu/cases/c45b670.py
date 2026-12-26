"""Differential case for CGameArea::GetBattleSongCounter (exe 0x45B670;
evidence docs/evidence/45B670.md).

  45b670  mov eax,DWORD PTR [ecx+0xaea]
  45b676  ret

Returns m_nBattleSongCounter.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CGameArea::GetBattleSongCounter',
    'short': 'CGameArea::GetBattleSongCounter',
    'exe': 0x45B670,
    'ours': ('map', '?GetBattleSongCounter@CGameArea@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB1C,
    'members': ('m_nBattleSongCounter',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_nBattleSongCounter')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
