"""Differential case for CGameAIBase::sub_45B6D0 (exe 0x45B6D0;
evidence docs/evidence/45B6D0.md).

  45b6d0  mov eax,DWORD PTR [ecx+0x58c]
  45b6d6  ret

Returns field_58C.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CGameAIBase::sub_45B6D0',
    'short': 'CGameAIBase::sub_45B6D0',
    'exe': 0x45B6D0,
    'ours': ('map', '?sub_45B6D0@CGameAIBase@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('field_58C',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'field_58C')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
