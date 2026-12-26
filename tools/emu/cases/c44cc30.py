"""Differential case for CGameObject::SetAIType (exe 0x44CC30;
evidence docs/evidence/44CC30.md).

  44cc30  mov eax,DWORD PTR [esp+0x4]
  44cc34  push eax
  44cc35  add ecx,0x20
  44cc38  call 0x40b6e0
  44cc3d  ret 0x8

Calls CAIObjectType::Set on m_typeAI with the argument it was given;
the second argument is not used.
Receiver and argument of the call are compared; the callee is a stub on both
sides (exe 0x40B6E0 carries that name in src/).
"""

CASE = {
    'name': 'CGameObject::SetAIType',
    'short': 'CGameObject::SetAIType',
    'exe': 0x44CC30,
    'ours': ('map', '?SetAIType@CGameObject@@UAEXABVCAIObjectType@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': ('m_typeAI',),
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
                         args=[('type', accessor.noise(0x3C, 9)),
                               ('a2', inp['seed']),])
    accessor.stub(m, 'CAIObjectType::Set', addrs['callee_' + side], nargs=1)
    off = ctx['off'][side]['m_typeAI']
    m.at_end.append(lambda: ('m_typeAI', [off]))
    return m


SETS = {
    'a': {'seed': 1},
    'b': {'seed': 2},
}
