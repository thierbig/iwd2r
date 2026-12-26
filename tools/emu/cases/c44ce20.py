"""Differential case for CGameAIBase::AddEffect (exe 0x44CE20;
evidence docs/evidence/44CE20.md).

  44ce20  mov ecx,DWORD PTR [esp+0x4]
  44ce24  test ecx,ecx
  44ce26  je 0x44ce2e
  44ce28  mov eax,DWORD PTR [ecx]
  44ce2a  push 0x1
  44ce2c  call DWORD PTR [eax]
  44ce2e  ret 0x10

Deletes the effect through its virtual destructor (slot 0, delete flag 1), or
does nothing for NULL.  The other three arguments are not read.
"""

CASE = {
    'name': 'CGameAIBase::AddEffect',
    'short': 'CGameAIBase::AddEffect',
    'exe': 0x44CE20,
    'ours': ('map', '?AddEffect@CGameAIBase@@UAEXPAVCGameEffect@@EHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('pEffect', accessor.SENTINEL if inp['effect'] else 0),
                               ('list', 0x101), ('noSave', 1), ('immediateApply', 1)])
    table, slots = accessor.vtable(m, 4)
    accessor.poke(m, accessor.SENTINEL, table.to_bytes(4, 'little'))
    for i, code in enumerate(slots):
        accessor.stub(m, f'effect vtable slot {i}', code, nargs=1 if i == 0 else 0)
    return m


SETS = {
    'null': {'effect': False},
    'effect': {'effect': True},
}
