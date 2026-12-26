"""Differential case for CGameObject::GetAIType (exe 0x44CB60;
evidence docs/evidence/44CB60.md).

  44cb60  lea eax,[ecx+0x20]
  44cb63  ret

Returns the address of m_typeAI.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CGameObject::GetAIType',
    'short': 'CGameObject::GetAIType',
    'exe': 0x44CB60,
    'ours': ('map', '?GetAIType@CGameObject@@UAEABVCAIObjectType@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': ('m_typeAI',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_typeAI')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
