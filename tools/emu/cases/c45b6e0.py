"""Differential case for CGameAIBase::sub_45B6E0 (exe 0x45B6E0;
evidence docs/evidence/45B6E0.md).

  45b6e0  mov eax,DWORD PTR [esp+0x4]
  45b6e4  push eax
  45b6e5  add ecx,0x3ba
  45b6eb  call 0x40b6e0
  45b6f0  ret 0x4

Calls CAIObjectType::Set on field_3BA with the argument it was given.
Receiver and argument of the call are compared; the callee is a stub on both
sides (exe 0x40B6E0 carries that name in src/).
"""

CASE = {
    'name': 'CGameAIBase::sub_45B6E0',
    'short': 'CGameAIBase::sub_45B6E0',
    'exe': 0x45B6E0,
    'ours': ('map', '?sub_45B6E0@CGameAIBase@@QAEXABVCAIObjectType@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('field_3BA',),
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
    off = ctx['off'][side]['field_3BA']
    m.at_end.append(lambda: ('field_3BA', [off]))
    return m


SETS = {
    'a': {'seed': 1},
    'b': {'seed': 2},
}
