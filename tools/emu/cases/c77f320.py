"""CResBitmap::ReleaseLoadedBitmap (exe 0x77F320).

Clears the parsed flag and the two header pointers, and leaves the pixels and palette.

The original:

  0x77F320  xor eax,eax
  0x77F322  mov [ecx+0x58],eax
  0x77F325  mov [ecx+0x60],eax
  0x77F328  mov [ecx+0x64],eax
  0x77F32B  ret
"""

CASE = {
    'name': 'CResBitmap::ReleaseLoadedBitmap',
    'short': 'CResBitmap::ReleaseLoadedBitmap',
    'exe': 0x77F320,
    'ours': ('map', '?ReleaseLoadedBitmap@CResBitmap@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x6c,
    'members': (),
    'field_mapped': False,
    'watch': (('nColors', 4), ('nXWords', 4), ('bParsed', 4), ('pBitmapData', 4),
              ('pBitmapFileHeader', 4), ('pBitmapInfoHeader', 4), ('pColorTable', 4)),
    'extra': {},
    'returns': 'void',
}

SETS = {
    'dirty': {},
    'clear': {'raw': b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
                     b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
                     b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
                     b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
                     b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
                     b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
                     b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
                     b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
                     b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
