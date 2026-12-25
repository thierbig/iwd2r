"""Differential case for CVariableHash::~CVariableHash (exe 0x54FC10;
evidence docs/evidence/54FC10.md).

  54fc10  push esi
  54fc11  mov esi,ecx
  54fc13  mov eax,DWORD PTR [esi+0x8]
  54fc16  push eax
  54fc17  mov DWORD PTR [esi],0x84ecf4
  54fc1d  call 0x7fc984
  54fc22  add esp,0x4
  54fc25  mov DWORD PTR [esi],0x84ecd4
  54fc2b  pop esi
  54fc2c  ret

Frees m_hashEntries.  VC6 has one operator delete; ours frees the array with
delete[], recorded under the same name.  The vtable stores are left out by the
vptr lane.
"""

CASE = {
    'name': 'CVariableHash::~CVariableHash',
    'short': 'CVariableHash::~CVariableHash',
    'exe': 0x54FC10,
    'ours': ('map', '??1CVariableHash@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVariableHash',
    'this_size': 0xC,
    'members': ('m_hashEntries',),
    'field_mapped': False,
    'extra': {
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??_V@YAXPAX@Z'),
    },
    'vptr_norm': True,
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx))
    accessor.poke(m, m.this_addr, bytes(4))
    accessor.plant(m, ctx['off'][side]['m_hashEntries'], accessor.SENTINEL if inp['table'] else 0)
    accessor.stub(m, 'operator delete', addrs['del_' + side], conv='cdecl', nargs=1)
    return m


SETS = {
    'table': {'table': True},
    'null': {'table': False},
}
