"""CResRef::CResRef (exe 0x78A960).

The empty constructor: eight zero bytes and nothing past them; EAX is `this`.

The original:

  0x78A960  mov eax,ecx
  0x78A962  mov [eax],0x0
  0x78A968  mov [eax+0x4],0x0
  0x78A96F  ret
"""

CASE = {
    'name': 'CResRef::CResRef',
    'short': 'CResRef::CResRef',
    'exe': 0x78A960,
    'ours': ('map', '??0CResRef@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResRef',
    'this_size': 0x8,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}

SETS = {
    'dirty': {'raw': b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
