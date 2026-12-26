"""Differential case for CAIGroup::GetCount (exe 0x68C000;
evidence docs/evidence/68C000.md).

  68c000  mov al,BYTE PTR [ecx+0x12]
  68c003  ret

The low byte of the member count.
"""

CASE = {
    'name': 'CAIGroup::GetCount',
    'short': 'CAIGroup::GetCount',
    'exe': 0x68C000,
    'ours': ('map', '?GetCount@CAIGroup@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CAIGroup',
    'this_size': 0x24,
    'members': ('m_memberList',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    import layout
    from machine import blk_alloc
    cnt = layout.our_offsets(ctx['pdb'], 'CPtrList')
    head, count = (4, 0xC) if side == 'orig' else (cnt['m_pNodeHead'][0], cnt['m_nCount'][0])
    base = ctx['off'][side]['m_memberList']
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx))
    accessor.plant(m, base + count, inp['count'])
    return m


SETS = {
    'empty': {'count': 0},
    'six': {'count': 6},
    'full-byte': {'count': 255},
    'wraps': {'count': 0x1234},
}
