"""CResPLT::CResPLT (exe 0x77F330).

The constructor: the base constructor on the same object, the class's own vtable, and
the members below; EAX is `this`. The base (CRes::CRes) is stubbed, the object is
dirty beforehand, so a member left out keeps its garbage.

The original:

  0x77F330  push esi
  0x77F331  mov esi,ecx
  0x77F333  call 0x77e250
  0x77F338  xor eax,eax
  0x77F33A  mov [esi],0x85dadc
  0x77F340  mov [esi+0x50],eax
  0x77F343  mov [esi+0x54],eax
  0x77F346  mov [esi+0x58],eax
  0x77F349  mov eax,esi
  0x77F34B  pop esi
  0x77F34C  ret
"""

CASE = {
    'name': 'CResPLT::CResPLT',
    'short': 'CResPLT::CResPLT',
    'exe': 0x77F330,
    'ours': ('map', '??0CResPLT@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResPLT',
    'this_size': 0x5c,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::CRes', 'base', 0),),
    'watch': (('field_50', 4), ('field_54', 4), ('field_58', 4)),
    'extra': {
        'base_orig': 0x77E250,
        'base_ours': ('map', '??0CRes@@QAE@XZ'),
        'vtbl_orig': 0x85DADC,
        'vtbl_ours': ('map', '??_7CResPLT@@6B@'),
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
