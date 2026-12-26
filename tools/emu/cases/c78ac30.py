"""CResRef::operator= (exe 0x78AC30).

Copies the eight bytes as they are and returns a copy of the new value through the hidden
result pointer (first argument), which is EAX. The last set assigns an object to itself.

The original:

  0x78AC30  mov eax,[esp+0x8]
  0x78AC34  mov edx,[eax]
  0x78AC36  mov [ecx],edx
  0x78AC38  mov eax,[eax+0x4]
  0x78AC3B  mov [ecx+0x4],eax
  0x78AC3E  mov eax,[esp+0x4]
  0x78AC42  mov [eax],edx
  0x78AC44  mov ecx,[ecx+0x4]
  0x78AC47  mov [eax+0x4],ecx
  0x78AC4A  ret 0x8
"""

CASE = {
    'name': 'CResRef::operator=',
    'short': 'CResRef::operator=',
    'exe': 0x78AC30,
    'ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': 'CResRef',
    'this_size': 0x8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}

SETS = {
    'long': {'raw': b'OLDVALUE\xee\xee\xee\xee\xee\xee\xee\xee',
             'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc'),
                      ('*', b'ABCDEFGH')]},
    'short': {'raw': b'OLDVALUE\xee\xee\xee\xee\xee\xee\xee\xee',
              'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc'),
                       ('*', b'AR1000\x00\x00')]},
    'empty': {'raw': b'OLDVALUE\xee\xee\xee\xee\xee\xee\xee\xee',
              'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc'),
                       ('*', b'\x00\x00\x00\x00\x00\x00\x00\x00')]},
    'stale-tail': {'raw': b'OLDVALUE\xee\xee\xee\xee\xee\xee\xee\xee',
                   'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc'),
                            ('*', b'\x00BCDEFGH')]},
    'high-byte': {'raw': b'OLDVALUE\xee\xee\xee\xee\xee\xee\xee\xee',
                  'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc'),
                           ('*', b'\x80BCDEFG\xff')]},
    'itself': {'raw': b'AR\x00DEFGH\xee\xee\xee\xee\xee\xee\xee\xee',
               'args': [('*', b'\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc\xcc'), '@this']},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
