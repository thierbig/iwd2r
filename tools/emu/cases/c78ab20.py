"""CResRef::operator!= (exe 0x78AB20).

operator!=(CString): the exe negates its operator== (0x78ABB0), ours asks its operator!= for
character pointers; both run for real, so what is compared is the answer. Eight characters
count, without regard to case; a high byte differs from itself (signed against unsigned).

The original:

  0x78AB20  mov eax,[esp+0x4]
  0x78AB24  mov eax,[eax]
  0x78AB26  push eax
  0x78AB27  call 0x78abb0
  0x78AB2C  neg eax
  0x78AB2E  sbb eax,eax
  0x78AB30  inc eax
  0x78AB31  ret 0x4
"""

CASE = {
    'name': 'CResRef::operator!=',
    'short': 'CResRef::operator!=',
    'exe': 0x78AB20,
    'ours': ('map', '??9CResRef@@QBEHABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CResRef',
    'this_size': 0x8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'same': {'raw': b'AR1000\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee', 'args': [('s', b'AR1000')]},
    'case-name': {'raw': b'AR1000\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee',
                  'args': [('s', b'ar1000')]},
    'case-ref': {'raw': b'ar1000\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee',
                 'args': [('s', b'AR1000')]},
    'shorter': {'raw': b'AR1000\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee', 'args': [('s', b'AR10')]},
    'longer': {'raw': b'AR10\x00\x00\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee',
               'args': [('s', b'AR1000')]},
    'both-empty': {'raw': b'\x00\x00\x00\x00\x00\x00\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee',
                   'args': [('s', b'')]},
    'empty-name': {'raw': b'AR1000\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee', 'args': [('s', b'')]},
    'empty-ref': {'raw': b'\x00\x00\x00\x00\x00\x00\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee',
                  'args': [('s', b'AR1000')]},
    'eight': {'raw': b'ABCDEFGH\xee\xee\xee\xee\xee\xee\xee\xee', 'args': [('s', b'abcdefgh')]},
    'ninth-ignored': {'raw': b'ABCDEFGH\xee\xee\xee\xee\xee\xee\xee\xee',
                      'args': [('s', b'ABCDEFGHI')]},
    'last-differs': {'raw': b'ABCDEFGH\xee\xee\xee\xee\xee\xee\xee\xee',
                     'args': [('s', b'ABCDEFGX')]},
    'high-byte': {'raw': b'\x80A\x00\x00\x00\x00\x00\x00\xee\xee\xee\xee\xee\xee\xee\xee',
                  'args': [('s', b'\x80A')]},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
