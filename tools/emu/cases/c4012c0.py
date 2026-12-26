"""CResWED::GetTiledObjectList (exe 0x4012C0).

The doors' tile list: the header plus its offset at +0x1C; NULL before the parse.

The original:

  0x4012C0  mov eax,[ecx+0x68]
  0x4012C3  test eax,eax
  0x4012C5  jne 0x4012ca
  0x4012C7  xor eax,eax
  0x4012C9  ret
  0x4012CA  mov ecx,[ecx+0x50]
  0x4012CD  mov eax,[ecx+0x1c]
  0x4012D0  add eax,ecx
  0x4012D2  ret
"""

CASE = {
    'name': 'CResWED::GetTiledObjectList',
    'short': 'CResWED::GetTiledObjectList',
    'exe': 0x4012C0,
    'ours': ('map', '?GetTiledObjectList@CResWED@@QAEPAGXZ'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}

SETS = {
    'parsed': {'mem': {'m_bParsed': 1, 'm_pHeader': '@hdr'},
               'blk': {'hdr': {24: ('I', 68), 28: ('I', 136), 32: ('I', 153)}}},
    'not-parsed': {'mem': {'m_bParsed': 0, 'm_pHeader': '@hdr'},
                   'blk': {'hdr': {24: ('I', 68), 28: ('I', 136), 32: ('I', 153)}}},
    'flag-other': {'mem': {'m_bParsed': 256, 'm_pHeader': '@hdr'},
                   'blk': {'hdr': {24: ('I', 68), 28: ('I', 136), 32: ('I', 153)}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
