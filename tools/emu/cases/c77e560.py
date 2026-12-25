"""CRes::GetID (exe 0x77E560).

The resource id, m_nID.

The original:

  0x77E560  mov eax,[ecx+0x4c]
  0x77E563  ret
"""

CASE = {
    'name': 'CRes::GetID',
    'short': 'CRes::GetID',
    'exe': 0x77E560,
    'ours': ('map', '?GetID@CRes@@QAEIXZ'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'archive': {'mem': {'m_nID': 5317445}},
    'override': {'mem': {'m_nID': 4293918723}},
    'none': {'mem': {'m_nID': 0}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
