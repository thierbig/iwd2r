"""Differential case for CGameObject::GetTargetId (exe 0x44CB70;
evidence docs/evidence/44CB70.md).

  44cb70  mov eax,ds:0x851878
  44cb75  ret

Returns CGameObjectArray::INVALID_INDEX; the exe loads its copy at 0x851878,
which holds -1.
"""

CASE = {
    'name': 'CGameObject::GetTargetId',
    'short': 'CGameObject::GetTargetId',
    'exe': 0x44CB70,
    'ours': ('map', '?GetTargetId@CGameObject@@UAEHXZ'),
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
    return accessor.constant(side, inp, pe, addrs, ctx, CASE)


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
