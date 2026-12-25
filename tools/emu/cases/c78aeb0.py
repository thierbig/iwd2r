"""CResRef::GetResRef (exe 0x78AEB0).

All eight characters into the caller's buffer, without a terminator.

The original:

  0x78AEB0  mov eax,[esp+0x4]
  0x78AEB4  mov edx,[ecx]
  0x78AEB6  mov [eax],edx
  0x78AEB8  mov ecx,[ecx+0x4]
  0x78AEBB  mov [eax+0x4],ecx
  0x78AEBE  ret 0x4
"""

CASE = {
    'name': 'CResRef::GetResRef',
    'short': 'CResRef::GetResRef',
    'exe': 0x78AEB0,
    'ours': ('map', '?GetResRef@CResRef@@QBEXPAE@Z'),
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
