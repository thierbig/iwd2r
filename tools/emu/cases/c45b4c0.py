"""Differential case for CAITrigger::SetInt1 (exe 0x45B4C0;
evidence docs/evidence/45B4C0.md).

  45b4c0  mov eax,DWORD PTR [esp+0x4]
  45b4c4  mov DWORD PTR [ecx+0x46],eax
  45b4c7  ret 0x4

Stores its argument in m_specific2; the rest of the receiver must stay.
"""

CASE = {
    'name': 'CAITrigger::SetInt1',
    'short': 'CAITrigger::SetInt1',
    'exe': 0x45B4C0,
    'ours': ('map', '?SetInt1@CAITrigger@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x58,
    'members': ('m_specific2',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.setter(side, inp, pe, addrs, ctx, CASE, 'm_specific2')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678},
}
