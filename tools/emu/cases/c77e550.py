"""CRes::GetDemands (exe 0x77E550).

The number of demands, field_40. The neighbours hold other values.

The original:

  0x77E550  mov eax,[ecx+0x40]
  0x77E553  ret
"""

CASE = {
    'name': 'CRes::GetDemands',
    'short': 'CRes::GetDemands',
    'exe': 0x77E550,
    'ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'five': {'mem': {'field_40': 5, 'field_44': 6}},
    'negative': {'mem': {'field_40': -1, 'field_44': 0}},
    'zero': {'mem': {'field_40': 0}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
