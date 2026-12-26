"""Differential case for CAITrigger::Decode (exe 0x45B490;
evidence docs/evidence/45B490.md).

  45b490  mov eax,DWORD PTR [esp+0x4]
  45b494  push eax
  45b495  add ecx,0x6
  45b498  call 0x40b880
  45b49d  ret 0x4

Calls CAIObjectType::Decode on m_triggerCause with the argument it was given.
Receiver and argument of the call are compared; the callee is a stub on both
sides (exe 0x40B880 carries that name in src/).
"""

CASE = {
    'name': 'CAITrigger::Decode',
    'short': 'CAITrigger::Decode',
    'exe': 0x45B490,
    'ours': ('map', '?Decode@CAITrigger@@QAEXPAVCGameAIBase@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x58,
    'members': ('m_triggerCause',),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x40B880,
        'callee_ours': ('map', '?Decode@CAIObjectType@@QAEXPAVCGameAIBase@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx), seed=inp['seed'],
                         args=[('caller', accessor.noise(0x3C, 9)),])
    accessor.stub(m, 'CAIObjectType::Decode', addrs['callee_' + side], nargs=1)
    off = ctx['off'][side]['m_triggerCause']
    m.at_end.append(lambda: ('m_triggerCause', [off]))
    return m


SETS = {
    'a': {'seed': 1},
    'b': {'seed': 2},
}
