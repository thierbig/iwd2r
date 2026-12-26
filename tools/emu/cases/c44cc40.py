"""Differential case for CGameObject::SetVertListPos (exe 0x44CC40;
evidence docs/evidence/44CC40.md).

  44cc40  mov eax,DWORD PTR [esp+0x4]
  44cc44  mov DWORD PTR [ecx+0x16],eax
  44cc47  ret 0x4

Stores its argument in m_posVertList; the rest of the receiver must stay.
"""

CASE = {
    'name': 'CGameObject::SetVertListPos',
    'short': 'CGameObject::SetVertListPos',
    'exe': 0x44CC40,
    'ours': ('map', '?SetVertListPos@CGameObject@@UAEXPAU__POSITION@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': ('m_posVertList',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.setter(side, inp, pe, addrs, ctx, CASE, 'm_posVertList')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678},
}
