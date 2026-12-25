"""Differential case for CAIAction::OfType (exe 0x403BC0;
evidence docs/evidence/403BC0.md).

  403bc0  mov cx,WORD PTR [ecx]
  403bc3  xor eax,eax
  403bc5  cmp cx,WORD PTR [esp+0x4]
  403bca  sete al
  403bcd  ret 0x4

Whether m_actionID equals the SHORT argument; the rubbish above the argument
must not count.
"""

CASE = {
    'name': 'CAIAction::OfType',
    'short': 'CAIAction::OfType',
    'exe': 0x403BC0,
    'ours': ('map', '?OfType@CAIAction@@QBEHF@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD8,
    'members': ('m_actionID',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('type', inp['type'])])
    accessor.plant(m, ctx['off'][side]['m_actionID'], inp['id'], 2)
    return m


SETS = {
    'same': {'id': 23, 'type': 23},
    'other': {'id': 23, 'type': 24},
    'zero': {'id': 0, 'type': 0},
    'negative': {'id': 0xFFFF, 'type': 0xFFFFFFFF},
    'high-half': {'id': 23, 'type': 0x7FFF0017},
    'low-byte-only': {'id': 0x0117, 'type': 0x0017},
}
