"""CResItem::CResItem (exe 0x401560).

The constructor: the base constructor on the same object, the class's own vtable, and
the members below; EAX is `this`. The base (CRes::CRes) is stubbed, the object is
dirty beforehand, so a member left out keeps its garbage.

The original:

  0x401560  push esi
  0x401561  mov esi,ecx
  0x401563  call 0x77e250
  0x401568  xor eax,eax
  0x40156A  mov [esi+0x5c],eax
  0x40156D  mov [esi+0x50],eax
  0x401570  mov [esi+0x54],eax
  0x401573  mov [esi+0x58],eax
  0x401576  mov [esi],0x8475f8
  0x40157C  mov eax,esi
  0x40157E  pop esi
  0x40157F  ret
"""

CASE = {
    'name': 'CResItem::CResItem',
    'short': 'CResItem::CResItem',
    'exe': 0x401560,
    'ours': ('map', '??0CResItem@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResItem',
    'this_size': 0x60,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::CRes', 'base', 0),),
    'watch': (('m_pAbilities', 4), ('m_pEffects', 4), ('m_pHeader', 4), ('m_bParsed', 4)),
    'extra': {
        'base_orig': 0x77E250,
        'base_ours': ('map', '??0CRes@@QAE@XZ'),
        'vtbl_orig': 0x8475F8,
        'vtbl_ours': ('map', '??_7CResItem@@6B@'),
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
