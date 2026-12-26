"""Differential case for CGameObject::GetId (exe 0x4530B0;
evidence docs/evidence/4530B0.md).

  4530b0  mov eax,DWORD PTR [ecx+0x5c]
  4530b3  ret

Returns m_id.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CGameObject::GetId',
    'short': 'CGameObject::GetId',
    'exe': 0x4530B0,
    'ours': ('map', '?GetId@CGameObject@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': ('m_id',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_id')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
