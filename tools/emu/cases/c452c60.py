"""Differential case for CVariable::SetName (exe 0x452C60;
evidence docs/evidence/452C60.md).

  452c60  mov eax,DWORD PTR [esp+0x4]
  452c64  push 0x20
  452c66  push eax
  452c67  push ecx
  452c68  call 0x7e83a0
  452c6d  add esp,0xc
  452c70  lea ecx,[esp+0x4]
  452c74  call 0x7fcc1a
  452c79  ret 0x4

strncpy of 32 characters into m_name: short names are padded with zeros, a
name of 32 or more is cut without a terminator.  The argument is a CString by
value, so the callee destroys it.  The exe runs its own strncpy (0x7E83A0);
ours imports it from the runtime DLL and gets the model of lib_model.
"""
import lib_model


CASE = {
    'name': 'CVariable::SetName',
    'short': 'CVariable::SetName',
    'exe': 0x452C60,
    'ours': ('map', '?SetName@CVariable@@QAEXVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVariable',
    'this_size': 0x54,
    'members': ('m_name',),
    'field_mapped': False,
    'extra': {**lib_model.extra('cstring'),
              'c_strncpy_ours': ('import', 'strncpy')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    lib = lib_model.Lib(m := accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                                              args=[('sName', 0)]), side, addrs)
    cell = next(a for n, a, _s, _m in m.arg_blocks if n == 'sName')
    accessor.poke(m, cell, lib.new_chars(inp['name']).to_bytes(4, 'little'))
    dtor = m.stubs[addrs['s_dtor_' + side]]
    dtor['action'] = lambda mach, a: (0, [lib.get(a[0])])
    m.at_end.append(lambda: ('m_name', [bytes(m.uc.mem_read(m.this_addr, 0x20))]))
    return m


SETS = {
    'empty': {'name': b''},
    'short': {'name': b'CHAPTER'},
    'embedded-space': {'name': b'KULDAHAR WARDSTONE'},
    'len-31': {'name': b'ABCDEFGHIJKLMNOPQRSTUVWXYZ01234'},
    'len-32': {'name': b'ABCDEFGHIJKLMNOPQRSTUVWXYZ012345'},
    'len-33': {'name': b'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456'},
    'len-60': {'name': b'X' * 60},
}
