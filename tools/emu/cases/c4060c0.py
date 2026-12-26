"""Differential case for CAIGroup::GetGroupLeader (exe 0x4060C0;
evidence docs/evidence/4060C0.md).

  4060c0  mov eax,DWORD PTR [ecx+0x12]
  4060c3  test eax,eax
  4060c5  jle 0x4060ce
  4060c7  mov eax,DWORD PTR [ecx+0xa]
  4060ca  mov eax,DWORD PTR [eax+0x8]
  4060cd  ret
  4060ce  mov eax,ds:0x851878
  4060d3  ret

The first id of m_memberList, or CGameObjectArray::INVALID_INDEX (exe 0x851878,
-1) when the count is 0 or less.
"""

CASE = {
    'name': 'CAIGroup::GetGroupLeader',
    'short': 'CAIGroup::GetGroupLeader',
    'exe': 0x4060C0,
    'ours': ('map', '?GetGroupLeader@CAIGroup@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CAIGroup',
    'this_size': 0x24,
    'members': ('m_memberList',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    import layout
    from machine import blk_alloc
    cnt = layout.our_offsets(ctx['pdb'], 'CPtrList')
    head, count = (4, 0xC) if side == 'orig' else (cnt['m_pNodeHead'][0], cnt['m_nCount'][0])
    base = ctx['off'][side]['m_memberList']
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx))
    node = blk_alloc(12)
    accessor.poke(m, node, b'\x11' * 8 + (inp['id'] & 0xFFFFFFFF).to_bytes(4, 'little'))
    accessor.plant(m, base + head, node if inp['count'] else 0)
    accessor.plant(m, base + count, inp['count'])
    return m


SETS = {
    'empty': {'count': 0, 'id': 5},
    'negative-count': {'count': -1, 'id': 5},
    'one': {'count': 1, 'id': 5},
    'six': {'count': 6, 'id': 0x12345},
    'zero-id': {'count': 2, 'id': 0},
}
