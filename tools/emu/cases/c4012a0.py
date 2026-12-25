"""CResWED::GetTiledObjects (exe 0x4012A0).

The door records: the header plus its offset at +0x18; NULL before the parse.

The original:

  0x4012A0  mov eax,[ecx+0x68]
  0x4012A3  test eax,eax
  0x4012A5  jne 0x4012aa
  0x4012A7  xor eax,eax
  0x4012A9  ret
  0x4012AA  mov ecx,[ecx+0x50]
  0x4012AD  mov eax,[ecx+0x18]
  0x4012B0  add eax,ecx
  0x4012B2  ret
"""

CASE = {
    'name': 'CResWED::GetTiledObjects',
    'short': 'CResWED::GetTiledObjects',
    'exe': 0x4012A0,
    'ours': ('map', '?GetTiledObjects@CResWED@@QAEPAUWED_TiledObject_st@@XZ'),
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
               'blk': {'hdr': {20: ('I', 17), 24: ('I', 68), 28: ('I', 136)}}},
    'not-parsed': {'mem': {'m_bParsed': 0, 'm_pHeader': '@hdr'},
                   'blk': {'hdr': {20: ('I', 17), 24: ('I', 68), 28: ('I', 136)}}},
    'flag-other': {'mem': {'m_bParsed': 256, 'm_pHeader': '@hdr'},
                   'blk': {'hdr': {20: ('I', 17), 24: ('I', 68), 28: ('I', 136)}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
