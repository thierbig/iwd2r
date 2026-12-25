"""0x769650 CSpawnPoint::~CSpawnPoint

0x769650 is the scalar deleting destructor: it restores the class vtable,
frees the object when bit 0 of the flags is set and returns this.  Ours is
the compiler's helper of the same kind around an empty ~CSpawnPoint.
"""
CASE = {
    'name': 'CSpawnPoint::~CSpawnPoint',
    'short': 'CSpawnPoint::~CSpawnPoint',
    'exe': 0x769650,
    'ours': ('map', '??_GCSpawnPoint@@UAEPAXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CSpawnPoint',
    'this_size': 0x10,
    'members': ('mLocation',),
    'field_mapped': False,
    'extra': {
        'delete_orig': 0x7FC984,
        'delete_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, stub
    m, _ = make(CASE, side, pe, addrs, ctx, args=[('flags', inp['flags'])])
    stub(m, 'operator delete', addrs['delete_' + side], 'cdecl', 1)
    return m


SETS = {
    'in-place': dict(flags=0xCCCCCC00),
    'delete':   dict(flags=1),
    'array':    dict(flags=2),                   # bit 0 alone decides
}
