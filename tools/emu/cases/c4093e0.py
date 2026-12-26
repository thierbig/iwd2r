"""Differential case for CAIGroup::InList (exe 0x4093E0;
evidence docs/evidence/4093E0.md).

  4093e0  mov eax,DWORD PTR [esp+0x4]
  4093e4  push 0x0
  4093e6  push eax
  4093e7  add ecx,0x6
  4093ea  call 0x7fb41a
  4093ef  neg eax
  4093f1  sbb eax,eax
  4093f3  neg eax
  4093f5  ret 0x4

Whether the id is in m_memberList.  The list search is not stubbed: each side
walks real nodes with its own CPtrList::Find (exe 0x7FB41A).
"""

CASE = {
    'name': 'CAIGroup::InList',
    'short': 'CAIGroup::InList',
    'exe': 0x4093E0,
    'ours': ('map', '?InList@CAIGroup@@QAEHH@Z'),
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
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('characterId', inp['id'])])
    nodes = [blk_alloc(12) for _ in inp['members']]
    for i, value in enumerate(inp['members']):
        link = [nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0, value]
        accessor.poke(m, nodes[i], b''.join((v & 0xFFFFFFFF).to_bytes(4, 'little') for v in link))
    accessor.plant(m, base + head, nodes[0] if nodes else 0)
    accessor.plant(m, base + count, len(nodes))
    return m


SETS = {
    'empty': {'members': [], 'id': 5},
    'first': {'members': [5, 6, 7], 'id': 5},
    'middle': {'members': [5, 6, 7], 'id': 6},
    'last': {'members': [5, 6, 7], 'id': 7},
    'absent': {'members': [5, 6, 7], 'id': 8},
    'invalid-id': {'members': [5, -1], 'id': -1},
    'zero-id': {'members': [5, 0], 'id': 0},
}
