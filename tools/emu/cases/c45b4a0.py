"""Differential case for CAITrigger::SetSpecifics (exe 0x45B4A0;
evidence docs/evidence/45B4A0.md).

  45b4a0  mov eax,DWORD PTR [esp+0x4]
  45b4a4  mov DWORD PTR [ecx+0x2],eax
  45b4a7  ret 0x4

Stores its argument in m_specificID; the rest of the receiver must stay.
"""

CASE = {
    'name': 'CAITrigger::SetSpecifics',
    'short': 'CAITrigger::SetSpecifics',
    'exe': 0x45B4A0,
    'ours': ('map', '?SetSpecifics@CAITrigger@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x58,
    'members': ('m_specificID',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.setter(side, inp, pe, addrs, ctx, CASE, 'm_specificID')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678},
}
