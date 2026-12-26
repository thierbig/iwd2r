"""CResUI::GetPanelNo (exe 0x4014A0).

The panel count of the CHU header (+8), 0 before the parse.

The original:

  0x4014A0  mov eax,[ecx+0x5c]
  0x4014A3  test eax,eax
  0x4014A5  jne 0x4014aa
  0x4014A7  xor eax,eax
  0x4014A9  ret
  0x4014AA  mov eax,[ecx+0x50]
  0x4014AD  mov eax,[eax+0x8]
  0x4014B0  ret
"""

CASE = {
    'name': 'CResUI::GetPanelNo',
    'short': 'CResUI::GetPanelNo',
    'exe': 0x4014A0,
    'ours': ('map', '?GetPanelNo@CResUI@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResUI',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'parsed': {'mem': {'m_bParsed': 1, 'm_pHeader': '@hdr'},
               'blk': {'hdr': {4: ('I', 1), 8: ('I', 53), 12: ('I', 2)}}},
    'not-parsed': {'mem': {'m_bParsed': 0, 'm_pHeader': '@hdr'},
                   'blk': {'hdr': {4: ('I', 1), 8: ('I', 53), 12: ('I', 2)}}},
    'flag-other': {'mem': {'m_bParsed': 256, 'm_pHeader': '@hdr'},
                   'blk': {'hdr': {4: ('I', 1), 8: ('I', 53), 12: ('I', 2)}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
