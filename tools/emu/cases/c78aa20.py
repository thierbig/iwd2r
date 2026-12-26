"""CResRef::GetResRef (exe 0x78AA20).

The address of the eight characters, which is the object's.

The original:

  0x78AA20  mov eax,ecx
  0x78AA22  ret
"""

CASE = {
    'name': 'CResRef::GetResRef',
    'short': 'CResRef::GetResRef',
    'exe': 0x78AA20,
    'ours': ('map', '?GetResRef@CResRef@@QBEPBEXZ'),
    'convention': 'thiscall',
    'this_class': 'CResRef',
    'this_size': 0x8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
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
