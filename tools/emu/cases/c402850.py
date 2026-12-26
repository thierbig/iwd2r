"""CResEffect::CResEffect (exe 0x402850).

The constructor: the base constructor on the same object, the class's own vtable, and
the members below; EAX is `this`. The base (CRes::CRes) is stubbed, the object is
dirty beforehand, so a member left out keeps its garbage.

The original:

  0x402850  push esi
  0x402851  mov esi,ecx
  0x402853  call 0x77e250
  0x402858  mov [esi],0x84773c
  0x40285E  mov [esi+0x50],0x0
  0x402865  mov eax,esi
  0x402867  pop esi
  0x402868  ret
"""

CASE = {
    'name': 'CResEffect::CResEffect',
    'short': 'CResEffect::CResEffect',
    'exe': 0x402850,
    'ours': ('map', '??0CResEffect@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResEffect',
    'this_size': 0x54,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::CRes', 'base', 0),),
    'watch': (('m_bParsed', 4),),
    'extra': {
        'base_orig': 0x77E250,
        'base_ours': ('map', '??0CRes@@QAE@XZ'),
        'vtbl_orig': 0x84773C,
        'vtbl_ours': ('map', '??_7CResEffect@@6B@'),
    },
    'returns': 'ptr',
}

SETS = {
    'dirty-a5': {},
    'dirty-ff': {'raw': b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
