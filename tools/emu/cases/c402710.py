"""CResDLG::CResDLG (exe 0x402710).

The constructor: the base constructor on the same object, the class's own vtable, and
the members below; EAX is `this`. The base (CRes::CRes) is stubbed, the object is
dirty beforehand, so a member left out keeps its garbage.

The original:

  0x402710  push esi
  0x402711  mov esi,ecx
  0x402713  call 0x77e250
  0x402718  mov [esi],0x8476f4
  0x40271E  mov [esi+0x50],0x0
  0x402725  mov eax,esi
  0x402727  pop esi
  0x402728  ret
"""

CASE = {
    'name': 'CResDLG::CResDLG',
    'short': 'CResDLG::CResDLG',
    'exe': 0x402710,
    'ours': ('map', '??0CResDLG@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResDLG',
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
        'vtbl_orig': 0x8476F4,
        'vtbl_ours': ('map', '??_7CResDLG@@6B@'),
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
