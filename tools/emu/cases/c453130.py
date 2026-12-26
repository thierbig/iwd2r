"""Differential case for CGameAIBase::SetLastActionReturn (exe 0x453130;
evidence docs/evidence/453130.md).

  453130  mov ax,WORD PTR [esp+0x4]
  453135  mov WORD PTR [ecx+0x592],ax
  45313c  ret 0x4

Stores its argument in m_nLastActionReturn; the rest of the receiver must stay.
"""

CASE = {
    'name': 'CGameAIBase::SetLastActionReturn',
    'short': 'CGameAIBase::SetLastActionReturn',
    'exe': 0x453130,
    'ours': ('map', '?SetLastActionReturn@CGameAIBase@@QAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('m_nLastActionReturn',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.setter(side, inp, pe, addrs, ctx, CASE, 'm_nLastActionReturn', width=2)


SETS = {
    'zero': {'value': 0xABCD0000},
    'one': {'value': 0xFFFF0001},
    'max': {'value': 0x00017FFF},
    'min': {'value': 0x8000},
    'minus-one': {'value': 0x5555FFFF},
    'pattern': {'value': 0x76541234},
}
