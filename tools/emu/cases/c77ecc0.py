"""CResBitmap::GetColorCount (exe 0x77ECC0).

The number of colours; 0 in the file means 256; -1 before the parse.

The original:

  0x77ECC0  mov eax,[ecx+0x58]
  0x77ECC3  test eax,eax
  0x77ECC5  je 0x77ecd4
  0x77ECC7  mov eax,[ecx+0x50]
  0x77ECCA  test eax,eax
  0x77ECCC  jne 0x77ecd7
  0x77ECCE  mov eax,0x100
  0x77ECD3  ret
  0x77ECD4  or eax,0xffffffff
  0x77ECD7  ret
"""

CASE = {
    'name': 'CResBitmap::GetColorCount',
    'short': 'CResBitmap::GetColorCount',
    'exe': 0x77ECC0,
    'ours': ('map', '?GetColorCount@CResBitmap@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'sixteen': {'mem': {'bParsed': 1, 'nColors': 16, 'nXWords': 9}},
    'zero': {'mem': {'bParsed': 1, 'nColors': 0, 'nXWords': 9}},
    'negative': {'mem': {'bParsed': 1, 'nColors': -5, 'nXWords': 9}},
    'not-parsed': {'mem': {'bParsed': 0, 'nColors': 16, 'nXWords': 9}},
    'flag-other': {'mem': {'bParsed': 256, 'nColors': 16, 'nXWords': 9}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
