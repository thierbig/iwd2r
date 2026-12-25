"""Differential case for CGameAIBase::GetScriptName (exe 0x460D60;
evidence docs/evidence/460D60.md).

  460d60  lea eax,[ecx+0x554]
  460d66  ret

Returns the address of m_scriptName.  'returns' is void because at_end
compares EAX itself, as the distance from the member on each side.
"""

CASE = {
    'name': 'CGameAIBase::GetScriptName',
    'short': 'CGameAIBase::GetScriptName',
    'exe': 0x460D60,
    'ours': ('map', '?GetScriptName@CGameAIBase@@QAEAAY0CA@DXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('m_scriptName',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.address_getter(side, inp, pe, addrs, ctx, CASE, 'm_scriptName')


SETS = {
    'here': {'seed': 1, 'pad': 0},
    'moved': {'seed': 2, 'pad': 0x40},
}
