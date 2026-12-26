"""Differential case for CGameObject::GetVertListPos (exe 0x44CBA0;
evidence docs/evidence/44CBA0.md).

  44cba0  mov eax,DWORD PTR [ecx+0x16]
  44cba3  ret

Returns m_posVertList.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CGameObject::GetVertListPos',
    'short': 'CGameObject::GetVertListPos',
    'exe': 0x44CBA0,
    'ours': ('map', '?GetVertListPos@CGameObject@@UAEPAU__POSITION@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': ('m_posVertList',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_posVertList')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
