"""Differential case for CGameAIBase::sub_453110 (exe 0x453110;
evidence docs/evidence/453110.md).

  453110  mov eax,DWORD PTR [esp+0x4]
  453114  push eax
  453115  add ecx,0x37e
  45311b  call 0x40b6e0
  453120  ret 0x4

Calls CAIObjectType::Set on field_37E with the argument it was given.
Receiver and argument of the call are compared; the callee is a stub on both
sides (exe 0x40B6E0 carries that name in src/).
"""

CASE = {
    'name': 'CGameAIBase::sub_453110',
    'short': 'CGameAIBase::sub_453110',
    'exe': 0x453110,
    'ours': ('map', '?sub_453110@CGameAIBase@@QAEXABVCAIObjectType@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('field_37E',),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x40B6E0,
        'callee_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx), seed=inp['seed'],
                         args=[('type', accessor.noise(0x3C, 9)),])
    accessor.stub(m, 'CAIObjectType::Set', addrs['callee_' + side], nargs=1)
    off = ctx['off'][side]['field_37E']
    m.at_end.append(lambda: ('field_37E', [off]))
    return m


SETS = {
    'a': {'seed': 1},
    'b': {'seed': 2},
}
