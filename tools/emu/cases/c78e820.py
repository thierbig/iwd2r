"""Differential case for CWarp::GetNumVirtualKeys (exe 0x78E820;
evidence docs/evidence/78E820.md).

  78e820  xor ax,ax
  78e823  ret

Returns 0 as a SHORT.
"""

CASE = {
    'name': 'CWarp::GetNumVirtualKeys',
    'short': 'CWarp::GetNumVirtualKeys',
    'exe': 0x78E820,
    'ours': ('map', '?GetNumVirtualKeys@CWarp@@UAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CWarp',
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    import accessor
    return accessor.constant(side, inp, pe, addrs, ctx, CASE)


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
