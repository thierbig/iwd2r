"""Differential case for CInfinity::SetAreaType (exe 0x452C30;
evidence docs/evidence/452C30.md).

  452c30  mov ax,WORD PTR [esp+0x4]
  452c35  mov WORD PTR [ecx+0x158],ax
  452c3c  ret 0x4

Stores its argument in m_areaType; the rest of the receiver must stay.
"""

CASE = {
    'name': 'CInfinity::SetAreaType',
    'short': 'CInfinity::SetAreaType',
    'exe': 0x452C30,
    'ours': ('map', '?SetAreaType@CInfinity@@QAEXG@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2A0,
    'members': ('m_areaType',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.setter(side, inp, pe, addrs, ctx, CASE, 'm_areaType', width=2)


SETS = {
    'zero': {'value': 0xABCD0000},
    'one': {'value': 0xFFFF0001},
    'max': {'value': 0x00017FFF},
    'min': {'value': 0x8000},
    'minus-one': {'value': 0x5555FFFF},
    'pattern': {'value': 0x76541234},
}
