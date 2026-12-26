"""CResBitmap::GetBitDepth (exe 0x77ECA0).

biBitCount, the WORD at +0xE of the info header, zero-extended; -1 before the parse.

The original:

  0x77ECA0  mov eax,[ecx+0x58]
  0x77ECA3  test eax,eax
  0x77ECA5  je 0x77ecb3
  0x77ECA7  mov eax,[ecx+0x64]
  0x77ECAA  xor ecx,ecx
  0x77ECAC  mov cx,word [eax+0xe]
  0x77ECB0  mov eax,ecx
  0x77ECB2  ret
  0x77ECB3  or eax,0xffffffff
  0x77ECB6  ret
"""

CASE = {
    'name': 'CResBitmap::GetBitDepth',
    'short': 'CResBitmap::GetBitDepth',
    'exe': 0x77ECA0,
    'ours': ('map', '?GetBitDepth@CResBitmap@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'bits-8': {'mem': {'bParsed': 1, 'pBitmapInfoHeader': '@bih'},
               'blk': {'bih': {12: ('H', 1), 14: ('H', 8), 16: ('I', 3)}}},
    'bits-24': {'mem': {'bParsed': 1, 'pBitmapInfoHeader': '@bih'},
                'blk': {'bih': {12: ('H', 1), 14: ('H', 24), 16: ('I', 3)}}},
    'bits-65535': {'mem': {'bParsed': 1, 'pBitmapInfoHeader': '@bih'},
                   'blk': {'bih': {12: ('H', 1), 14: ('H', 65535), 16: ('I', 3)}}},
    'not-parsed': {'mem': {'bParsed': 0, 'pBitmapInfoHeader': '@bih'},
                   'blk': {'bih': {12: ('H', 1), 14: ('H', 8), 16: ('I', 3)}}},
    'flag-other': {'mem': {'bParsed': 256, 'pBitmapInfoHeader': '@bih'},
                   'blk': {'bih': {12: ('H', 1), 14: ('H', 8), 16: ('I', 3)}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
