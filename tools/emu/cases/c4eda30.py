"""Differential case for CVariable::GetName (exe 0x4EDA30;
evidence docs/evidence/4EDA30.md).

  4eda30  push ecx
  4eda31  push esi
  4eda32  mov esi,DWORD PTR [esp+0xc]
  4eda36  push ecx
  4eda37  mov ecx,esi
  4eda39  mov DWORD PTR [esp+0x8],0x0
  4eda41  call 0x7fcc88
  4eda46  mov eax,esi
  4eda48  pop esi
  4eda49  pop ecx
  4eda4a  ret 0x4

Returns a CString of m_name.  Both sides hand the member to the CString(const
char*) constructor, modelled by lib_model on the bytes in memory; the case
compares the text that comes back.
"""
import lib_model


CASE = {
    'name': 'CVariable::GetName',
    'short': 'CVariable::GetName',
    'exe': 0x4EDA30,
    'ours': ('map', '?GetName@CVariable@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVariable',
    'this_size': 0x54,
    'members': ('m_name',),
    'field_mapped': False,
    'extra': lib_model.extra('cstring'),
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('result', bytes(4))])
    lib = lib_model.Lib(m, side, addrs)
    accessor.poke(m, m.this_addr + ctx['off'][side]['m_name'], inp['name'])
    m.at_end.append(lambda: ('result', [m.ret == m.arg_blocks[0][1], lib.get(m.ret)]))
    return m


SETS = {
    'empty': {'name': bytes(32)},
    'short': {'name': b'CHAPTER'.ljust(32, b'\0')},
    'rubbish-behind': {'name': b'AB\0CD'.ljust(32, b'x')},
    'len-31': {'name': b'ABCDEFGHIJKLMNOPQRSTUVWXYZ01234\0'},
    'len-32': {'name': b'ABCDEFGHIJKLMNOPQRSTUVWXYZ012345\1\0'},
}
