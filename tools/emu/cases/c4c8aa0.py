"""0x4C8AA0 CGamePermission::SetSinglePermission

One unchecked byte store, `mov [edx+ecx],al` (0x4C8AA8).
"""
CASE = {
    'name': 'CGamePermission::SetSinglePermission',
    'short': 'CGamePermission::SetSinglePermission',
    'exe': 0x4C8AA0,
    'ours': ('map', '?SetSinglePermission@CGamePermission@@QAEXHE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import byte_arg, make
    m, _ = make(CASE, side, pe, addrs, ctx, None,
                [('nPermission', inp['index']), ('bValue', byte_arg(inp['value']))])
    return m


SETS = {
    'first-on': dict(index=0, value=1),
    'last-off': dict(index=7, value=0),
    'raw-byte': dict(index=3, value=0x7F),   # stored as given, not normalised
}
