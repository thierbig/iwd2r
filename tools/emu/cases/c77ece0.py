"""CResBitmap::GetColorTable (exe 0x77ECE0).

The palette once the bitmap is parsed, otherwise NULL.

The original:

  0x77ECE0  mov eax,[ecx+0x58]
  0x77ECE3  test eax,eax
  0x77ECE5  je 0x77eceb
  0x77ECE7  mov eax,[ecx+0x68]
  0x77ECEA  ret
  0x77ECEB  xor eax,eax
  0x77ECED  ret
"""

CASE = {
    'name': 'CResBitmap::GetColorTable',
    'short': 'CResBitmap::GetColorTable',
    'exe': 0x77ECE0,
    'ours': ('map', '?GetColorTable@CResBitmap@@QAEPAURGBQUAD@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'parsed': {'mem': {'bParsed': 1, 'pColorTable': 305419896, 'pBitmapInfoHeader': 273}},
    'not-parsed': {'mem': {'bParsed': 0, 'pColorTable': 305419896, 'pBitmapInfoHeader': 273}},
    'flag-other': {'mem': {'bParsed': 256, 'pColorTable': 305419896, 'pBitmapInfoHeader': 273}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
