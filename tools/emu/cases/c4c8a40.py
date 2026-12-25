"""0x4C8A40 CGamePermission::CGamePermission

The eight permission bytes all start at 1 (0x4C8A42..0x4C8A59); returns this.
"""
CASE = {
    'name': 'CGamePermission::CGamePermission',
    'short': 'CGamePermission::CGamePermission',
    'exe': 0x4C8A40,
    'ours': ('map', '??0CGamePermission@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make
    m, _ = make(CASE, side, pe, addrs, ctx)
    return m


SETS = {
    'all': {},
}
