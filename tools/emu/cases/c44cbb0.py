"""Differential case for CGameObject::GetVertListType (exe 0x44CBB0;
evidence docs/evidence/44CBB0.md).

  44cbb0  mov al,BYTE PTR [ecx+0x1a]
  44cbb3  ret

Returns m_listType.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CGameObject::GetVertListType',
    'short': 'CGameObject::GetVertListType',
    'exe': 0x44CBB0,
    'ours': ('map', '?GetVertListType@CGameObject@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': ('m_listType',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_listType', width=1)


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'sign': {'value': 0x80},
    'full': {'value': 0xFF},
    'pattern': {'value': 0x5A, 'seed': 2},
}
