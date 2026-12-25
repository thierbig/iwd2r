"""Differential case for CGameObject::DoesIntersect (exe 0x44CBD0;
evidence docs/evidence/44CBD0.md).

  44cbd0  xor eax,eax
  44cbd2  ret 0x10

Returns FALSE.  The CRect arrives by value (ret 0x10) and is not read.
"""

CASE = {
    'name': 'CGameObject::DoesIntersect',
    'short': 'CGameObject::DoesIntersect',
    'exe': 0x44CBD0,
    'ours': ('map', '?DoesIntersect@CGameObject@@UAEHVCRect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.constant(side, inp, pe, addrs, ctx, CASE, args=4)


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
