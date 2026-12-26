"""Differential case for CAIAction::GetActionID (exe 0x452B80;
evidence docs/evidence/452B80.md).

  452b80  mov ax,WORD PTR [ecx]
  452b83  ret

Returns m_actionID.  Every other byte of the receiver is noise.
"""

CASE = {
    'name': 'CAIAction::GetActionID',
    'short': 'CAIAction::GetActionID',
    'exe': 0x452B80,
    'ours': ('map', '?GetActionID@CAIAction@@QBEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD8,
    'members': ('m_actionID',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_actionID', width=2)


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFF},
    'min': {'value': 0x8000},
    'minus-one': {'value': 0xFFFF},
    'pattern': {'value': 0x1234, 'seed': 2},
}
