"""CResRef::operator! (exe 0x78AC20).

operator!: 1 when the first character is zero, whatever follows it.

The original:

  0x78AC20  mov dl,byte [ecx]
  0x78AC22  xor eax,eax
  0x78AC24  test dl,dl
  0x78AC26  sete al
  0x78AC29  ret
"""

CASE = {
    'name': 'CResRef::operator!',
    'short': 'CResRef::operator!',
    'exe': 0x78AC20,
    'ours': ('map', '??7CResRef@@QBEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResRef',
    'this_size': 0x8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'long': {'raw': b'ABCDEFGH\xee\xee\xee\xee\xee\xee\xee\xee'},
    'short': {'raw': b'AR1000\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee'},
    'empty': {'raw': b'\x00\x00\x00\x00\x00\x00\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee'},
    'stale-tail': {'raw': b'\x00BCDEFGH\xee\xee\xee\xee\xee\xee\xee\xee'},
    'high-byte': {'raw': b'\x80BCDEFG\xff\xee\xee\xee\xee\xee\xee\xee'},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
