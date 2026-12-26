"""CResWED::GetNumTiledObjects (exe 0x401150).

The number of doors in the WED header (+0xC), 0 before the parse.

The original:

  0x401150  mov eax,[ecx+0x68]
  0x401153  test eax,eax
  0x401155  jne 0x40115a
  0x401157  xor eax,eax
  0x401159  ret
  0x40115A  mov eax,[ecx+0x50]
  0x40115D  mov eax,[eax+0xc]
  0x401160  ret
"""

CASE = {
    'name': 'CResWED::GetNumTiledObjects',
    'short': 'CResWED::GetNumTiledObjects',
    'exe': 0x401150,
    'ours': ('map', '?GetNumTiledObjects@CResWED@@QAEIXZ'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'parsed': {'mem': {'m_bParsed': 1, 'm_pHeader': '@hdr'},
               'blk': {'hdr': {8: ('I', 5), 12: ('I', 53), 16: ('I', 2)}}},
    'not-parsed': {'mem': {'m_bParsed': 0, 'm_pHeader': '@hdr'},
                   'blk': {'hdr': {8: ('I', 5), 12: ('I', 53), 16: ('I', 2)}}},
    'flag-other': {'mem': {'m_bParsed': 256, 'm_pHeader': '@hdr'},
                   'blk': {'hdr': {8: ('I', 5), 12: ('I', 53), 16: ('I', 2)}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
