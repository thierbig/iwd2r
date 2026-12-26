"""Differential case for CGameAIBase::sub_4530F0 (exe 0x4530F0;
evidence docs/evidence/4530F0.md).

  4530f0  mov eax,DWORD PTR [esp+0x4]
  4530f4  push eax
  4530f5  add ecx,0x342
  4530fb  call 0x40b6e0
  453100  ret 0x4

Calls CAIObjectType::Set on field_342 with the argument it was given.
Receiver and argument of the call are compared; the callee is a stub on both
sides (exe 0x40B6E0 carries that name in src/).
"""

CASE = {
    'name': 'CGameAIBase::sub_4530F0',
    'short': 'CGameAIBase::sub_4530F0',
    'exe': 0x4530F0,
    'ours': ('map', '?sub_4530F0@CGameAIBase@@QAEXABVCAIObjectType@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('field_342',),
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
    off = ctx['off'][side]['field_342']
    m.at_end.append(lambda: ('field_342', [off]))
    return m


SETS = {
    'a': {'seed': 1},
    'b': {'seed': 2},
}
