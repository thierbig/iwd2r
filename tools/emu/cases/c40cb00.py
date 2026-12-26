"""Differential case for CGameObject::GetArea (exe 0x40CB00;
evidence docs/evidence/40CB00.md).

  40cb00  mov eax,DWORD PTR [ecx+0x12]
  40cb03  ret

Returns m_pArea.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CGameObject::GetArea',
    'short': 'CGameObject::GetArea',
    'exe': 0x40CB00,
    'ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': ('m_pArea',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_pArea')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
