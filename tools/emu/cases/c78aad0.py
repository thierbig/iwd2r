"""CResRef::CopyToString (exe 0x78AAD0).

All eight characters, then a zero at the ninth: garbage after an earlier zero is copied too.

The original:

  0x78AAD0  mov eax,[esp+0x4]
  0x78AAD4  mov edx,[ecx]
  0x78AAD6  mov [eax],edx
  0x78AAD8  mov ecx,[ecx+0x4]
  0x78AADB  mov [eax+0x4],ecx
  0x78AADE  mov byte [eax+0x8],0x0
  0x78AAE2  ret 0x4
"""

CASE = {
    'name': 'CResRef::CopyToString',
    'short': 'CResRef::CopyToString',
    'exe': 0x78AAD0,
    'ours': ('map', '?CopyToString@CResRef@@QBEXPAD@Z'),
    'convention': 'thiscall',
    'this_class': 'CResRef',
    'this_size': 0x8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}

SETS = {
    'long': {'raw': b'ABCDEFGH\xee\xee\xee\xee\xee\xee\xee\xee',
             'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc')]},
    'short': {'raw': b'AR1000\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee',
              'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc')]},
    'empty': {'raw': b'\x00\x00\x00\x00\x00\x00\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee',
              'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc')]},
    'stale-tail': {'raw': b'\x00BCDEFGH\xee\xee\xee\xee\xee\xee\xee\xee',
                   'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc')]},
    'high-byte': {'raw': b'\x80BCDEFG\xff\xee\xee\xee\xee\xee\xee\xee',
                  'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc')]},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
