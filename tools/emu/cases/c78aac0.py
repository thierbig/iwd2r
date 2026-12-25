"""CResRef::IsValid (exe 0x78AAC0).

1 when the first character is not zero, whatever follows it.

The original:

  0x78AAC0  mov dl,byte [ecx]
  0x78AAC2  xor eax,eax
  0x78AAC4  test dl,dl
  0x78AAC6  setne al
  0x78AAC9  ret
"""

CASE = {
    'name': 'CResRef::IsValid',
    'short': 'CResRef::IsValid',
    'exe': 0x78AAC0,
    'ours': ('map', '?IsValid@CResRef@@QBEHXZ'),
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
