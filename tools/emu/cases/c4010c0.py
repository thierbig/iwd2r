"""CRes::GetFixedResourceSize (exe 0x4010C0).

-1: a resource has no fixed size.

The original:

  0x4010C0  or eax,0xffffffff
  0x4010C3  ret
"""

CASE = {
    'name': 'CRes::GetFixedResourceSize',
    'short': 'CRes::GetFixedResourceSize',
    'exe': 0x4010C0,
    'ours': ('map', '?GetFixedResourceSize@CRes@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'any-object': {},
    'object-ff': {'raw': b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                         b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                         b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                         b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                         b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                         b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                         b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                         b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                         b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
