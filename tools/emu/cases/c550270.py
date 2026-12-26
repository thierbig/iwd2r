"""Differential case for CVariableHash::RemoveKey (exe 0x550270;
evidence docs/evidence/550270.md).

  550270  lea ecx,[esp+0x4]
  550274  call 0x7fcc1a
  550279  xor eax,eax
  55027b  ret 0xc

Destroys its by-value CString and returns 0: this table never forgets a
variable.  It is the last entry of the CVariableHash vtable (0x84ECF4 + 0x1C).
"""
import lib_model


CASE = {
    'name': 'CVariableHash::RemoveKey',
    'short': 'CVariableHash::RemoveKey',
    'exe': 0x550270,
    'ours': ('map', '?RemoveKey@CVariableHash@@UAEHVCString@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVariableHash',
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'extra': lib_model.extra('cstring'),
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('sVarName', 0), ('a2', inp['a2']), ('nValue', inp['value'])])
    lib = lib_model.Lib(m, side, addrs)
    cell = m.arg_blocks[0][1]
    accessor.poke(m, cell, lib.new_chars(b'CHAPTER').to_bytes(4, 'little'))
    dtor = m.stubs[addrs['s_dtor_' + side]]
    dtor['action'] = lambda mach, a: (0, [lib.get(a[0])])
    return m


SETS = {
    'by-name': {'a2': 0, 'value': 0},
    'by-value': {'a2': 1, 'value': 3},
}
