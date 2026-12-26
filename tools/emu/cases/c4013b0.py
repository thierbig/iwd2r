"""CResUI::CResUI (exe 0x4013B0).

The constructor: the base constructor on the same object, the class's own vtable, and
the members below; EAX is `this`. The base (CRes::CRes) is stubbed, the object is
dirty beforehand, so a member left out keeps its garbage.

The original:

  0x4013B0  push esi
  0x4013B1  mov esi,ecx
  0x4013B3  call 0x77e250
  0x4013B8  xor eax,eax
  0x4013BA  mov [esi+0x5c],eax
  0x4013BD  mov [esi+0x50],eax
  0x4013C0  mov [esi+0x54],eax
  0x4013C3  mov [esi+0x58],eax
  0x4013C6  mov [esi],0x8475d4
  0x4013CC  mov eax,esi
  0x4013CE  pop esi
  0x4013CF  ret
"""

CASE = {
    'name': 'CResUI::CResUI',
    'short': 'CResUI::CResUI',
    'exe': 0x4013B0,
    'ours': ('map', '??0CResUI@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResUI',
    'this_size': 0x60,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::CRes', 'base', 0),),
    'watch': (('m_pHeader', 4), ('m_pPanels', 4), ('m_pControlTable', 4), ('m_bParsed', 4)),
    'extra': {
        'base_orig': 0x77E250,
        'base_ours': ('map', '??0CRes@@QAE@XZ'),
        'vtbl_orig': 0x8475D4,
        'vtbl_ours': ('map', '??_7CResUI@@6B@'),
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
